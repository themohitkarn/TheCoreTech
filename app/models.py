from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    phone = Column(String(40), nullable=False, default="")
    password_hash = Column(String(260), nullable=False)
    is_admin = Column(Boolean, default=False)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user_name = Column(String(120), nullable=False)
    email = Column(String(160), nullable=False)
    phone = Column(String(40), nullable=False, default="")
    channel = Column(String(30), nullable=False, default="email+whatsapp")
    message = Column(Text, nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    status = Column(String(30), nullable=False, default="pending")  # pending | sent | logged | failed
    note = Column(String(240), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(80), index=True, nullable=False)
    user_email = Column(String(160), nullable=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    sources = Column(String(300), nullable=True)
    used_llm = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(120), nullable=False)
    tagline = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    icon = Column(String(60), nullable=False, default="code")
    features = Column(Text, nullable=False)  # newline-separated
    price_label = Column(String(40), nullable=False)
    billing_cycle = Column(String(40), nullable=False, default="project")
    delivery_time = Column(String(60), nullable=False, default="2-4 weeks")
    is_popular = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    def feature_list(self):
        return [f.strip() for f in self.features.splitlines() if f.strip()]


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    role = Column(String(100), nullable=False)
    specialty = Column(String(160), nullable=False)
    bio = Column(Text, nullable=False)
    skills = Column(Text, nullable=False)  # comma-separated
    experience = Column(String(40), nullable=False)
    location = Column(String(100), nullable=False)
    availability = Column(String(80), nullable=False, default="Available for projects")
    email = Column(String(120), nullable=False)
    avatar_url = Column(String(300), nullable=False)
    github_url = Column(String(200), nullable=True)
    linkedin_url = Column(String(200), nullable=True)
    sort_order = Column(Integer, default=0)

    def skill_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    title = Column(String(160), nullable=False)
    client_name = Column(String(120), nullable=False)
    category = Column(String(50), nullable=False)  # web, app, design, ecommerce
    summary = Column(String(260), nullable=False)
    challenge = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    result_metric = Column(String(120), nullable=False)
    tech_stack = Column(String(240), nullable=False)  # comma-separated
    image_url = Column(String(300), nullable=False)
    live_url = Column(String(240), nullable=True)
    year = Column(String(10), nullable=False, default="2026")
    is_featured = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    def stack_list(self):
        return [t.strip() for t in self.tech_stack.split(",") if t.strip()]


class BlogPost(Base):
    __tablename__ = "blog_posts"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(160), unique=True, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False)
    author_name = Column(String(100), nullable=False)
    author_role = Column(String(100), nullable=False)
    read_time = Column(String(30), nullable=False, default="5 min read")
    excerpt = Column(String(320), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(String(200), nullable=False)  # comma-separated
    image_url = Column(String(300), nullable=False)
    published_at = Column(String(30), nullable=False)
    views = Column(Integer, default=0)
    is_featured = Column(Boolean, default=False)

    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]


class Testimonial(Base):
    __tablename__ = "testimonials"

    id = Column(Integer, primary_key=True, index=True)
    client_name = Column(String(100), nullable=False)
    role = Column(String(120), nullable=False)
    company = Column(String(120), nullable=False)
    quote = Column(Text, nullable=False)
    rating = Column(Integer, default=5)


class ContactInquiry(Base):
    __tablename__ = "contact_inquiries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), nullable=False)
    phone = Column(String(40), nullable=True)
    company = Column(String(120), nullable=True)
    service_type = Column(String(100), nullable=False)
    budget = Column(String(80), nullable=True)
    message = Column(Text, nullable=False)
    status = Column(String(30), default="new")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(160), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
