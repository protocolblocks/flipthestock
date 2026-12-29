/* Homepage opening piece, hung-gallery reveal and viewing room (December 29, 2026).
   - Opening piece: one work chosen on the client at random from the top
     max(10% of the gallery, 12) pieces by hidden quality score. It fills the
     screen under the masthead and shrinks and fades as the visitor scrolls into
     the gallery. Without JS the section stays hidden and the gallery shows as before.
   - Reveal: gallery pieces fade in as they enter the viewport.
   - Viewing room: clicking a gallery piece opens it large on a near-black ground. */
(function () {
  "use strict";
  var gallery = document.getElementById("art-gallery");
  var docEl = document.documentElement;
  var reduceMotion = false;
  try { reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) {}

  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function dateLabel(iso) {
    var m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!m) return "";
    return MONTHS[Number(m[2]) - 1] + " " + Number(m[3]) + ", " + m[1];
  }
  function pieces() {
    if (typeof window.artPieces !== "function") return [];
    return window.artPieces("").filter(function (p) { return !p.gold; });
  }

  /* ---------- Opening piece ---------- */
  // The opening piece is always a meme (December 29, 2026).
  function pickHero(all) {
    var list = all.filter(function (p) { return p.kind === "meme"; });
    if (!list.length) return null;
    var sorted = list.slice().sort(function (a, b) {
      return b.quality - a.quality || b.date.localeCompare(a.date);
    });
    var n = Math.min(sorted.length, Math.max(Math.ceil(sorted.length * 0.1), 12));
    var pool = sorted.slice(0, n);
    var r = Math.random();
    try {
      if (window.crypto && window.crypto.getRandomValues) {
        var buf = new Uint32Array(1);
        window.crypto.getRandomValues(buf);
        r = buf[0] / 4294967296;
      }
    } catch (e) {}
    var pick = pool[Math.floor(r * pool.length)] || pool[0];
    pick.poolSize = pool.length;
    return pick;
  }

  function heroMediaHtml(p) {
    var dims = (p.width && p.height) ? ' width="' + p.width + '" height="' + p.height + '"' : "";
    // The mat (padding, border, background, shadow) sits on the still frame; the image zooms inside it.
    return '<span class="art-hero-mat"><span class="art-hero-zoom">' +
      '<img class="art-hero-media" src="' + esc(p.image) + '" alt="' + esc(p.alt) + '"' + dims + ' decoding="async" fetchpriority="high">' +
      "</span></span>";
  }

  function setupHero() {
    var hero = document.getElementById("art-hero");
    if (!hero) return;
    var pick = pickHero(pieces());
    if (!pick) return;
    var stage = hero.querySelector(".art-hero-stage");
    var label = hero.querySelector(".art-hero-label");
    var mediaLink = hero.querySelector(".art-hero-link");
    if (!stage || !label || !mediaLink) return;

    mediaLink.innerHTML = heroMediaHtml(pick);
    mediaLink.setAttribute("href", pick.href);
    mediaLink.setAttribute("aria-label", "View " + (pick.title || "this piece"));
    var when = dateLabel(pick.day);
    label.innerHTML =
      '<span class="art-hero-kind">' + (pick.kind === "video" ? "Video" : "Meme") + "</span>" +
      '<span class="art-hero-by">' +
        (pick.handle ? '<a class="art-hero-handle" href="aeons/#' + esc(pick.handle.toLowerCase()) + '">@' + esc(pick.handle) + "</a>" : "") +
        (pick.handle && when ? '<span class="art-date-sep" aria-hidden="true">\u00b7</span>' : "") +
        (when ? '<time datetime="' + esc(pick.day) + '">' + esc(when) + "</time>" : "") +
      "</span>" +
      '<a class="art-hero-view" href="' + esc(pick.href) + '">View piece</a>';
    hero.setAttribute("data-piece", pick.href);
    hero.setAttribute("data-pool", String(pick.poolSize));
    hero.hidden = false;
    docEl.classList.add("has-art-hero");


    function sizeHero() {
      var mast = document.querySelector("header.mast");
      var mastH = mast ? Math.round(mast.getBoundingClientRect().height) : 0;
      var vh = window.innerHeight || docEl.clientHeight;
      var firstItem = gallery && gallery.querySelector(".art-item");
      var heroBottom = hero.getBoundingClientRect().bottom;
      var aboveItem = firstItem ? Math.max(0, Math.round(firstItem.getBoundingClientRect().top - heroBottom)) : 120;
      var peek = 75;
      var heroH = Math.max(260, Math.round(vh - mastH - aboveItem - peek));
      hero.style.setProperty("--hero-h", heroH + "px");

      var zoom = hero.querySelector(".art-hero-zoom");
      var mat = hero.querySelector(".art-hero-mat");
      var img = hero.querySelector("img.art-hero-media");
      if (zoom && mat) {
        var ar = (pick.width && pick.height)
          ? (pick.width / pick.height)
          : (img && img.naturalWidth && img.naturalHeight ? img.naturalWidth / img.naturalHeight : 1);
        var st = window.getComputedStyle(stage);
        var mt = window.getComputedStyle(mat);
        var lb = window.getComputedStyle(label);
        var padY = (parseFloat(st.paddingTop) || 0) + (parseFloat(st.paddingBottom) || 0);
        var padX = (parseFloat(st.paddingLeft) || 0) + (parseFloat(st.paddingRight) || 0);
        var matX = (parseFloat(mt.paddingLeft) || 0) + (parseFloat(mt.paddingRight) || 0) +
          (parseFloat(mt.borderLeftWidth) || 0) + (parseFloat(mt.borderRightWidth) || 0);
        var matY = (parseFloat(mt.paddingTop) || 0) + (parseFloat(mt.paddingBottom) || 0) +
          (parseFloat(mt.borderTopWidth) || 0) + (parseFloat(mt.borderBottomWidth) || 0);
        var labelH = label.getBoundingClientRect().height + (parseFloat(lb.marginTop) || 0);
        var maxH = Math.max(120, Math.floor(heroH - padY - labelH - matY));
        var maxW = Math.max(120, Math.floor(Math.min((stage.clientWidth || docEl.clientWidth) - padX, 1180) - matX));
        var w = Math.min(maxW, maxH * ar);
        var h = w / ar;
        zoom.style.width = Math.round(w) + "px";
        zoom.style.height = Math.round(h) + "px";
      }
    }
    sizeHero();
    window.addEventListener("load", sizeHero);
    window.addEventListener("resize", sizeHero);
    window.addEventListener("orientationchange", sizeHero);
    var heroImg = hero.querySelector("img.art-hero-media");
    if (heroImg && (!pick.width || !pick.height)) heroImg.addEventListener("load", sizeHero);

    if (reduceMotion) {
      hero.classList.add("art-hero-still");
      return;
    }

    var ticking = false;
    function progress() {
      ticking = false;
      var travel = Math.max(1, hero.offsetHeight);
      var y = window.pageYOffset || docEl.scrollTop || 0;
      var p = Math.min(1, Math.max(0, y / travel));
      // Ease in and out so the shrink starts gently and settles gently.
      var eased = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
      hero.style.setProperty("--p", eased.toFixed(4));
      hero.classList.toggle("art-hero-passed", p >= 0.98);
    }
    function onScroll() {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(progress);
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    progress();
  }

  /* ---------- Fade in as pieces enter the viewport ---------- */
  function setupReveal() {
    if (reduceMotion || !("IntersectionObserver" in window)) return;
    gallery.classList.add("art-reveal");
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-hung");
        io.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.05 });
    function watch() {
      var vh = window.innerHeight || docEl.clientHeight;
      Array.prototype.forEach.call(gallery.querySelectorAll(".art-item"), function (item) {
        if (item.classList.contains("is-hung") || item.getAttribute("data-reveal") === "on") return;
        var rect = item.getBoundingClientRect();
        if (rect.height && rect.top < vh && rect.bottom > 0) {
          item.classList.add("is-hung");
          return;
        }
        item.setAttribute("data-reveal", "on");
        io.observe(item);
      });
    }
    watch();
    // Pieces hidden by a filter are observed once they become visible again.
    gallery.addEventListener("fts:relayout", watch);
    window.addEventListener("hashchange", function () { setTimeout(watch, 0); });
    Array.prototype.forEach.call(document.querySelectorAll(".art-filters [data-filter]"), function (a) {
      a.addEventListener("click", function () { setTimeout(watch, 0); });
    });
  }

  /* ---------- Viewing room ---------- */
  function readItem(fig) {
    var frame = fig.querySelector(".arc-meme-frame");
    var img = fig.querySelector("img");
    var credit = fig.querySelector(".arc-credit");
    var time = fig.querySelector(".art-date");
    return {
      kind: fig.getAttribute("data-kind") || "meme",
      href: frame ? frame.getAttribute("href") : "",
      image: img ? img.getAttribute("src") : "",
      alt: img ? img.getAttribute("alt") || "" : "",
      width: img ? img.getAttribute("width") : "",
      height: img ? img.getAttribute("height") : "",
      handle: credit ? credit.textContent.trim() : "",
      handleHref: credit ? credit.getAttribute("href") : "",
      date: time ? time.textContent.trim() : "",
      datetime: time ? time.getAttribute("datetime") : "",
      youtube: fig.getAttribute("data-youtube") || "",
      x: fig.getAttribute("data-x") || ""
    };
  }

  function visibleItems() {
    return Array.prototype.slice.call(gallery.querySelectorAll(".art-item")).filter(function (f) {
      return !f.hidden;
    }).sort(function (a, b) {
      return Number(a.getAttribute("data-art-order") || 0) - Number(b.getAttribute("data-art-order") || 0);
    });
  }

  function setupLightbox() {
    var room = document.createElement("div");
    room.className = "art-room";
    room.id = "art-room";
    room.hidden = true;
    room.setAttribute("role", "dialog");
    room.setAttribute("aria-modal", "true");
    room.setAttribute("aria-label", "Viewing room");
    room.innerHTML =
      '<button type="button" class="art-room-close" aria-label="Close viewing room"><span aria-hidden="true">\u00d7</span></button>' +
      '<button type="button" class="art-room-nav art-room-prev" aria-label="Previous piece"><span aria-hidden="true">\u2039</span></button>' +
      '<button type="button" class="art-room-nav art-room-next" aria-label="Next piece"><span aria-hidden="true">\u203a</span></button>' +
      '<figure class="art-room-figure">' +
        '<div class="art-room-stage"></div>' +
        '<figcaption class="art-room-label"></figcaption>' +
      "</figure>" +
      '<p class="art-room-count" aria-live="polite"></p>';
    document.body.appendChild(room);

    var stage = room.querySelector(".art-room-stage");
    var label = room.querySelector(".art-room-label");
    var count = room.querySelector(".art-room-count");
    var closeBtn = room.querySelector(".art-room-close");
    var prevBtn = room.querySelector(".art-room-prev");
    var nextBtn = room.querySelector(".art-room-next");
    var list = [];
    var index = 0;
    var opener = null;
    var isOpen = false;
    var embedSeq = 0;

    // widgets.js is fetched only the first time an X video opens in the room.
    function loadXWidgets(done) {
      function ready() { return !!(window.twttr && window.twttr.widgets && window.twttr.widgets.createTweet); }
      if (ready()) { done(true); return; }
      var script = document.getElementById("twitter-wjs");
      if (!script) {
        script = document.createElement("script");
        script.id = "twitter-wjs";
        script.async = true;
        script.src = "https://platform.twitter.com/widgets.js";
        document.body.appendChild(script);
      }
      var settled = false;
      var finish = function (ok) {
        if (settled) return;
        settled = true;
        done(ok);
      };
      script.addEventListener("load", function () {
        if (ready()) { finish(true); return; }
        if (window.twttr && window.twttr.ready) window.twttr.ready(function () { finish(ready()); });
        else setTimeout(function () { finish(ready()); }, 0);
      });
      script.addEventListener("error", function () { finish(false); });
      setTimeout(function () { finish(ready()); }, 8000);
    }

    function failXEmbed(box) {
      if (!box) return;
      box.classList.remove("is-ready");
      box.classList.add("is-failed");
      var post = box.querySelector(".art-room-x-post");
      if (post) post.innerHTML = "";
      var note = box.querySelector(".art-room-x-note");
      if (note) note.textContent = "Watch on X";
    }

    function mountXEmbed(seq) {
      var box = stage.querySelector(".art-room-x");
      if (!box) return;
      var id = box.getAttribute("data-x-id");
      var post = box.querySelector(".art-room-x-post");
      loadXWidgets(function (ok) {
        if (seq !== embedSeq || !isOpen || !box.isConnected) return;
        if (!ok) { failXEmbed(box); return; }
        post.innerHTML = "";
        var watcher = null;
        if (window.MutationObserver) {
          watcher = new MutationObserver(function () {
            if (seq !== embedSeq || !box.isConnected) { watcher.disconnect(); return; }
            if (post.querySelector("iframe")) {
              watcher.disconnect();
              clearTimeout(timer);
              box.classList.add("is-ready");
            }
          });
          watcher.observe(post, { childList: true, subtree: true });
        }
        var timer = setTimeout(function () {
          if (seq === embedSeq && !box.classList.contains("is-ready")) failXEmbed(box);
        }, 10000);
        var result;
        try {
          result = window.twttr.widgets.createTweet(id, post, {
            theme: "dark",
            conversation: "none",
            dnt: true,
            align: "center"
          });
        } catch (e) {
          clearTimeout(timer);
          failXEmbed(box);
          return;
        }
        Promise.resolve(result).then(function (el) {
          if (seq !== embedSeq || !box.isConnected) {
            // Moved on while the embed was loading: drop it so nothing keeps playing.
            if (el && el.parentNode) el.parentNode.removeChild(el);
            if (post) post.innerHTML = "";
            return;
          }
          clearTimeout(timer);
          if (!el && !post.querySelector("iframe")) { failXEmbed(box); return; }
          box.classList.add("is-ready");
        }, function () {
          clearTimeout(timer);
          if (seq === embedSeq) failXEmbed(box);
        });
      });
    }

    // X videos play through X's own embedded post, full length and with sound.
    function xPostId(url) {
      var m = String(url || "").match(/^https:\/\/(?:www\.)?(?:x\.com|twitter\.com)\/[A-Za-z0-9_]+\/status\/(\d+)/);
      return m ? m[1] : "";
    }

    function xEmbedHtml(p) {
      var dims = (p.width && p.height) ? ' width="' + p.width + '" height="' + p.height + '"' : "";
      return '<div class="art-room-x" data-x-id="' + esc(xPostId(p.x)) + '">' +
        '<a class="art-room-x-fallback" href="' + esc(p.x) + '" target="_blank" rel="noopener noreferrer">' +
          '<img class="art-room-media" src="' + esc(p.image) + '" alt="' + esc(p.alt) + '"' + dims + ' decoding="async">' +
          '<span class="art-room-x-note">Loading video</span>' +
        "</a>" +
        '<div class="art-room-x-post">' +
          '<blockquote class="twitter-tweet" data-theme="dark" data-conversation="none" data-dnt="true" data-media-max-width="550">' +
            '<a href="' + esc(p.x) + '">' + esc(p.title || p.alt || "Watch on X") + "</a>" +
          "</blockquote>" +
        "</div>" +
      "</div>";
    }

    function mediaHtml(p) {
      var dims = (p.width && p.height) ? ' width="' + p.width + '" height="' + p.height + '"' : "";
      if (p.kind === "video" && xPostId(p.x)) return xEmbedHtml(p);
      if (p.kind === "video" && p.youtube) {
        var id = encodeURIComponent(p.youtube);
        return '<iframe class="art-room-media art-room-embed" src="https://www.youtube-nocookie.com/embed/' + id +
          '?autoplay=1&loop=1&playlist=' + id + '&playsinline=1&rel=0" title="' + esc(p.alt) +
          '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';
      }
      return '<img class="art-room-media" src="' + esc(p.image) + '" alt="' + esc(p.alt) + '"' + dims + ' decoding="async">';
    }

    function show(i) {
      if (!list.length) return;
      index = (i + list.length) % list.length;
      var fig = list[index];
      var p = readItem(fig);
      embedSeq++;
      // Replacing the stage also removes any X or YouTube player, which stops its audio.
      if (xPostId(p.x) && p.kind === "video") {
        stage.innerHTML = xEmbedHtml(p);
        mountXEmbed(embedSeq);
      } else {
        stage.innerHTML = '<a class="art-room-piece" href="' + esc(p.href) + '" tabindex="-1" aria-hidden="true">' + mediaHtml(p) + "</a>";
      }
      stage.classList.toggle("is-portrait", Number(p.height) > Number(p.width));
      label.innerHTML =
        '<span class="art-room-kind">' + (p.kind === "video" ? "Video" : "Meme") + "</span>" +
        '<span class="art-room-by">' +
          (p.handle ? (p.handleHref ? '<a class="art-room-handle" href="' + esc(p.handleHref) + '">' + esc(p.handle) + "</a>" : esc(p.handle)) : "") +
          (p.handle && p.date ? '<span class="art-date-sep" aria-hidden="true">\u00b7</span>' : "") +
          (p.date ? '<time datetime="' + esc(p.datetime || "") + '">' + esc(p.date) + "</time>" : "") +
        "</span>" +
        '<a class="art-room-view" href="' + esc(p.href) + '">View piece</a>';
      count.textContent = (index + 1) + " of " + list.length;
      var many = list.length > 1;
      prevBtn.hidden = !many;
      nextBtn.hidden = !many;
      room.classList.remove("is-changing");
      void room.offsetWidth;
      room.classList.add("is-changing");
    }

    function open(fig) {
      list = visibleItems();
      index = Math.max(0, list.indexOf(fig));
      opener = fig.querySelector(".arc-meme-frame") || document.activeElement;
      isOpen = true;
      show(index);
      room.hidden = false;
      docEl.classList.add("art-room-open");
      window.requestAnimationFrame(function () { room.classList.add("is-open"); });
      closeBtn.focus({ preventScroll: true });
    }

    function close() {
      if (!isOpen) return;
      isOpen = false;
      room.classList.remove("is-open");
      docEl.classList.remove("art-room-open");
      var finish = function () {
        if (isOpen) return;
        room.hidden = true;
        stage.innerHTML = "";
      };
      embedSeq++;
      // Stop any embedded player straight away rather than after the fade.
      stage.innerHTML = "";
      if (reduceMotion) finish(); else setTimeout(finish, 260);
      if (opener && opener.focus) opener.focus({ preventScroll: true });
    }

    gallery.addEventListener("click", function (event) {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      var a = event.target.closest ? event.target.closest("a") : null;
      if (!a || !gallery.contains(a)) return;
      if (!a.classList.contains("arc-meme-frame") && !a.classList.contains("arc-meme-title")) return;
      var fig = a.closest(".art-item");
      if (!fig) return;
      event.preventDefault();
      open(fig);
    });

    // The opening piece opens the viewing room on that piece, like a gallery piece.
    // The small "View piece" link in the hero label still goes to the piece page.
    // Enter on the focused hero link fires a click, so the keyboard works too.
    var heroLink = document.querySelector("#art-hero .art-hero-link");
    function heroFigure() {
      if (!heroLink) return null;
      var href = heroLink.getAttribute("href");
      var figs = Array.prototype.slice.call(gallery.querySelectorAll(".art-item"));
      for (var i = 0; i < figs.length; i++) {
        var frame = figs[i].querySelector(".arc-meme-frame");
        if (frame && frame.getAttribute("href") === href) return figs[i];
      }
      return null;
    }
    if (heroLink) {
      heroLink.addEventListener("click", function (event) {
        if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        var fig = heroFigure();
        if (!fig) return;
        event.preventDefault();
        open(fig);
        opener = heroLink;
      });
    }

    closeBtn.addEventListener("click", close);
    prevBtn.addEventListener("click", function () { show(index - 1); });
    nextBtn.addEventListener("click", function () { show(index + 1); });
    room.addEventListener("click", function (event) {
      if (event.target === room || event.target.classList.contains("art-room-figure") || event.target === stage) close();
    });

    document.addEventListener("keydown", function (event) {
      if (!isOpen) return;
      if (event.key === "Escape") { event.preventDefault(); close(); return; }
      if (event.key === "ArrowLeft") { event.preventDefault(); show(index - 1); return; }
      if (event.key === "ArrowRight") { event.preventDefault(); show(index + 1); return; }
      if (event.key === "Tab") {
        var focusable = Array.prototype.slice.call(room.querySelectorAll("button:not([hidden]), a[href]:not([tabindex='-1'])"))
          .filter(function (el) { return el.offsetParent !== null; });
        if (!focusable.length) return;
        var first = focusable[0];
        var last = focusable[focusable.length - 1];
        if (event.shiftKey && (document.activeElement === first || !room.contains(document.activeElement))) {
          event.preventDefault(); last.focus();
        } else if (!event.shiftKey && (document.activeElement === last || !room.contains(document.activeElement))) {
          event.preventDefault(); first.focus();
        }
      }
    });

    var tx = 0, ty = 0, tracking = false;
    room.addEventListener("touchstart", function (event) {
      if (event.touches.length !== 1) { tracking = false; return; }
      tracking = true;
      tx = event.touches[0].clientX;
      ty = event.touches[0].clientY;
    }, { passive: true });
    room.addEventListener("touchend", function (event) {
      if (!tracking) return;
      tracking = false;
      var t = event.changedTouches[0];
      var dx = t.clientX - tx;
      var dy = t.clientY - ty;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.3) {
        if (dx < 0) show(index + 1); else show(index - 1);
      } else if (Math.abs(dy) > 80 && Math.abs(dy) > Math.abs(dx) * 1.3) {
        close();
      }
    }, { passive: true });
  }

  /* ---------- Scroll hint on the opening piece ---------- */
  function setupScrollHint() {
    var hero = document.getElementById("art-hero");
    var hint = hero && hero.querySelector(".art-scroll-hint");
    if (!hint) return;
    function update() {
      var y = window.pageYOffset || docEl.scrollTop || 0;
      hint.classList.toggle("is-hidden", y > 24);
    }
    hint.addEventListener("click", function (event) {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      var target = document.getElementById("art-gallery");
      if (!target) return;
      event.preventDefault();
      var mast = document.querySelector("header.mast");
      // Land at the top of the gallery section, below the opening piece's scroll travel.
      var top = hero.getBoundingClientRect().bottom + (window.pageYOffset || 0);
      if (hero.classList.contains("art-hero-still")) top = target.getBoundingClientRect().top + (window.pageYOffset || 0) - 12;
      window.scrollTo({ top: Math.max(0, top), behavior: reduceMotion ? "auto" : "smooth" });
    });
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  /* ---------- Fade in Aeons and Events as they enter the viewport ---------- */
  function setupWallReveal() {
    if (reduceMotion || !("IntersectionObserver" in window)) return;
    var items = Array.prototype.slice.call(document.querySelectorAll(
      ".voices-grid .voice-entry, #stack .ev-next, #stack .ev-card, #stack .ev-regulars .event, #stack .ev-month"
    ));
    if (!items.length) return;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-hung");
        io.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.05 });
    items.forEach(function (item) {
      // Anything already on screen, or reached by a #handle link, shows straight away.
      var rect = item.getBoundingClientRect();
      if (rect.top < (window.innerHeight || docEl.clientHeight) && rect.bottom > 0) {
        item.classList.add("is-hung");
        return;
      }
      item.classList.add("wall-pending");
      io.observe(item);
    });
    function revealTarget() {
      var id = String(location.hash || "").slice(1);
      var t = id && document.getElementById(id);
      if (t) { t.classList.add("is-hung"); t.classList.remove("wall-pending"); }
    }
    window.addEventListener("hashchange", revealTarget);
    revealTarget();
    // Sorting, searching or paging can bring a pending piece into view without scrolling.
    document.addEventListener("click", function () { setTimeout(showVisible, 60); });
    document.addEventListener("input", function () { setTimeout(showVisible, 60); });
    function showVisible() {
      items.forEach(function (item) {
        if (!item.classList.contains("wall-pending") || item.hidden) return;
        var rect = item.getBoundingClientRect();
        if (rect.height && rect.top < (window.innerHeight || docEl.clientHeight) && rect.bottom > 0) {
          item.classList.add("is-hung");
          item.classList.remove("wall-pending");
          io.unobserve(item);
        }
      });
    }
  }

  if (gallery) {
    setupHero();
    setupReveal();
    setupLightbox();
    setupScrollHint();
  }
  setupWallReveal();
})();
