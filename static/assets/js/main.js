// ── Preloader ─────────────────────────────────────────────────────────────
window.addEventListener("load", () => {
  const preloader = document.getElementById("preloader");
  if (preloader) {
    preloader.style.opacity = "0";
    setTimeout(() => preloader.remove(), 400);
  }
});

// ── Back to top ───────────────────────────────────────────────────────────
const backTop = document.getElementById("back-top");
if (backTop) {
  window.addEventListener("scroll", () => {
    backTop.classList.toggle("visible", window.scrollY > 400);
  });
  backTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
}

// ── Sticky header shadow ──────────────────────────────────────────────────
const header = document.getElementById("siteHeader");
if (header) {
  window.addEventListener("scroll", () => {
    header.style.boxShadow = window.scrollY > 10 ? "0 2px 12px rgba(0,0,0,0.08)" : "";
  });
}

// ── User dropdown ─────────────────────────────────────────────────────────
const userMenuBtn = document.getElementById("userMenuBtn");
const userDropdown = document.getElementById("userDropdown");
if (userMenuBtn && userDropdown) {
  userMenuBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    userDropdown.classList.toggle("open");
  });
  document.addEventListener("click", () => userDropdown.classList.remove("open"));
}

// ── Offcanvas mobile menu ─────────────────────────────────────────────────
const hamburger = document.getElementById("hamburgerBtn");
const offcanvasMenu = document.getElementById("offcanvasMenu");
const offcanvasOverlay = document.getElementById("offcanvasOverlay");
const offcanvasClose = document.getElementById("offcanvasClose");

function openOffcanvas() {
  offcanvasMenu?.classList.add("open");
  offcanvasOverlay?.classList.add("open");
  document.body.style.overflow = "hidden";
}
function closeOffcanvas() {
  offcanvasMenu?.classList.remove("open");
  offcanvasOverlay?.classList.remove("open");
  document.body.style.overflow = "";
}

hamburger?.addEventListener("click", openOffcanvas);
offcanvasClose?.addEventListener("click", closeOffcanvas);
offcanvasOverlay?.addEventListener("click", closeOffcanvas);

// ── Flash message close ───────────────────────────────────────────────────
document.querySelectorAll(".flash-close").forEach((btn) => {
  btn.addEventListener("click", () => btn.closest(".flash")?.remove());
});

// Auto-dismiss flash messages after 5s
setTimeout(() => {
  document.querySelectorAll(".flash").forEach((el) => el.remove());
}, 5000);

// ── Star rating input enhancement ────────────────────────────────────────
document.querySelectorAll(".star-input").forEach((container) => {
  const labels = container.querySelectorAll("label");
  labels.forEach((label) => {
    label.addEventListener("mouseenter", () => {
      const val = label.getAttribute("for").replace("star", "");
      labels.forEach((l) => {
        const lv = parseInt(l.getAttribute("for").replace("star", ""));
        l.style.color = lv <= parseInt(val) ? "var(--amber)" : "#ddd";
      });
    });
  });
  container.addEventListener("mouseleave", () => {
    const checked = container.querySelector("input:checked");
    const checkedVal = checked ? parseInt(checked.value) : 0;
    labels.forEach((l) => {
      const lv = parseInt(l.getAttribute("for").replace("star", ""));
      l.style.color = lv <= checkedVal ? "var(--amber)" : "#ddd";
    });
  });
});

// ── Smooth scroll for anchor links ────────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
  anchor.addEventListener("click", (e) => {
    const target = document.querySelector(anchor.getAttribute("href"));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
});
