/* DiaCare — Home Page JS */

// ── Scroll Reveal ──────────────────────────────
function initReveal() {
  const targets = document.querySelectorAll(
    ".feat-card, .how-step, .stat-block, .why-card, .aw-card, .testi-card, .about-split__img, .about-split__text",
  );
  targets.forEach((el, i) => {
    el.classList.add("reveal");
    el.classList.add(`reveal--delay-${(i % 4) + 1}`);
  });

  const obs = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add("visible");
          obs.unobserve(e.target);
        }
      });
    },
    { threshold: 0.12 },
  );

  targets.forEach((el) => obs.observe(el));
}

// ── Counter Animation ──────────────────────────
function animateCounter(el, target, duration = 1600) {
  const start = performance.now();
  const update = (now) => {
    const progress = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
    el.textContent = Math.round(eased * target);
    if (progress < 1) requestAnimationFrame(update);
  };
  requestAnimationFrame(update);
}

function initCounters() {
  const counters = document.querySelectorAll(".hstat-num, .stat-block__num");
  const obs = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          const target = parseInt(e.target.getAttribute("data-target"));
          if (target) animateCounter(e.target, target);
          obs.unobserve(e.target);
        }
      });
    },
    { threshold: 0.5 },
  );
  counters.forEach((c) => obs.observe(c));
}

// ── Update base navbar to remove emoji ─────────
function cleanNavbar() {
  const logoIcon = document.querySelector(".logo-icon");
  if (logoIcon) {
    logoIcon.innerHTML =
      '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>';
  }

  const footerLogo = document.querySelector(".footer-logo");
  if (footerLogo) {
    footerLogo.innerHTML =
      '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00bfa6" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;margin-right:6px"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg> Dia<span>Care</span>';
  }
}

// ── Add social icons to footer ─────────────────
function enhanceFooter() {
  const footerBrand = document.querySelector(".footer-brand");
  if (footerBrand && !footerBrand.querySelector(".footer-social")) {
    footerBrand.insertAdjacentHTML(
      "beforeend",
      `
      <div class="footer-social">
        <a href="#" aria-label="Twitter"><i class="fab fa-twitter"></i></a>
        <a href="#" aria-label="LinkedIn"><i class="fab fa-linkedin-in"></i></a>
        <a href="#" aria-label="Instagram"><i class="fab fa-instagram"></i></a>
        <a href="#" aria-label="Facebook"><i class="fab fa-facebook-f"></i></a>
      </div>
    `,
    );
  }

  const footerBottom = document.querySelector(".footer-bottom p");
  if (footerBottom) {
    footerBottom.innerHTML = footerBottom.innerHTML.replace(
      "❤️",
      '<i class="fas fa-heart" style="color:#00bfa6"></i>',
    );
  }
}

// ── Init ───────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initReveal();
  initCounters();
  cleanNavbar();
  enhanceFooter();
});
