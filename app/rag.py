"""Live DB-backed RAG retrieval (TF-IDF cosine + optional Gemini API).

Strictly English only, zero emojis, zero invented facts.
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
    "tell", "give", "please",
}

BRAND_EMAIL = os.getenv("CONTACT_EMAIL", "thecoretech.dev@gmail.com")
BRAND_PHONE = os.getenv("CONTACT_PHONE", "+91 73200 73117")
BRAND_WHATSAPP = os.getenv("WHATSAPP_NUMBER", "917320073117")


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

        site_facts = [
            (
                "TheCoreTech Overview",
                f"TheCoreTech builds websites, online stores, and custom Python web applications. "
                f"Pages: Home (/), Services (/services), Work (/work), Team (/team), Blog (/blog), and Contact (/contact). "
                f"Phone: {BRAND_PHONE}. WhatsApp: {BRAND_WHATSAPP}. Email: {BRAND_EMAIL}.",
            ),
            (
                "How We Work",
                "We follow three clear steps: 1. Share your requirements and business details. "
                "2. Review the proposed layout and scope. 3. Build, test, and launch with full code ownership.",
            ),
        ]
        for title, text in site_facts:
            chunks.append(KnowledgeChunk(source="website", kind="site", title=title, text=text, tf=Counter(tokenize(title + " " + text))))

        for s in db.query(Service).order_by(Service.sort_order, Service.id).all():
            feats = ", ".join(s.feature_list())
            text = (
                f"Service: {s.title}. Summary: {s.tagline}. Description: {s.description} "
                f"Included: {feats}. Starting rate: {s.price_label} ({s.billing_cycle}). "
                f"Timeline: {s.delivery_time}. Details at /services/{s.slug} (login required for full rate details)."
            )
            chunks.append(KnowledgeChunk(source=f"/services/{s.slug}", kind="service", title=s.title, text=text, tf=Counter(tokenize(text))))

        members = db.query(TeamMember).order_by(TeamMember.sort_order).all()
        if members:
            names = ", ".join(m.name for m in members)
            t_text = f"TheCoreTech team members: {names}. Mohit Karn portfolio: https://mohit-portfolio-kohl.vercel.app"
            chunks.append(KnowledgeChunk(source="/about", kind="team", title="Team", text=t_text, tf=Counter(tokenize(t_text))))

        for p in db.query(Project).order_by(Project.sort_order).all():
            text = f"Project: {p.title}. Summary: {p.summary} Details: /portfolio/{p.slug}."
            chunks.append(KnowledgeChunk(source=f"/portfolio/{p.slug}", kind="project", title=p.title, text=text, tf=Counter(tokenize(text))))

        for post in db.query(BlogPost).all():
            text = f"Article: {post.title}. Summary: {post.excerpt} URL: /blog/{post.slug}."
            chunks.append(KnowledgeChunk(source=f"/blog/{post.slug}", kind="blog", title=post.title, text=text, tf=Counter(tokenize(text))))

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
        "You are TheCoreTech's assistant. Reply in simple, clear English only. "
        "Do not use emojis, hype words, Hindi, or Hinglish. "
        "ONLY use facts from the Context below. Never invent team roles, bios, numbers, or projects. "
        f"If information is missing, direct the user to {BRAND_EMAIL} or /contact.\n\n"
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

    llm_answer = call_gemini_if_configured(question, context_text)
    if llm_answer:
        return {"answer": llm_answer, "sources": sources, "used_llm": True}

    if any(k in q_lower for k in ["team", "member", "who", "mohit", "jagriti", "aastha", "prince"]):
        members = db.query(TeamMember).order_by(TeamMember.sort_order).all()
        names = ", ".join(m.name for m in members)
        return {"answer": f"TheCoreTech team: {names}.", "sources": ["/about"], "used_llm": False}

    if any(k in q_lower for k in ["price", "pricing", "cost", "rate", "charge", "budget"]):
        services = db.query(Service).order_by(Service.sort_order, Service.id).all()
        if is_logged_in:
            lines = [f"- {s.title}: {s.price_label} ({s.billing_cycle}, {s.delivery_time})" for s in services]
            return {"answer": "Current starting rates:\n" + "\n".join(lines), "sources": ["/services"], "used_llm": False}
        titles = ", ".join(s.title for s in services)
        return {
            "answer": f"Services available: {titles}. Please sign in at /login to view full rates and deliverables.",
            "sources": ["/services", "/login"],
            "used_llm": False,
        }

    if any(k in q_lower for k in ["service", "offer", "build", "website", "store", "seo", "design"]):
        services = db.query(Service).order_by(Service.sort_order, Service.id).all()
        lines = [f"- {s.title}: {s.tagline}" for s in services]
        return {"answer": "Services at TheCoreTech:\n" + "\n".join(lines), "sources": ["/services"], "used_llm": False}

    if any(k in q_lower for k in ["contact", "email", "phone", "whatsapp", "call", "hire", "reach"]):
        return {
            "answer": f"Phone: {BRAND_PHONE}\nWhatsApp: +91 73200 73117\nEmail: {BRAND_EMAIL}\nYou can also send details using the form at /contact.",
            "sources": ["/contact"],
            "used_llm": False,
        }

    top = hits[0][1]
    return {"answer": f"From {top.title}:\n{top.text}", "sources": sources, "used_llm": False}
