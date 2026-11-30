const slides = document.querySelectorAll(".slide");
const typed = document.querySelector("#typed");
const lines = [
  "Clearer streets. Clearer records.",
  "Fifty plots across five blocks.",
  "Ten shops on the front boulevard.",
  "A mosque and a park on the plan."
];
let slideIndex = 0;
if (slides.length > 1 && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
  setInterval(() => {
    slides[slideIndex].classList.remove("on");
    slideIndex = (slideIndex + 1) % slides.length;
    slides[slideIndex].classList.add("on");
  }, 5200);
}
if (typed) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) {
    typed.textContent = lines[0];
  } else {
    let line = 0;
    let char = 0;
    let deleting = false;
    const tick = () => {
      const text = lines[line];
      char += deleting ? -1 : 1;
      typed.textContent = text.slice(0, char);
      let wait = deleting ? 28 : 62;
      if (!deleting && char === text.length) {
        wait = 1600;
        deleting = true;
      } else if (deleting && char === 0) {
        deleting = false;
        line = (line + 1) % lines.length;
        wait = 360;
      }
      setTimeout(tick, wait);
    };
    tick();
  }
}

const tiltNodes = document.querySelectorAll(".card3d, .shot-card, .photo-card, .prop-card, .siteplan");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (tiltNodes.length && !reducedMotion && window.innerWidth > 980) {
  const tilt = () => {
    const view = window.innerHeight;
    tiltNodes.forEach((node) => {
      const box = node.getBoundingClientRect();
      if (box.bottom < -40 || box.top > view + 40) return;
      const progress = (box.top + box.height / 2) / view;
      const angle = Math.max(-14, Math.min(14, (progress - 0.45) * 26));
      node.style.setProperty("--rx", angle.toFixed(2) + "deg");
      const photo = node.querySelector("img");
      if (photo) {
        const shift = Math.max(-18, Math.min(18, (progress - 0.5) * -28));
        photo.style.setProperty("--shift", shift.toFixed(1) + "px");
      }
    });
  };
  window.addEventListener("scroll", tilt, { passive: true });
  window.addEventListener("resize", tilt);
  tilt();
} else {
  tiltNodes.forEach((node) => node.style.setProperty("--rx", "0deg"));
}

const toggle = document.querySelector(".nav-toggle");
const nav = document.querySelector(".main-nav");
if (toggle && nav) {
  toggle.addEventListener("click", () => nav.classList.toggle("open"));
  nav.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => nav.classList.remove("open"));
  });
}

const propertySelect = document.querySelector("#property_id");
const priceInput = document.querySelector("#price");
const advanceInput = document.querySelector("#advance_paid");
const remainingInput = document.querySelector("#remaining");
const paymentType = document.querySelector("#payment_type");

function syncPayment() {
  if (!priceInput) return;
  const selected = propertySelect && propertySelect.selectedOptions[0];
  const price = Number(selected ? selected.dataset.price || 0 : priceInput.dataset.price || 0);
  if (propertySelect) priceInput.value = price ? price.toLocaleString("en-PK") : "";
  const installment = paymentType && paymentType.value === "Installment";
  document.querySelectorAll(".installment-only").forEach((el) => {
    el.hidden = !installment;
  });
  if (!installment && advanceInput) advanceInput.value = price || "";
  const advance = Number(String(advanceInput && advanceInput.value || "0").replace(/,/g, "")) || 0;
  if (remainingInput) remainingInput.value = Math.max(price - advance, 0).toLocaleString("en-PK");
}

[propertySelect, advanceInput, paymentType].forEach((el) => {
  if (el) el.addEventListener("change", syncPayment);
  if (el && el === advanceInput) el.addEventListener("input", syncPayment);
});
syncPayment();
