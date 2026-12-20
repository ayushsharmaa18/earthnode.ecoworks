# Earthnode Ecoworks - Official Website

A premium, inspiring website for Earthnode Ecoworks - an environmental movement based in India focused on creating measurable environmental impact through community action, technology, and collaboration.

## 🌱 Vision
To create a world where communities, innovation and nature thrive together through measurable environmental actions.

## 🎯 Mission
To empower individuals and organizations to contribute toward environmental conservation through collaboration, technology, education, and community-driven initiatives.

## 🎨 Design Philosophy
- **Premium & Inspiring**: Feels like Apple, Patagonia, WWF, Stripe, Linear, Notion
- **Minimal**: Lots of whitespace, large typography, beautiful imagery
- **Emotional Impact**: Creates trust, hope, purpose, and professionalism within 5 seconds
- **Thoughtful Animations**: Fade, parallax, scroll reveal, floating leaves, soft gradients
- **Pixel Perfect**: Responsive on desktop, tablet, mobile (especially iPhone)

## 🎨 Color Palette
- **Forest Green**: `#042b1d`, `#0d5a3b` (Primary)
- **Emerald Green**: `#10b981`, `#059669` (Secondary/Accent)
- **White**: `#ffffff` (Background/Text)

## 🔤 Typography
- **Headings**: Space Grotesk (Bold, impactful)
- **Body**: Inter (Clean, readable)
- **Accents**: Manrope (Buttons, UI elements)

## 🏗️ Architecture
```
earthnode.ecoworks/
├── index.html          # Main HTML structure
├── style.css           # All styling (CSS3, modern features)
├── script.js           # Interactivity, animations, functionality
├── assets/             # Images, icons, media
│   ├── logo.png        # Primary logo
│   ├── hero-bg.jpg     # Hero background image
│   ├── vision.jpg      # Vision section image
│   └── favicon.ico     # Browser favicon
└── README.md           # This file
```

## ✨ Features Implemented
- **Responsive Design**: Works flawlessly on all devices
- **Smooth Animations**: Scroll-triggered, hover effects, floating elements
- **Interactive Navigation**: Mobile-friendly menu with smooth transitions
- **Tabbed Content**: Focus areas section with smooth tab switching
- **Custom Cursor**: Enhanced user experience with animated cursor
- **Performance Optimized**: Efficient JS, CSS optimizations
- **SEO Ready**: Proper meta tags, semantic HTML, structured data ready
- **Accessibility**: ARIA labels, proper contrast, keyboard navigation
- **Print Optimized**: Clean print stylesheet

## 🚀 Sections
1. **Hero** - Cinematic full-screen introduction
2. **Vision** - Our aspirational future
3. **Mission** - How we achieve our vision
4. **Core Values** - Our guiding principles
5. **Focus Areas** - Our six key initiatives (Tree Plantation, Waste Management, etc.)
6. **Why Earthnode** - What makes us different
7. **Impact** - Current and projected impact metrics
8. **Gallery** - Placeholder for visual storytelling
9. **Volunteer CTA** - Call to action for joining the movement
10. **Footer** - Comprehensive navigation and contact info

## 🛠️ Development
Built with:
- HTML5 (Semantic)
- CSS3 (Custom properties, Flexbox, Grid, Animations)
- Vanilla JavaScript (No frameworks for lightweight performance)
- Google Fonts (Inter, Manrope, Space Grotesk)

## 📱 Responsiveness
Tested and optimized for:
- Desktop: 1920px+
- Laptop: 1024px-1280px
- Tablet: 768px-1024px
- Mobile: 320px-768px
- Special attention to iPhone devices

## 🔧 Installation & Deployment
1. Clone or download this repository
2. `python -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt`
4. `cp .env.example .env` and fill in your Razorpay keys (test keys while developing)
5. `python run.py` and visit `http://localhost:5000/donate`
6. Deploy to Vercel or any Flask-compatible hosting service

## 💳 Donations (Razorpay)

The donate page accepts one-time donations through [Razorpay](https://razorpay.com)
using the Orders API (server-side order creation + signature verification).

Flow:

1. Donor submits name, email and amount on `/donate`
2. `POST /api/create-order` creates a Razorpay Order server-side
   (`app.razorpay_client.order.create`). Minimum amount is 100 paise (₹1).
3. The Razorpay Checkout popup opens with the `order_id` — the amount can't be tampered with
4. After payment, `POST /api/verify-payment` recomputes the Razorpay signature
   as `HMAC-SHA256(order_id + "|" + payment_id, RAZORPAY_KEY_SECRET)` and only
   marks the donation as paid when it matches (constant-time comparison)
5. Donor lands on `/donate/success` with their payment reference

Environment variables:

| Variable              | Where to get it                                        |
| --------------------- | ------------------------------------------------------ |
| `RAZORPAY_KEY_ID`     | https://dashboard.razorpay.com/app/keys                |
| `RAZORPAY_KEY_SECRET` | https://dashboard.razorpay.com/app/keys                |
| `DATABASE_URL`        | Optional locally; needed on Vercel to persist donations |

Notes:

- Donations are recorded in the `donations` table (run `flask db migrate` /
  `flask db upgrade` after adding the model, or create the table however you
  provision the database).
- Even without a database the payment still completes — the success page will
  show the Razorpay payment ID.
- Donor receipts: email the donor using the stored payment reference; donation
  amounts are fetched from Razorpay at verification time, never from the browser.

## 🎯 Future Enhancements
- Actual image assets in `/assets` folder
- Blog section integration
- Donation/payment processing
- Volunteer management system
- Impact tracking dashboard
- Multi-language support
- Blog/news section
- Event calendar

## 💡 Design Inspiration
- **Apple**: Premium feel, whitespace, typography
- **Patagonia**: Environmental mission, authentic imagery
- **WWF**: Conservation focus, impact visualization
- **Stripe**: Clean UI, thoughtful interactions
- **Linear**: Modern aesthetics, micro-interactions
- **Notion**: Versatility, clean information architecture

## 📝 Note on Images
Currently using CSS gradients and placeholder backgrounds. Replace with actual high-quality environmental photography:
- Hero background: Lush forest or diverse landscape
- Vision section: Community planting trees or clean water initiative
- Other sections: Relevant environmental action photos

## 🌍 Impact Tracking
The impact section is designed to eventually connect to a live API showing real-time metrics:
- Trees planted
- Waste diverted
- Water conserved
- Communities engaged
- Volunteers mobilized

---

*Built with passion for the planet. Join us in connecting, collaborating, and creating impact.*