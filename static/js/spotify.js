/* One quiet line about the last thing played on Spotify.
   The Worker (see worker/) answers:
     { playing, played_at, track: { title, artists[], url } }
   The last answer is kept in localStorage so the line appears at once,
   then refreshes every minute while the tab is visible. */

(function () {
  "use strict";

  var line = document.querySelector("[data-now]");
  if (!line || !window.fetch) return;
  var endpoint = line.dataset.now;
  var KEY = "now-playing";
  var timer = 0;

  var ago = function (iso) {
    var t = Date.parse(iso);
    if (!Number.isFinite(t)) return "";
    var m = Math.max(0, Math.floor((Date.now() - t) / 60000));
    if (m < 1) return "just now";
    if (m < 60) return m + (m === 1 ? " minute ago" : " minutes ago");
    var h = Math.floor(m / 60);
    if (h < 24) return h + (h === 1 ? " hour ago" : " hours ago");
    var d = Math.floor(h / 24);
    return d + (d === 1 ? " day ago" : " days ago");
  };

  var render = function (data) {
    if (!data || !data.track || !data.track.title) return;
    var track = data.track;
    var artist = (track.artists || []).filter(Boolean).join(", ");
    line.textContent = "";
    line.append(data.playing ? "Listening to " : "Last listened to ");
    var title = document.createElement(track.url ? "a" : "span");
    title.textContent = track.title;
    if (track.url) title.href = track.url;
    line.append(title);
    if (artist) line.append(" by " + artist);
    if (!data.playing && data.played_at) {
      var when = ago(data.played_at);
      if (when) line.append(", " + when);
    }
    line.append(" on Spotify.");
    line.hidden = false;
  };

  try { render(JSON.parse(localStorage.getItem(KEY))); } catch (e) { /* nothing cached */ }

  var load = function () {
    fetch(endpoint, { mode: "cors" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data) return;
        render(data);
        try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* private mode */ }
      })
      .catch(function () { /* keep the last line we had */ });
  };

  var sync = function () {
    clearInterval(timer);
    if (document.hidden) return;
    load();
    timer = setInterval(load, 60000);
  };
  document.addEventListener("visibilitychange", sync);
  sync();
})();
