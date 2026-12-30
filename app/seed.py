from sqlalchemy.orm import Session
from app.models import BlogPost, Project, Service, TeamMember, Testimonial, User
from app.security import hash_password


def seed_database(db: Session):
    if db.query(User).filter(User.is_admin.is_(True)).count() == 0:
        db.add(
            User(
                name="TheCoreTech Admin",
                email="admin@thecoretech.in",
                phone="+91 9000000000",
                password_hash=hash_password("Admin@1234"),
                is_admin=True,
            )
        )

    if db.query(Service).count() == 0:
        services = [
            Service(
                slug="web-development",
                title="Custom Web Development",
                tagline="Fast, SEO-ready websites & full-stack web apps built to convert.",
                description="From high-converting landing pages to custom FastAPI/React SaaS dashboards, we engineer responsive, maintainable web products tailored to your business goals.",
                icon="code",
                features="Responsive UI across mobile, tablet & desktop\nFastAPI / Django / Next.js backend architecture\nREST API & SQLite/PostgreSQL database setup\nTechnical SEO, meta tags & Core Web Vitals\nAdmin panel & deployment included",
                price_label="₹18,000+",
                billing_cycle="starting",
                delivery_time="2–4 weeks",
                is_popular=False,
                sort_order=1,
            ),
            Service(
                slug="ecommerce-solutions",
                title="E-Commerce Stores",
                tagline="Online stores built for smooth checkout and repeat orders.",
                description="Complete storefronts with product filtering, cart management, Razorpay/Stripe payments, order tracking, and mobile-first checkout flows that reduce drop-offs.",
                icon="shopping-bag",
                features="Custom product catalog & smart search\nRazorpay, UPI & Stripe payment integration\nOrder tracking & invoice generation\nInventory & coupon management dashboard\nConversion-focused mobile checkout",
                price_label="₹32,000+",
                billing_cycle="starting",
                delivery_time="3–5 weeks",
                is_popular=True,
                sort_order=2,
            ),
            Service(
                slug="ui-ux-design",
                title="UI/UX & Brand Design",
                tagline="Clear, modern interfaces that make customers trust you instantly.",
                description="We turn rough ideas into clean Figma wireframes, design systems, and clickable prototypes before writing a single line of production code.",
                icon="palette",
                features="User flow mapping & wireframes\nHigh-fidelity Figma UI kits & prototypes\nMobile-first responsive layouts\nAccessible typography & color systems\nDeveloper-ready handoff specs",
                price_label="₹12,000+",
                billing_cycle="starting",
                delivery_time="1–2 weeks",
                is_popular=False,
                sort_order=3,
            ),
            Service(
                slug="automation-seo",
                title="SEO & Growth Automation",
                tagline="Get found on Google and automate repetitive workflows.",
                description="Improve organic search visibility with structured audits, speed optimization, analytics setup, and Python automation scripts that save hours every week.",
                icon="trending-up",
                features="On-page SEO & schema markup setup\nGoogle Analytics 4 & Search Console\nPage speed & image optimization\nCustom lead capture & email automation\nMonthly performance reporting",
                price_label="₹9,500",
                billing_cycle="per month",
                delivery_time="Ongoing",
                is_popular=False,
                sort_order=4,
            ),
        ]
        db.add_all(services)

    if db.query(TeamMember).count() == 0:
        team = [
            TeamMember(
                name="Mohit Karn",
                role="Founder & Full-Stack Engineer",
                specialty="Python, FastAPI, System Architecture & Web Products",
                bio="Leads backend engineering, API design, and product delivery at TheCoreTech. Focused on building fast, reliable web apps that solve practical business problems without unnecessary bloat.",
                skills="Python, FastAPI, SQL, JavaScript, REST APIs, Git, Deployment",
                experience="3+ yrs building web apps",
                location="India",
                availability="Open for new projects",
                email="hello@thecoretech.in",
                avatar_url="https://api.dicebear.com/9.x/initials/svg?seed=MK&backgroundColor=0f172a&textColor=10b981&fontWeight=700",
                github_url="https://github.com",
                linkedin_url="https://linkedin.com",
                sort_order=1,
            ),
            TeamMember(
                name="Jagriti Verma",
                role="Frontend & UI Engineer",
                specialty="Responsive Interfaces, CSS Motion & Accessibility",
                bio="Crafts clean, mobile-first interfaces and smooth micro-interactions that feel effortless on every screen size. Ensures design consistency from wireframe to production.",
                skills="HTML5, CSS3, JavaScript, Bootstrap, Figma, Animations",
                experience="2+ yrs frontend design",
                location="India",
                availability="Open for UI projects",
                email="design@thecoretech.in",
                avatar_url="https://api.dicebear.com/9.x/initials/svg?seed=JV&backgroundColor=0f172a&textColor=14b8a6&fontWeight=700",
                github_url="https://github.com",
                linkedin_url="https://linkedin.com",
                sort_order=2,
            ),
            TeamMember(
                name="Aastha Singh",
                role="Content & SEO Strategist",
                specialty="Technical SEO, Copywriting & Client Growth",
                bio="Helps businesses turn website traffic into real inquiries through clear messaging, keyword strategy, structured blog content, and conversion audits.",
                skills="Technical SEO, Copywriting, GA4, Content Strategy, Audits",
                experience="2+ yrs digital growth",
                location="India",
                availability="Open for retainers",
                email="growth@thecoretech.in",
                avatar_url="https://api.dicebear.com/9.x/initials/svg?seed=AS&backgroundColor=0f172a&textColor=34d399&fontWeight=700",
                github_url=None,
                linkedin_url="https://linkedin.com",
                sort_order=3,
            ),
        ]
        db.add_all(team)

    if db.query(Project).count() == 0:
        projects = [
            Project(
                slug="shopledger-inventory-web-app",
                title="ShopLedger — Retail Billing & Inventory",
                client_name="Local Retail Merchants",
                category="web",
                summary="A clean invoicing, stock tracking, and daily sales dashboard built for small retail shops.",
                challenge="Small shop owners were juggling paper bills and spreadsheets, leading to missed stock alerts and slow end-of-day reconciliation.",
                solution="Built a responsive web app with instant GST-ready invoicing, low-stock warnings, customer credit ledger, and real-time profit summaries backed by a relational SQL database.",
                result_metric="65% faster daily billing",
                tech_stack="Python, FastAPI, SQLite, JavaScript, Chart.js",
                image_url="https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=1000&q=80",
                live_url=None,
                year="2026",
                is_featured=True,
                sort_order=1,
            ),
            Project(
                slug="desimasala-cloud-kitchen",
                title="DesiMasala — Direct Ordering Storefront",
                client_name="DesiMasala Kitchen",
                category="ecommerce",
                summary="Mobile-first food ordering website with category browsing, cart drawer, and zero-commission checkout.",
                challenge="High aggregator commissions were cutting into margins, and customers struggled to reorder favorite combos directly.",
                solution="Designed an appetizing, ultra-fast menu storefront with instant cart updates, combo upsells, coupon codes, and direct order confirmation flows.",
                result_metric="2.4x direct order growth",
                tech_stack="HTML5, CSS3, JavaScript, FastAPI, Payments",
                image_url="https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1000&q=80",
                live_url=None,
                year="2026",
                is_featured=True,
                sort_order=2,
            ),
            Project(
                slug="fintrack-mobile-ui-system",
                title="FinTrack — Personal Finance UI Kit",
                client_name="FinTrack Concept",
                category="design",
                summary="A minimal dark-and-light Figma design system for expense tracking, goals, and monthly budgets.",
                challenge="Most budgeting apps overwhelm first-time users with cluttered charts and confusing navigation.",
                solution="Created a calm, high-contrast mobile UI system with 40+ reusable components, clear hierarchy, and one-tap expense logging.",
                result_metric="40+ reusable components",
                tech_stack="Figma, Design Systems, Prototyping, UX Research",
                image_url="https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1000&q=80",
                live_url=None,
                year="2026",
                is_featured=True,
                sort_order=3,
            ),
            Project(
                slug="edupath-student-portal",
                title="EduPath — Coaching Institute Portal",
                client_name="EduPath Academy",
                category="app",
                summary="Student onboarding, batch timetable, mock test scores, and inquiry management portal.",
                challenge="Admissions inquiries were scattered across WhatsApp chats, and students had no single place to track notes and test results.",
                solution="Built a unified web portal with automated inquiry capture, structured batch pages, announcement feed, and performance history.",
                result_metric="3x fewer missed leads",
                tech_stack="Python, FastAPI, SQLAlchemy, Jinja2, CSS Grid",
                image_url="https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=1000&q=80",
                live_url=None,
                year="2026",
                is_featured=False,
                sort_order=4,
            ),
        ]
        db.add_all(projects)

    if db.query(BlogPost).count() == 0:
        posts = [
            BlogPost(
                slug="how-to-plan-a-freelance-website-that-converts",
                title="How to Plan a Small Business Website That Actually Brings Leads",
                category="Web Design",
                author_name="Mohit Karn",
                author_role="Founder & Engineer",
                read_time="6 min read",
                excerpt="A practical checklist covering clear messaging, mobile speed, trust signals, and contact flow before you write a line of code.",
                content="""Most small business websites look decent on a laptop screen, yet fail to generate even a single qualified inquiry per week. The problem is rarely the color palette — it is unclear structure.

### 1. Answer 3 Questions Above the Fold
When a visitor lands on your homepage, they should understand within 5 seconds:
- What exact problem you solve
- Who you help
- What single action they should take next

### 2. Design for Thumbs First
Over 70% of local and freelance client traffic arrives on mobile. Make sure buttons are large, text stays legible without zooming, and navigation collapses cleanly.

### 3. Replace Fake Buzzwords with Real Proof
Skip vague phrases like "Digital Excellence" or "Cutting-Edge Solutions." Show real work, explain the problem you solved, and list one honest metric per project.

### 4. Make Contacting You Effortless
Keep your contact form short: Name, Email/Phone, Project Type, and a brief message. Always store inquiries safely in a database so zero leads are lost.""",
                tags="Web Design,Conversion,Small Business",
                image_url="https://images.unsplash.com/photo-1499750310107-5fef28a66643?auto=format&fit=crop&w=1000&q=80",
                published_at="Dec 2026",
                views=142,
                is_featured=True,
            ),
            BlogPost(
                slug="fastapi-vs-laravel-for-small-agency-sites",
                title="Why We Moved This Site from Laravel to FastAPI",
                category="Engineering",
                author_name="Mohit Karn",
                author_role="Founder & Engineer",
                read_time="5 min read",
                excerpt="Less boilerplate, instant API docs, clean SQLAlchemy models, and snappy Jinja2 templates make FastAPI ideal for agile freelance builds.",
                content="""Heavy frameworks shine when you have a large team building complex enterprise features. For a lean freelancing studio site with fast APIs, a clean SQLite/PostgreSQL database, and custom templates, FastAPI is a breath of fresh air.

### Zero Unused Bloat
Instead of carrying hundreds of vendor files and unused build steps, our entire backend lives in a handful of readable Python modules: `database.py`, `models.py`, `seed.py`, and `main.py`.

### Built-In Validation & OpenAPI Docs
With Pydantic models, every contact inquiry and newsletter signup is strictly validated automatically. Visit `/docs` any time to test every API endpoint live.

### Seamless Upgrade Path
Need an AI assistant, payment webhook, or analytics job later? Because you are already in Python, adding those features takes minutes instead of a second microservice.""",
                tags="Python,FastAPI,Backend",
                image_url="https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80",
                published_at="Dec 2026",
                views=98,
                is_featured=True,
            ),
            BlogPost(
                slug="seo-checklist-before-launching-your-website",
                title="The 10-Minute Technical SEO Checklist Before Going Live",
                category="SEO",
                author_name="Aastha Singh",
                author_role="Content & SEO",
                read_time="4 min read",
                excerpt="Meta descriptions, semantic headings, clean URLs, sitemap basics, and image optimization you should never skip on launch day.",
                content="""Launching a website without basic technical SEO is like opening a shop with no signboard on the street.

### Quick Launch Checklist
- Unique `<title>` and `<meta name="description">` on every page
- Exactly one `<h1>` heading per page with real readable text (never empty JS typing!)
- Clean human-readable URLs like `/services` and `/portfolio/shopledger`
- Descriptive `alt` attributes on every image
- Fast-loading CSS & deferred JavaScript so mobile pages render instantly
- Working internal links with zero 404 errors

Check these items once before shipping, and your site starts ahead of most competitors.""",
                tags="SEO,Launch,Checklist",
                image_url="https://images.unsplash.com/photo-1432888498266-38ffec3eaf0a?auto=format&fit=crop&w=1000&q=80",
                published_at="Nov 2026",
                views=76,
                is_featured=False,
            ),
        ]
        db.add_all(posts)

    if db.query(Testimonial).count() == 0:
        testimonials = [
            Testimonial(
                client_name="Rohan Mehta",
                role="Founder",
                company="ShopLedger Retail",
                quote="They turned our messy billing spreadsheet into a clean web app in three weeks. Communication was direct, updates came on time, and everything just works on mobile.",
                rating=5,
            ),
            Testimonial(
                client_name="Priya Nair",
                role="Owner",
                company="DesiMasala Kitchen",
                quote="Our direct online orders jumped right after launch. Customers love how simple the menu feels on their phones — no clutter, no slow popups.",
                rating=5,
            ),
            Testimonial(
                client_name="Ankit Sharma",
                role="Director",
                company="EduPath Academy",
                quote="Finally a dev team that focuses on clarity and real results instead of throwing flashy buzzwords around. Best freelance decision we made this year.",
                rating=5,
            ),
        ]
        db.add_all(testimonials)

    db.commit()
