// TheCoreTech — Clean, bug-free client interactions

document.addEventListener("DOMContentLoaded", () => {
  // 1. Sticky navbar shadow
  const header = document.querySelector(".site-header");
  if (header) {
    const onScroll = () => header.classList.toggle("scrolled", window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // 2. Theme toggle (persisted in localStorage, light by default)
  const themeBtn = document.getElementById("themeToggle");
  const root = document.documentElement;
  const saved = localStorage.getItem("tct-theme");
  if (saved === "light" || saved === "dark") {
    root.setAttribute("data-theme", saved);
  }
  const syncThemeIcon = () => {
    if (!themeBtn) return;
    const isLight = root.getAttribute("data-theme") !== "dark";
    themeBtn.setAttribute("aria-label", isLight ? "Switch to dark mode" : "Switch to light mode");
    themeBtn.textContent = isLight ? "🌙" : "☀️";
  };
  syncThemeIcon();
  themeBtn?.addEventListener("click", () => {
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    localStorage.setItem("tct-theme", next);
    syncThemeIcon();
  });

  // 3. Mobile menu toggle
  const menuBtn = document.getElementById("menuToggle");
  const navLinks = document.getElementById("navLinks");
  menuBtn?.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("open");
    menuBtn.setAttribute("aria-expanded", String(isOpen));
    menuBtn.textContent = isOpen ? "✕" : "☰";
  });

  // 4. Scroll reveal (progressive enhancement)
  const reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && reveals.length) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -24px 0px" }
    );
    reveals.forEach((el, idx) => {
      el.style.transitionDelay = `${Math.min(idx % 4, 3) * 60}ms`;
      io.observe(el);
    });
  } else {
    reveals.forEach((el) => el.classList.add("in"));
  }

  // 5. Bug-free animated stat counters (runs once per element)
  const counters = document.querySelectorAll("[data-count]");
  if ("IntersectionObserver" in window && counters.length) {
    const co = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const el = entry.target;
          co.unobserve(el);
          const target = Number(el.dataset.count) || 0;
          const suffix = el.dataset.suffix || "";
          const duration = 900;
          const start = performance.now();
          const tick = (now) => {
            const p = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            el.textContent = `${Math.round(eased * target)}${suffix}`;
            if (p < 1) requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        });
      },
      { threshold: 0.4 }
    );
    counters.forEach((el) => co.observe(el));
  }

  // 6. Contact form submission -> FastAPI POST /api/contact
  const contactForm = document.getElementById("contactForm");
  if (contactForm) {
    const statusBox = document.getElementById("contactStatus");
    const submitBtn = contactForm.querySelector('button[type="submit"]');
    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      statusBox.className = "form-status";
      submitBtn.disabled = true;
      const origText = submitBtn.textContent;
      submitBtn.textContent = "Sending...";

      const data = Object.fromEntries(new FormData(contactForm).entries());
      try {
        const res = await fetch("/api/contact", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        });
        const body = await res.json();
        if (res.ok) {
          statusBox.className = "form-status ok";
          statusBox.textContent = body.message || "Message received!";
          contactForm.reset();
        } else {
          const detail = Array.isArray(body.detail)
            ? body.detail.map((d) => `${d.loc?.slice(-1)[0]}: ${d.msg}`).join(" • ")
            : body.detail || "Please check your details and try again.";
          statusBox.className = "form-status err";
          statusBox.textContent = detail;
        }
      } catch {
        statusBox.className = "form-status err";
        statusBox.textContent = "Network error. Please try again in a moment.";
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = origText;
      }
    });
  }

  // 8. Newsletter form -> FastAPI POST /api/newsletter
  document.querySelectorAll(".newsletter-form").forEach((form) => {
    const msg = form.nextElementSibling;
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = form.querySelector('input[name="email"]').value.trim();
      if (!email) return;
      try {
        const res = await fetch("/api/newsletter", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email }),
        });
        const body = await res.json();
        if (msg) {
          msg.className = res.ok ? "form-status ok" : "form-status err";
          msg.textContent = body.message || body.detail || "Please enter a valid email.";
        }
        if (res.ok && !body.already_subscribed) form.reset();
      } catch {
        if (msg) {
          msg.className = "form-status err";
          msg.textContent = "Could not subscribe right now.";
        }
      }
    });
  });

  // 9. Team member modal (on /about)
  const modal = document.getElementById("memberModal");
  const modalContent = document.getElementById("memberModalContent");
  const teamDataEl = document.getElementById("teamData");
  if (modal && modalContent && teamDataEl) {
    const teamData = JSON.parse(teamDataEl.textContent || "[]");
    const openMember = (id) => {
      const m = teamData.find((item) => item.id === Number(id));
      if (!m) return;
      modalContent.innerHTML = `
        <div class="team-top">
          <img class="team-avatar" src="${m.avatar_url}" alt="${m.name}" style="width:72px;height:72px;">
          <div>
            <h2 style="font-size:1.55rem;letter-spacing:-0.02em;">${m.name}</h2>
            <div class="team-role">${m.role}</div>
            <div style="color:var(--text-subtle);font-size:0.86rem;">${m.location} • ${m.experience}</div>
          </div>
        </div>
        <p style="color:var(--text-muted);margin-bottom:18px;">${m.bio}</p>
        <div class="mono" style="color:var(--accent-bright);margin-bottom:8px;">Core Skills</div>
        <div class="tag-row" style="margin-top:0;">
          ${m.skills.map((s) => `<span class="tag">${s}</span>`).join("")}
        </div>
        <div style="padding-top:18px;border-top:1px solid var(--border);display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-size:0.9rem;">
          <span style="color:var(--text-muted);">${m.availability}</span>
          <a href="mailto:${m.email}" style="color:var(--accent-bright);font-weight:600;">${m.email}</a>
        </div>
      `;
      modal.classList.add("open");
      document.body.style.overflow = "hidden";
    };
    const closeModal = () => {
      modal.classList.remove("open");
      document.body.style.overflow = "";
    };

    document.querySelectorAll("[data-member-id]").forEach((card) => {
      card.addEventListener("click", () => openMember(card.dataset.memberId));
      card.querySelectorAll("a").forEach((a) => {
        a.addEventListener("click", (e) => e.stopPropagation());
      });
    });
    document.getElementById("memberModalClose")?.addEventListener("click", closeModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modal.classList.contains("open")) closeModal();
    });
  }

  // 10. Floating RAG AI Chatbot Widget
  const chatToggle = document.getElementById("chatToggleBtn");
  const chatClose = document.getElementById("chatCloseBtn");
  const chatWidget = document.getElementById("chatWidget");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatMessages = document.getElementById("chatMessages");

  if (chatToggle && chatWidget && chatForm && chatInput && chatMessages) {
    const sessionId =
      localStorage.getItem("tct-chat-sid") ||
      `sid-${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem("tct-chat-sid", sessionId);

    const appendMsg = (text, role, sources = []) => {
      const div = document.createElement("div");
      div.className = `chat-msg ${role}`;
      div.textContent = text;
      if (role === "bot" && sources.length) {
        const src = document.createElement("div");
        src.className = "chat-msg-src";
        src.textContent = `Sources: ${sources.join(", ")}`;
        div.appendChild(src);
      }
      chatMessages.appendChild(div);
      chatMessages.scrollTop = chatMessages.scrollHeight;
      return div;
    };

    const sendChat = async (question) => {
      const q = question.trim();
      if (!q) return;
      appendMsg(q, "user");
      chatInput.value = "";
      const thinking = appendMsg("Thinking...", "bot");
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: q, session_id: sessionId }),
        });
        const data = await res.json();
        thinking.remove();
        appendMsg(
          data.answer || "Sorry, I could not answer that right now.",
          "bot",
          data.sources || []
        );
      } catch {
        thinking.remove();
        appendMsg("Connection issue. Please try again.", "bot");
      }
    };

    chatToggle.addEventListener("click", () => {
      chatWidget.classList.toggle("open");
      if (chatWidget.classList.contains("open")) chatInput.focus();
    });
    chatClose?.addEventListener("click", () => chatWidget.classList.remove("open"));
    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      sendChat(chatInput.value);
    });
    chatMessages.querySelectorAll(".chat-chip").forEach((chip) => {
      chip.addEventListener("click", () => sendChat(chip.dataset.q || chip.textContent));
    });
  }
});
