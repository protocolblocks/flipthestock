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
    layout();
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
  /* Round-robin column stacks: visible work i goes to column i % cols, so the
     newest works read left to right across the top row and each following row,
     like a timeline scrolling down. Without JS the CSS grid fallback does the
     same left-to-right fill. */
  var columns = [];
  var laidOutCols = 0;

  function columnCount() {
    var w = window.innerWidth || document.documentElement.clientWidth || 1280;
    return w <= 600 ? 1 : (w <= 960 ? 2 : 3);
  }

  function inGalleryOrder() {
    return Array.prototype.slice.call(gallery.querySelectorAll(".art-item")).sort(function (a, b) {
      return Number(a.getAttribute("data-art-order")) - Number(b.getAttribute("data-art-order"));
    });
  }

  function layout() {
    var all = Array.prototype.slice.call(gallery.querySelectorAll(".art-item"));
    if (!all.length) return;
    all.forEach(function (item, i) {
      if (!item.hasAttribute("data-art-order")) item.setAttribute("data-art-order", String(i));
    });
    all = inGalleryOrder();
    var cols = columnCount();
    while (columns.length < cols) {
      var col = document.createElement("div");
      col.className = "art-bucket";
      columns.push(col);
    }
    while (columns.length > cols) {
      var extra = columns.pop();
      if (extra.parentNode) extra.parentNode.removeChild(extra);
    }
    columns.forEach(function (col) { gallery.appendChild(col); });
    var slot = 0;
    all.forEach(function (item) {
      if (item.hidden) { gallery.appendChild(item); return; }
      columns[slot % cols].appendChild(item);
      slot++;
    });
    gallery.classList.add("art-columns");
    gallery.setAttribute("data-cols", String(cols));
    laidOutCols = cols;
  }

  var resizeTimer = null;
  window.addEventListener("resize", function () {
    if (columnCount() === laidOutCols) return;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(layout, 80);
  });

  window.addEventListener("hashchange", apply);
  window.addEventListener("popstate", apply);
  apply();
})();
