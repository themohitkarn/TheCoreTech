// TheCoreTech — Smooth mobile-safe parallax, solid header transition, forms & chat
// Respects prefers-reduced-motion. English only. Zero emojis.

document.addEventListener("DOMContentLoaded", () => {
  const header = document.getElementById("siteHeader");
  const isHeroPage = header?.dataset.transparentHero === "true";

  // 1. Transparent navbar over hero -> solid white on scroll
  if (header) {
    const syncHeader = () => {
      if (!isHeroPage || window.scrollY > 48) {
        header.classList.add("solid");
      } else {
        header.classList.remove("solid");
      }
    };
    syncHeader();
    window.addEventListener("scroll", syncHeader, { passive: true });
  }

  // 2. Mobile menu drawer
  const menuBtn = document.getElementById("menuToggle");
  const navLinks = document.getElementById("navLinks");
  if (menuBtn && navLinks) {
    menuBtn.addEventListener("click", () => {
      const open = navLinks.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(open));
      menuBtn.textContent = open ? "Close" : "Menu";
      if (open && header) header.classList.add("solid");
    });
  }

  // 3. Smooth mobile-safe parallax using translate3d (no background-attachment: fixed)
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const parallaxItems = Array.from(document.querySelectorAll(".parallax-media"));
  if (!reducedMotion && parallaxItems.length) {
    let ticking = false;
    const updateParallax = () => {
      const vh = window.innerHeight || 800;
      parallaxItems.forEach((img) => {
        const parent = img.parentElement;
        if (!parent) return;
        const rect = parent.getBoundingClientRect();
        if (rect.bottom < -100 || rect.top > vh + 100) return;
        const progress = (rect.top + rect.height / 2 - vh / 2) / vh;
        const shift = Math.max(-54, Math.min(54, progress * -48));
        img.style.transform = `translate3d(0, ${shift.toFixed(1)}px, 0)`;
      });
      ticking = false;
    };
    updateParallax();
    window.addEventListener(
      "scroll",
      () => {
        if (!ticking) {
          ticking = true;
          requestAnimationFrame(updateParallax);
        }
      },
      { passive: true }
    );
    window.addEventListener("resize", updateParallax, { passive: true });
  }

  // 3b. Gentle one-time scroll reveal with slight zoom-out for service & step photos
  const revealEls = Array.from(document.querySelectorAll(".photo-reveal"));
  if (!reducedMotion && "IntersectionObserver" in window && revealEls.length) {
    const ro = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            ro.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -30px 0px" }
    );
    revealEls.forEach((el) => ro.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  }

  // 4. Contact form -> FastAPI POST /api/contact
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
          statusBox.textContent = body.message || "Your enquiry has been saved.";
          contactForm.reset();
        } else {
          const detail = Array.isArray(body.detail)
            ? body.detail.map((d) => `${d.loc?.slice(-1)[0]}: ${d.msg}`).join("; ")
            : body.detail || "Please check your details and try again.";
          statusBox.className = "form-status err";
          statusBox.textContent = detail;
        }
      } catch {
        statusBox.className = "form-status err";
        statusBox.textContent = "Network error. Please try again.";
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = origText;
      }
    });
  }

  // 5. Newsletter form -> FastAPI POST /api/newsletter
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

  // 6. Floating RAG Assistant (English only, no emojis)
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
        src.textContent = `Source: ${sources.join(", ")}`;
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
      const thinking = appendMsg("Checking...", "bot");
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: q, session_id: sessionId }),
        });
        const data = await res.json();
        thinking.remove();
        appendMsg(
          data.answer || "Sorry, I could not find an answer right now.",
          "bot",
          data.sources || []
        );
      } catch {
        thinking.remove();
        appendMsg("Connection error. Please try again.", "bot");
      }
    };

    chatToggle.addEventListener("click", () => {
      const open = chatWidget.classList.toggle("open");
      chatToggle.setAttribute("aria-expanded", String(open));
      if (open) chatInput.focus();
    });
    chatClose?.addEventListener("click", () => {
      chatWidget.classList.remove("open");
      chatToggle.setAttribute("aria-expanded", "false");
      chatToggle.focus();
    });
    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      sendChat(chatInput.value);
    });
    chatMessages.querySelectorAll(".chat-chip").forEach((chip) => {
      chip.addEventListener("click", () => sendChat(chip.dataset.q || chip.textContent));
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && chatWidget.classList.contains("open")) {
        chatWidget.classList.remove("open");
        chatToggle.setAttribute("aria-expanded", "false");
      }
    });
  }
});
