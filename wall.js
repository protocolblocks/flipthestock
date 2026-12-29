/* The Year in Art (/wall/): renders the mosaic if it was not baked, and offers
   a Closer / Whole year zoom. Tiles link straight to each piece's page. */
(function () {
  "use strict";
  var wall = document.getElementById("year-wall");
  if (!wall) return;
  if (!wall.querySelector(".wall-month") && typeof window.renderArtWall === "function") {
    window.renderArtWall(wall, "../");
  }
  var group = document.querySelector(".wall-zoom");
  if (!group) return;
  group.hidden = false;
  var buttons = Array.prototype.slice.call(group.querySelectorAll("[data-zoom]"));
  function setZoom(mode) {
    wall.setAttribute("data-zoom", mode);
    document.body.classList.toggle("wall-year-view", mode === "year");
    buttons.forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-zoom") === mode ? "true" : "false");
    });
  }
  buttons.forEach(function (b) {
    b.addEventListener("click", function () { setZoom(b.getAttribute("data-zoom")); });
  });
})();
