// Click a standalone figure to view it at full size; click anywhere or press Esc to close.
// Event delegation keeps it working across Material's instant navigation.
(function () {
  var overlay = null;

  function close() {
    if (overlay) {
      overlay.remove();
      overlay = null;
      document.documentElement.style.overflow = "";
    }
  }

  document.addEventListener("click", function (event) {
    if (overlay) {
      close();
      return;
    }
    var img = event.target.closest(".md-content .md-typeset p > img:only-child");
    if (!img || img.closest("a")) return;
    overlay = document.createElement("div");
    overlay.className = "site-zoom";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-label", img.alt || "figure");
    var big = document.createElement("img");
    big.src = img.currentSrc || img.src;
    big.alt = img.alt;
    // Fit the viewport; vector figures may grow freely, raster ones at most 1.6x.
    var w = img.naturalWidth || img.width;
    var h = img.naturalHeight || img.height;
    var limit = /\.svg($|\?)/i.test(big.src) ? Infinity : 1.6;
    var scale = Math.min(window.innerWidth * 0.96 / w, window.innerHeight * 0.94 / h, limit);
    big.style.width = Math.round(w * scale) + "px";
    overlay.appendChild(big);
    document.body.appendChild(overlay);
    document.documentElement.style.overflow = "hidden";
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") close();
  });

  if (typeof document$ !== "undefined") document$.subscribe(close);

  // Subtle top reading-progress ribbon for long chapters & bedtime stories
  var bar = document.createElement("div");
  bar.className = "site-read-progress";
  document.body.appendChild(bar);

  function updateProgress() {
    var doc = document.documentElement;
    var scrollTop = window.scrollY || doc.scrollTop || 0;
    var total = Math.max(1, doc.scrollHeight - window.innerHeight);
    var pct = Math.min(100, Math.max(0, (scrollTop / total) * 100));
    bar.style.width = pct.toFixed(1) + "%";
  }

  window.addEventListener("scroll", updateProgress, { passive: true });
  window.addEventListener("resize", updateProgress, { passive: true });
  if (typeof document$ !== "undefined") document$.subscribe(updateProgress);
  updateProgress();

  // Prominent A4 print bar right under H1 on every book chapter page
  function injectA4PrintBar() {
    var content = document.querySelector(".md-content__inner.md-typeset");
    if (!content || content.querySelector(".site-a4-bar")) return;
    var h1 = content.querySelector("h1");
    if (!h1) return;
    var barEl = document.createElement("div");
    barEl.className = "site-a4-bar";
    var baseLink = document.querySelector(".pg-announce-cta");
    var pgHref = baseLink ? baseLink.getAttribute("href") : "playground/";
    var printCenterHref = pgHref.replace(/#.*$/, "") + "#print";
    barEl.innerHTML =
      '<span>🖨️ <strong>无屏纸质共读</strong>：本页已专门做好 A4 打印排版，可干净印出文字与手绘插画</span>' +
      '<span class="site-a4-actions">' +
      '<button type="button" class="site-a4-btn" id="site-btn-print-page">🖨️ 一键打印本页 A4</button>' +
      '<a class="site-a4-btn site-a4-btn-ghost" href="' + printCenterHref + '">✂️ 去打印本周纸卡/十格阵</a>' +
      "</span>";
    h1.insertAdjacentElement("afterend", barEl);
    var btn = barEl.querySelector("#site-btn-print-page");
    if (btn) {
      btn.addEventListener("click", function () {
        window.print();
      });
    }
  }

  injectA4PrintBar();
  if (typeof document$ !== "undefined") document$.subscribe(injectA4PrintBar);
})();
