(function () {
  // Set by _tools/bake_pages.js while it writes the static copy of each list into
  // the HTML. In that mode dates are absolute and times are in Mountain, so the
  // baked markup never goes stale-wrong. Browsers never set this flag.
  var BAKING = !!window.STACKS_BAKE_MODE;

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function data() {
    var stacks = window.STACKS || {};
    return {
      articles: Array.isArray(stacks.articles) ? stacks.articles : [],
      voiceDescriptions: stacks.voiceDescriptions,
      voiceHeadshots: stacks.voiceHeadshots,
      memes: Array.isArray(stacks.memes) ? stacks.memes : [],
      videos: Array.isArray(stacks.videos) ? stacks.videos : [],
      events: Array.isArray(stacks.events) ? stacks.events : []
    };
  }

  function formatDate(iso) {
    var date = new Date(String(iso) + "T00:00:00");
    if (isNaN(date.getTime())) return esc(iso);
    return date.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  }

  var BLOCKED_X_HANDLES = { flipthestock: true };

  function xHandle(value) {
    var handle = String(value || "").trim().replace(/^@+/, "");
    if (!/^[A-Za-z0-9_]{1,15}$/.test(handle)) return "";
    if (BLOCKED_X_HANDLES[handle.toLowerCase()]) return "";
    return handle;
  }

  // Optional library.js field "nominated_by" (older name: "nominator"): the X
  // handle of the reader who nominated a picked meme or video. Renders
  // "Reader’s pick · nominated by @handle". Empty when absent or not a valid handle.
  // A credit like "Post on X · @handle": the post link keeps "Post on X", and the
  // @handle links to that creator's card on /aeons/ (never FlipTheStock).
  function creditWithVoice(label, href) {
    var text = String(label || "");
    var link = function (inner) {
      return '<a class="credit" href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">' + inner + '</a>';
    };
    if (/@flipthestock\b/i.test(text)) return link(esc(text));
    var m = text.match(/^(.*?)\s*\u00b7\s*@([A-Za-z0-9_]{1,15})\s*$/);
    if (!m || !m[1].trim()) return link(esc(text));
    return link(esc(m[1].trim())) + ' <span class="credit-sep">\u00b7</span> ' +
      '<a class="credit credit-voice" href="../aeons/#' + esc(m[2].toLowerCase()) + '">@' + esc(m[2]) + '</a>';
  }

  function nominatorHtml(item) {
    if (!item) return "";
    var value = item.nominated_by;
    if (value === undefined || value === null || String(value).trim() === "") value = item.nominator;
    var handle = xHandle(value);
    if (!handle) return "";
    return '<span class="nominator">Reader’s pick · nominated by ' +
      '<a href="https://x.com/' + handle + '" target="_blank" rel="noopener noreferrer">@' + esc(handle) + '</a></span>';
  }

  function safeHttpUrl(value) {
    var url = String(value || "");
    var match = url.match(/^https:\/\/([A-Za-z0-9.-]+)(\/[^\s]*)$/);
    if (!match) return "";
    var host = match[1].toLowerCase();
    var allowed = {
      "x.com": true,
      "www.x.com": true,
      "twitter.com": true,
      "www.twitter.com": true,
      "luma.com": true,
      "www.luma.com": true,
      "meetup.com": true,
      "www.meetup.com": true,
      "youtube.com": true,
      "www.youtube.com": true,
      "youtu.be": true,
      "my.weezevent.com": true
    };
    if (!allowed[host]) return "";
    if (/\/(?:FlipTheStock|flipthestock)(?:\/|$|\?)/i.test(url)) return "";
    return url;
  }

  function parseStamp(value) {
    if (!value) return NaN;
    var time = Date.parse(value);
    return isNaN(time) ? NaN : time;
  }

  function eventEndTime(event) {
    var end = parseStamp(event && event.end);
    if (!isNaN(end)) return end;
    var start = parseStamp(event && event.start);
    if (isNaN(start)) return NaN;
    return start + 2 * 60 * 60 * 1000;
  }

  function isStanding(event) {
    return !!(event && event.standing);
  }

  function isExpired(event, now) {
    var end = eventEndTime(event);
    return !isNaN(end) && end <= (now || Date.now());
  }

  function isUpcoming(event, now) {
    return !!(event && event.start && !isStanding(event) && !isExpired(event, now));
  }

  function isRecent(event, now) {
    return !!(event && event.start && !isStanding(event) && event.type === "in-person" && isExpired(event, now));
  }

  function sortByStart(a, b) {
    return parseStamp(a.start) - parseStamp(b.start);
  }

  function upcomingEvents(now) {
    return data().events.filter(function (event) {
      return isUpcoming(event, now);
    }).sort(sortByStart);
  }

  function standingEvents() {
    return data().events.filter(isStanding);
  }

  function recentEvents(now) {
    return data().events.filter(function (event) {
      return isRecent(event, now);
    }).sort(function (a, b) {
      return parseStamp(b.start) - parseStamp(a.start);
    });
  }

  function firstUpcomingOfType(type, now) {
    var list = upcomingEvents(now);
    for (var i = 0; i < list.length; i++) {
      if (list[i].type === type) return list[i];
    }
    return null;
  }

  function clockInZone(date, timeZone) {
    var text = date.toLocaleTimeString("en-GB", {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
      timeZone: timeZone
    });
    return text.replace(/\s*(am|pm)/i, function (_, mer) {
      return mer.toLowerCase() === "am" ? " a.m." : " p.m.";
    });
  }

  function formatLocalWhen(date) {
    var dayOpts = {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric"
    };
    var timeOpts = {
      hour: "numeric",
      minute: "2-digit",
      hour12: true
    };
    if (BAKING) {
      dayOpts.timeZone = "America/Edmonton";
      timeOpts.timeZone = "America/Edmonton";
    } else {
      timeOpts.timeZoneName = "short";
    }
    var day = date.toLocaleDateString("en-GB", dayOpts);
    var time = date.toLocaleTimeString("en-GB", timeOpts).replace(/\s*(am|pm)/i, function (_, mer) {
      return mer.toLowerCase() === "am" ? " a.m." : " p.m.";
    });
    return day + ", " + time + (BAKING ? " MT" : "");
  }

  function zoneHints(date) {
    return clockInZone(date, "America/Edmonton") + " Mountain, " +
      clockInZone(date, "America/New_York") + " Eastern";
  }

  function typeLabel(event) {
    return event && event.type === "in-person" ? "In person" : "X Space";
  }

  function hostHtml(event) {
    var raw = String(event && event.host || "");
    if (raw.charAt(0) === "@") {
      var handle = xHandle(raw);
      if (handle) {
        return '<a class="text-link" href="https://x.com/' + handle + '" target="_blank" rel="noopener noreferrer">@' + esc(handle) + '</a>';
      }
    }
    return raw ? esc(raw) : "";
  }

  function eventLinks(event) {
    var url = safeHttpUrl(event && event.url);
    var source = safeHttpUrl(event && event.source);
    var articleSlug = String(event && event.article || "");
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(articleSlug)) articleSlug = "";
    var parts = [];
    if (url) {
      var label = event.type === "in-person" ? "Tickets or details" : "Space link";
      if (/meetup\.com/i.test(url)) label = "Meetup";
      if (/luma\.com/i.test(url)) label = "Tickets";
      if (/youtube\.com|youtu\.be/i.test(url)) label = "Livestream";
      parts.push('<a class="text-link" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + label + '</a>');
    }
    if (source && source !== url) {
      parts.push('<a class="text-link" href="' + esc(source) + '" target="_blank" rel="noopener noreferrer">Source</a>');
    }
    return parts.join('<span class="event-sep"> · </span>');
  }

  function eventWhenHtml(event) {
    var start = parseStamp(event && event.start);
    if (isNaN(start)) return "";
    if (event.when_label) return '<p class="when">' + esc(event.when_label) + '</p>';
    var date = new Date(start);
    var local = formatLocalWhen(date);
    var hints = zoneHints(date);
    var flag = event.inferred ? '<span class="flag">Expected</span>' : "";
    return '<p class="when">' + flag + esc(local) + '</p><p class="when-hint">' + esc(hints) + '</p>';
  }

  // "Add to calendar" on /events/: a per-gathering .ics file (written by
  // _tools/calendar_feed.py) and a Google Calendar template link. A gathering
  // with a when_label ("Times to be announced") becomes an all-day entry, so no
  // made-up time is sent to a calendar. Keep in step with calendar_feed.py.
  function icsStamp(ms) {
    return new Date(ms).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
  }

  function localDayKey(ms, timeZone) {
    try {
      return new Date(ms).toLocaleDateString("en-CA", {
        timeZone: timeZone || "UTC", year: "numeric", month: "2-digit", day: "2-digit"
      }).replace(/-/g, "");
    } catch (e) {
      return icsStamp(ms).slice(0, 8);
    }
  }

  function nextDayKey(key) {
    var d = new Date(Date.UTC(+key.slice(0, 4), +key.slice(4, 6) - 1, +key.slice(6, 8) + 1));
    return icsStamp(d.getTime()).slice(0, 8);
  }

  function googleCalendarUrl(event) {
    var start = parseStamp(event && event.start);
    if (isNaN(start)) return "";
    var dates;
    var details = [];
    if (event.note) details.push(String(event.note));
    if (event.when_label) {
      var day = localDayKey(start, event.timezone);
      dates = day + "/" + nextDayKey(day);
      var label = String(event.when_label).trim();
      details.push(/[.]$/.test(label) ? label : label + ".");
    } else {
      var end = parseStamp(event.end);
      dates = icsStamp(start) + "/" + icsStamp(!isNaN(end) && end > start ? end : start);
      if (event.inferred) details.push("Expected: this date follows the usual pattern and has not been confirmed yet.");
    }
    if (event.host) details.push("Hosted by " + event.host);
    var url = safeHttpUrl(event.url);
    var source = safeHttpUrl(event.source);
    if (event.type !== "online" && url) details.push("Tickets or details: " + url);
    if (source && (source !== url || event.type === "online")) details.push("Announced here: " + source);
    var slug = String(event.article || "");
    if (/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) details.push("Read the story: https://www.flipthestock.com/articles/" + slug + "/");
    details.push("All gatherings: https://www.flipthestock.com/events/");
    var location = event.type === "online" ? "Online on X" : String(event.location || "");
    var params = [
      "action=TEMPLATE",
      "text=" + encodeURIComponent(String(event.title || "Gathering")),
      "dates=" + dates,
      "details=" + encodeURIComponent(details.join("\n"))
    ];
    if (location) params.push("location=" + encodeURIComponent(location));
    return "https://calendar.google.com/calendar/render?" + params.join("&");
  }

  function calendarHtml(event) {
    var id = String(event && event.id || "");
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)) return "";
    if (event.standing || isNaN(parseStamp(event.start))) return "";
    var google = googleCalendarUrl(event);
    var title = esc(event.title || "Gathering");
    function fileLink(app) {
      return '<a class="cal-link" href="/events/ics/' + id + '.ics" download="' + id + '.ics" type="text/calendar" ' +
        'aria-label="Download ' + title + ' for ' + app + '">' + app + '</a>';
    }
    var sep = '<span class="event-sep" aria-hidden="true"> · </span>';
    return '<p class="event-cal"><span class="event-cal-label">Add to calendar:</span> ' +
      '<span class="event-cal-links">' +
      fileLink("Apple Calendar") + sep +
      '<a class="cal-link" href="' + esc(google) + '" target="_blank" rel="noopener noreferrer" ' +
      'aria-label="Add ' + title + ' to Google Calendar (opens in a new tab)">Google Calendar</a>' + sep +
      fileLink("Outlook") +
      '</span></p>';
  }

  function eventItemHtml(event, opts) {
    opts = opts || {};
    var compact = !!opts.compact;
    var kicker = typeLabel(event);
    var title = esc(event.title || "Gathering");
    var host = hostHtml(event);
    var when = eventWhenHtml(event);
    var location = event.location ? '<p class="event-place">' + esc(event.location) + '</p>' : "";
    var note = !compact && event.note ? '<p class="event-note">' + esc(event.note) + '</p>' : "";
    var links = eventLinks(event);
    var hostLine = host ? '<p class="credit">Hosted by ' + host + '</p>' : "";
    if (compact) {
      return '<article class="event event-compact">' +
        '<p class="kicker">' + esc(kicker) + '</p>' +
        '<h3>' + title + '</h3>' +
        when +
        (links ? '<p class="event-links">' + links + '</p>' : "") +
        '</article>';
    }
    return '<article class="event">' +
      '<p class="kicker">' + esc(kicker) + '</p>' +
      '<h2>' + title + '</h2>' +
      when +
      hostLine +
      location +
      note +
      (links ? '<p class="event-links">' + links + '</p>' : "") +
      calendarHtml(event) +
      '</article>';
  }

  function standingItemHtml(event) {
    var host = hostHtml(event);
    var links = eventLinks(event);
    return '<article class="event' + (event.type === "in-person" ? " ev-in-person" : " ev-online") + '">' +
      '<p class="kicker">' + esc(typeLabel(event)) + '</p>' +
      '<h2>' + esc(event.title || "Gathering") + '</h2>' +
      (host ? '<p class="credit">Hosted by ' + host + '</p>' : "") +
      (event.location ? '<p class="event-place">' + esc(event.location) + '</p>' : "") +
      (event.note ? '<p class="event-note">' + esc(event.note) + '</p>' : "") +
      (links ? '<p class="event-links">' + links + '</p>' : "") +
      '</article>';
  }

  // /events/ redesign (Dec 15, 2026): a "Next up" hero for the next gathering,
  // the other upcoming gatherings as date-block cards grouped by month, the
  // regulars, and a quieter "Recent gatherings" section. The homepage Next
  // gathering box keeps eventItemHtml({ compact: true }) and is not affected.
  function zoneOf(event) {
    return (event && event.timezone) || "UTC";
  }

  function eventDayParts(event) {
    var start = parseStamp(event && event.start);
    if (isNaN(start)) return null;
    var d = new Date(start);
    var tz = zoneOf(event);
    function part(opts) {
      try { return d.toLocaleDateString("en-GB", Object.assign({ timeZone: tz }, opts)); }
      catch (e) { return d.toLocaleDateString("en-GB", Object.assign({ timeZone: "UTC" }, opts)); }
    }
    return {
      key: localDayKey(start, tz),
      day: part({ day: "numeric" }),
      mon: part({ month: "short" }).replace(".", ""),
      weekday: part({ weekday: "long" }),
      monthYear: part({ month: "long", year: "numeric" }),
      full: part({ weekday: "long", day: "numeric", month: "long", year: "numeric" })
    };
  }

  function zoneShortName(date, tz) {
    try {
      var parts = new Intl.DateTimeFormat("en-GB", { timeZone: tz, timeZoneName: "short", hour: "numeric" }).formatToParts(date);
      for (var i = 0; i < parts.length; i++) if (parts[i].type === "timeZoneName") return parts[i].value;
    } catch (e) {}
    return "";
  }

  // "7:30 p.m. Central European Time" style, in the gathering's own time zone.
  function eventLocalTime(event) {
    var start = parseStamp(event && event.start);
    if (isNaN(start) || event.when_label) return "";
    var d = new Date(start);
    var tz = zoneOf(event);
    var time = clockInZone(d, tz);
    var name = zoneAbbrev(d, tz);
    return time + (name ? " " + name : "");
  }

  // Short time-zone label: "EST", "CET". Falls back to the GMT offset form
  // ("GMT+1") for zones without a known abbreviation.
  var ZONE_ABBR = {
    "America/New_York": ["EST", "EDT"],
    "America/Chicago": ["CST", "CDT"],
    "America/Denver": ["MST", "MDT"],
    "America/Los_Angeles": ["PST", "PDT"],
    "America/Toronto": ["EST", "EDT"],
    "America/Edmonton": ["MST", "MDT"],
    "America/Vancouver": ["PST", "PDT"],
    "Europe/Amsterdam": ["CET", "CEST"],
    "Europe/Madrid": ["CET", "CEST"],
    "Europe/Paris": ["CET", "CEST"],
    "Europe/Berlin": ["CET", "CEST"],
    "Europe/London": ["GMT", "BST"],
    "UTC": ["UTC", "UTC"]
  };

  function zoneOffsetMinutes(date, tz) {
    try {
      var parts = new Intl.DateTimeFormat("en-US", {
        timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
        hour: "2-digit", minute: "2-digit"
      }).formatToParts(date);
      var v = {};
      parts.forEach(function (p) { v[p.type] = p.value; });
      var asUtc = Date.UTC(+v.year, +v.month - 1, +v.day, +v.hour % 24, +v.minute);
      return Math.round((asUtc - date.getTime()) / 60000);
    } catch (e) {
      return 0;
    }
  }

  function zoneAbbrev(date, tz) {
    var pair = ZONE_ABBR[tz];
    if (pair) {
      var year = date.getUTCFullYear();
      var jan = zoneOffsetMinutes(new Date(Date.UTC(year, 0, 15)), tz);
      var jul = zoneOffsetMinutes(new Date(Date.UTC(year, 6, 15)), tz);
      var standard = Math.min(jan, jul);
      return zoneOffsetMinutes(date, tz) > standard ? pair[1] : pair[0];
    }
    return zoneShortName(date, tz);
  }

  function dayNumber(key) {
    return Date.UTC(+key.slice(0, 4), +key.slice(4, 6) - 1, +key.slice(6, 8)) / 86400000;
  }

  // Countdown line for the hero. While baking, and without JavaScript, the
  // static date is shown; in the browser it becomes Today / Tomorrow / In N days.
  function countdownText(event, now) {
    var parts = eventDayParts(event);
    if (!parts) return "";
    if (BAKING) return "";
    var start = parseStamp(event.start);
    var todayKey = localDayKey(now || Date.now(), zoneOf(event));
    var diff = Math.round(dayNumber(parts.key) - dayNumber(todayKey));
    if ((now || Date.now()) >= start && isUpcoming(event, now)) return "Happening now";
    if (diff <= 0) return "Today";
    if (diff === 1) return "Tomorrow";
    return "In " + diff + " days";
  }

  function dateBlockHtml(event) {
    var parts = eventDayParts(event);
    if (!parts) return "";
    return '<div class="ev-date" aria-hidden="true"><span class="ev-date-day">' + esc(parts.day) + '</span>' +
      '<span class="ev-date-mon">' + esc(parts.mon) + '</span></div>';
  }

  function eventCardHtml(event, quiet) {
    var host = hostHtml(event);
    var links = eventLinks(event);
    var parts = eventDayParts(event);
    var flag = event.inferred ? '<span class="flag">Expected</span>' : "";
    var whenBits = [];
    if (parts) whenBits.push(esc(parts.weekday));
    if (event.when_label) {
      whenBits.push(esc(String(event.when_label).replace(/^[^,]+,\s*/, "").replace(/^\d{1,2} [A-Z][a-z]+ \d{4}\s*·\s*/, "")));
    } else {
      var t = eventLocalTime(event);
      if (t) whenBits.push(esc(t));
    }
    var place = event.location ? esc(event.location) : (event.type === "online" ? "Online on X" : "");
    return '<article class="ev-card' + (quiet ? " ev-card-quiet" : "") + (event.type === "in-person" ? " ev-in-person" : " ev-online") + '" data-event="' + esc(event.id || "") + '">' +
      dateBlockHtml(event) +
      '<div class="ev-card-body">' +
      '<p class="kicker">' + flag + esc(typeLabel(event)) + '</p>' +
      '<h3 class="ev-card-title">' + esc(event.title || "Gathering") + '</h3>' +
      (whenBits.length ? '<p class="ev-when"><time datetime="' + esc(event.start || "") + '">' + whenBits.join(" · ") + '</time></p>' : "") +
      (place ? '<p class="event-place">' + place + '</p>' : "") +
      (host ? '<p class="credit">Hosted by ' + host + '</p>' : "") +
      (!quiet && event.note ? '<p class="event-note">' + esc(event.note) + '</p>' : "") +
      (links ? '<p class="event-links">' + links + '</p>' : "") +
      calendarHtml(event) +
      '</div></article>';
  }

  function nextUpHtml(event) {
    var host = hostHtml(event);
    var links = eventLinks(event);
    var parts = eventDayParts(event);
    var flag = event.inferred ? '<span class="flag">Expected</span>' : "";
    var t = event.when_label ? esc(String(event.when_label).replace(/^[^,]+,\s*/, "")) : esc(eventLocalTime(event));
    var place = event.location ? esc(event.location) : (event.type === "online" ? "Online on X" : "");
    return '<section class="ev-next' + (event.type === "in-person" ? " ev-in-person" : " ev-online") + '" aria-label="Next up">' +
      '<div class="ev-next-when">' +
      dateBlockHtml(event) +
      '<p class="ft-tag">Next up</p>' +
      '<p class="ev-countdown" data-start="' + esc(event.start || "") + '">' + esc(countdownText(event)) + '</p>' +
      (parts ? '<p class="ev-next-date">' + esc(parts.full) + '</p>' : "") +
      (t ? '<p class="ev-next-time">' + t + '</p>' : "") +
      '</div>' +
      '<div class="ev-next-body">' +
      '<p class="kicker">' + flag + esc(typeLabel(event)) + '</p>' +
      '<h2 class="ev-next-title">' + esc(event.title || "Gathering") + '</h2>' +
      (place ? '<p class="event-place">' + place + '</p>' : "") +
      (host ? '<p class="credit">Hosted by ' + host + '</p>' : "") +
      (event.note ? '<p class="event-note">' + esc(event.note) + '</p>' : "") +
      (links ? '<p class="event-links">' + links + '</p>' : "") +
      calendarHtml(event) +
      '</div></section>';
  }

  window.renderEvents = function (root) {
    if (!root) return;
    var upcoming = upcomingEvents();
    var regulars = standingEvents();
    var recent = recentEvents();
    var html = "";
    if (upcoming.length) {
      html += nextUpHtml(upcoming[0]);
      var rest = upcoming.slice(1);
      html += '<section class="event-band ev-upcoming" aria-label="Upcoming">';
      if (rest.length) {
        html += '<h2 class="col-head">Coming up</h2>';
        var month = "";
        rest.forEach(function (event) {
          var parts = eventDayParts(event);
          var label = parts ? parts.monthYear : "";
          if (label !== month) {
            if (month) html += '</div>';
            month = label;
            html += '<h3 class="ev-month">' + esc(label) + '</h3><div class="ev-cards">';
          }
          html += eventCardHtml(event, false);
        });
        if (month) html += '</div>';
      }
      html += '</section>';
    } else {
      html += '<section class="event-band" aria-label="Upcoming">' +
        '<h2 class="col-head">Upcoming</h2>' +
        '<p class="event-empty">Nothing dated is on the calendar just now. The regulars below still stand.</p>' +
        '</section>';
    }
    html += '<section class="event-band" aria-label="Regulars">' +
      '<h2 class="col-head">Regulars</h2>';
    if (regulars.length) {
      html += '<div class="ev-regulars">' + regulars.map(standingItemHtml).join("") + '</div>';
    } else {
      html += '<p class="event-empty">No regular gatherings are listed.</p>';
    }
    html += '</section>';
    html += '<section class="event-band ev-recent" aria-label="Recent gatherings">' +
      '<h2 class="col-head">Recent gatherings</h2>';
    if (recent.length) {
      html += '<div class="ev-cards ev-cards-quiet">' + recent.map(function (event) { return eventCardHtml(event, true); }).join("") + '</div>';
    } else {
      html += '<p class="event-empty">No recent gatherings are listed.</p>';
    }
    html += '</section>';
    root.innerHTML = html;
    if (!BAKING && upcoming.length) {
      var line = root.querySelector(".ev-countdown");
      if (line) line.textContent = countdownText(upcoming[0]);
    }
  };

  function pieceHref(prefix, slug) {
    var safe = String(slug || "");
    if (!/^[a-z0-9-]+$/.test(safe)) return prefix || "./";
    return (prefix || "") + safe + "/";
  }

  function topicSlug(kicker) {
    return String(kicker || "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
  }

  function topicHref(articlesPrefix, kicker) {
    var slug = topicSlug(kicker);
    if (!slug) return articlesPrefix || "./";
    return (articlesPrefix || "") + "topic/" + slug + "/";
  }

  window.topicSlug = topicSlug;

  function safeImage(src) {
    var path = String(src || "");
    if (!/^[A-Za-z0-9_./-]+$/.test(path) || path.indexOf("..") !== -1) return "";
    return path;
  }


  function articleImage(article) {
    var src = safeImage(article && article.image);
    if (!src) return null;
    var width = parseInt(article.image_width || article.imageWidth, 10);
    var height = parseInt(article.image_height || article.imageHeight, 10);
    if (!(width > 0 && height > 0)) {
      width = 16;
      height = 9;
    }
    return {
      src: src,
      alt: article.image_alt || article.imageAlt || "",
      width: width,
      height: height
    };
  }

  function articlePicHtml(article) {
    var img = articleImage(article);
    if (!img) return "";
    return '<figure class="article-pic">' + imgTag({
      src: "/" + img.src,
      alt: img.alt,
      width: img.width,
      height: img.height,
      eager: true
    }) + '</figure>';
  }

  function entrySize(entry, fallbackW, fallbackH) {
    var width = parseInt(entry && entry.width, 10);
    var height = parseInt(entry && entry.height, 10);
    if (width > 0 && height > 0) return { width: width, height: height };
    if (fallbackW > 0 && fallbackH > 0) return { width: fallbackW, height: fallbackH };
    return { width: 0, height: 0 };
  }

  function imgTag(opts) {
    var parts = ['src="' + esc(opts.src) + '"', 'alt="' + esc(opts.alt || "") + '"'];
    if (opts.className) parts.push('class="' + esc(opts.className) + '"');
    if (opts.width > 0 && opts.height > 0) {
      parts.push('width="' + opts.width + '"');
      parts.push('height="' + opts.height + '"');
    }
    parts.push('decoding="async"');
    if (opts.eager) parts.push('fetchpriority="high"');
    else parts.push('loading="lazy"');
    if (opts.extra) parts.push(opts.extra);
    return "<img " + parts.join(" ") + ">";
  }

  function playYoutubeButton(button) {
    var id = button && button.getAttribute("data-youtube-id") || "";
    if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
    var frame = button.closest(".frame");
    if (!frame) return;
    var title = button.getAttribute("data-title") || "";
    var iframe = document.createElement("iframe");
    iframe.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1";
    iframe.title = title;
    iframe.setAttribute("allow", "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share");
    iframe.setAttribute("allowfullscreen", "");
    frame.innerHTML = "";
    frame.appendChild(iframe);
  }

  function bindYoutubePlay(root) {
    if (!root || root.getAttribute("data-yt-play") === "on") return;
    root.setAttribute("data-yt-play", "on");
    root.addEventListener("click", function (event) {
      var button = event.target.closest("button.yt-play[data-youtube-id]");
      if (!button || !root.contains(button)) return;
      playYoutubeButton(button);
    });
  }

  function youtubePosterHtml(video, eager) {
    var id = youtubeId(video);
    if (!id) return "";
    var title = video.title || "video";
    var thumb = "https://i.ytimg.com/vi/" + id + "/hqdefault.jpg";
    return '<div class="frame"><button type="button" class="yt-play" data-youtube-id="' + esc(id) + '" data-title="' + esc(title) + '" aria-label="Play ' + esc(title) + '">' +
      imgTag({ src: thumb, alt: "", width: 480, height: 360, eager: !!eager }) +
      '<span class="ft-play" aria-hidden="true"></span></button>' +
      '<noscript><iframe src="https://www.youtube-nocookie.com/embed/' + id + '" title="' + esc(title) + '" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe></noscript></div>';
  }

  function empty(title, text) {
    return '<div class="empty"><div class="idx">Empty</div><h2>' + esc(title) + '</h2><p>' + esc(text) + '</p></div>';
  }

  var VIDEO_PAGE_SIZE = 10;
  var MEME_PAGE_SIZE = 10;
  var ARTICLE_PAGE_SIZE = 10;

  function youtubeId(video) {
    var id = String(video && video.id || "");
    return /^[A-Za-z0-9_-]{11}$/.test(id) ? id : "";
  }

  function xPost(video) {
    var url = String(video && video.x || "");
    var match = url.match(/^https:\/\/(?:www\.)?(?:x\.com|twitter\.com)\/([A-Za-z0-9_]+)\/status\/(\d+)(?:[/?#].*)?$/);
    if (!match || !safeImage(video.poster)) return null;
    return { user: match[1], id: match[2], href: "https://x.com/" + match[1] + "/status/" + match[2] };
  }

  function videoKey(video) {
    var yt = youtubeId(video);
    if (yt) return yt;
    var x = xPost(video);
    return x ? x.id : "";
  }

  function posterSrc(path) {
    var safe = safeImage(path);
    if (!safe) return "";
    return "/" + safe.replace(/^\//, "");
  }

  function validVideos() {
    return data().videos.filter(function (video) {
      return !!videoKey(video);
    }).slice().sort(function (a, b) {
      return String(b.date || "").localeCompare(String(a.date || ""));
    });
  }

  function clampPage(page, totalPages) {
    var n = parseInt(page, 10);
    if (!(n > 0)) n = 1;
    if (totalPages < 1) return 1;
    return n > totalPages ? totalPages : n;
  }

  function pageFromSearch() {
    try {
      return clampPage(new URLSearchParams(location.search).get("page"), Number.MAX_SAFE_INTEGER);
    } catch (err) {
      return 1;
    }
  }

  function setPageQuery(page) {
    var url = new URL(location.href);
    if (page <= 1) url.searchParams.delete("page");
    else url.searchParams.set("page", String(page));
    url.hash = "";
    var next = url.pathname + url.search;
    if (next !== location.pathname + location.search + location.hash) {
      history.replaceState(null, "", next);
    }
  }

  function pageForVideoHash(videos) {
    var hash = String(location.hash || "").replace(/^#/, "");
    if (!hash) return 0;
    for (var i = 0; i < videos.length; i++) {
      var key = videoKey(videos[i]);
      if (key && "v-" + key === hash) return Math.floor(i / VIDEO_PAGE_SIZE) + 1;
    }
    return 0;
  }

  function loadTwitterWidgets(root) {
    if (!root || !root.querySelector || !root.querySelector(".twitter-tweet")) return;
    function paint() {
      if (!window.twttr || !window.twttr.widgets) return false;
      if (window.twttr.events && !loadTwitterWidgets.bound) {
        loadTwitterWidgets.bound = true;
        window.twttr.events.bind("rendered", function (el) {
          var frame = el && el.closest ? el.closest(".frame-x") : null;
          if (frame) frame.classList.add("is-ready");
        });
      }
      window.twttr.widgets.load(root);
      return true;
    }
    if (paint()) return;
    var script = document.getElementById("twitter-wjs");
    if (!script) {
      script = document.createElement("script");
      script.id = "twitter-wjs";
      script.async = true;
      script.src = "https://platform.twitter.com/widgets.js";
      document.body.appendChild(script);
    }
    script.addEventListener("load", function () { paint(); });
  }

  function validMemes() {
    return data().memes.filter(function (meme) {
      return !!safeImage(meme.src);
    });
  }

  function memeAnchor(src) {
    var name = String(src || "").split("/").pop().replace(/\.[A-Za-z0-9]+$/, "");
    if (!/^[A-Za-z0-9_-]+$/.test(name)) return "";
    return "m-" + name;
  }

  function slugify(text) {
    var s = String(text || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
    s = s.replace(/['\u2019]/g, "");
    s = s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    if (s.length > 80) s = s.slice(0, 80).replace(/-+$/g, "");
    return s;
  }

  function slugSuffix(key) {
    return String(key || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }

  function assignSlugs(items, baseFn, keyFn) {
    var used = {};
    var byKey = {};
    for (var i = items.length - 1; i >= 0; i--) {
      var key = keyFn(items[i]);
      if (!key) continue;
      var base = baseFn(items[i]) || ("item-" + slugSuffix(key));
      if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(base)) base = "item-" + slugSuffix(key);
      var slug = base;
      if (used[slug]) {
        slug = base + "-" + slugSuffix(key);
        var n = 2;
        while (used[slug]) {
          slug = base + "-" + slugSuffix(key) + "-" + n;
          n += 1;
        }
      }
      used[slug] = true;
      byKey[key] = slug;
    }
    return byKey;
  }

  function memeFileKey(meme) {
    return safeImage(meme && meme.src);
  }

  function memeSlugBase(meme) {
    var src = memeFileKey(meme);
    var name = String(src || "").split("/").pop().replace(/\.[A-Za-z0-9]+$/, "");
    return slugify(name.replace(/_/g, "-")) || slugify(meme && meme.caption);
  }

  var _videoSlugs = null;
  var _memeSlugs = null;

  function videoSlugMap() {
    if (!_videoSlugs) _videoSlugs = assignSlugs(validVideos(), function (v) { return slugify(v.title); }, videoKey);
    return _videoSlugs;
  }

  function memeSlugMap() {
    if (!_memeSlugs) _memeSlugs = assignSlugs(validMemes(), memeSlugBase, memeFileKey);
    return _memeSlugs;
  }

  function itemHref(prefix, slug) {
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(String(slug || ""))) return prefix || "./";
    return (prefix || "") + slug + "/";
  }

  function videoHref(video, prefix) {
    var slug = videoSlugMap()[videoKey(video)];
    return slug ? itemHref(prefix, slug) : (prefix || "./");
  }

  function memeHref(meme, prefix) {
    var slug = memeSlugMap()[memeFileKey(meme)];
    return slug ? itemHref(prefix, slug) : (prefix || "./");
  }

  window.mediaSlugMaps = function () {
    return { videos: videoSlugMap(), memes: memeSlugMap() };
  };

  function redirectIndexHash(kind) {
    if (typeof location === "undefined") return false;
    var hash = String(location.hash || "").replace(/^#/, "");
    if (!hash) return false;
    if (kind === "video" && hash.indexOf("v-") === 0) {
      var key = hash.slice(2);
      var slug = videoSlugMap()[key];
      if (slug) {
        location.replace(itemHref("", slug));
        return true;
      }
    }
    if (kind === "meme" && hash.indexOf("m-") === 0) {
      var memes = validMemes();
      for (var i = 0; i < memes.length; i++) {
        if (memeAnchor(memes[i].src) === hash) {
          var slug = memeSlugMap()[memeFileKey(memes[i])];
          if (slug) {
            location.replace(itemHref("", slug));
            return true;
          }
        }
      }
    }
    return false;
  }

  window.bindMediaEmbed = function (root) {
    bindYoutubePlay(root);
    loadTwitterWidgets(root);
  };


  // Cover for the left-hand "This issue" thumbnail. Uses the archive only
  // (everything after memes[0]), so it never matches the featured meme on
  // the main hero. The index is (library length * 7) % archive length: it
  // changes when the daily routine prepends a new memes[0], and 7 keeps the
  // pick from always being the previous day's neighbour.
  function archiveCoverMeme() {
    var memes = validMemes();
    if (memes.length < 2) return null;
    var leadSrc = safeImage(memes[0].src);
    var archive = memes.slice(1).filter(function (meme) {
      var src = safeImage(meme.src);
      return src && src !== leadSrc;
    });
    if (!archive.length) return null;
    return archive[(memes.length * 7) % archive.length];
  }

  function pageForMemeHash(memes) {
    var hash = String(location.hash || "").replace(/^#/, "");
    if (!hash) return 0;
    for (var i = 0; i < memes.length; i++) {
      var id = memeAnchor(memes[i].src);
      if (id && id === hash) return Math.floor(i / MEME_PAGE_SIZE) + 1;
    }
    return 0;
  }

  function pagerHtml(page, totalPages, label) {
    if (totalPages <= 1) return "";
    var html = '<nav class="pager" aria-label="' + esc(label || "Video pages") + '">';
    html += page > 1
      ? '<button type="button" data-page="' + (page - 1) + '">Previous</button>'
      : '<button type="button" disabled>Previous</button>';
    for (var i = 1; i <= totalPages; i++) {
      html += i === page
        ? '<button type="button" data-page="' + i + '" aria-current="page">' + i + '</button>'
        : '<button type="button" data-page="' + i + '">' + i + '</button>';
    }
    html += page < totalPages
      ? '<button type="button" data-page="' + (page + 1) + '">Next</button>'
      : '<button type="button" disabled>Next</button>';
    return html + '</nav>';
  }

  function placePager(root, page, totalPages, onPage, label) {
    var existing = root.nextElementSibling;
    if (existing && existing.classList.contains("pager")) existing.remove();
    if (totalPages <= 1) return;
    root.insertAdjacentHTML("afterend", pagerHtml(page, totalPages, label));
    root.nextElementSibling.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-page]");
      if (!button || button.disabled) return;
      var next = parseInt(button.getAttribute("data-page"), 10);
      if (next > 0) onPage(next);
    });
  }

  var SITE = "Flip the Stock";
  var ORIGIN = "https://www.flipthestock.com";

  function metaContent(id, value) {
    var el = document.getElementById(id);
    if (el) el.setAttribute("content", value);
  }

  function setPieceMeta(title, description, url, type, jsonLd, robots) {
    document.title = title;
    metaContent("meta-description", description);
    metaContent("og-title", title);
    metaContent("og-description", description);
    metaContent("og-url", url);
    metaContent("og-type", type);
    metaContent("twitter-title", title);
    metaContent("twitter-description", description);
    metaContent("meta-robots", robots);
    var canonical = document.getElementById("canonical");
    if (canonical) canonical.setAttribute("href", url);
    var ld = document.getElementById("page-jsonld");
    if (ld && jsonLd) ld.textContent = JSON.stringify(jsonLd).replace(/</g, "\\u003c");
  }

  window.renderArticles = function (root, settings) {
    settings = settings || {};
    var topic = String(settings.topic || "");
    var hrefPrefix = settings.hrefPrefix || "";
    var articles = sortedArticles();
    if (topic) {
      articles = articles.filter(function (article) {
        return topicSlug(article.kicker || "") === topic;
      });
    }
    if (!articles.length) {
      root.innerHTML = empty(
        topic ? "No articles in this topic yet." : "The shelf is empty.",
        "Written pieces will be filed here, newest first."
      );
      placePager(root, 1, 0);
      return;
    }

    function streamItems(list, lastDate) {
      return list.map(function (article) {
        var showDate = article.date !== lastDate;
        lastDate = article.date;
        var img = articleImage(article);
        var thumb = img
          ? '<span class="stream-thumb">' + imgTag({
              src: "/" + img.src,
              alt: img.alt || "",
              className: "pic",
              width: img.width,
              height: img.height
            }) + '</span>'
          : "";
        return '<li class="stream-item' + (img ? " stream-item-has-thumb" : "") + '"><p class="stream-date">' + (showDate ? formatDate(article.date) : "") + '</p>' +
          '<a class="stream-body" href="' + pieceHref(hrefPrefix, article.slug) + '">' +
          '<span class="stream-copy">' +
          '<span class="ft-tag">' + esc(article.kicker || "Latest") + '</span>' +
          '<span class="stream-title">' + esc(article.title) + '</span>' +
          '<span class="ft-dek">' + esc(article.dek) + '</span>' +
          '<span class="ft-stamp">' + esc(stampText(article.date)) + '</span></span>' +
          thumb + '</a></li>';
      }).join("");
    }

    function draw(page, opts) {
      opts = opts || {};
      var totalPages = Math.ceil(articles.length / ARTICLE_PAGE_SIZE);
      page = clampPage(page, totalPages);
      var slice = articles.slice((page - 1) * ARTICLE_PAGE_SIZE, page * ARTICLE_PAGE_SIZE);
      var html = "";
      if (page === 1 && slice.length) {
        var lead = slice[0];
        html += '<a class="sec-lead" href="' + pieceHref(hrefPrefix, lead.slug) + '">' +
          '<span class="ft-tag">' + esc(lead.kicker || "Latest") + '</span>' +
          '<span class="sec-lead-title">' + esc(lead.title) + '</span>' +
          '<span class="ft-dek">' + esc(lead.dek) + '</span>' +
          '<span class="ft-stamp">' + esc(stampText(lead.date)) + '</span></a>';
        var rest = slice.slice(1);
        if (rest.length || !topic) {
          html += '<h2 class="col-head">Latest articles</h2><ol class="stream">' + streamItems(rest, lead.date) + '</ol>';
        }
      } else {
        html += '<h2 class="col-head">Latest articles</h2><ol class="stream">' + streamItems(slice, null) + '</ol>';
      }
      root.innerHTML = html;
      placePager(root, page, totalPages, function (next) {
        setPageQuery(next);
        draw(next, { scroll: "grid" });
      }, "Article pages");
      if (opts.scroll === "grid") {
        var section = document.getElementById("main") || root;
        section.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }

    draw(clampPage(pageFromSearch(), Math.ceil(articles.length / ARTICLE_PAGE_SIZE)));
  };

  window.renderPiece = function (root) {
    var params = new URLSearchParams(window.location.search);
    var slug = params.get("slug");
    var article = data().articles.filter(function (item) { return item.slug === slug; })[0];
    if (!article) {
      root.innerHTML = '<a class="back" href="./">All articles</a>' +
        empty("That piece is not on the shelf.", "The link may be old, or the piece has not been filed yet.");
      var missingUrl = ORIGIN + "/articles/";
      var missingDescription = "That piece is not on the shelf. The link may be old, or it has not been filed yet.";
      setPieceMeta(
        "Article not found — " + SITE,
        missingDescription,
        missingUrl,
        "website",
        {
          "@context": "https://schema.org",
          "@type": "WebPage",
          "name": "Article not found",
          "url": missingUrl,
          "description": missingDescription,
          "isPartOf": { "@type": "WebSite", "name": SITE, "url": ORIGIN + "/" },
          "inLanguage": "en"
        },
        "noindex, follow"
      );
      return;
    }
    var pieceUrl = ORIGIN + "/articles/piece.html?slug=" + encodeURIComponent(article.slug || "");
    var pieceDescription = article.dek || "A written piece on SPX6900, filed on Flip the Stock.";
    var articleLd = {
      "@context": "https://schema.org",
      "@type": "Article",
      "headline": article.title,
      "description": pieceDescription,
      "inLanguage": "en",
      "mainEntityOfPage": pieceUrl,
      "url": pieceUrl,
      "image": (function () {
        var img = articleImage(article);
        return img ? ORIGIN + "/" + img.src : ORIGIN + "/assets/og.jpg?v=3";
      })(),
      "author": { "@type": "Organization", "name": SITE, "url": ORIGIN + "/" },
      "publisher": { "@type": "Organization", "name": SITE, "url": ORIGIN + "/" },
      "isPartOf": { "@type": "WebSite", "name": SITE, "url": ORIGIN + "/" }
    };
    if (article.date) articleLd.datePublished = article.date;
    setPieceMeta(
      article.title + " — " + SITE,
      pieceDescription,
      pieceUrl,
      "article",
      articleLd,
      "index, follow"
    );
    var rawHtml = article.html;
    if (Array.isArray(rawHtml)) rawHtml = rawHtml.join("");
    var body = String(rawHtml || "").replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "");
    var voices = articleVoices(article);
    var shareX = "https://x.com/intent/post?text=" + encodeURIComponent(shareText(article.title, voices)) + "&url=" + encodeURIComponent(pieceUrl);
    var more = sortedArticles().filter(function (item) { return item.slug !== article.slug; }).slice(0, 4);
    root.innerHTML = '<div class="article-layout"><article class="article">' +
      '<p class="article-tag"><a class="ft-tag" href="' + esc(topicHref("./", article.kicker || "")) + '">' + esc(article.kicker || "Articles") + '</a></p>' +
      '<h1>' + esc(article.title) + '</h1>' +
      '<p class="article-dek">' + esc(article.dek) + '</p>' +
      '<div class="byline"><p><b>Flip the Stock</b>' +
      (article.date ? '<span class="byline-date">' + formatDate(article.date) + '</span>' : '') + '</p>' +
      '<p class="share"><a href="' + esc(shareX) + '" target="_blank" rel="noopener noreferrer">Share on X</a>' +
      '<button type="button" class="share-copy" data-url="' + esc(pieceUrl) + '">Copy link</button></p></div>' +
      voicesHtml(voices) +
      articlePicHtml(article) +
      '<div class="article-body">' + body + '</div>' +
      '<p class="article-foot">Nothing here is an offer or financial advice. ' +
      (String(article.kicker || "").toLowerCase() === "event" ? '<a class="back" href="../events/">See all gatherings</a> ' : '') +
      '<a class="back" href="./">All articles</a></p>' +
      '<p class="article-correction">Spotted an error? <a href="../contact/">Send a correction</a></p></article>' +
      '<aside class="rail" id="article-rail" aria-label="More on this site"></aside></div>' +
      (more.length ? '<section class="ft-slice related-slice" aria-label="More from Flip the Stock">' +
        '<h2 class="ft-slice-head"><a href="./">More from Flip the Stock</a></h2><div class="ft-row">' +
        more.map(function (item) {
          return '<article class="ft-teaser"><a href="' + pieceHref("", item.slug) + '">' +
            '<p class="ft-tag">' + esc(item.kicker || "Latest") + '</p><h3>' + esc(item.title) + '</h3>' +
            '<p class="ft-dek">' + esc(item.dek) + '</p></a>' + stampHtml(item.date) + '</article>';
        }).join("") + '</div></section>' : '');
    renderRail(document.getElementById("article-rail"), "../");
    var copy = root.querySelector(".share-copy");
    if (copy) copy.addEventListener("click", function () {
      var url = copy.getAttribute("data-url");
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { copy.textContent = "Link copied"; });
    });
  };

  // Voices in this story: X handles quoted or credited in an article.
  // library.js stores them without the @ (a leading @ is tolerated).
  // Kept in step with article_voices / share_text / voices_html in _tools/build_articles.py.
  var HANDLE_RE = /^[A-Za-z0-9_]{1,15}$/;
  var EXCLUDED_VOICES = ["flipthestock"];
  var SHARE_LIMIT = 280;   // X counts every link as 23 characters
  var SHARE_URL_WEIGHT = 23;
  var MAX_SHARE_VOICES = 5;

  function articleVoices(article) {
    var raw = article && article.voices;
    if (typeof raw === "string") raw = [raw];
    if (!Array.isArray(raw)) return [];
    var out = [], seen = {};
    raw.forEach(function (item) {
      if (typeof item !== "string") return;
      var handle = item.trim().replace(/^@+/, "").trim();
      var key = handle.toLowerCase();
      if (!HANDLE_RE.test(handle) || EXCLUDED_VOICES.indexOf(key) !== -1 || seen[key]) return;
      seen[key] = true;
      out.push(handle);
    });
    return out;
  }

  function xLen(text) {
    var n = 0;
    Array.from(String(text)).forEach(function (ch) { n += ch.codePointAt(0) > 0x10FF ? 2 : 1; });
    return n;
  }

  function shareText(title, voices) {
    title = String(title || "");
    var budget = SHARE_LIMIT - SHARE_URL_WEIGHT - 1;
    var chosen = [];
    var list = voices.slice(0, MAX_SHARE_VOICES);
    for (var i = 0; i < list.length; i++) {
      var candidate = title + " — with " + chosen.concat([list[i]]).map(function (h) { return "@" + h; }).join(" ");
      if (xLen(candidate) > budget) break;
      chosen.push(list[i]);
    }
    if (!chosen.length) return title;
    return title + " — with " + chosen.map(function (h) { return "@" + h; }).join(" ");
  }

  function voicesHtml(voices) {
    if (!voices.length) return "";
    // Each handle links to its entry on /aeons/; a small X link beside it opens the profile.
    return '<p class="article-voices">Voices in this story: ' + voices.map(function (h) {
      return '<a href="../aeons/#' + esc(h.toLowerCase()) + '">@' + esc(h) + '</a> ' +
        '<a class="voice-x" href="https://x.com/' + esc(h) + '" target="_blank" rel="noopener noreferrer" aria-label="@' + esc(h) + ' on X" title="@' + esc(h) + ' on X">X<span aria-hidden="true">&#8599;</span></a>';
    }).join(", ") + '</p>';
  }

  function safePostUrl(value) {
    var url = String(value || "");
    if (!/^https:\/\/(x\.com|twitter\.com)\/[A-Za-z0-9_./?=&%-]+$/.test(url)) return "";
    return url;
  }

  function sortedArticles() {
    return data().articles.slice().sort(function (a, b) {
      return String(b.date || "").localeCompare(String(a.date || ""));
    });
  }

  function stampText(iso) {
    var m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!m) return "";
    var then = Date.UTC(+m[1], +m[2] - 1, +m[3]);
    var today = new Date().toLocaleDateString("en-CA", { timeZone: "America/Edmonton" }).split("-");
    var now = Date.UTC(+today[0], +today[1] - 1, +today[2]);
    var days = Math.round((now - then) / 86400000);
    if (!BAKING) {
      if (days === 0) return "Today";
      if (days === 1) return "Yesterday";
      if (days > 1 && days < 7) return days + " days ago";
    }
    return new Date(then + 43200000).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  }

  function stampHtml(iso) {
    var text = stampText(iso);
    return text ? '<p class="ft-stamp">' + esc(text) + '</p>' : "";
  }

  function frontMemes() {
    return validMemes();
  }

  // The hero feature slot uses the latest article's lead image when it has one.
  // Otherwise it keeps today's featured meme, and the Memes row stays unchanged.
  function latestArticleImage() {
    var articles = sortedArticles();
    return articles.length ? articleImage(articles[0]) : null;
  }

  function frontMemeStrip() {
    var memes = frontMemes();
    return latestArticleImage() ? memes.slice(0, 4) : memes.slice(1, 5);
  }

  function upcomingInPerson(now, limit) {
    var list = upcomingEvents(now).filter(function (event) {
      return event.type === "in-person";
    });
    return typeof limit === "number" ? list.slice(0, limit) : list;
  }

  /* The next online gathering first, then the next two in-person ones
     (at most three). The homepage box passes limit 2 so the row beside
     the lead photo stays short; the rail keeps all three. */
  function nextGatheringCards(limit) {
    var online = firstUpcomingOfType("online");
    var inPerson = upcomingInPerson(null, 2);
    var cards = [];
    if (online) cards.push(online);
    inPerson.forEach(function (event) {
      cards.push(event);
    });
    if (typeof limit === "number") cards = cards.slice(0, limit);
    var items = "";
    cards.forEach(function (event) {
      items += eventItemHtml(event, { compact: true });
    });
    if (!items) {
      items = '<p class="event-empty">Nothing dated is on the calendar just now. The regulars still meet.</p>';
    }
    return items;
  }

  /* Homepage Market snapshot (approved 15 Dec 2026), under Next gathering in
     the hero's right column. Figures come from STACKS.heroSnapshot, which
     _tools/hero_snapshot.py copies from data/market.json, data/holders.json
     and data/holding-periods.json. Formatting matches /market-data/. */
  function snapPrice(n) {
    if (typeof n !== "number" || !isFinite(n) || n < 0) return "—";
    var text = Number(n).toPrecision(4);
    if (/e/i.test(text)) {
      var exp = Math.floor(Math.log(Math.abs(n)) / Math.LN10);
      text = n.toFixed(Math.max(0, 3 - exp));
    }
    return "$" + text;
  }

  function snapChange(n) {
    if (typeof n !== "number" || !isFinite(n)) return "";
    var arrow = n > 0 ? "▲" : n < 0 ? "▼" : "–";
    return arrow + " " + Math.abs(n).toFixed(1) + "%";
  }

  function snapTrim(value, decimals) {
    var text = Number(value).toFixed(decimals);
    if (text.indexOf(".") !== -1) text = text.replace(/0+$/, "").replace(/\.$/, "");
    return text;
  }

  function snapUsdCompact(n) {
    if (typeof n !== "number" || !isFinite(n) || n < 0) return "—";
    if (n >= 1e9) return "$" + snapTrim(n / 1e9, 2) + "bn";
    if (n >= 1e6) return "$" + snapTrim(n / 1e6, n >= 1e8 ? 1 : 2) + "m";
    if (n >= 1e3) return "$" + snapTrim(n / 1e3, 1) + "k";
    return "$" + snapTrim(n, 2);
  }

  function snapDay(iso, withTime) {
    if (!iso) return "";
    var d = /^\d{4}-\d{2}-\d{2}$/.test(String(iso)) ? new Date(String(iso) + "T12:00:00Z") : new Date(iso);
    if (isNaN(d.getTime())) return "";
    var opts = { timeZone: "America/Edmonton", day: "numeric", month: "long", year: "numeric" };
    if (withTime) { opts.hour = "numeric"; opts.minute = "2-digit"; opts.hour12 = true; }
    var parts = new Intl.DateTimeFormat("en-GB", opts).formatToParts(d);
    var get = function (type) {
      var part = parts.find(function (p) { return p.type === type; });
      return part ? part.value : "";
    };
    var out = get("day") + " " + get("month") + " " + get("year");
    if (withTime) {
      var period = (get("dayPeriod") || "").toLowerCase().replace(/\./g, "") === "pm" ? "p.m." : "a.m.";
      out += ", " + get("hour") + ":" + get("minute") + " " + period + " MT";
    }
    return out;
  }

  function snapRow(key, value, href) {
    var inner = '<span class="hm-k">' + esc(key) + '</span><span class="hm-v">' + esc(value) + '</span>';
    return href ? '<a class="hm-row" href="' + esc(href) + '">' + inner + '</a>'
      : '<span class="hm-row">' + inner + '</span>';
  }

  function marketSnapshotHtml() {
    var snap = (window.STACKS && window.STACKS.heroSnapshot) || null;
    if (!snap || typeof snap !== "object") return "";
    var hasPrice = typeof snap.price_usd === "number";
    var change = snap.change_24h_pct;
    var changeCls = typeof change !== "number" || !isFinite(change) || change === 0 ? "md-change"
      : change > 0 ? "md-change is-up" : "md-change is-down";
    var rows = "";
    if (typeof snap.unmoved_1y_pct === "number") {
      rows += snapRow("Unmoved 1 year+", snap.unmoved_1y_pct.toFixed(1) + "%", "diamond-hands/");
    }
    if (typeof snap.holders_total === "number") {
      rows += snapRow("Total holders", snap.holders_total.toLocaleString("en-CA"));
    }
    if (typeof snap.market_cap_usd === "number") {
      rows += snapRow("Market cap", snapUsdCompact(snap.market_cap_usd));
    }
    if (!hasPrice && !rows) return "";
    var notes = "";
    if (typeof snap.unmoved_1y_pct === "number" && snap.unmoved_as_of) {
      var src = [snap.unmoved_source, snap.unmoved_via ? "via " + snap.unmoved_via : ""].filter(Boolean).join(", ");
      notes += '<span class="hero-market-asof">Unmoved 1 year+: share of SPX6900 supply on ' +
        esc(snap.unmoved_chain || "Ethereum") + ', as of ' + esc(snapDay(snap.unmoved_as_of, false)) +
        (src ? " · " + esc(src) : "") + '</span>';
    }
    if (snap.market_as_of) {
      notes += '<span class="hero-market-asof">Price, holders and market cap as of ' +
        esc(snapDay(snap.market_as_of, true)) + ' · ' + esc(snap.market_source || "CoinGecko") + '</span>';
    }
    return '<div class="hero-extra hero-market"><p class="ft-label"><a href="market-data/">This Week’s Numbers</a></p>' +
      (hasPrice ? '<a class="hero-market-price" href="market-data/"><span class="hm-price">' + esc(snapPrice(snap.price_usd)) +
        '</span>' + (snapChange(change) ? ' <span class="' + changeCls + '">' + esc(snapChange(change)) + '</span>' : '') + '</a>' : '') +
      (rows ? '<span class="hero-market-rows">' + rows + '</span>' : '') +
      notes +
      '<p class="ft-all hero-market-links"><a class="more" href="market-data/">Market data</a>' +
      '<a class="more" href="diamond-hands/">Diamond hands</a></p></div>';
  }

  function frontGatheringHtml(eventsHref) {
    return '<aside class="ft-picks next-box" aria-label="Next gathering">' +
      '<p class="ft-label"><a href="' + esc(eventsHref) + '">Next gathering</a></p>' + nextGatheringCards(2) +
      '<p class="ft-all"><a class="more" href="' + esc(eventsHref) + '">All gatherings</a></p>' +
      marketSnapshotHtml() + '</aside>';
  }

  function teaserHtml(article, withDek) {
    return '<article class="ft-teaser"><a href="' + pieceHref("articles/", article.slug) + '">' +
      '<p class="ft-tag">' + esc(article.kicker || "Latest") + '</p>' +
      '<h3>' + esc(article.title) + '</h3>' +
      (withDek && article.dek ? '<p class="ft-dek">' + esc(article.dek) + '</p>' : '') +
      '</a>' + stampHtml(article.date) + '</article>';
  }

  /* Weekly Cultural & Historical Archive (Year -> Week editions).
     Editions live in STACKS.weeks (synced from data/weeks.json by _tools/build_weeks.py). */
  function weeklyConfig() {
    var w = window.STACKS && window.STACKS.weeks;
    return (w && typeof w === "object" && Array.isArray(w.editions)) ? w : null;
  }

  function weeklyEditions() {
    var cfg = weeklyConfig();
    return cfg ? cfg.editions : [];
  }

  /* Only finished Sunday editions are public. In-progress weeks (the current
     Monday-Sunday week before its Sunday-evening publish) stay out of the
     homepage dropdown, the More editions list and /archive/. */
  function publishedEditions() {
    return weeklyEditions().filter(function (ed) { return ed && ed.status !== "in_progress"; });
  }

  function isPublished(ed) {
    return !!(ed && ed.status !== "in_progress");
  }

  function findEditionById(id) {
    if (!id) return null;
    var list = weeklyEditions();
    for (var i = 0; i < list.length; i++) {
      if (list[i].id === id) return list[i];
    }
    return null;
  }

  function requestedWeekId() {
    if (window.STACKS_BAKE_MODE) return "";
    try {
      var search = (window.location && window.location.search) || "";
      if (!search) return "";
      var m = search.match(/[?&]week=([0-9]{4}-W[0-9]{2})/i);
      return m ? m[1].toUpperCase() : "";
    } catch (_e) {
      return "";
    }
  }

  function activeEdition(explicitId) {
    var cfg = weeklyConfig();
    if (!cfg || !cfg.editions.length) return null;
    var wanted = explicitId || requestedWeekId();
    if (wanted) {
      var hit = findEditionById(wanted);
      if (isPublished(hit)) return hit;
    }
    var def = findEditionById(cfg.defaultEdition);
    if (isPublished(def)) return def;
    return publishedEditions()[0] || cfg.editions[0];
  }

  function articleBySlug(slug) {
    var list = sortedArticles();
    for (var i = 0; i < list.length; i++) {
      if (list[i].slug === slug) return list[i];
    }
    return null;
  }

  function memeBySrc(src) {
    var list = validMemes();
    for (var i = 0; i < list.length; i++) {
      if (list[i].src === src) return list[i];
    }
    return null;
  }

  function videoByPick(pick) {
    if (!pick) return null;
    var list = validVideos();
    for (var i = 0; i < list.length; i++) {
      var v = list[i];
      if (pick.x && v.x === pick.x) return v;
      if (pick.id && v.id === pick.id) return v;
      if (pick.title && v.title === pick.title) return v;
    }
    return null;
  }

  function eventById(id) {
    var list = (window.STACKS && Array.isArray(window.STACKS.events)) ? window.STACKS.events : [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].id === id) return list[i];
    }
    return null;
  }

  function weeklyFiguresHtml(edition, isDefault, prefix) {
    prefix = prefix || "";
    if (isDefault) return marketSnapshotHtml();
    var fig = (edition && edition.figures) || {};
    var rows = "";
    rows += snapRow(
      "Unmoved 1 year+",
      typeof fig.unmoved_1y_pct === "number" ? fig.unmoved_1y_pct.toFixed(1) + "%" : "—",
      prefix + "diamond-hands/"
    );
    rows += snapRow(
      "Total holders",
      typeof fig.holders_total === "number" ? fig.holders_total.toLocaleString("en-CA") : "—"
    );
    rows += snapRow(
      "Market cap",
      typeof fig.market_cap_usd === "number" ? snapUsdCompact(fig.market_cap_usd) : "—"
    );
    var notes = "";
    if (typeof fig.holders_total === "number" && fig.holders_as_of) {
      notes += '<span class="hero-market-asof">Holders archived as of ' + esc(snapDay(fig.holders_as_of, false)) + '</span>';
    }
    if (typeof fig.market_cap_usd !== "number") {
      notes += '<span class="hero-market-asof">Weekly market cap snapshots archived from Week 51.</span>';
    }
    return '<div class="hero-extra hero-market"><p class="ft-label"><a href="' + esc(prefix) + 'market-data/">This Week’s Numbers</a></p>' +
      (typeof fig.price_usd === "number"
        ? '<a class="hero-market-price" href="' + esc(prefix) + 'market-data/"><span class="hm-price">' + esc(snapPrice(fig.price_usd)) + '</span></a>'
        : '') +
      '<span class="hero-market-rows">' + rows + '</span>' +
      notes +
      '<p class="ft-all hero-market-links"><a class="more" href="' + esc(prefix) + 'market-data/">Market data</a>' +
      '<a class="more" href="' + esc(prefix) + 'diamond-hands/">Diamond hands</a></p></div>';
  }

  function weeklyGatheringAsideHtml(edition, isDefault, eventsHref) {
    if (isDefault) {
      var upcoming = nextGatheringCards(2);
      var count = (upcoming.match(/class="event event-compact"/g) || []).length;
      if (count < 2 && edition && Array.isArray(edition.gatherings)) {
        for (var j = 0; j < edition.gatherings.length && count < 2; j++) {
          var fallbackEv = eventById(edition.gatherings[j]);
          if (fallbackEv) {
            upcoming += eventItemHtml(fallbackEv, { compact: true });
            count++;
          }
        }
      }
      return '<aside class="ft-picks next-box" aria-label="Next gathering">' +
        '<p class="ft-label"><a href="' + esc(eventsHref) + '">Next gathering</a></p>' + upcoming +
        '<p class="ft-all"><a class="more" href="' + esc(eventsHref) + '">All gatherings</a></p>' +
        marketSnapshotHtml() + '</aside>';
    }
    var ids = (edition && Array.isArray(edition.gatherings)) ? edition.gatherings : [];
    var cards = "";
    var shown = 0;
    for (var i = 0; i < ids.length && shown < 2; i++) {
      var ev = eventById(ids[i]);
      if (ev) {
        cards += eventItemHtml(ev, { compact: true });
        shown++;
      }
    }
    if (!cards) cards = nextGatheringCards(2);
    return '<aside class="ft-picks next-box" aria-label="Gatherings of the week">' +
      '<p class="ft-label"><a href="' + esc(eventsHref) + '">Gatherings of the week</a></p>' + cards +
      '<p class="ft-all"><a class="more" href="' + esc(eventsHref) + '">All gatherings</a></p>' +
      weeklyFiguresHtml(edition, false, "") + '</aside>';
  }

  function creatorCreditHtml(creator, sourceUrl) {
    if (!creator) return "";
    if (sourceUrl && /^https?:\/\//i.test(sourceUrl)) {
      return '<a class="weekly-credit-link" href="' + esc(sourceUrl) + '" target="_blank" rel="noopener noreferrer">' + esc(creator) + '</a>';
    }
    return '<span class="weekly-credit-link">' + esc(creator) + '</span>';
  }

  function weeklyShowcaseHtml(edition, prefix) {
    prefix = prefix || "";
    var memePick = edition && edition.memeOfTheWeek;
    var videoPick = edition && edition.videoOfTheWeek;

    var memeCard = "";
    if (memePick && memePick.src) {
      var memeEntry = memeBySrc(memePick.src);
      var mHref = memeEntry ? memeHref(memeEntry, prefix + "memes/") : prefix + "memes/";
      var mSrc = prefix + "memes/" + safeImage(memePick.src);
      var mAlt = (memeEntry && memeEntry.alt) || memePick.caption || memePick.title || "";
      var mSize = memeEntry ? entrySize(memeEntry) : { width: 1200, height: 900 };
      memeCard = '<article class="weekly-pick weekly-pick-meme">' +
        '<a class="weekly-pick-media" href="' + esc(mHref) + '">' +
          '<span class="ft-thumb ft-thumb-meme weekly-thumb">' + imgTag({
            src: mSrc, alt: mAlt, className: "pic",
            width: mSize.width, height: mSize.height
          }) + '</span>' +
        '</a>' +
        '<div class="weekly-pick-body">' +
          '<h3><a href="' + esc(mHref) + '">' + esc(memePick.title || memePick.caption || "Meme of the Week") + '</a></h3>' +
          (memePick.caption ? '<p class="ft-dek">' + esc(memePick.caption) + '</p>' : '') +
          '<p class="weekly-pick-meta">Creator: ' + creatorCreditHtml(memePick.creator, memePick.sourceUrl) +
            ' · <a class="more" href="' + esc(prefix) + 'memes/">All memes</a></p>' +
        '</div></article>';
    } else {
      memeCard = '<article class="weekly-pick weekly-pick-empty">' +
        '<h3>Selected Sunday evening</h3>' +
        '<p class="ft-dek">Chosen from the week’s most popular SPX6900 community memes on X.</p>' +
        '<p class="weekly-pick-meta"><a class="more" href="' + esc(prefix) + 'memes/">Browse all memes</a></p>' +
        '</article>';
    }

    var videoCard = "";
    if (videoPick && (videoPick.x || videoPick.id || videoPick.title)) {
      var videoEntry = videoByPick(videoPick);
      var vHref = videoEntry ? videoHref(videoEntry, prefix + "videos/") : (videoPick.sourceUrl || (prefix + "videos/"));
      var isExt = !videoEntry && /^https?:\/\//i.test(vHref);
      var vThumb = videoPick.poster
        ? (/^https?:\/\//i.test(videoPick.poster) ? videoPick.poster : prefix + videoPick.poster.replace(/^\//, ""))
        : (videoEntry && videoEntry.poster ? posterSrc(videoEntry.poster) : (videoPick.id ? "https://i.ytimg.com/vi/" + videoPick.id + "/hqdefault.jpg" : ""));
      var vSize = videoEntry ? entrySize(videoEntry, 16, 9) : { width: 1200, height: 675 };
      videoCard = '<article class="weekly-pick weekly-pick-video">' +
        '<a class="weekly-pick-media" href="' + esc(vHref) + '"' + (isExt ? ' target="_blank" rel="noopener noreferrer"' : '') + '>' +
          '<span class="ft-thumb weekly-thumb">' + (vThumb ? imgTag({
            src: vThumb, alt: "", className: "pic",
            width: vSize.width, height: vSize.height
          }) : '') + '<span class="ft-play" aria-hidden="true"></span></span>' +
        '</a>' +
        '<div class="weekly-pick-body">' +
          '<h3><a href="' + esc(vHref) + '"' + (isExt ? ' target="_blank" rel="noopener noreferrer"' : '') + '>' + esc(videoPick.title || "Video of the Week") + '</a></h3>' +
          (videoEntry && videoEntry.note ? '<p class="ft-dek">' + esc(videoEntry.note.split(". ").slice(0, 2).join(". ") + (videoEntry.note.indexOf(". ") !== -1 ? "." : "")) + '</p>' : '') +
          '<p class="weekly-pick-meta">Creator: ' + creatorCreditHtml(videoPick.creator, videoPick.sourceUrl) +
            ' · <a class="more" href="' + esc(prefix) + 'videos/">All videos</a></p>' +
        '</div></article>';
    } else {
      videoCard = '<article class="weekly-pick weekly-pick-empty">' +
        '<h3>Selected Sunday evening</h3>' +
        '<p class="ft-dek">Chosen from the week’s most popular SPX6900 community videos on X.</p>' +
        '<p class="weekly-pick-meta"><a class="more" href="' + esc(prefix) + 'videos/">Browse all videos</a></p>' +
        '</article>';
    }

    return '<section class="ft-slice weekly-showcase" aria-label="Meme of the Week and Video of the Week">' +
      '<div class="weekly-showcase-grid">' +
        '<div class="weekly-pick-col"><h2 class="ft-slice-head"><a href="' + esc(prefix) + 'memes/">Meme of the Week</a></h2>' + memeCard + '</div>' +
        '<div class="weekly-pick-col"><h2 class="ft-slice-head"><a href="' + esc(prefix) + 'videos/">Video of the Week</a></h2>' + videoCard + '</div>' +
      '</div>' +
      '</section>';
  }

  function issueDateline(edition) {
    var range = String(edition.label || edition.shortLabel || "").replace(/^Week\s+\d+\s*·\s*/, "");
    if (!/\d{4}\s*$/.test(range)) range += ", " + edition.year;
    return "Edition · Week " + edition.week + " · " + range;
  }

  function issueTitle(edition) {
    return issueDateline(edition).replace(/^Edition\s*·\s*/, "");
  }

  function editionBarHtml(edition, editions) {
    var opts = editions.map(function (ed) {
      return '<option value="' + esc(ed.id) + '"' + (ed.id === edition.id ? ' selected' : '') + '>' +
        esc(ed.year + " · " + (ed.shortLabel || ed.label)) + '</option>';
    }).join("");
    return '<div class="edition-bar" aria-label="Weekly edition">' +
      '<div class="edition-bar-id">' +
        '<span class="edition-eyebrow"><span class="edition-kicker">Edition</span><span class="edition-rhythm">Published every Sunday evening</span></span>' +
        '<span class="edition-title">' + esc(issueTitle(edition)) + '</span>' +
      '</div>' +
      '<div class="edition-bar-controls">' +
        '<label class="edition-select-wrap"><span class="edition-select-label">Choose edition</span><select class="edition-select" data-week-select aria-label="Choose weekly edition">' + opts + '</select></label>' +
      '</div>' +
    '</div>';
  }

  function weekBriefHtml(edition) {
    var brief = edition && typeof edition.brief === "string" ? edition.brief.trim() : "";
    if (!brief) return "";
    return '<div class="week-brief" aria-label="This Week in Brief">' +
      '<p class="week-brief-label">This Week in Brief</p>' +
      '<p class="week-brief-text">' + esc(brief) + '</p>' +
    '</div>';
  }

  /* Voices of the Week: positive handles quoted in this week's stories, plus
     the week's Meme and Video of the Week creators. Deduped; never
     @FlipTheStock; never hardship voices. */
  var HARDSHIP_VOICES = ["ridewithlimi"];

  function weekVoices(edition) {
    var out = [], seen = {};
    function add(handle, link) {
      handle = String(handle || "").trim().replace(/^@+/, "");
      var key = handle.toLowerCase();
      if (!handle || !HANDLE_RE.test(handle)) return;
      if (EXCLUDED_VOICES.indexOf(key) !== -1 || HARDSHIP_VOICES.indexOf(key) !== -1) return;
      if (seen[key]) return;
      seen[key] = true;
      out.push({ handle: handle, link: link });
    }
    [edition.leadStory].concat(edition.stories || []).forEach(function (slug) {
      var article = slug ? articleBySlug(slug) : null;
      if (!article || slug === "selling-to-survive") return;
      articleVoices(article).forEach(function (h) {
        add(h, { href: pieceHref("articles/", article.slug), title: article.title, external: false });
      });
    });
    var meme = edition.memeOfTheWeek;
    if (meme && meme.creator && meme.src) {
      var memeEntry = memeBySrc(meme.src);
      add(meme.creator, {
        href: memeEntry ? memeHref(memeEntry, "memes/") : "memes/",
        title: "Meme of the Week: " + (meme.title || meme.caption || ""),
        external: false
      });
    }
    var video = edition.videoOfTheWeek;
    if (video && video.creator && (video.x || video.id || video.title)) {
      var videoEntry = videoByPick(video);
      var vHref = videoEntry ? videoHref(videoEntry, "videos/") : (video.sourceUrl || "videos/");
      add(video.creator, {
        href: vHref,
        title: "Video of the Week: " + (video.title || ""),
        external: !videoEntry && /^https?:\/\//i.test(vHref)
      });
    }
    return out;
  }

  function weekVoicesHtml(edition) {
    var voices = weekVoices(edition);
    var items = voices.map(function (v) {
      var anchor = v.handle.toLowerCase();
      var desc = voiceDescription(v.handle) || "Featured in this week’s SPX6900 edition.";
      var ext = v.link && v.link.external ? ' target="_blank" rel="noopener noreferrer"' : '';
      return '<li class="voices-strip-item">' + voiceAvatarHtml(v.handle, 48, "") +
        '<div class="voices-strip-text"><p class="voices-strip-handle"><a href="aeons/#' + esc(anchor) + '">@' + esc(v.handle) + '</a></p>' +
        '<p class="voices-strip-desc">' + esc(desc) + '</p>' +
        (v.link ? '<p class="voices-strip-story"><a href="' + esc(v.link.href) + '"' + ext + '>' + esc(v.link.title) + '</a></p>' : '') +
        '</div></li>';
    }).join("");
    return '<h2 class="ft-slice-head"><a href="aeons/">Voices of the Week</a></h2>' +
      (items ? '<ul class="voices-strip-grid voices-week-grid">' + items + '</ul>'
             : '<p class="weekly-empty-note">No voices were recorded for this week.</p>') +
      '<p class="ft-all voices-strip-all"><a class="more" href="aeons/">All voices</a></p>';
  }

  window.renderVoicesOfTheWeek = function (root, explicitWeekId) {
    if (!root) return;
    var edition = activeEdition(explicitWeekId);
    if (!edition) { root.innerHTML = ""; return; }
    root.innerHTML = weekVoicesHtml(edition);
  };

  window.renderNews = function (root, explicitWeekId) {
    if (!root) return;
    var cfg = weeklyConfig();
    var editions = publishedEditions();
    var edition = activeEdition(explicitWeekId);
    var articles = sortedArticles();
    var isDefault = !!(cfg && edition && edition.id === cfg.defaultEdition);

    if (!edition || !articles.length) {
      var fallbackPicks = frontGatheringHtml("events/");
      root.innerHTML = '<section class="ft-hero">' +
        '<div class="ft-lead">' + empty("Nothing filed yet.", "The latest edition will lead this page.") + '</div>' +
        '<div class="ft-feature"></div>' + fallbackPicks + '</section>';
      return;
    }

    var lead = articleBySlug(edition.leadStory) || articles[0];
    var weekStories = (edition.stories || []).map(articleBySlug).filter(Boolean);
    var related = weekStories.slice(0, 2);
    var leadHref = pieceHref("articles/", lead.slug);

    function relatedListHtml(list) {
      return list.length ? '<ul class="ft-related">' + list.map(function (article) {
        return '<li><a href="' + pieceHref("articles/", article.slug) + '">' + esc(article.title) + '</a></li>';
      }).join("") + '</ul>' : '';
    }

    var leadHtml = '<div class="ft-lead">' +
      '<a href="' + leadHref + '">' +
      '<p class="ft-tag">' + esc(lead.kicker || "Cover") + '</p>' +
      '<h2>' + esc(lead.title) + '</h2></a>' +
      (lead.dek ? '<p class="ft-dek">' + esc(lead.dek) + '</p>' : '') +
      stampHtml(lead.date) +
      relatedListHtml(related) +
      '</div>';

    var featureHtml = '<div class="ft-feature"></div>';
    var leadImg = articleImage(lead);
    if (leadImg) {
      featureHtml = '<div class="ft-feature ft-feature-fill"><a href="' + leadHref + '">' +
        '<span class="ft-feature-pic">' + imgTag({
          src: leadImg.src,
          alt: leadImg.alt,
          className: "pic pic-fill",
          width: leadImg.width,
          height: leadImg.height,
          eager: true
        }) + '</span></a></div>';
    }

    var picks = weeklyGatheringAsideHtml(edition, isDefault, "events/");

    /* Stories of the Week: all non-lead stories from this edition, plus a
       compact "Recent editions" column when the week has fewer than 3 other stories
       so the FT grid always looks balanced. */
    var storiesHtml = "";
    if (weekStories.length) {
      var recentLinks = editions.filter(function (ed) { return ed.id !== edition.id; }).slice(0, 5).map(function (ed) {
        return '<li><a href="?week=' + esc(ed.id) + '" data-week-switch="' + esc(ed.id) + '">' +
          esc(ed.shortLabel || ed.label) + '</a></li>';
      }).join("");
      var archiveAside = '<aside class="ft-most weekly-archive-aside" aria-label="Other weekly editions">' +
        '<p class="ft-most-head"><a href="archive/">More editions</a></p>' +
        '<ol class="ft-most-list weekly-editions-list">' + recentLinks + '</ol>' +
        '<p class="ft-all"><a class="more" href="archive/">Full Year → Week archive</a></p>' +
        '</aside>';
      storiesHtml = '<section class="ft-slice" aria-label="Also This Week">' +
        '<h2 class="ft-slice-head"><a href="articles/">Also This Week</a></h2>' +
        '<div class="ft-row weekly-stories-row">' +
        weekStories.slice(0, 3).map(function (a) { return teaserHtml(a, true); }).join("") +
        archiveAside +
        '</div>' +
        (weekStories.length > 3
          ? '<div class="ft-row weekly-stories-extra">' + weekStories.slice(3).map(function (a) { return teaserHtml(a, true); }).join("") + '</div>'
          : '') +
        '<p class="ft-all weekly-all-stories"><a class="more" href="articles/">All stories</a></p>' +
        '</section>';
    } else {
      storiesHtml = '<section class="ft-slice" aria-label="Also This Week">' +
        '<h2 class="ft-slice-head"><a href="articles/">Also This Week</a></h2>' +
        '<p class="weekly-empty-note">' +
          (edition.status === "in_progress"
            ? 'This week’s edition is underway. More stories, Meme of the Week and Video of the Week will be published on Sunday evening.'
            : 'One feature story was archived for this week.') +
          ' <a class="more" href="archive/">Browse all weekly editions</a></p>' +
        '</section>';
    }

    var showcaseHtml = weeklyShowcaseHtml(edition, "");

    root.innerHTML = editionBarHtml(edition, editions) +
      weekBriefHtml(edition) +
      '<section class="ft-hero" aria-label="Lead stories">' + leadHtml + featureHtml + picks + '</section>' +
      storiesHtml +
      showcaseHtml;

    if (typeof document !== "undefined" && typeof document.getElementById === "function") {
      window.renderVoicesOfTheWeek(document.getElementById("community-voices"), edition.id);
    }

    if (!window.STACKS_BAKE_MODE && root.getAttribute("data-week-bound") !== "on") {
      root.setAttribute("data-week-bound", "on");
      function switchTo(weekId) {
        if (!weekId || !isPublished(findEditionById(weekId))) return;
        if (window.history && typeof window.history.replaceState === "function") {
          var url = (cfg && weekId === cfg.defaultEdition) ? "./" : "?week=" + encodeURIComponent(weekId);
          window.history.replaceState(null, "", url);
        }
        window.renderNews(root, weekId);
      }
      root.addEventListener("click", function (event) {
        var btn = event.target.closest("[data-week-switch]");
        if (!btn || !root.contains(btn)) return;
        var targetId = btn.getAttribute("data-week-switch");
        if (!targetId) return;
        event.preventDefault();
        switchTo(targetId);
      });
      root.addEventListener("change", function (event) {
        var sel = event.target.closest("[data-week-select]");
        if (!sel || !root.contains(sel)) return;
        switchTo(sel.value);
      });
    }
  };

  window.renderMostRead = function (root, prefix, opts) {
    if (!root) return;
    prefix = prefix || "";
    opts = opts || {};
    var skip = {};
    (opts.exclude || []).forEach(function (slug) { skip[slug] = true; });
    var articles = sortedArticles().filter(function (article) { return !skip[article.slug]; });
    var most = articles.slice(0, 5).map(function (article, index) {
      return '<li><span class="ft-num">' + (index + 1) + '</span><a href="' + pieceHref(prefix + "articles/", article.slug) + '">' +
        esc(article.title) + '</a></li>';
    }).join("");
    var empty = sortedArticles().length ? "" : '<p class="event-empty">Nothing filed yet.</p>';
    root.innerHTML = '<p class="ft-most-head"><a href="' + esc(prefix) + 'articles/">Latest</a></p>' +
      (most ? '<ol class="ft-most-list">' + most + '</ol>' : empty);
  };

  /* Right rail for section and article pages, like ft.com's: Latest,
     the next gathering, and a newsletter nudge. */
  window.renderRail = function (root, prefix, opts) {
    if (!root) return;
    opts = opts || {};
    prefix = prefix || "../";
    // The old "Latest" box linked to the retired /articles/ archive, so it is gone (December 22, 2026).
    var html = "";
    if (!opts.noEvents) {
      html += '<section class="rail-block ft-picks" aria-label="Next gathering"><h2 class="rail-head"><a href="' + esc(prefix) + 'events/">Next gathering</a></h2>' +
        nextGatheringCards() + '</section>';
    }
    // Newsletter paused (December 16, 2026): sync_chrome.py stamps
    // data-newsletter="off" on <html> while NEWSLETTER_ENABLED is False.
    var newsletterOff = document.documentElement && typeof document.documentElement.getAttribute === "function" &&
      document.documentElement.getAttribute("data-newsletter") === "off";
    if (!newsletterOff) html += '<section class="rail-block rail-letter" aria-label="Newsletter"><h2 class="rail-head">The monthly letter</h2>' +
      '<p>The writing, the memes, and the videos, once a month.</p>' +
      '<p><a class="btn" href="#newsletter">Sign up</a></p></section>';
    root.innerHTML = html;
  };

  function postedDate(entry) {
    var fmt = { day: "numeric", month: "long", year: "numeric", timeZone: "America/Edmonton" };
    if (entry.date && /^\d{4}-\d{2}-\d{2}$/.test(String(entry.date))) {
      var parts = String(entry.date).split("-");
      return new Date(Date.UTC(+parts[0], +parts[1] - 1, +parts[2], 12)).toLocaleDateString("en-GB", fmt);
    }
    var m = String(entry.x || entry.href || "").match(/\/status\/(\d{15,20})/);
    if (m) return new Date(Math.floor(Number(m[1]) / 4194304) + 1288834974657).toLocaleDateString("en-GB", fmt);
    var d = String(entry.note || "").match(/\b(\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})\b/);
    return d ? d[1] : "";
  }

  window.renderFrontMemes = function (root) {
    var featuredInStrip = !!latestArticleImage();
    var memes = frontMemeStrip();
    if (!memes.length) {
      root.innerHTML = empty("Nothing on the wall.", "Meme images will be hung here.");
      return;
    }
    root.innerHTML = memes.map(function (meme, index) {
      var src = safeImage(meme.src);
      if (!src) return "";
      var open = '<a href="' + esc(memeHref(meme, "memes/")) + '">';
      var when = postedDate(meme);
      var tag = featuredInStrip && index === 0 ? "Featured meme" : "Meme";
      return '<article class="ft-card">' + open +
        '<span class="ft-thumb ft-thumb-meme">' + imgTag({
          src: "memes/" + src, alt: meme.alt || "", className: "pic",
          width: entrySize(meme).width, height: entrySize(meme).height
        }) + '</span>' +
        '<span class="ft-card-body"><span class="ft-tag">' + tag + '</span>' +
        '<span class="ft-card-title">' + esc(meme.caption) + '</span>' +
        (when ? '<span class="ft-stamp">' + esc(when) + '</span>' : '') + '</span></a>' +
        nominatorHtml(meme) + '</article>';
    }).join("");
  };

  window.renderFrontVideos = function (root) {
    var videos = validVideos().slice(0, 4);
    if (!videos.length) {
      root.innerHTML = empty("No reels filed.", "The best videos will play here.");
      return;
    }
    root.innerHTML = videos.map(function (video, index) {
      var key = videoKey(video);
      if (!key) return "";
      var note = postedDate(video);
      var x = xPost(video);
      var thumb = x
        ? posterSrc(video.poster)
        : "https://i.ytimg.com/vi/" + youtubeId(video) + "/hqdefault.jpg";
      return '<article class="ft-card"><a href="' + esc(videoHref(video, "videos/")) + '">' +
        '<span class="ft-thumb">' + imgTag({
          src: thumb, alt: "", className: "pic",
          width: (x ? entrySize(video, 16, 9) : { width: 480, height: 360 }).width,
          height: (x ? entrySize(video, 16, 9) : { width: 480, height: 360 }).height
        }) + '<span class="ft-play" aria-hidden="true"></span></span>' +
        '<span class="ft-card-body"><span class="ft-tag">' + (index === 0 ? "Featured video" : "Video") + '</span>' +
        '<span class="ft-card-title">' + esc(video.title) + '</span>' +
        (note ? '<span class="ft-stamp">' + esc(note) + '</span>' : '') + '</span></a>' +
        nominatorHtml(video) + '</article>';
    }).join("");
  };

  window.renderMemes = function (root) {
    if (redirectIndexHash("meme")) return;
    var memes = validMemes();
    if (!memes.length) {
      root.innerHTML = empty("Nothing on the wall.", "Meme images will be hung here.");
      placePager(root, 1, 0);
      return;
    }

    if (root.getAttribute("data-viewer") !== "on") {
      root.setAttribute("data-viewer", "on");
      root.addEventListener("click", function (event) {
        var button = event.target.closest("button[data-src]");
        if (!button || !root.contains(button)) return;
        var dialog = document.getElementById("viewer");
        if (!dialog) return;
        var image = dialog.querySelector("img");
        image.src = button.getAttribute("data-src");
        image.alt = button.getAttribute("data-alt") || "";
        dialog.showModal();
      });
    }

    function draw(page, opts) {
      opts = opts || {};
      var totalPages = Math.ceil(memes.length / MEME_PAGE_SIZE);
      page = clampPage(page, totalPages);
      var slice = memes.slice((page - 1) * MEME_PAGE_SIZE, page * MEME_PAGE_SIZE);
      root.innerHTML = slice.map(function (meme, index) {
        var src = safeImage(meme.src);
        if (!src) return "";
        var href = safePostUrl(meme.href);
        var credit = href
          ? (meme.credit ? creditWithVoice(meme.credit, href) : '<a class="credit" href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">Source on X</a>')
          : "";
        credit += nominatorHtml(meme);
        var id = memeAnchor(src);
        var number = (page - 1) * MEME_PAGE_SIZE + index + 1;
        var lead = page === 1 && index === 0;
        var when = postedDate(meme);
        return '<figure class="meme' + (lead ? ' meme-lead' : '') + '"' + (id ? ' id="' + id + '"' : '') + '>' +
          '<figcaption><span class="ft-tag">' + (lead ? "Featured meme" : "Meme") + '</span>' +
          '<span class="meme-title"><a href="' + esc(memeHref(meme, "")) + '">' + esc(meme.caption) + '</a></span>' +
          (when ? '<span class="ft-stamp">' + esc(when) + '</span>' : '') + credit + '</figcaption>' +
          '<button type="button" data-src="' + esc(src) + '" data-alt="' + esc(meme.alt) + '" aria-label="Enlarge meme">' +
          imgTag({
          src: src, alt: meme.alt || ("Meme " + number),
          width: entrySize(meme).width, height: entrySize(meme).height,
          eager: lead
        }) + '</button></figure>';
      }).join("");
      placePager(root, page, totalPages, function (next) {
        setPageQuery(next);
        draw(next, { scroll: "grid" });
      }, "Meme pages");
      if (opts.scroll === "grid") {
        var section = document.getElementById("main") || root;
        section.scrollIntoView({ behavior: "smooth", block: "start" });
      } else if (opts.scroll === "hash") {
        var target = document.getElementById(String(location.hash || "").replace(/^#/, ""));
        if (target) target.scrollIntoView();
      }
    }

    var hashPage = pageForMemeHash(memes);
    var page = hashPage || clampPage(pageFromSearch(), Math.ceil(memes.length / MEME_PAGE_SIZE));
    draw(page, { scroll: hashPage ? "hash" : "" });
  };

  function videoCopy(video, lead, credit) {
    var when = postedDate(video);
    return '<div class="video-copy"><span class="ft-tag">' + (lead ? "Featured video" : "Video") + '</span>' +
      '<h2><a href="' + esc(videoHref(video, "")) + '">' + esc(video.title) + '</a></h2>' +
      (when ? '<span class="ft-stamp">' + esc(when) + '</span>' : '') +
      (video.note ? '<p>' + esc(video.note) + '</p>' : '') +
      (credit || "") +
      '</div>';
  }

  window.renderVideos = function (root) {
    if (redirectIndexHash("video")) return;
    var videos = validVideos();
    if (!videos.length) {
      root.innerHTML = empty("No reels filed.", "The best videos will play here.");
      placePager(root, 1, 0);
      return;
    }

    function draw(page, opts) {
      opts = opts || {};
      var totalPages = Math.ceil(videos.length / VIDEO_PAGE_SIZE);
      page = clampPage(page, totalPages);
      var slice = videos.slice((page - 1) * VIDEO_PAGE_SIZE, page * VIDEO_PAGE_SIZE);
      root.innerHTML = slice.map(function (video, index) {
        var lead = page === 1 && index === 0;
        var x = xPost(video);
        if (x) {
          var poster = posterSrc(video.poster);
          var fallback = poster
            ? '<a class="x-fallback" href="' + esc(x.href) + '" target="_blank" rel="noopener noreferrer">' +
              imgTag({
                src: poster, alt: "",
                width: entrySize(video).width, height: entrySize(video).height,
                eager: lead
              }) +
              '<span class="x-fallback-label">Watch on X</span></a>'
            : "";
          var credit = video.credit
            ? creditWithVoice(video.credit, x.href)
            : "";
          credit += nominatorHtml(video);
          return '<article class="video' + (lead ? ' video-lead' : '') + '" id="v-' + x.id + '">' +
            videoCopy(video, lead, credit) +
            '<div class="frame frame-x">' + fallback +
            '<blockquote class="twitter-tweet" data-dnt="true" data-media-max-width="560">' +
            '<a href="' + esc(x.href) + '">' + esc(video.title || "View on X") + '</a></blockquote></div>' +
            '</article>';
        }
        var id = youtubeId(video);
        if (!id) return "";
        return '<article class="video' + (lead ? ' video-lead' : '') + '" id="v-' + id + '">' +
          videoCopy(video, lead, nominatorHtml(video)) +
          youtubePosterHtml(video, lead) +
          '</article>';
      }).join("");
      loadTwitterWidgets(root);
      bindYoutubePlay(root);
      var hashId = String(location.hash || "").replace(/^#v-/, "");
      if (/^[A-Za-z0-9_-]{11}$/.test(hashId)) {
        var playBtn = root.querySelector('button.yt-play[data-youtube-id="' + hashId + '"]');
        if (playBtn) playYoutubeButton(playBtn);
      }
      placePager(root, page, totalPages, function (next) {
        setPageQuery(next);
        draw(next, { scroll: "grid" });
      });
      if (opts.scroll === "grid") {
        var section = document.getElementById("main") || root;
        section.scrollIntoView({ behavior: "smooth", block: "start" });
      } else if (opts.scroll === "hash") {
        var target = document.getElementById(String(location.hash || "").replace(/^#/, ""));
        if (target) target.scrollIntoView();
      }
    }

    var hashPage = pageForVideoHash(videos);
    var page = hashPage || clampPage(pageFromSearch(), Math.ceil(videos.length / VIDEO_PAGE_SIZE));
    draw(page, { scroll: hashPage ? "hash" : "" });
  };


  // Homepage "Community voices" strip, below Latest. Shows the most recently
  // quoted voices in the same order as /aeons/ (build_voices.collect), preferring
  // handles that have a real description in data/voices.json (copied into
  // library.js as STACKS.voiceDescriptions by _tools/build_voices.py).
  var COMMUNITY_VOICES_COUNT = 6;
  var COMMUNITY_VOICES_FALLBACK = "Quoted in SPX6900 community stories.";

  function communityVoiceRecords() {
    var records = [], byKey = {};
    sortedArticles().forEach(function (article, index) {
      articleVoices(article).forEach(function (handle) {
        var key = handle.toLowerCase();
        if (!byKey[key]) {
          byKey[key] = { handle: handle, stories: [], first: index };
          records.push(byKey[key]);
        }
        if (byKey[key].stories.indexOf(article) === -1) byKey[key].stories.push(article);
      });
    });
    return records.sort(function (a, b) {
      return (a.first - b.first) || (b.stories.length - a.stories.length) ||
        (a.handle.toLowerCase() < b.handle.toLowerCase() ? -1 : a.handle.toLowerCase() > b.handle.toLowerCase() ? 1 : 0);
    });
  }

  function voiceDescription(handle) {
    var map = data().voiceDescriptions;
    var text = map && typeof map === "object" ? map[String(handle).toLowerCase()] : "";
    return typeof text === "string" && text.trim() ? text.trim() : "";
  }


  // Round headshot from assets/voices/<handle>.jpg (listed in STACKS.voiceHeadshots
  // by _tools/build_voices.py), or an initials monogram when there is no file.
  // Kept in step with avatar_html / monogram in _tools/build_voices.py.
  function voiceAvatarHtml(handle, size, prefix) {
    var key = String(handle || "").toLowerCase();
    var shots = data().voiceHeadshots;
    var has = Array.isArray(shots) && shots.indexOf(key) !== -1 && /^[a-z0-9_]+$/.test(key);
    if (!has) {
      var letters = String(handle || "").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase() || "?";
      return '<span class="voice-avatar voice-monogram" aria-hidden="true">' + esc(letters) + '</span>';
    }
    return '<img class="voice-avatar" src="' + (prefix || "") + 'assets/voices/' + esc(key) + '.jpg" alt="" width="' + size + '" height="' + size + '" loading="lazy" decoding="async">';
  }

  window.renderCommunityVoices = function (root) {
    if (!root) return;
    var records = communityVoiceRecords();
    var described = records.filter(function (r) { return !!voiceDescription(r.handle); });
    var picked = described.length >= COMMUNITY_VOICES_COUNT ? described.slice(0, COMMUNITY_VOICES_COUNT) : records.slice(0, COMMUNITY_VOICES_COUNT);
    if (!picked.length) {
      root.innerHTML = "";
      return;
    }
    root.innerHTML = '<h2 class="ft-slice-head"><a href="aeons/">Community voices</a></h2>' +
      '<ul class="voices-strip-grid">' + picked.map(function (r) {
        var anchor = r.handle.toLowerCase();
        var story = r.stories[0];
        var desc = voiceDescription(r.handle) || COMMUNITY_VOICES_FALLBACK;
        return '<li class="voices-strip-item">' + voiceAvatarHtml(r.handle, 48, "") +
          '<div class="voices-strip-text"><p class="voices-strip-handle"><a href="aeons/#' + esc(anchor) + '">@' + esc(r.handle) + '</a></p>' +
          '<p class="voices-strip-desc">' + esc(desc) + '</p>' +
          (story ? '<p class="voices-strip-story"><a href="' + esc(pieceHref("articles/", story.slug)) + '">' + esc(story.title) + '</a></p>' : '') +
          '</div></li>';
      }).join("") + '</ul>' +
      '<p class="ft-all voices-strip-all"><a class="more" href="aeons/">All voices</a></p>';
  };

  window.renderArchive = function (root, prefix) {
    if (!root) return;
    prefix = prefix || "../";
    var editions = publishedEditions();
    if (!editions.length) {
      root.innerHTML = empty("No weekly editions yet.", "Weekly editions will be listed here by year and week.");
      return;
    }

    var byYear = {};
    var years = [];
    editions.forEach(function (ed) {
      var y = String(ed.year);
      if (!byYear[y]) { byYear[y] = []; years.push(y); }
      byYear[y].push(ed);
    });
    years.sort(function (a, b) { return Number(b) - Number(a); });

    root.innerHTML = years.map(function (year) {
      var list = byYear[year];
      var rows = list.map(function (ed) {
        var lead = articleBySlug(ed.leadStory);
        var storyCount = (lead ? 1 : 0) + (ed.stories ? ed.stories.length : 0);
        var openHref = prefix + "?week=" + encodeURIComponent(ed.id);
        var leadHref = lead ? pieceHref(prefix + "articles/", lead.slug) : openHref;

        var memeHtml = '<div class="aw-media aw-media-empty"><p class="aw-sublabel">Meme of the Week</p><p class="aw-muted">Selected Sunday evening</p></div>';
        if (ed.memeOfTheWeek && ed.memeOfTheWeek.src) {
          var mEntry = memeBySrc(ed.memeOfTheWeek.src);
          var mHref = mEntry ? memeHref(mEntry, prefix + "memes/") : prefix + "memes/";
          memeHtml = '<div class="aw-media">' +
            '<p class="aw-sublabel">Meme of the Week</p>' +
            '<a class="aw-media-link" href="' + esc(mHref) + '">' +
              '<span class="aw-thumb"><img src="' + esc(prefix + "memes/" + safeImage(ed.memeOfTheWeek.src)) + '" alt="" loading="lazy" decoding="async"></span>' +
              '<span class="aw-media-text"><strong>' + esc(ed.memeOfTheWeek.title || ed.memeOfTheWeek.caption) + '</strong>' +
              (ed.memeOfTheWeek.creator ? '<span class="aw-creator">' + esc(ed.memeOfTheWeek.creator) + '</span>' : '') + '</span>' +
            '</a></div>';
        }

        var videoHtml = '<div class="aw-media aw-media-empty"><p class="aw-sublabel">Video of the Week</p><p class="aw-muted">Selected Sunday evening</p></div>';
        if (ed.videoOfTheWeek && ed.videoOfTheWeek.title) {
          var vEntry = videoByPick(ed.videoOfTheWeek);
          var vHref = vEntry ? videoHref(vEntry, prefix + "videos/") : (ed.videoOfTheWeek.sourceUrl || (prefix + "videos/"));
          var vThumb = ed.videoOfTheWeek.poster
            ? (/^https?:\/\//i.test(ed.videoOfTheWeek.poster) ? ed.videoOfTheWeek.poster : prefix + ed.videoOfTheWeek.poster.replace(/^\//, ""))
            : "";
          videoHtml = '<div class="aw-media">' +
            '<p class="aw-sublabel">Video of the Week</p>' +
            '<a class="aw-media-link" href="' + esc(vHref) + '">' +
              '<span class="aw-thumb">' + (vThumb ? '<img src="' + esc(vThumb) + '" alt="" loading="lazy" decoding="async">' : '') + '<span class="ft-play aw-play" aria-hidden="true"></span></span>' +
              '<span class="aw-media-text"><strong>' + esc(ed.videoOfTheWeek.title) + '</strong>' +
              (ed.videoOfTheWeek.creator ? '<span class="aw-creator">' + esc(ed.videoOfTheWeek.creator) + '</span>' : '') + '</span>' +
            '</a></div>';
        }

        var fig = ed.figures || {};
        var figsHtml = '<div class="aw-figures" aria-label="Weekly figures">' +
          '<p class="aw-sublabel">Weekly figures</p>' +
          '<dl class="aw-fig-list">' +
            '<div><dt>Unmoved 1 year+</dt><dd>' + esc(typeof fig.unmoved_1y_pct === "number" ? fig.unmoved_1y_pct.toFixed(1) + "%" : "—") + '</dd></div>' +
            '<div><dt>Total holders</dt><dd>' + esc(typeof fig.holders_total === "number" ? fig.holders_total.toLocaleString("en-CA") : "—") + '</dd></div>' +
            '<div><dt>Market cap</dt><dd>' + esc(typeof fig.market_cap_usd === "number" ? snapUsdCompact(fig.market_cap_usd) : "—") + '</dd></div>' +
          '</dl></div>';

        return '<article class="archive-week" id="' + esc(ed.id) + '">' +
          '<div class="aw-head">' +
            '<div class="aw-head-meta">' +
              '<span class="aw-id">' + esc(ed.id) + '</span>' +
              '<h3 class="aw-label"><a href="' + esc(openHref) + '">' + esc(ed.label) + '</a></h3>' +
              (ed.status === "in_progress" ? '<span class="edition-badge edition-badge-light">In progress</span>' : '') +
            '</div>' +
            '<a class="aw-open" href="' + esc(openHref) + '">Open edition →</a>' +
          '</div>' +
          '<div class="aw-body">' +
            '<div class="aw-lead">' +
              '<p class="aw-sublabel">Lead story · ' + esc(storyCount + (storyCount === 1 ? " story" : " stories")) + '</p>' +
              (lead
                ? '<h4 class="aw-story-title"><a href="' + esc(leadHref) + '">' + esc(lead.title) + '</a></h4>' +
                  (lead.dek ? '<p class="aw-story-dek">' + esc(lead.dek) + '</p>' : '')
                : '<p class="aw-muted">No stories archived yet.</p>') +
            '</div>' +
            memeHtml +
            videoHtml +
            figsHtml +
          '</div>' +
        '</article>';
      }).join("");

      return '<section class="archive-year" aria-labelledby="year-' + esc(year) + '">' +
        '<header class="archive-year-head">' +
          '<h2 id="year-' + esc(year) + '">' + esc(year) + '</h2>' +
          '<span class="archive-year-count">' + esc(list.length + (list.length === 1 ? " weekly edition" : " weekly editions")) + '</span>' +
        '</header>' +
        '<div class="archive-weeks">' + rows + '</div>' +
      '</section>';
    }).join("");
  };

  // =========================================================================
  // SPX6900 Art & Culture Archive — Homepage Renderers
  // =========================================================================

  function isGoldCoinMeme(meme) {
    var hay = String((meme && meme.alt) || "") + " " + String((meme && meme.caption) || "");
    return /gold.*coin|coin.*gold|gold spx|golden coin/i.test(hay);
  }

  function mediaCreatorHandle(entry) {
    var credit = String((entry && entry.credit) || "");
    var m = credit.match(/@([A-Za-z0-9_]{1,15})\b/);
    if (m && m[1].toLowerCase() !== "flipthestock") return m[1];
    var note = String((entry && entry.note) || "");
    var nm = note.match(/\bon X as @([A-Za-z0-9_]{1,15})\b/);
    if (nm && nm[1].toLowerCase() !== "flipthestock") return nm[1];
    return "";
  }

  function videoThumbSrc(video, prefix) {
    prefix = prefix || "";
    var x = xPost(video);
    if (x) {
      var p = posterSrc(video.poster);
      return p ? prefix + p : "";
    }
    var id = youtubeId(video);
    return id ? "https://i.ytimg.com/vi/" + id + "/hqdefault.jpg" : "";
  }

  function isLandscapeVideo(video) {
    if (!video) return false;
    var w = Number(video.width) || 0;
    var h = Number(video.height) || 0;
    if (!w || !h) return !!youtubeId(video);
    return w >= h;
  }

  function pickHeroVideo(videos) {
    for (var i = 0; i < videos.length; i++) {
      var v = videos[i];
      var w = Number(v.width) || 0;
      var h = Number(v.height) || 0;
      if (w && h && (w / h) >= 1.5 && videoThumbSrc(v, "")) return v;
    }
    for (var j = 0; j < videos.length; j++) {
      if (isLandscapeVideo(videos[j]) && videoThumbSrc(videos[j], "")) return videos[j];
    }
    return videos[0] || null;
  }

  function playBadgeSvg() {
    return '<span class="arc-play" aria-hidden="true">' +
      '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" focusable="false">' +
      '<path d="M8 5.14v13.72a1 1 0 0 0 1.5.86l11.25-6.86a1 1 0 0 0 0-1.72L9.5 4.28A1 1 0 0 0 8 5.14z"/>' +
      '</svg></span>';
  }

  function creatorCreditHtml(entry, prefix) {
    var handle = mediaCreatorHandle(entry);
    if (!handle) return "";
    return '<a class="arc-credit" href="' + esc((prefix || "") + "aeons/#" + handle.toLowerCase()) + '">@' + esc(handle) + '</a>';
  }

  function shortNote(text, maxLen) {
    var s = String(text || "").replace(/\s+/g, " ").trim();
    if (!s) return "";
    // Strip leading "CreatorName, 15 December 2026. About thirty seconds. " boilerplate if present
    s = s.replace(/^[A-Za-z0-9_\s]+,\s+\d{1,2}\s+[A-Z][a-z]+\s+\d{4}\.\s*(?:About\s+[^.]+\.\s*)?/, "");
    if (s.length <= maxLen) return s;
    var cut = s.slice(0, maxLen).replace(/\s+\S*$/, "");
    return cut.replace(/[,;:\s]+$/, "") + "\u2026";
  }

  function nextGatheringsListHtml() {
    var now = Date.now();
    var upcoming = upcomingEvents(now);
    var standing = standingEvents();
    var items = [];
    upcoming.slice(0, 2).forEach(function (ev) { items.push({ kind: "upcoming", ev: ev }); });
    if (items.length < 3) {
      standing.slice(0, 3 - items.length).forEach(function (ev) { items.push({ kind: "standing", ev: ev }); });
    }
    if (!items.length) {
      return '<p class="arc-ev-empty">Upcoming Spaces and meetups will be posted here.</p>';
    }
    return '<ul class="arc-ev-list">' + items.map(function (row) {
      var ev = row.ev;
      var url = safeHttpUrl(ev.url);
      var when = "";
      if (row.kind === "standing") {
        when = ev.schedule || "";
      } else if (ev.when_label) {
        when = ev.when_label;
      } else {
        var start = parseStamp(ev.start);
        if (!isNaN(start)) {
          var d = new Date(start);
          when = d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "America/Edmonton" });
          if (!ev.inferred) {
            var t = clockInZone(d, "America/Edmonton");
            if (t) when += " \u00b7 " + t + " MT";
          }
        }
      }
      var tag = ev.type === "in-person" ? "In person" : (row.kind === "standing" ? "Weekly Space" : "X Space");
      var titleHtml = url
        ? '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(ev.title) + '</a>'
        : '<a href="events/">' + esc(ev.title) + '</a>';
      return '<li class="arc-ev-item">' +
        '<span class="arc-ev-meta"><span class="ft-tag">' + esc(tag) + '</span>' +
        (when ? '<span class="arc-ev-when">' + esc(when) + '</span>' : '') + '</span>' +
        '<h3 class="arc-ev-title">' + titleHtml + '</h3>' +
        (ev.location ? '<p class="arc-ev-loc">' + esc(ev.location) + '</p>' : '') +
        '</li>';
    }).join("") + '</ul>';
  }

  function creatorRecordsFromMedia() {
    var records = [], byKey = {};
    function add(entry, kind, date) {
      var handle = mediaCreatorHandle(entry);
      if (!handle) return;
      var key = handle.toLowerCase();
      if (!byKey[key]) {
        byKey[key] = { handle: handle, memes: 0, videos: 0, newest: date || "" };
        records.push(byKey[key]);
      }
      if (kind === "meme") byKey[key].memes++;
      else byKey[key].videos++;
      if (date && date > byKey[key].newest) byKey[key].newest = date;
    }
    validMemes().forEach(function (m) { add(m, "meme", String(m.date || "")); });
    validVideos().forEach(function (v) { add(v, "video", String(v.date || "")); });
    var shots = Array.isArray(data().voiceHeadshots) ? data().voiceHeadshots : [];
    records.sort(function (a, b) {
      var aHas = shots.indexOf(a.handle.toLowerCase()) !== -1 ? 1 : 0;
      var bHas = shots.indexOf(b.handle.toLowerCase()) !== -1 ? 1 : 0;
      if (bHas !== aHas) return bHas - aHas;
      if (b.newest !== a.newest) return b.newest > a.newest ? 1 : -1;
      return (b.memes + b.videos) - (a.memes + a.videos);
    });
    return records;
  }

  window.renderHomeHero = function (root) {
    if (!root) return;
    var videos = validVideos();
    var memes = validMemes();
    var hero = pickHeroVideo(videos);
    var creators = creatorRecordsFromMedia();

    var leftHtml = "";
    if (hero) {
      var thumb = videoThumbSrc(hero, "");
      var href = videoHref(hero, "videos/");
      var when = postedDate(hero);
      var credit = creatorCreditHtml(hero, "");
      var note = shortNote(hero.note, 175);
      leftHtml =
        '<article class="arc-spotlight">' +
          '<a class="arc-spotlight-media" href="' + esc(href) + '" aria-label="Watch ' + esc(hero.title) + '">' +
            imgTag({
              src: thumb,
              alt: hero.title || "Featured SPX6900 video",
              className: "arc-spotlight-img",
              width: entrySize(hero, 1200, 675).width,
              height: entrySize(hero, 1200, 675).height,
              eager: true
            }) +
            playBadgeSvg() +
          '</a>' +
          '<div class="arc-spotlight-copy">' +
            '<p class="ft-tag">Featured Film</p>' +
            '<h2 class="arc-spotlight-title"><a href="' + esc(href) + '">' + esc(hero.title) + '</a></h2>' +
            (note ? '<p class="arc-spotlight-note">' + esc(note) + '</p>' : '') +
            '<p class="arc-meta">' +
              (credit ? credit : '') +
              (credit && when ? '<span class="arc-dot" aria-hidden="true"> · </span>' : '') +
              (when ? '<span class="ft-stamp">' + esc(when) + '</span>' : '') +
            '</p>' +
          '</div>' +
        '</article>';
    }

    var rightHtml =
      '<aside class="arc-hero-rail" aria-label="Next gathering">' +
        '<div class="arc-rail-head">' +
          '<h2 class="arc-rail-title"><a href="events/">Next Gathering</a></h2>' +
          '<a class="arc-more-link" href="events/">All events &rarr;</a>' +
        '</div>' +
        nextGatheringsListHtml() +
        '<div class="arc-colophon">' +
          '<p class="ft-tag">The Collection</p>' +
          '<p class="arc-colophon-stats">' +
            '<strong>' + memes.length + '</strong> memes' +
            '<span class="arc-dot" aria-hidden="true"> · </span>' +
            '<strong>' + videos.length + '</strong> videos' +
            '<span class="arc-dot" aria-hidden="true"> · </span>' +
            '<strong>' + creators.length + '</strong> Aeons' +
          '</p>' +
          '<p class="arc-colophon-link">New to SPX6900? <a class="text-link" href="explained/">Read Explained &rarr;</a></p>' +
        '</div>' +
      '</aside>';

    root.innerHTML = '<div class="arc-hero-grid">' + leftHtml + rightHtml + '</div>';
  };

  window.renderHomeMemes = function (root) {
    if (!root) return;
    var memes = validMemes().filter(function (m) { return !isGoldCoinMeme(m); }).slice(0, 9);
    if (!memes.length) {
      root.innerHTML = empty("Nothing on the wall.", "Community memes will be curated here.");
      return;
    }
    root.innerHTML = memes.map(function (meme, index) {
      var src = safeImage(meme.src);
      if (!src) return "";
      var href = memeHref(meme, "memes/");
      var credit = creatorCreditHtml(meme, "");
      var size = entrySize(meme);
      return '<figure class="arc-meme">' +
        '<a class="arc-meme-frame" href="' + esc(href) + '">' +
          imgTag({
            src: "memes/" + src,
            alt: meme.alt || meme.caption || ("SPX6900 meme " + (index + 1)),
            className: "arc-meme-img",
            width: size.width,
            height: size.height,
            eager: index < 3
          }) +
        '</a>' +
        '<figcaption class="arc-meme-cap">' +
          '<a class="arc-meme-title" href="' + esc(href) + '">' + esc(meme.caption) + '</a>' +
          (credit ? '<span class="arc-meme-by">' + credit + '</span>' : '') +
          nominatorHtml(meme) +
        '</figcaption>' +
      '</figure>';
    }).join("");
  };

  window.renderHomeVideos = function (root) {
    if (!root) return;
    var all = validVideos();
    var hero = pickHeroVideo(all);
    var heroKey = hero ? videoKey(hero) : "";
    var picks = all.filter(function (v) {
      return videoKey(v) !== heroKey && isLandscapeVideo(v) && !!videoThumbSrc(v, "");
    }).slice(0, 6);
    if (!picks.length) {
      root.innerHTML = empty("No films filed.", "Standout community videos will appear here.");
      return;
    }
    root.innerHTML = picks.map(function (video) {
      var thumb = videoThumbSrc(video, "");
      var href = videoHref(video, "videos/");
      var credit = creatorCreditHtml(video, "");
      var when = postedDate(video);
      var size = entrySize(video, 1200, 675);
      return '<article class="arc-video">' +
        '<a class="arc-video-frame" href="' + esc(href) + '" aria-label="Watch ' + esc(video.title) + '">' +
          imgTag({
            src: thumb,
            alt: video.title || "",
            className: "arc-video-img",
            width: size.width,
            height: size.height
          }) +
          playBadgeSvg() +
        '</a>' +
        '<div class="arc-video-body">' +
          '<h3 class="arc-video-title"><a href="' + esc(href) + '">' + esc(video.title) + '</a></h3>' +
          '<p class="arc-meta">' +
            (credit ? credit : '') +
            (credit && when ? '<span class="arc-dot" aria-hidden="true"> · </span>' : '') +
            (when ? '<span class="ft-stamp">' + esc(when) + '</span>' : '') +
          '</p>' +
          nominatorHtml(video) +
        nominatorHtml(video) +
        '</div>' +
      '</article>';
    }).join("");
  };

  window.renderHomeVoices = function (root) {
    if (!root) return;
    var records = creatorRecordsFromMedia();
    var described = records.filter(function (r) { return !!voiceDescription(r.handle); });
    var picks = (described.length >= 8 ? described : records).slice(0, 8);
    if (!picks.length) {
      root.innerHTML = "";
      return;
    }
    root.innerHTML = picks.map(function (r) {
      var anchor = r.handle.toLowerCase();
      var desc = voiceDescription(r.handle) || (
        r.memes && r.videos ? "Featured SPX6900 meme and video creator."
          : r.videos ? "Featured SPX6900 video creator."
          : "Featured SPX6900 meme creator."
      );
      var parts = [];
      if (r.memes) parts.push(r.memes === 1 ? "1 meme" : r.memes + " memes");
      if (r.videos) parts.push(r.videos === 1 ? "1 video" : r.videos + " videos");
      return '<article class="arc-voice">' +
        '<a class="arc-voice-link" href="aeons/#' + esc(anchor) + '">' +
          voiceAvatarHtml(r.handle, 56, "") +
          '<div class="arc-voice-copy">' +
            '<h3 class="arc-voice-handle">@' + esc(r.handle) + '</h3>' +
            '<p class="arc-voice-desc">' + esc(desc) + '</p>' +
            (parts.length ? '<p class="arc-voice-count">' + esc(parts.join(" · ")) + '</p>' : '') +
          '</div>' +
        '</a>' +
      '</article>';
    }).join("");
  };

  // Homepage Art gallery (/): every meme and video in one gallery, newest first. Gold-coin memes are
  // left out (site rule). Filtering (All / Memes / Videos) is handled by art.js.
  // Quiet wall-label date under each Art gallery work (December 22, 2026). Uses the
  // entry's date, or for older memes the date in the image filename. The earliest
  // classics have neither, so they show no date.
  var ART_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function artDateLabel(entry, kind) {
    var iso = String((entry && entry.date) || "");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(iso) && kind === "meme") {
      var m = String((entry && entry.src) || "").match(/(?:^|\/)(\d{4}-\d{2}-\d{2})-/);
      iso = m ? m[1] : "";
    }
    var parts = iso.match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!parts) return "";
    var month = ART_MONTHS[Number(parts[2]) - 1];
    if (!month) return "";
    return '<time class="art-date" datetime="' + iso + '">' + month + " " + Number(parts[3]) + ", " + parts[1] + "</time>";
  }

  function artByHtml(kindLabel, credit, dateHtml) {
    var by = credit || "";
    if (dateHtml) by += (credit ? '<span class="art-date-sep" aria-hidden="true">\u00b7</span>' : "") + dateHtml;
    return '<span class="art-by"><span class="ft-tag art-kind">' + kindLabel + '</span>' +
      (by ? '<span class="arc-meme-by">' + by + '</span>' : '') + '</span>';
  }

  window.renderArt = function (root) {
    if (!root) return;
    var items = [];
    validMemes().forEach(function (meme, i) {
      if (isGoldCoinMeme(meme)) return;
      var src = safeImage(meme.src);
      if (!src) return;
      items.push({ kind: "meme", date: String(meme.date || ""), order: i, meme: meme, src: src });
    });
    validVideos().forEach(function (video, i) {
      var thumb = videoThumbSrc(video, "");
      if (!thumb) return;
      items.push({ kind: "video", date: String(video.date || ""), order: i, video: video, src: thumb });
    });
    items.sort(function (a, b) {
      return b.date.localeCompare(a.date) || (a.kind === b.kind ? a.order - b.order : (a.kind === "meme" ? -1 : 1));
    });
    if (!items.length) {
      root.innerHTML = empty("Nothing filed yet.", "Community art will be hung here.");
      return;
    }
    root.innerHTML = items.map(function (it, index) {
      var eager = index < 6;
      if (it.kind === "meme") {
        var meme = it.meme;
        var href = memeHref(meme, "memes/");
        var credit = creatorCreditHtml(meme, "");
        var size = entrySize(meme);
        return '<figure class="arc-meme art-item" data-kind="meme"' + artPieceAttrs(meme, "meme", "") + '>' +
          '<a class="arc-meme-frame" href="' + esc(href) + '">' +
            imgTag({ src: "memes/" + it.src, alt: meme.alt || meme.caption || "SPX6900 meme",
              className: "arc-meme-img", width: size.width, height: size.height, eager: eager }) +
          '</a>' +
          '<figcaption class="arc-meme-cap">' +
            '<a class="arc-meme-title" href="' + esc(href) + '">' + esc(meme.caption) + '</a>' +
            artByHtml("Meme", credit, artDateLabel(meme, "meme")) +
            nominatorHtml(meme) +
          '</figcaption>' +
        '</figure>';
      }
      var video = it.video;
      var vhref = videoHref(video, "videos/");
      var vcredit = creatorCreditHtml(video, "");
      var vsize = entrySize(video, 1280, 720);
      return '<figure class="arc-meme art-item art-item-video" data-kind="video"' + artPieceAttrs(video, "video", it.src) + '>' +
        '<a class="arc-meme-frame art-video-frame" href="' + esc(vhref) + '" aria-label="Watch ' + esc(video.title) + '">' +
          imgTag({ src: it.src, alt: video.title || "SPX6900 video", className: "arc-meme-img",
            width: vsize.width, height: vsize.height, eager: eager }) +
          playBadgeSvg() +
        '</a>' +
        '<figcaption class="arc-meme-cap">' +
          '<a class="arc-meme-title" href="' + esc(vhref) + '">' + esc(video.title) + '</a>' +
          artByHtml("Video", vcredit, artDateLabel(video, "video")) +
          nominatorHtml(video) +
        '</figcaption>' +
      '</figure>';
    }).join("");
  };


  // Hidden quality score (1 to 10), December 29, 2026.
  // The score is never shown; the homepage opening piece and the viewing room read it.
  function artQuality(entry) {
    var q = Number(entry && entry.quality);
    if (!isFinite(q) || q <= 0) return 5;
    return Math.max(1, Math.min(10, q));
  }

  function artIsoDate(entry, kind) {
    var iso = String((entry && entry.date) || "");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(iso) && kind === "meme") {
      var m = String((entry && entry.src) || "").match(/(?:^|\/)(\d{4}-\d{2}-\d{2})-/);
      iso = m ? m[1] : "";
    }
    return /^\d{4}-\d{2}-\d{2}$/.test(iso) ? iso : "";
  }

  function artPieceAttrs(entry, kind, thumb) {
    var out = ' data-quality="' + artQuality(entry) + '"';
    var x = kind === "video" ? xPost(entry) : null;
    if (x) out += ' data-x="' + esc(x.href) + '"';
    var yt = kind === "video" && !xPost(entry) ? youtubeId(entry) : "";
    if (yt) out += ' data-youtube="' + esc(yt) + '"';
    return out;
  }

  // Every art piece with the details the opening piece, viewing room and year wall need.
  // prefix is the relative path back to the site root ("" on /, "../" on /wall/).
  window.artPieces = function (prefix) {
    prefix = prefix || "";
    var items = [];
    validMemes().forEach(function (meme, i) {
      var src = safeImage(meme.src);
      if (!src) return;
      var size = entrySize(meme);
      items.push({
        kind: "meme", date: String(meme.date || ""), order: i,
        day: artIsoDate(meme, "meme"),
        gold: isGoldCoinMeme(meme),
        href: memeHref(meme, prefix + "memes/"),
        image: prefix + "memes/" + src,
        alt: meme.alt || meme.caption || "SPX6900 meme",
        title: meme.caption || "",
        handle: mediaCreatorHandle(meme) || "",
        width: size.width, height: size.height,
        quality: artQuality(meme), youtube: ""
      });
    });
    validVideos().forEach(function (video, i) {
      var thumb = videoThumbSrc(video, "");
      if (!thumb) return;
      var size = entrySize(video, 1280, 720);
      var image = /^https?:/.test(thumb) ? thumb : prefix + thumb.replace(/^\//, "");
      items.push({
        kind: "video", date: String(video.date || ""), order: i,
        day: artIsoDate(video, "video"),
        gold: false,
        href: videoHref(video, prefix + "videos/"),
        image: image,
        alt: video.title || "SPX6900 video",
        title: video.title || "",
        handle: mediaCreatorHandle(video) || "",
        width: size.width, height: size.height,
        quality: artQuality(video),
        youtube: !xPost(video) ? youtubeId(video) : ""
      });
    });
    items.sort(function (a, b) {
      return b.date.localeCompare(a.date) || (a.kind === b.kind ? a.order - b.order : (a.kind === "meme" ? -1 : 1));
    });
    return items;
  };

  // The Year in Art (/wall/): every dated piece placed on its day, grouped by month,
  // across a 365-day span that starts on the earliest dated piece.
  // Days without a piece show as faint placeholders. Undated classics stay off.
  var WALL_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  function wallPad(n) { return (n < 10 ? "0" : "") + n; }
  function wallIso(d) { return d.getUTCFullYear() + "-" + wallPad(d.getUTCMonth() + 1) + "-" + wallPad(d.getUTCDate()); }

  // One piece per calendar day on The Year in Art: the highest quality score wins.
  // Ties go to the newest, then to the piece that comes first in the gallery.
  function wallBestOfDay(byDay) {
    var best = {};
    Object.keys(byDay).forEach(function (day) {
      best[day] = byDay[day].slice().sort(function (a, b) {
        return b.quality - a.quality || String(b.date).localeCompare(String(a.date));
      })[0];
    });
    return best;
  }

  window.renderArtWall = function (root, prefix) {
    if (!root) return;
    prefix = prefix || "";
    var pieces = window.artPieces(prefix).filter(function (p) { return !!p.day; });
    if (!pieces.length) { root.innerHTML = ""; return; }
    var byDay = {};
    var first = pieces[0].day;
    var last = pieces[0].day;
    pieces.forEach(function (p) {
      (byDay[p.day] = byDay[p.day] || []).push(p);
      if (p.day < first) first = p.day;
      if (p.day > last) last = p.day;
    });
    var start = new Date(Date.UTC(Number(first.slice(0, 4)), Number(first.slice(5, 7)) - 1, Number(first.slice(8, 10))));
    var end = new Date(start.getTime());
    end.setUTCDate(end.getUTCDate() + 364);
    // If pieces ever run past the first span, keep extending by whole spans.
    while (wallIso(end) < last) end.setUTCDate(end.getUTCDate() + 365);

    var months = [];
    var current = null;
    var dayCount = 0;
    var filled = 0;
    var wallBest = wallBestOfDay(byDay);
    for (var d = new Date(start.getTime()); d <= end; d.setUTCDate(d.getUTCDate() + 1)) {
      var iso = wallIso(d);
      var key = iso.slice(0, 7);
      if (!current || current.key !== key) {
        current = { key: key, year: d.getUTCFullYear(), month: d.getUTCMonth(), tiles: [], count: 0 };
        months.push(current);
      }
      dayCount++;
      var list = byDay[iso] || [];
      if (!list.length) {
        current.tiles.push('<li class="wall-tile wall-empty" aria-hidden="true"><span class="wall-day">' + d.getUTCDate() + "</span></li>");
        continue;
      }
      filled++;
      [wallBest[iso]].forEach(function (p) {
        current.count++;
        var label = (p.handle ? "@" + p.handle : p.title) + ", " + ART_MONTHS[Number(iso.slice(5, 7)) - 1] + " " + Number(iso.slice(8, 10)) + ", " + iso.slice(0, 4);
        current.tiles.push('<li class="wall-tile wall-filled">' +
          '<a class="wall-link" href="' + esc(p.href) + '" aria-label="' + esc(label) + '">' +
            '<img src="' + esc(p.image) + '" alt="' + esc(p.alt) + '" loading="lazy" decoding="async">' +
            (p.kind === "video" ? '<span class="wall-video" aria-hidden="true"></span>' : "") +
          "</a>" +
          '<span class="wall-tip" aria-hidden="true">' + esc(label) + "</span>" +
        "</li>");
      });
    }
    root.innerHTML = months.map(function (m) {
      return '<section class="wall-month" aria-labelledby="wall-' + m.key + '">' +
        '<h2 class="wall-month-name" id="wall-' + m.key + '">' + WALL_MONTHS[m.month] + ' <span class="wall-month-year">' + m.year + "</span></h2>" +
        '<ol class="wall-grid">' + m.tiles.join("") + "</ol>" +
      "</section>";
    }).join("");
    root.setAttribute("data-days", String(dayCount));
    root.setAttribute("data-filled", String(filled));
  };

  // Homepage pointers to The Year in Art (December 29, 2026): a quiet day
  // counter by the filters and a thin strip of the year so far after the gallery.
  function artYearSpan(prefix) {
    var pieces = window.artPieces(prefix || "").filter(function (p) { return !!p.day; });
    if (!pieces.length) return null;
    var byDay = {};
    var first = pieces[0].day;
    var last = pieces[0].day;
    pieces.forEach(function (p) {
      (byDay[p.day] = byDay[p.day] || []).push(p);
      if (p.day < first) first = p.day;
      if (p.day > last) last = p.day;
    });
    var start = new Date(Date.UTC(+first.slice(0, 4), +first.slice(5, 7) - 1, +first.slice(8, 10)));
    var lastDate = new Date(Date.UTC(+last.slice(0, 4), +last.slice(5, 7) - 1, +last.slice(8, 10)));
    var day = Math.round((lastDate - start) / 86400000) + 1;
    var total = 365;
    while (day > total) total += 365;
    return { byDay: byDay, best: wallBestOfDay(byDay), start: start, day: day, total: total };
  }

  window.renderArtDayCount = function (root, prefix) {
    if (!root) return;
    var span = artYearSpan(prefix);
    if (!span) { root.innerHTML = ""; return; }
    root.innerHTML = '<a class="art-day-link" href="' + esc(prefix || "") + 'wall/">Day ' + span.day + " of " + span.total +
      '<span class="art-day-sep" aria-hidden="true"> \u00b7 </span><span class="art-day-see">See the year</span></a>';
  };

  window.renderArtYearStrip = function (root, prefix) {
    if (!root) return;
    prefix = prefix || "";
    var span = artYearSpan(prefix);
    if (!span) { root.innerHTML = ""; return; }
    var tiles = [];
    var d = new Date(span.start.getTime());
    for (var i = 0; i < span.total; i++) {
      var best = span.best[wallIso(d)];
      if (best) {
        tiles.push('<span class="year-strip-tile is-filled"><img src="' + esc(best.image) + '" alt="" loading="lazy" decoding="async"></span>');
      } else if (i < span.day) {
        tiles.push('<span class="year-strip-tile is-missed"></span>');
      } else {
        tiles.push('<span class="year-strip-tile"></span>');
      }
      d.setUTCDate(d.getUTCDate() + 1);
    }
    root.innerHTML = '<a class="year-strip-link" href="' + esc(prefix) + 'wall/" aria-label="The Year in Art, day ' + span.day + " of " + span.total + '">' +
      '<span class="year-strip-tiles" aria-hidden="true">' + tiles.join("") + "</span>" +
      '<span class="year-strip-caption">The Year in Art</span></a>';
  };

})();
