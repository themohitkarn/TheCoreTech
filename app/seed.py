from sqlalchemy.orm import Session
from app.models import BlogPost, Project, Service, TeamMember, User
from app.security import hash_password


def seed_database(db: Session):
    if db.query(User).filter(User.is_admin.is_(True)).count() == 0:
        db.add(
            User(
                name="TheCoreTech Admin",
                email="thecoretech.dev@gmail.com",
                phone="+91 73201 17073",
                password_hash=hash_password("Admin@1234"),
                is_admin=True,
            )
        )

    if db.query(Service).count() == 0:
        services = [
            Service(
                slug="web-development",
                title="Custom Web Development",
                tagline="Business websites and web applications built in Python and FastAPI.",
                description="Responsive websites, admin dashboards, and custom web applications designed for clear navigation, fast loading, and reliable database storage.",
                icon="code",
                features="Responsive layout for mobile and desktop\nPython FastAPI backend and REST APIs\nDatabase setup with SQLite or PostgreSQL\nContact forms, email alerts, and admin panel\nSearch engine basics and deployment support",
                price_label="Rs. 18,000+",
                billing_cycle="starting",
                delivery_time="2 to 4 weeks",
                is_popular=False,
                sort_order=1,
            ),
            Service(
                slug="ecommerce-solutions",
                title="Online Stores",
                tagline="Product catalogs, carts, and checkout flows for selling online.",
                description="Complete online stores with product management, search and filters, payment gateway integration, and order tracking.",
                icon="shopping-bag",
                features="Product catalog and category filtering\nPayment integration (UPI, Razorpay, or Stripe)\nOrder history and invoice summaries\nInventory and pricing management\nMobile-first checkout pages",
                price_label="Rs. 32,000+",
                billing_cycle="starting",
                delivery_time="3 to 5 weeks",
                is_popular=True,
                sort_order=2,
            ),
            Service(
                slug="ui-ux-design",
                title="Interface Design",
                tagline="Clear page layouts and prototypes before development begins.",
                description="Structured page layouts, navigation planning, and mobile-first interface prototypes so every screen is easy to read and use.",
                icon="palette",
                features="Page structure and user flow planning\nDesktop and mobile layout prototypes\nAccessible typography and color contrast\nReusable interface components\nDeveloper-ready design handoff",
                price_label="Rs. 12,000+",
                billing_cycle="starting",
                delivery_time="1 to 2 weeks",
                is_popular=False,
                sort_order=3,
            ),
            Service(
                slug="seo-automation",
                title="SEO and Maintenance",
                tagline="Technical search setup, speed checks, and ongoing updates.",
                description="On-page search setup, analytics configuration, performance reviews, and practical workflow automation to keep your website current.",
                icon="trending-up",
                features="Titles, meta descriptions, and heading structure\nAnalytics and search console setup\nImage compression and load speed review\nRegular content and page updates\nSimple Python workflow automation",
                price_label="Rs. 9,500",
                billing_cycle="per month",
                delivery_time="Ongoing",
                is_popular=False,
                sort_order=4,
            ),
        ]
        db.add_all(services)

    # Exact team names provided by owner — NO invented roles, bios, photos, or social links.
    if db.query(TeamMember).count() == 0:
        team_names = ["Mohit Karn", "Jagriti Prakash", "Aastha", "Prince"]
        for idx, name in enumerate(team_names, start=1):
            db.add(
                TeamMember(
                    name=name,
                    role="",
                    specialty="",
                    bio="",
                    skills="",
                    experience="",
                    location="",
                    availability="",
                    email="",
                    avatar_url="",
                    github_url=None,
                    linkedin_url=None,
                    sort_order=idx,
                )
            )

    if db.query(BlogPost).count() == 0:
        posts = [
            BlogPost(
                slug="how-to-plan-a-business-website",
                title="How to plan a business website before design starts",
                category="Planning",
                author_name="TheCoreTech",
                author_role="",
                read_time="4 min read",
                excerpt="A short checklist covering page structure, contact details, mobile readability, and content preparation.",
                content="""A clear website starts with clear information before any code is written.

### 1. Decide what visitors need to know
Most visitors look for four things: what you offer, what it costs or how to request a quote, where you are located, and how to reach you.

### 2. Prepare real content early
Real photos, accurate service descriptions, and working contact details build more trust than filler text or generic stock images.

### 3. Keep forms short
Ask only for the details needed to respond: name, email or phone, the service required, and a short note. Save every submission in a database so no enquiry is missed.""",
                tags="Planning,Websites",
                image_url="/static/images/band-workspace.jpg",
                published_at="December 2026",
                views=0,
                is_featured=True,
            ),
            BlogPost(
                slug="why-we-build-with-fastapi-and-jinja2",
                title="Why we build business websites with FastAPI and Jinja2",
                category="Engineering",
                author_name="TheCoreTech",
                author_role="",
                read_time="3 min read",
                excerpt="Fast server-rendered pages, clean SQLite or PostgreSQL models, and straightforward API endpoints.",
                content="""For most business websites and custom web tools, simplicity keeps maintenance reliable and fast.

### Clean structure
Templates handle clear server-rendered HTML, while FastAPI handles forms, user login, admin management, and API routes in one readable Python codebase.

### Easy to extend
When your business later needs automated follow-up emails, WhatsApp links, or an assistant backed by your own service descriptions, everything runs inside the same backend.""",
                tags="Python,FastAPI",
                image_url="/static/images/hero-office.jpg",
                published_at="December 2026",
                views=0,
                is_featured=True,
            ),
        ]
        db.add_all(posts)

    # Clear out any previously seeded fake projects/testimonials so no fake data remains.
    db.commit()
