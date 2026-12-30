import asyncio
import html
import re
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, SessionLocal, engine, get_db
from app.followups import (
    followup_worker_loop,
    process_due_followups,
    schedule_followup,
    send_enquiry_alert,
)
from app.models import (
    BlogPost,
    ChatMessage,
    ContactInquiry,
    FollowUp,
    NewsletterSubscriber,
    Project,
    Service,
    TeamMember,
    Testimonial,
    User,
)
from app.rag import answer_question, rag_index
from app.security import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE,
    create_session_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.seed import seed_database

APP_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        rag_index.rebuild(db)
    finally:
        db.close()

    worker_task = asyncio.create_task(followup_worker_loop())
    try:
        yield
    finally:
        worker_task.cancel()


app = FastAPI(
    title="TheCoreTech Studio API",
    description="Freelancing agency website, RAG AI chatbot, auth-gated pricing & admin panel",
    version="2.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or f"service-{secrets.token_hex(3)}"


import os

def render_page(
    request: Request,
    template_name: str,
    context: dict,
    db: Optional[Session] = None,
    status_code: int = 200,
):
    current_user = get_current_user(request, db) if db is not None else None
    base_context = {
        "request": request,
        "year": datetime.now().year,
        "brand_name": "TheCoreTech",
        "brand_email": os.getenv("CONTACT_EMAIL", "thecoretech.dev@gmail.com"),
        "brand_phone": os.getenv("CONTACT_PHONE", "+91 73200 73117"),
        "brand_phone_href": "+917320073117",
        "whatsapp_number": os.getenv("WHATSAPP_NUMBER", "917320073117").strip(),
        "current_user": current_user,
    }
    base_context.update(context)
    return templates.TemplateResponse(
        request=request, name=template_name, context=base_context, status_code=status_code
    )


def render_markdown_basic(text: str) -> str:
    lines = text.strip().splitlines()
    out = []
    in_list = False
    for raw in lines:
        line = html.escape(raw.strip())
        if not line:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line.startswith("### "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{line[2:]}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            line = re.sub(r"`([^`]+)`", r"<code>\1</code>", line)
            out.append(f"<p>{line}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


templates.env.filters["md_basic"] = render_markdown_basic


# ---------------- Pydantic Schemas ----------------
class ContactPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default="", max_length=40)
    company: Optional[str] = Field(default="", max_length=120)
    service_type: str = Field(..., min_length=2, max_length=100)
    budget: Optional[str] = Field(default="Not sure yet", max_length=80)
    message: str = Field(..., min_length=10, max_length=2000)


class NewsletterPayload(BaseModel):
    email: EmailStr


class ChatPayload(BaseModel):
    message: str = Field(..., min_length=1, max_length=800)
    session_id: Optional[str] = Field(default="anon", max_length=80)


# ---------------- Public Pages ----------------
@app.get("/", response_class=HTMLResponse, name="home")
def home_page(request: Request, db: Session = Depends(get_db)):
    services = db.query(Service).order_by(Service.sort_order, Service.id).all()
    projects = db.query(Project).order_by(Project.sort_order).all()
    team = db.query(TeamMember).order_by(TeamMember.sort_order).all()
    return render_page(
        request,
        "index.html",
        {
            "active_page": "home",
            "page_title": "TheCoreTech - Websites and Web Applications",
            "page_description": "TheCoreTech builds clear, reliable business websites and Python web applications.",
            "services": services,
            "projects": projects,
            "team": team,
        },
        db=db,
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    from fastapi.responses import Response
    return Response(status_code=204)


@app.get("/work", include_in_schema=False)
def work_redirect():
    return RedirectResponse(url="/portfolio", status_code=302)


@app.get("/team", include_in_schema=False)
def team_redirect():
    return RedirectResponse(url="/about", status_code=302)


@app.get("/how-we-work", response_class=HTMLResponse, name="how_we_work")
def how_we_work_page(request: Request, db: Session = Depends(get_db)):
    return render_page(
        request,
        "how_we_work.html",
        {
            "active_page": "how_we_work",
            "page_title": "How we work - TheCoreTech",
            "page_description": "Three straightforward steps from your first enquiry to launch.",
        },
        db=db,
    )


@app.get("/services", response_class=HTMLResponse, name="services")
def services_page(request: Request, db: Session = Depends(get_db)):
    services = db.query(Service).order_by(Service.sort_order, Service.id).all()
    return render_page(
        request,
        "services.html",
        {
            "active_page": "services",
            "page_title": "Services & Pricing — TheCoreTech",
            "page_description": "Explore our services. Sign in to unlock full pricing and deliverables.",
            "services": services,
        },
        db=db,
    )


@app.get("/services/{slug}", response_class=HTMLResponse, name="service_detail")
def service_detail_page(slug: str, request: Request, db: Session = Depends(get_db)):
    service = db.query(Service).filter(Service.slug == slug).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    user = get_current_user(request, db)
    if not user:
        next_url = quote(f"/services/{slug}", safe="/")
        return RedirectResponse(url=f"/login?next={next_url}", status_code=303)

    other_services = (
        db.query(Service).filter(Service.id != service.id).order_by(Service.sort_order).limit(3).all()
    )
    return render_page(
        request,
        "service_detail.html",
        {
            "active_page": "services",
            "page_title": f"{service.title} Pricing — TheCoreTech",
            "page_description": service.tagline,
            "service": service,
            "other_services": other_services,
        },
        db=db,
    )


@app.get("/portfolio", response_class=HTMLResponse, name="portfolio")
def portfolio_page(
    request: Request, category: Optional[str] = "all", db: Session = Depends(get_db)
):
    allowed = {"all", "web", "app", "design", "ecommerce"}
    selected = (category or "all").lower()
    if selected not in allowed:
        selected = "all"

    query = db.query(Project).order_by(Project.sort_order)
    if selected != "all":
        query = query.filter(Project.category == selected)
    projects = query.all()

    return render_page(
        request,
        "portfolio.html",
        {
            "active_page": "portfolio",
            "page_title": "Our Work — TheCoreTech Portfolio",
            "page_description": "Case studies across web development, portals, UI systems, and e-commerce.",
            "projects": projects,
            "selected_category": selected,
        },
        db=db,
    )


@app.get("/portfolio/{slug}", response_class=HTMLResponse, name="project_detail")
def project_detail_page(slug: str, request: Request, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.slug == slug).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    more_projects = (
        db.query(Project)
        .filter(Project.id != project.id)
        .order_by(Project.sort_order)
        .limit(2)
        .all()
    )
    return render_page(
        request,
        "project_detail.html",
        {
            "active_page": "portfolio",
            "page_title": f"{project.title} — TheCoreTech",
            "page_description": project.summary,
            "project": project,
            "more_projects": more_projects,
        },
        db=db,
    )


@app.get("/about", response_class=HTMLResponse, name="about")
def about_page(request: Request, db: Session = Depends(get_db)):
    team = db.query(TeamMember).order_by(TeamMember.sort_order).all()
    team_json = [
        {
            "id": m.id,
            "name": m.name,
            "role": m.role,
            "specialty": m.specialty,
            "bio": m.bio,
            "skills": m.skill_list(),
            "experience": m.experience,
            "location": m.location,
            "availability": m.availability,
            "email": m.email,
            "avatar_url": m.avatar_url,
            "github_url": m.github_url,
            "linkedin_url": m.linkedin_url,
        }
        for m in team
    ]
    return render_page(
        request,
        "about.html",
        {
            "active_page": "about",
            "page_title": "About & Team — TheCoreTech",
            "page_description": "Meet the engineers and designers behind TheCoreTech studio.",
            "team": team,
            "team_json": team_json,
        },
        db=db,
    )


@app.get("/blog", response_class=HTMLResponse, name="blog")
def blog_page(
    request: Request,
    q: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(BlogPost).order_by(BlogPost.id.desc())
    search_term = (q or "").strip()
    active_category = (category or "").strip()

    if search_term:
        like = f"%{search_term}%"
        query = query.filter(
            or_(
                BlogPost.title.ilike(like),
                BlogPost.excerpt.ilike(like),
                BlogPost.tags.ilike(like),
                BlogPost.category.ilike(like),
            )
        )
    if active_category:
        query = query.filter(BlogPost.category == active_category)

    posts = query.all()
    all_categories = [
        row[0] for row in db.query(BlogPost.category).distinct().order_by(BlogPost.category).all()
    ]

    return render_page(
        request,
        "blog.html",
        {
            "active_page": "blog",
            "page_title": "Blog & Guides — TheCoreTech",
            "page_description": "Practical guides on web development, FastAPI, SEO, and growth.",
            "posts": posts,
            "categories": all_categories,
            "search_term": search_term,
            "active_category": active_category,
        },
        db=db,
    )


@app.get("/blog/{slug}", response_class=HTMLResponse, name="blog_detail")
def blog_detail_page(slug: str, request: Request, db: Session = Depends(get_db)):
    post = db.query(BlogPost).filter(BlogPost.slug == slug).first()
    if not post:
        raise HTTPException(status_code=404, detail="Article not found")
    post.views = (post.views or 0) + 1
    db.commit()
    db.refresh(post)
    related = db.query(BlogPost).filter(BlogPost.id != post.id).limit(2).all()
    return render_page(
        request,
        "blog_detail.html",
        {
            "active_page": "blog",
            "page_title": f"{post.title} — TheCoreTech",
            "page_description": post.excerpt,
            "post": post,
            "related": related,
        },
        db=db,
    )


@app.get("/contact", response_class=HTMLResponse, name="contact")
def contact_page(request: Request, service: Optional[str] = None, db: Session = Depends(get_db)):
    services = db.query(Service).order_by(Service.sort_order, Service.id).all()
    return render_page(
        request,
        "contact.html",
        {
            "active_page": "contact",
            "page_title": "Start a Project — TheCoreTech",
            "page_description": "Tell us about your project and get a reply within 24 hours.",
            "services": services,
            "preselected_service": service or "",
        },
        db=db,
    )


# ---------------- Auth Pages ----------------
@app.get("/login", response_class=HTMLResponse, name="login")
def login_page(request: Request, next: str = "/services", db: Session = Depends(get_db)):
    return render_page(
        request,
        "auth.html",
        {
            "active_page": "login",
            "page_title": "Sign In — TheCoreTech",
            "page_description": "Log in to unlock full service pricing and project estimates.",
            "mode": "login",
            "next_url": next if next.startswith("/") else "/services",
            "error": "",
        },
        db=db,
    )


@app.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form("/services"),
    db: Session = Depends(get_db),
):
    safe_next = next if next.startswith("/") else "/services"
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if not user or not verify_password(password, user.password_hash):
        return render_page(
            request,
            "auth.html",
            {
                "active_page": "login",
                "page_title": "Sign In — TheCoreTech",
                "page_description": "Sign in to TheCoreTech.",
                "mode": "login",
                "next_url": safe_next,
                "error": "Invalid email or password.",
            },
            db=db,
            status_code=401,
        )

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    if not user.is_admin:
        schedule_followup(db, user, service_interest=safe_next.replace("/services/", "").replace("-", " ") or "our services")

    token = create_session_token(user.id)
    redirect_to = "/admin" if (user.is_admin and safe_next == "/services") else safe_next
    resp = RedirectResponse(url=redirect_to, status_code=303)
    resp.set_cookie(SESSION_COOKIE_NAME, token, httponly=True, max_age=SESSION_MAX_AGE, samesite="lax")
    return resp


@app.get("/register", response_class=HTMLResponse, name="register")
def register_page(request: Request, next: str = "/services", db: Session = Depends(get_db)):
    return render_page(
        request,
        "auth.html",
        {
            "active_page": "login",
            "page_title": "Create Account — TheCoreTech",
            "page_description": "Create a free account to unlock service pricing.",
            "mode": "register",
            "next_url": next if next.startswith("/") else "/services",
            "error": "",
        },
        db=db,
    )


@app.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    next: str = Form("/services"),
    db: Session = Depends(get_db),
):
    safe_next = next if next.startswith("/") else "/services"
    clean_email = email.strip().lower()
    if len(password) < 6:
        return render_page(
            request,
            "auth.html",
            {
                "active_page": "login",
                "page_title": "Create Account — TheCoreTech",
                "page_description": "Create account.",
                "mode": "register",
                "next_url": safe_next,
                "error": "Password must be at least 6 characters.",
            },
            db=db,
            status_code=400,
        )
    if db.query(User).filter(User.email == clean_email).first():
        return render_page(
            request,
            "auth.html",
            {
                "active_page": "login",
                "page_title": "Create Account — TheCoreTech",
                "page_description": "Create account.",
                "mode": "register",
                "next_url": safe_next,
                "error": "An account with this email already exists. Please sign in.",
            },
            db=db,
            status_code=400,
        )

    user = User(
        name=name.strip(),
        email=clean_email,
        phone=phone.strip(),
        password_hash=hash_password(password),
        is_admin=False,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Auto-schedule 1-hour follow-up on email + phone/WhatsApp!
    schedule_followup(db, user, service_interest=safe_next.replace("/services/", "").replace("-", " ") or "our services")

    token = create_session_token(user.id)
    resp = RedirectResponse(url=safe_next, status_code=303)
    resp.set_cookie(SESSION_COOKIE_NAME, token, httponly=True, max_age=SESSION_MAX_AGE, samesite="lax")
    return resp


@app.get("/logout", name="logout")
def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie(SESSION_COOKIE_NAME)
    return resp


# ---------------- Admin Panel ----------------
def require_admin(request: Request, db: Session) -> User | None:
    user = get_current_user(request, db)
    if not user or not user.is_admin:
        return None
    return user


@app.get("/admin", response_class=HTMLResponse, name="admin")
def admin_dashboard(request: Request, msg: str = "", db: Session = Depends(get_db)):
    admin = require_admin(request, db)
    if not admin:
        return RedirectResponse(url="/login?next=/admin", status_code=303)

    services = db.query(Service).order_by(Service.sort_order, Service.id).all()
    users = db.query(User).order_by(User.created_at.desc()).limit(30).all()
    inquiries = db.query(ContactInquiry).order_by(ContactInquiry.created_at.desc()).limit(30).all()
    followups = db.query(FollowUp).order_by(FollowUp.created_at.desc()).limit(30).all()
    chats = db.query(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(25).all()

    return render_page(
        request,
        "admin.html",
        {
            "active_page": "admin",
            "page_title": "Admin Dashboard — TheCoreTech",
            "page_description": "Manage services, AI RAG context, users, leads, and 1-hour follow-ups.",
            "services": services,
            "users": users,
            "inquiries": inquiries,
            "followups": followups,
            "chats": chats,
            "rag_chunk_count": len(rag_index.chunks),
            "flash_msg": msg,
        },
        db=db,
    )


@app.post("/admin/services/add")
def admin_add_service(
    request: Request,
    title: str = Form(...),
    tagline: str = Form(...),
    description: str = Form(...),
    features: str = Form(...),
    price_label: str = Form(...),
    billing_cycle: str = Form("starting"),
    delivery_time: str = Form("2–4 weeks"),
    is_popular: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    if not require_admin(request, db):
        return RedirectResponse(url="/login?next=/admin", status_code=303)

    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    while db.query(Service).filter(Service.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    svc = Service(
        slug=slug,
        title=title.strip(),
        tagline=tagline.strip(),
        description=description.strip(),
        icon="code",
        features=features.strip(),
        price_label=price_label.strip(),
        billing_cycle=billing_cycle.strip(),
        delivery_time=delivery_time.strip(),
        is_popular=bool(is_popular),
        sort_order=db.query(Service).count() + 1,
    )
    db.add(svc)
    db.commit()

    # INSTANTLY feed the new service & description into the RAG AI chatbot!
    chunks = rag_index.rebuild(db)
    return RedirectResponse(
        url=f"/admin?msg={quote(f'Service added & AI RAG updated ({chunks} chunks)!')}",
        status_code=303,
    )


@app.post("/admin/services/{service_id}/delete")
def admin_delete_service(service_id: int, request: Request, db: Session = Depends(get_db)):
    if not require_admin(request, db):
        return RedirectResponse(url="/login?next=/admin", status_code=303)
    svc = db.query(Service).filter(Service.id == service_id).first()
    if svc:
        db.delete(svc)
        db.commit()
        rag_index.rebuild(db)
    return RedirectResponse(url=f"/admin?msg={quote('Service removed & AI RAG refreshed.')}", status_code=303)


@app.post("/admin/rag/rebuild")
def admin_rebuild_rag(request: Request, db: Session = Depends(get_db)):
    if not require_admin(request, db):
        return RedirectResponse(url="/login?next=/admin", status_code=303)
    chunks = rag_index.rebuild(db)
    return RedirectResponse(
        url=f"/admin?msg={quote(f'RAG Knowledge Base rebuilt: {chunks} live chunks indexed.')}",
        status_code=303,
    )


@app.post("/admin/followups/process")
def admin_process_followups(request: Request, db: Session = Depends(get_db)):
    if not require_admin(request, db):
        return RedirectResponse(url="/login?next=/admin", status_code=303)
    count = process_due_followups(db, force_all=True)
    return RedirectResponse(
        url=f"/admin?msg={quote(f'Processed {count} pending follow-up(s).')}",
        status_code=303,
    )


@app.post("/admin/inquiries/{inquiry_id}/status")
def admin_update_inquiry_status(
    inquiry_id: int, request: Request, status: str = Form(...), db: Session = Depends(get_db)
):
    if not require_admin(request, db):
        return RedirectResponse(url="/login?next=/admin", status_code=303)
    inq = db.query(ContactInquiry).filter(ContactInquiry.id == inquiry_id).first()
    if inq and status in {"new", "replied", "closed"}:
        inq.status = status
        db.commit()
    return RedirectResponse(url=f"/admin?msg={quote('Inquiry status updated.')}", status_code=303)


# ---------------- JSON API Endpoints ----------------
@app.get("/api/health", name="api_health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "services": db.query(Service).count(),
        "projects": db.query(Project).count(),
        "posts": db.query(BlogPost).count(),
        "users": db.query(User).count(),
        "rag_chunks": len(rag_index.chunks),
    }


@app.post("/api/chat", name="api_chat")
def chat_endpoint(payload: ChatPayload, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    result = answer_question(payload.message.strip(), db=db, is_logged_in=bool(user))
    log = ChatMessage(
        session_id=payload.session_id or "anon",
        user_email=user.email if user else None,
        question=payload.message.strip(),
        answer=result["answer"],
        sources=",".join(result["sources"]),
        used_llm=result["used_llm"],
    )
    db.add(log)
    db.commit()
    return {
        "ok": True,
        "answer": result["answer"],
        "sources": result["sources"],
        "used_llm": result["used_llm"],
    }


@app.post("/api/contact", name="api_contact")
def submit_contact(payload: ContactPayload, db: Session = Depends(get_db)):
    inquiry = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.lower(),
        phone=(payload.phone or "").strip(),
        company=(payload.company or "").strip(),
        service_type=payload.service_type.strip(),
        budget=(payload.budget or "Not sure yet").strip(),
        message=payload.message.strip(),
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    send_enquiry_alert(inquiry)
    return JSONResponse(
        status_code=201,
        content={
            "ok": True,
            "id": inquiry.id,
            "message": f"Thank you, {inquiry.name}. Your enquiry has been saved and routed to thecoretech.dev@gmail.com.",
        },
    )


@app.post("/api/newsletter", name="api_newsletter")
def subscribe_newsletter(payload: NewsletterPayload, db: Session = Depends(get_db)):
    email = payload.email.lower()
    existing = (
        db.query(NewsletterSubscriber).filter(NewsletterSubscriber.email == email).first()
    )
    if existing:
        return {"ok": True, "already_subscribed": True, "message": "You are already subscribed!"}
    db.add(NewsletterSubscriber(email=email))
    db.commit()
    return JSONResponse(
        status_code=201,
        content={
            "ok": True,
            "already_subscribed": False,
            "message": "Subscribed! Expect practical updates, zero spam.",
        },
    )


@app.get("/api/inquiries", name="api_inquiries")
def list_inquiries(request: Request, db: Session = Depends(get_db)):
    if not require_admin(request, db):
        raise HTTPException(status_code=401, detail="Admin login required")
    rows = db.query(ContactInquiry).order_by(ContactInquiry.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "email": r.email,
            "service_type": r.service_type,
            "budget": r.budget,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and not request.url.path.startswith("/api/"):
        db = SessionLocal()
        try:
            return render_page(
                request,
                "404.html",
                {
                    "active_page": "",
                    "page_title": "Page Not Found — TheCoreTech",
                    "page_description": "Page not found.",
                },
                db=db,
                status_code=404,
            )
        finally:
            db.close()
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
