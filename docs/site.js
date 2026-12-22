(function () {
  // mobile menu
  var toggle = document.querySelector(".menu-toggle");
  var menu = document.getElementById("site-nav");
  if (toggle && menu) {
    var setOpen = function (open) {
      toggle.setAttribute("aria-expanded", String(open));
      document.body.classList.toggle("menu-open", open);
    };
    toggle.addEventListener("click", function () { setOpen(toggle.getAttribute("aria-expanded") !== "true"); });
    menu.addEventListener("click", function (e) { if (e.target.closest("a")) setOpen(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setOpen(false); });
  }

  // phone: CV and contact stay within reach once the first buttons are out of view
  var dock = document.querySelector(".dock"), first = document.querySelector(".cta");
  if (dock && first && "IntersectionObserver" in window) {
    var seen = new Map(), ends = [first, document.querySelector(".contact, .pm-end"), document.querySelector(".footer")].filter(Boolean);
    var watch = new IntersectionObserver(function (es) {
      es.forEach(function (e) { seen.set(e.target, e.isIntersecting); });
      dock.classList.toggle("on", window.scrollY > 200 && !Array.from(seen.values()).some(Boolean));
    });
    ends.forEach(function (el) { watch.observe(el); });
  }

  // reveal on scroll
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    document.querySelectorAll(".section-head, .game, .craft article, .timeline > li, .proj, .jam, .japan, .contact > *")
      .forEach(function (el) { el.classList.add("reveal"); io.observe(el); });
  }
})();
