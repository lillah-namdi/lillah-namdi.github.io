/* lillah:ila-alhuda v1 — إلى الهدى: الأقسام الثلاثة، شيفرون فاتح بلا دائرة، فهرس عناوين كل كتاب */
(function () {
  if (typeof document === "undefined" || typeof window === "undefined") return;
  var path = "";
  try { path = String(window.location.pathname || ""); } catch (e) {}
  if (path.indexOf("/ila-alhuda/") !== 0) return;

  function injectCss() {
    try {
      if (document.getElementById("lillah-ila-fix")) return;
      var st = document.createElement("style");
      st.id = "lillah-ila-fix";
      st.textContent = [
        ".ihd-row-go{position:absolute;left:.72rem;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;justify-content:center;width:1.35rem;height:1.55rem;border-radius:0;background:transparent;color:rgba(18,38,31,.34);}",
        ".ihd-row-go .ic{width:1.02rem;height:1.15rem;color:currentColor;stroke-width:2.2;}",
        ".ihd-row:hover .ihd-row-go{background:transparent;color:var(--app-green);}",
        "html[data-lillah-theme=\"dark\"] .ihd-row-go{color:rgba(246,243,230,.82);}",
        "html[data-lillah-theme=\"dark\"] .ihd-row:hover .ihd-row-go{background:transparent;color:var(--app-gold);}",
        ".kt-wrap[data-kt-mode=\"list\"] .kt-card{display:none;}",
        ".kt-wrap[data-kt-mode=\"read\"] .kt-card{display:none;}",
        ".kt-wrap[data-kt-mode=\"read\"] .kt-card.is-open{display:block;}",
        ".kt-wrap[data-kt-mode=\"read\"] .kt-toc{display:none;}",
        ".kt-wrap:not([data-kt-mode=\"read\"]) .kt-back{display:none;}",
        ".kt-toc{margin:0;}",
        ".kt-toc-row{width:100%;margin:0;cursor:pointer;-webkit-appearance:none;appearance:none;}",
        ".kt-back{justify-self:start;display:inline-flex;align-items:center;justify-content:center;gap:.3rem;padding:.55rem .85rem .55rem .7rem;border-radius:999px;border:1px solid var(--app-line,rgba(15,60,46,.12));background:#ffffff;color:var(--app-green);font-family:var(--font-display);font-size:.95rem;font-weight:700;line-height:1.4;cursor:pointer;-webkit-tap-highlight-color:transparent;}",
        ".kt-back .ic{width:1rem;height:1rem;stroke-width:2.4;}",
        "html[data-lillah-theme=\"dark\"] .kt-back{background:var(--app-card);color:var(--app-gold);border-color:var(--app-line);}"
      ].join("\n");
      (document.head || document.documentElement).appendChild(st);
    } catch (e) {}
  }

  function trimIndex() {
    try {
      var top = document.querySelector(".ihd-wrap .ihd-list.ihd-top");
      if (!top) return;
      var lists = document.querySelectorAll(".ihd-wrap nav.ihd-list");
      for (var i = 0; i < lists.length; i++) {
        if (lists[i] !== top && lists[i].parentNode) lists[i].parentNode.removeChild(lists[i]);
      }
      var ics = top.querySelectorAll(".ihd-row-ic");
      for (var j = 0; j < ics.length; j++) {
        if (ics[j].parentNode) ics[j].parentNode.removeChild(ics[j]);
      }
    } catch (e) {}
  }

  function buildBook() {
    try {
      var wrap = document.querySelector(".ihd-wrap.kt-wrap");
      if (!wrap || wrap.getAttribute("data-ila-toc") === "1") return;
      var cards = Array.prototype.slice.call(wrap.querySelectorAll("article.kt-card"));
      if (!cards.length) return;
      wrap.setAttribute("data-ila-toc", "1");
      wrap.setAttribute("data-kt-mode", "list");

      var toc = document.createElement("nav");
      toc.className = "ihd-list kt-toc";
      toc.setAttribute("aria-label", "عناوين الكتاب");
      var count = 0;
      cards.forEach(function (card, i) {
        var h2 = card.querySelector("h2.kt-title");
        if (!h2) return;
        var id = card.getAttribute("data-kt-item") || ("i" + (i + 1));
        if (!card.getAttribute("data-kt-item")) card.setAttribute("data-kt-item", id);
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ihd-row kt-toc-row";
        btn.setAttribute("data-kt-goto", id);
        var label = document.createElement("span");
        label.textContent = String(h2.textContent || "").replace(/\s+/g, " ").trim();
        btn.appendChild(label);
        var go = document.createElement("span");
        go.className = "ihd-row-go";
        go.setAttribute("aria-hidden", "true");
        go.innerHTML = "<svg class=\"ic\" aria-hidden=\"true\" focusable=\"false\"><use href=\"#i-chevron\"></use></svg>";
        btn.appendChild(go);
        toc.appendChild(btn);
        count++;
      });
      if (!count) return;

      var back = document.createElement("button");
      back.type = "button";
      back.className = "kt-back";
      back.setAttribute("data-kt-back", "");
      back.innerHTML = "<svg class=\"ic\" aria-hidden=\"true\" focusable=\"false\"><use href=\"#i-chevron\"></use></svg><span>رجوع للكتاب</span>";
      wrap.insertBefore(toc, wrap.firstChild);
      wrap.insertBefore(back, toc);

      var lastScroll = 0;
      var fromList = false;
      function isReadHash() { return /^#kt-/.test(window.location.hash || ""); }
      function findCard(id) {
        for (var i = 0; i < cards.length; i++) {
          if (cards[i].getAttribute("data-kt-item") === id) return cards[i];
        }
        return null;
      }
      function paint() {
        var m = /^#kt-(.+)$/.exec(window.location.hash || "");
        var card = m ? findCard(decodeURIComponent(m[1])) : null;
        if (card) {
          wrap.setAttribute("data-kt-mode", "read");
          for (var i = 0; i < cards.length; i++) {
            if (cards[i] === card) cards[i].classList.add("is-open");
            else cards[i].classList.remove("is-open");
          }
        } else {
          wrap.setAttribute("data-kt-mode", "list");
          for (var j = 0; j < cards.length; j++) cards[j].classList.remove("is-open");
        }
      }
      var buttons = toc.querySelectorAll("[data-kt-goto]");
      for (var b = 0; b < buttons.length; b++) {
        buttons[b].addEventListener("click", function () {
          lastScroll = window.pageYOffset || document.documentElement.scrollTop || 0;
          fromList = true;
          var id = this.getAttribute("data-kt-goto");
          var h = "kt-" + encodeURIComponent(id);
          if ((window.location.hash || "") === "#" + h) { paint(); window.scrollTo(0, 0); }
          else window.location.hash = h;
        });
      }
      back.addEventListener("click", function () {
        if (fromList && isReadHash()) {
          window.history.back();
        } else {
          try { window.history.replaceState(null, "", window.location.pathname + window.location.search); } catch (e) {}
          paint();
          window.scrollTo(0, lastScroll);
        }
      });
      window.addEventListener("hashchange", function () {
        paint();
        if (isReadHash()) window.scrollTo(0, 0);
        else { fromList = false; window.scrollTo(0, lastScroll); }
      });
      paint();
      if (isReadHash()) window.scrollTo(0, 0);
    } catch (e) {}
  }

  function run() {
    injectCss();
    trimIndex();
    buildBook();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run);
  else run();
})();
