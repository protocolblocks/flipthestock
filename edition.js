(function () {
  var date = new Date().toLocaleDateString("en-GB", {
    timeZone: "America/Edmonton",
    day: "numeric",
    month: "long",
    year: "numeric"
  });
  var nodes = document.querySelectorAll(".edition");
  for (var i = 0; i < nodes.length; i++) {
    nodes[i].textContent = date;
  }
})();

/* Mobile section nav: a single row that scrolls sideways. Show a soft fade on
   whichever edge still hides links, and bring the current section into view. */
(function () {
  var bar = document.querySelector(".nav-bar");
  var nav = bar && bar.querySelector(".nav-links");
  if (!nav) return;

  function updateFades() {
    var max = nav.scrollWidth - nav.clientWidth;
    bar.classList.toggle("nav-more-left", nav.scrollLeft > 2);
    bar.classList.toggle("nav-more-right", max - nav.scrollLeft > 2);
  }

  function revealCurrent() {
    var cur = nav.querySelector('a[aria-current="page"]');
    var max = nav.scrollWidth - nav.clientWidth;
    if (cur && max > 0) {
      var navRect = nav.getBoundingClientRect();
      var curRect = cur.getBoundingClientRect();
      var hidden = curRect.left < navRect.left - 1 || curRect.right > navRect.right - 1;
      if (hidden) {
        var target = nav.scrollLeft + (curRect.left - navRect.left) - (nav.clientWidth - curRect.width) / 2;
        nav.scrollLeft = Math.min(max, Math.max(0, target));
      }
    }
    updateFades();
  }

  nav.addEventListener("scroll", updateFades, { passive: true });
  window.addEventListener("resize", updateFades);
  window.addEventListener("load", revealCurrent);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(revealCurrent);
  revealCurrent();
})();
