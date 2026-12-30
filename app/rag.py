"""Live DB-backed RAG pipeline (TF-IDF cosine retrieval + optional Gemini API generation).

Whenever Admin adds/edits/deletes a Service, Team Member, or Project,
calling rebuild_rag_index(db) refreshes the AI's knowledge instantly.
"""
import json
import math
import os
import re
import urllib.request
from collections import Counter
from dataclasses import dataclass
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models import BlogPost, Project, Service, TeamMember

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "and", "or", "with", "about", "me", "my", "you", "your", "our", "we",
    "can", "could", "do", "does", "what", "which", "who", "how", "when", "where",
    "tell", "give", "please", "batao", "btao", "kya", "ky", "hai", "h", "ke",
    "ka", "ki", "ko", "se", "aur", "ya", "mujhe", "hum", "hm", "ap", "aap",
}


def tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if len(w) > 1 and w not in STOPWORDS]


@dataclass
class KnowledgeChunk:
    source: str
    kind: str
    title: str
    text: str
    tf: Counter


class RAGIndex:
    def __init__(self):
        self.chunks: List[KnowledgeChunk] = []
        self.idf: dict = {}

    def rebuild(self, db: Session) -> int:
        chunks: List[KnowledgeChunk] = []

        # 1. Website overview & workflow facts
        site_facts = [
            (
                "Website Overview",
                "TheCoreTech is a freelance web development, e-commerce, UI/UX design, and SEO studio based in India serving clients worldwide. "
                "Pages available: Home (/), Services & Pricing (/services), Portfolio (/portfolio), About & Team (/about), Blog (/blog), and Contact (/contact). "
                "To view full service pricing details, users simply log in or create a free account at /login. "
                "Contact email: hello@thecoretech.in. Typical response time: within 24 hours (Mon-Sat, 10 AM - 7 PM IST).",
            ),
            (
                "How We Work & Payments",
                "TheCoreTech follows a 4-step workflow: 01 Brief & Wireframe (Day 1-3), 02 UI Design & Prototype (Week 1-2), "
                "03 FastAPI/Web Build & Database (Week 2-4), 04 Launch & Support. "
                "Payments are milestone-based: 50% kickoff and 50% on final approved launch. Clients get 100% ownership of source code and database.",
            ),
        ]
        for title, text in site_facts:
            chunks.append(KnowledgeChunk(source="website", kind="site", title=title, text=text, tf=Counter(tokenize(title + " " + text))))

        # 2. Services (live from DB — updated whenever Admin adds/edits!)
        for s in db.query(Service).order_by(Service.sort_order).all():
            feats = ", ".join(s.feature_list())
            text = (
                f"Service: {s.title}. Tagline: {s.tagline}. Description: {s.description} "
                f"Features included: {feats}. Starting price: {s.price_label} ({s.billing_cycle}). "
                f"Estimated delivery: {s.delivery_time}. View pricing at /services/{s.slug} (login required for full pricing breakdown)."
            )
            chunks.append(KnowledgeChunk(source=f"/services/{s.slug}", kind="service", title=s.title, text=text, tf=Counter(tokenize(text))))

        # 3. Team Members (live from DB)
        for m in db.query(TeamMember).order_by(TeamMember.sort_order).all():
            text = (
                f"Team Member: {m.name}, Role: {m.role}. Specialty: {m.specialty}. "
                f"Bio: {m.bio} Skills: {m.skills}. Experience: {m.experience}. "
                f"Location: {m.location}. Availability: {m.availability}. Email: {m.email}."
            )
            chunks.append(KnowledgeChunk(source="/about", kind="team", title=m.name, text=text, tf=Counter(tokenize(text))))

        # 4. Projects / Portfolio (live from DB)
        for p in db.query(Project).order_by(Project.sort_order).all():
            text = (
                f"Project: {p.title} ({p.category}, {p.year}). Client: {p.client_name}. "
                f"Summary: {p.summary} Challenge: {p.challenge} Solution: {p.solution} "
                f"Outcome: {p.result_metric}. Tech Stack: {p.tech_stack}. Case study: /portfolio/{p.slug}."
            )
            chunks.append(KnowledgeChunk(source=f"/portfolio/{p.slug}", kind="project", title=p.title, text=text, tf=Counter(tokenize(text))))

        # 5. Blog Posts (live from DB)
        for post in db.query(BlogPost).all():
            text = f"Blog Article: {post.title} ({post.category}). Excerpt: {post.excerpt}. Tags: {post.tags}. URL: /blog/{post.slug}."
            chunks.append(KnowledgeChunk(source=f"/blog/{post.slug}", kind="blog", title=post.title, text=text, tf=Counter(tokenize(text))))

        # Compute IDF
        df = Counter()
        for ch in chunks:
            for term in ch.tf.keys():
                df[term] += 1
        n = max(len(chunks), 1)
        self.idf = {term: math.log((n + 1) / (count + 1)) + 1.0 for term, count in df.items()}
        self.chunks = chunks
        return len(chunks)

    def retrieve(self, query: str, top_k: int = 4) -> List[Tuple[float, KnowledgeChunk]]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return [(0.0, c) for c in self.chunks[:top_k]]
        q_tf = Counter(q_tokens)
        q_vec = {t: c * self.idf.get(t, 1.0) for t, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored: List[Tuple[float, KnowledgeChunk]] = []
        for ch in self.chunks:
            dot = 0.0
            c_norm_sq = 0.0
            for t, c in ch.tf.items():
                w = c * self.idf.get(t, 1.0)
                c_norm_sq += w * w
                if t in q_vec:
                    dot += w * q_vec[t]
            c_norm = math.sqrt(c_norm_sq) or 1.0
            score = dot / (q_norm * c_norm)
            if score > 0:
                scored.append((score, ch))

        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            # Default to website overview + services
            return [(0.0, c) for c in self.chunks[:3]]
        return scored[:top_k]


rag_index = RAGIndex()


def call_gemini_if_configured(question: str, context_text: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "You are TheCoreTech's helpful AI studio assistant. Answer the user's question clearly, concisely, and warmly "
        "(match the user's language — English or Hinglish). "
        "ONLY use the facts in the Context below. If something is not in the context, invite them to contact hello@thecoretech.in or /contact. "
        "Note: Full service pricing breakdown requires a free login at /login.\n\n"
        f"CONTEXT:\n{context_text}\n\n"
        f"USER QUESTION: {question}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


def answer_question(question: str, db: Session, is_logged_in: bool = False) -> dict:
    if not rag_index.chunks:
        rag_index.rebuild(db)

    q_lower = question.lower()
    hits = rag_index.retrieve(question, top_k=4)
    context_text = "\n\n".join([f"[{c.title} | {c.source}]\n{c.text}" for _, c in hits])
    sources = list(dict.fromkeys([c.source for _, c in hits]))

    # Mask exact price if not logged in? Gently guide to login for full pricing page
    llm_answer = call_gemini_if_configured(question, context_text)
    if llm_answer:
        return {"answer": llm_answer, "sources": sources, "used_llm": True}

    # Clean, grounded extractive fallback (works immediately without API key!)
    if any(k in q_lower for k in ["team", "member", "founder", "kon", "kaun", "mohit", "jagriti", "aastha"]):
        members = db.query(TeamMember).order_by(TeamMember.sort_order).all()
        lines = [f"• {m.name} — {m.role} ({m.specialty})" for m in members]
        ans = "Our TheCoreTech team:\n" + "\n".join(lines) + "\n\nVisit /about to view full profiles and skills!"
        return {"answer": ans, "sources": ["/about"], "used_llm": False}

    if any(k in q_lower for k in ["price", "pricing", "cost", "rate", "kitna", "charge", "budget"]):
        services = db.query(Service).order_by(Service.sort_order).all()
        if is_logged_in:
            lines = [f"• {s.title}: {s.price_label} ({s.billing_cycle}, {s.delivery_time})" for s in services]
            ans = "Here is our current starting pricing:\n" + "\n".join(lines) + "\n\nClick any service on /services for full details!"
        else:
            titles = ", ".join(s.title for s in services)
            ans = (
                f"We offer: {titles}. "
                "To unlock full pricing & deliverables for each service, please sign in or create a free account at /login — it takes 20 seconds!"
            )
        return {"answer": ans, "sources": ["/services", "/login"], "used_llm": False}

    if any(k in q_lower for k in ["service", "offer", "build", "website", "ecommerce", "seo", "design"]):
        services = db.query(Service).order_by(Service.sort_order).all()
        lines = [f"• {s.title}: {s.tagline}" for s in services]
        ans = "Here is everything we currently build at TheCoreTech:\n" + "\n".join(lines) + "\n\nClick any service on /services to view full pricing & deliverables."
        return {"answer": ans, "sources": [f"/services/{s.slug}" for s in services[:3]], "used_llm": False}

    if any(k in q_lower for k in ["contact", "email", "hire", "book", "call", "reach", "start"]):
        ans = (
            "You can start a project directly on /contact (every brief is saved in our database and answered within 24 hours), "
            "or email us at hello@thecoretech.in."
        )
        return {"answer": ans, "sources": ["/contact"], "used_llm": False}

    # General RAG answer using top matching chunk
    top = hits[0][1]
    ans = f"Based on our {top.kind} info ({top.title}):\n{top.text}"
    if len(hits) > 1 and hits[1][0] > 0.15:
        ans += f"\n\nAlso relevant — {hits[1][1].title}: {hits[1][1].text[:220]}..."
    return {"answer": ans, "sources": sources, "used_llm": False}
