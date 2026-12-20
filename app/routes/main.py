from flask import Blueprint, current_app, render_template, request, redirect, url_for, flash, jsonify
from uuid import uuid4
import hashlib
import hmac
import requests
from requests.auth import HTTPBasicAuth
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Campaign, ContactMessage, VolunteerApplication, Subscriber, Donation
from app.forms import ContactForm, VolunteerForm, NewsletterForm
from sqlalchemy.exc import SQLAlchemyError


RAZORPAY_BASE_URL = "https://api.razorpay.com/v1"

main_bp = Blueprint("main", __name__)


DATABASE_UNAVAILABLE_MESSAGE = (
    "This feature is temporarily unavailable while our data service is being configured."
)

DONATION_MIN_AMOUNT = 1            # rupees (Razorpay minimum is 100 paise)
DONATION_MAX_AMOUNT = 1_000_000    # rupees (₹10 lakh)


def _razorpay_basic_auth():
    """Basic-auth tuple for Razorpay API calls (Key ID, Key Secret).

    The secret is read from the environment and never leaves the server.
    """
    return HTTPBasicAuth(
        current_app.config.get("RAZORPAY_KEY_ID", ""),
        current_app.config.get("RAZORPAY_KEY_SECRET", ""),
    )


def database_is_available():
    """Return whether persistence is configured and usable for this request."""
    return current_app.config["DATABASE_CONFIGURED"]


@main_bp.route("/")
def home():
    database_unavailable = not database_is_available()
    try:
        if database_unavailable:
            raise SQLAlchemyError()
        featured_campaigns = (
            Campaign.query.filter_by(
                is_active=True,
                is_featured=True
            )
            .order_by(Campaign.created_at.desc())
            .limit(6)
            .all()
        )
    except SQLAlchemyError:
        featured_campaigns = []
    newsletter_form = NewsletterForm()
    return render_template("Index.html", campaigns=featured_campaigns, newsletter_form=newsletter_form)


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/campaigns")
def campaigns():
    pillar = request.args.get("pillar")
    database_unavailable = not database_is_available()
    try:
        if database_unavailable:
            raise SQLAlchemyError()
        query = Campaign.query.filter_by(is_active=True)
        if pillar:
            query = query.filter_by(pillar=pillar)
        all_campaigns = query.order_by(Campaign.created_at.desc()).all()
    except SQLAlchemyError:
        all_campaigns = []
        database_unavailable = True
    return render_template(
        "campaigns.html",
        campaigns=all_campaigns,
        active_pillar=pillar,
        database_unavailable=database_unavailable,
    )


@main_bp.route("/campaigns/<slug>")
def campaign_detail(slug):
    if not database_is_available():
        flash(DATABASE_UNAVAILABLE_MESSAGE, "info")
        return redirect(url_for("main.campaigns"))
    try:
        campaign = Campaign.query.filter_by(slug=slug, is_active=True).first_or_404()
    except SQLAlchemyError:
        flash(DATABASE_UNAVAILABLE_MESSAGE, "info")
        return redirect(url_for("main.campaigns"))
    return render_template("campaign_detail.html", campaign=campaign)


@main_bp.route("/get-involved", methods=["GET", "POST"])
def get_involved():
    form = VolunteerForm()
    if form.validate_on_submit():
        if not database_is_available():
            flash(DATABASE_UNAVAILABLE_MESSAGE + " Please contact us by email.", "info")
            return redirect(url_for("main.get_involved"))
        application = VolunteerApplication(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data,
            interest=form.interest.data,
            message=form.message.data,
        )
        try:
            db.session.add(application)
            db.session.commit()
            flash("Thank you! We've received your application and will reach out soon.", "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash(DATABASE_UNAVAILABLE_MESSAGE + " Please contact us by email.", "info")
        return redirect(url_for("main.get_involved"))
    return render_template("get_involved.html", form=form)


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        if not database_is_available():
            flash(DATABASE_UNAVAILABLE_MESSAGE + " Please email us directly.", "info")
            return redirect(url_for("main.contact"))
        msg = ContactMessage(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data,
            message=form.message.data,
        )
        try:
            db.session.add(msg)
            db.session.commit()
            flash("Your message has been sent. We'll get back to you shortly.", "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash(DATABASE_UNAVAILABLE_MESSAGE + " Please email us directly.", "info")
        return redirect(url_for("main.contact"))
    return render_template("contact.html", form=form)


@main_bp.route("/donate")
def donate():
    razorpay_enabled = current_app.razorpay_client is not None
    return render_template(
        "donate.html",
        razorpay_enabled=razorpay_enabled,
        razorpay_key_id=current_app.config["RAZORPAY_KEY_ID"] if razorpay_enabled else None,
    )


@main_bp.route("/api/create-order", methods=["POST"])
def create_donation_order():
    """Create a Razorpay Order for a donation.

    Server-side order creation is required for the secure Checkout flow:
    the amount is fixed here (in rupees) and converted to paise, so it
    can never be tampered with in the browser.
    """
    client = current_app.razorpay_client
    if client is None:
        return (
            jsonify(
                {
                    "error": "Online payments are temporarily unavailable. "
                    "Please use the bank-transfer details or contact us."
                }
            ),
            503,
        )

    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()[:120]
    email = str(data.get("email") or "").strip()[:120]

    try:
        amount = int(data.get("amount"))
    except (TypeError, ValueError):
        amount = 0

    if amount < DONATION_MIN_AMOUNT or amount > DONATION_MAX_AMOUNT:
        return (
            jsonify(
                {
                    "error": (
                        f"Amount must be between ₹{DONATION_MIN_AMOUNT:,} "
                        f"and ₹{DONATION_MAX_AMOUNT:,}."
                    )
                }
            ),
            400,
        )

    try:
        response = requests.post(
            f"{RAZORPAY_BASE_URL}/orders",
            json={
                "amount": amount * 100,  # rupees -> paise (minimum 100)
                "currency": "INR",
                "receipt": f"don_{uuid4().hex[:16]}",
                "notes": {
                    "purpose": "donation",
                    "donor_name": name,
                    "donor_email": email,
                },
            },
            auth=_razorpay_basic_auth(),
            timeout=10,
        )
    except requests.exceptions.RequestException as exc:
        current_app.logger.exception("Razorpay order creation failed: %s", exc)
        return (
            jsonify(
                {"error": "Payment gateway is temporarily unreachable. Please try again shortly."}
            ),
            502,
        )

    if response.status_code == 401:
        current_app.logger.error("Razorpay authentication failed: %s", response.text)
        return (
            jsonify(
                {
                    "error": "Payment gateway authentication failed. "
                    "Check RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET."
                }
            ),
            401,
        )
    if response.status_code >= 400:
        current_app.logger.error(
            "Razorpay API error %s: %s", response.status_code, response.text
        )
        return jsonify({"error": "Payment gateway error. Please try again shortly."}), 500

    order = response.json()
    return jsonify(
        {
            "order_id": order["id"],
            "amount": order["amount"],
            "amount_paise": order["amount"],
            "currency": order.get("currency", "INR"),
            "key_id": current_app.config.get("RAZORPAY_KEY_ID", ""),
        }
    )


@main_bp.route("/api/verify-payment", methods=["POST"])
def verify_donation():
    """Verify the Razorpay payment signature and record the donation.

    Algorithm: HMAC-SHA256(order_id + "|" + payment_id, RAZORPAY_KEY_SECRET)
    compared (constant-time) with the razorpay_signature returned to the
    browser. The payment is only marked as received when they match.
    """
    data = request.get_json(silent=True) or {}
    order_id = str(data.get("order_id") or "")
    payment_id = str(data.get("payment_id") or "")
    signature = str(data.get("signature") or "")
    name = str(data.get("name") or "").strip()[:120]
    email = str(data.get("email") or "").strip()[:120]

    if not (order_id and payment_id and signature):
        return jsonify({"error": "Missing payment details."}), 400

    key_secret = current_app.config.get("RAZORPAY_KEY_SECRET") or ""
    expected = hmac.new(
        key_secret.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        current_app.logger.warning(
            "Razorpay signature verification failed for order %s payment %s",
            order_id,
            payment_id,
        )
        return jsonify({"error": "Payment could not be verified."}), 400

    # Use the canonical amount/status from Razorpay rather than the browser.
    amount_paise = 0
    payment_status = "authorized"
    try:
        payment_response = requests.get(
            f"{RAZORPAY_BASE_URL}/payments/{payment_id}",
            auth=_razorpay_basic_auth(),
            timeout=10,
        )
        if payment_response.ok:
            payment = payment_response.json()
            amount_paise = int(payment.get("amount") or 0)
            payment_status = str(payment.get("status") or "authorized")
    except requests.exceptions.RequestException as exc:
        current_app.logger.warning("Could not fetch Razorpay payment %s: %s", payment_id, exc)

    try:
        existing = Donation.query.filter_by(payment_id=payment_id).first()
        if existing is None:
            donation = Donation(
                order_id=order_id,
                payment_id=payment_id,
                signature=signature,
                amount=amount_paise // 100,
                currency="INR",
                name=name or None,
                email=email or None,
                status="captured" if payment_status == "captured" else payment_status,
            )
            db.session.add(donation)
            db.session.commit()
    except (SQLAlchemyError, IntegrityError):
        db.session.rollback()
        current_app.logger.exception("Failed to record donation %s", payment_id)

    return jsonify(
        {
            "success": True,
            "redirect": url_for("main.donate_success", payment_id=payment_id),
        }
    )


@main_bp.route("/donate/success")
def donate_success():
    payment_id = request.args.get("payment_id", "")
    donation = None
    if payment_id:
        try:
            donation = Donation.query.filter_by(payment_id=payment_id).first()
        except SQLAlchemyError:
            donation = None
    if not donation and not payment_id:
        return render_template("404.html"), 404
    return render_template(
        "donate_success.html",
        donation=donation,
        payment_id=payment_id,
    )


@main_bp.route("/newsletter/subscribe", methods=["POST"])
def newsletter_subscribe():
    form = NewsletterForm()
    if form.validate_on_submit():
        if not database_is_available():
            flash(DATABASE_UNAVAILABLE_MESSAGE, "info")
        else:
            try:
                existing = Subscriber.query.filter_by(email=form.email.data).first()
                if existing:
                    flash("You're already subscribed. Thanks for sticking with us!", "info")
                else:
                    sub = Subscriber(email=form.email.data)
                    db.session.add(sub)
                    db.session.commit()
                    flash("Subscribed! Watch your inbox for updates.", "success")
            except (IntegrityError, SQLAlchemyError):
                db.session.rollback()
                flash(DATABASE_UNAVAILABLE_MESSAGE, "info")
    else:
        flash("Please enter a valid email address.", "danger")
    return redirect(request.referrer or url_for("main.home"))
