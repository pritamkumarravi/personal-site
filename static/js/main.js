/* Site behaviours. Vanilla JS, no dependencies. Everything here is
   progressive enhancement: every page reads fine without JavaScript. */

(function () {
  "use strict";

  /* ---- colour theme ---- */
  var root = document.documentElement;
  var toggle = document.querySelector(".theme-toggle");
  var dark = window.matchMedia("(prefers-color-scheme: dark)");
  var current = function () { return root.dataset.theme || (dark.matches ? "dark" : "light"); };
  if (toggle) {
    var label = function () {
      var next = current() === "dark" ? "Light" : "Dark";
      toggle.textContent = next;
      toggle.setAttribute("aria-label", next + " theme");
    };
    toggle.hidden = false;
    label();
    toggle.addEventListener("click", function () {
      var next = current() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem("theme", next); } catch (e) { /* private mode */ }
      label();
    });
    dark.addEventListener("change", label);
  }

  /* ---- copy buttons on code blocks ---- */
  document.querySelectorAll(".prose .codehilite").forEach(function (block) {
    var pre = block.querySelector("pre");
    if (!pre) return;
    var btn = document.createElement("button");
    btn.className = "copy-btn";
    btn.type = "button";
    btn.textContent = "Copy";
    var reset;
    btn.addEventListener("click", function () {
      var done = function (text) {
        btn.textContent = text;
        clearTimeout(reset);
        reset = setTimeout(function () { btn.textContent = "Copy"; }, 1600);
      };
      if (!navigator.clipboard) return done("Copy failed");
      navigator.clipboard.writeText(pre.textContent).then(
        function () { done("Copied"); },
        function () { done("Copy failed"); }
      );
    });
    block.appendChild(btn);
  });

  /* ---- contents: mark the section being read ---- */
  var toc = document.querySelector(".toc");
  if (toc) {
    var byId = {};
    toc.querySelectorAll("a[href^='#']").forEach(function (a) {
      byId[decodeURIComponent(a.getAttribute("href").slice(1))] = a;
    });
    var headings = Object.keys(byId)
      .map(function (id) { return document.getElementById(id); })
      .filter(Boolean);
    var active = null;
    var queued = false;
    var mark = function () {
      queued = false;
      var line = window.innerHeight * 0.3;
      var now = headings[0];
      headings.forEach(function (h) { if (h.getBoundingClientRect().top <= line) now = h; });
      // the last section may be too short to ever reach the line
      if (window.innerHeight + window.scrollY >= root.scrollHeight - 2) now = headings[headings.length - 1];
      if (!now || now === active) return;
      if (active) byId[active.id].removeAttribute("aria-current");
      active = now;
      byId[now.id].setAttribute("aria-current", "location");
    };
    var queue = function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(mark);
    };
    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    mark();
  }
})();
