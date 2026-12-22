/* Homepage Art gallery filter: All / Memes / Videos.
   Reads ?type=memes|videos first, then #memes|#videos, so direct links and the
   old /art/, /memes/ and /videos/ redirects land on the right view. Filter clicks
   update the URL hash without reloading. */
(function () {
  "use strict";
  var gallery = document.getElementById("art-gallery");
  if (!gallery) return;
  if (typeof window.renderArt === "function") window.renderArt(gallery);

  var links = Array.prototype.slice.call(document.querySelectorAll(".art-filters [data-filter]"));

  function wanted() {
    var type = "";
    try { type = String(new URLSearchParams(location.search).get("type") || "").toLowerCase(); } catch (e) {}
    if (type !== "memes" && type !== "videos") {
      type = String(location.hash || "").replace(/^#/, "").toLowerCase();
    }
    return type === "memes" || type === "videos" ? type : "all";
  }

  function apply() {
    var filter = wanted();
    var kind = filter === "memes" ? "meme" : "video";
    Array.prototype.forEach.call(gallery.querySelectorAll(".art-item"), function (item) {
      item.hidden = filter !== "all" && item.getAttribute("data-kind") !== kind;
    });
    gallery.setAttribute("data-filter", filter);
    links.forEach(function (a) {
      if (a.getAttribute("data-filter") === filter) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  }

  links.forEach(function (a) {
    a.addEventListener("click", function (event) {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.button) return;
      event.preventDefault();
      var filter = a.getAttribute("data-filter");
      var url = location.pathname + (filter === "all" ? "" : "#" + filter);
      history.replaceState(null, "", url);
      apply();
    });
  });
  window.addEventListener("hashchange", apply);
  window.addEventListener("popstate", apply);
  apply();
})();
