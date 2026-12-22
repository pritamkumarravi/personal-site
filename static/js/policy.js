/* The line under the homepage headline is chosen by a small softmax policy
   over the lines in data/site.yaml. A reader's answer is the reward, and one
   REINFORCE step updates the policy. The rays draw its probabilities.
   Nothing is stored or sent anywhere: a reload starts over. */

(function () {
  "use strict";

  var root = document.querySelector("[data-policy]");
  if (!root) return;

  var arms = JSON.parse(root.dataset.policy);
  var start = Math.max(0, arms.findIndex(function (a) { return a.first; }));
  var rays = Array.from(root.querySelectorAll(".ray"));
  var line = root.querySelector(".policy-line");
  var note = root.querySelector(".policy-note");
  var forget = root.querySelector("[data-forget]");
  var more = root.querySelector("[data-reward='1']");
  var intro = note.textContent;
  var RATE = 1.1;
  var logits, pick, turns;

  var policy = function () {
    var e = logits.map(Math.exp);
    var z = e.reduce(function (a, b) { return a + b; }, 0);
    return e.map(function (x) { return x / z; });
  };

  var draw = function () {
    var p = policy();
    var top = Math.max.apply(null, p);
    var per = rays.length / p.length;
    rays.forEach(function (ray, i) {
      // blend neighbouring probabilities so the bars read as one curtain
      var at = (i + 0.5) / per - 0.5;
      var a = Math.floor(at);
      var f = at - a;
      var t = f * f * (3 - 2 * f);
      var v = p[Math.max(0, a)] * (1 - t) + p[Math.min(p.length - 1, a + 1)] * t;
      var x = i / rays.length;
      // height is the probability next to the likeliest line's
      var height = (0.2 + 0.68 * Math.pow(v / top, 0.8)) * (0.88 + 0.12 * Math.sin(i * 1.3) * Math.cos(i * 0.47));
      // the lower edge hangs in folds instead of standing on a floor
      var hang = 6 + 3.5 * Math.sin(x * 11) + 2.5 * Math.sin(x * 23 + 1);
      var away = (i + 0.5) / per - 0.5 - pick;
      ray.style.transform = "translateY(" + (-hang).toFixed(1) + "%) scaleY(" + height.toFixed(3) + ")";
      ray.style.setProperty("--grain", (0.72 + 0.28 * Math.sin(i * 0.9) * Math.sin(i * 0.37 + 2)).toFixed(2));
      ray.style.setProperty("--lit", Math.exp(-away * away * 2.2).toFixed(2));
    });
  };

  // sample the next line, leaving out the one just shown
  var sample = function () {
    var q = policy();
    q[pick] = 0;
    var u = Math.random() * q.reduce(function (a, b) { return a + b; }, 0);
    var last = pick;
    for (var i = 0; i < q.length; i++) {
      if (!q[i]) continue;
      last = i;
      u -= q[i];
      if (u <= 0) break;
    }
    return last;
  };

  var reset = function () {
    logits = arms.map(function (a) { return a.weight || 0; });
    pick = start;
    turns = 0;
    line.textContent = arms[pick].say;
    note.textContent = intro;
    forget.hidden = true;
    draw();
  };

  var reward = function (r) {
    // step along r * grad log p(pick), kept in range so no line dies out
    var p = policy();
    logits = logits.map(function (l, i) {
      return Math.max(-3, Math.min(4, l + RATE * r * ((i === pick ? 1 : 0) - p[i])));
    });
    pick = sample();
    turns += 1;
    line.textContent = arms[pick].say;
    note.textContent = "The last line is now " + (r > 0 ? "more" : "less") +
      " likely. It has learned from you " + (turns === 1 ? "once." : turns + " times.");
    forget.hidden = false;
    draw();
  };

  root.querySelectorAll("[data-reward]").forEach(function (button) {
    button.addEventListener("click", function () { reward(Number(button.dataset.reward)); });
  });
  forget.addEventListener("click", function () {
    reset();
    more.focus({ preventScroll: true });
  });

  // let the flat rays paint once, so they rise into place
  requestAnimationFrame(function () { requestAnimationFrame(reset); });
})();
