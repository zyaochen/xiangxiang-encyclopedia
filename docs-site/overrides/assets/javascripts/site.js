// Eye-care comfort toolbar, focus reading mode, gentle 15-min eye-break reminder, and click-to-zoom lightbox.
(function () {
  var PREF_KEY = "xiangxiang_reader_comfort_v1";
  var overlay = null;

  function loadPref() {
    try {
      var raw = localStorage.getItem(PREF_KEY);
      if (raw) return JSON.parse(raw);
    } catch (_) {
      /* ignore storage restrictions */
    }
    return { size: "md", sepia: false, focus: false };
  }

  function savePref(p) {
    try {
      localStorage.setItem(PREF_KEY, JSON.stringify(p));
    } catch (_) {
      /* ignore */
    }
  }

  var pref = loadPref();

  function applyPref() {
    var root = document.documentElement;
    root.classList.remove("xx-size-sm", "xx-size-md", "xx-size-lg");
    root.classList.add("xx-size-" + (pref.size || "md"));
    root.classList.toggle("xx-sepia", Boolean(pref.sepia));
    root.classList.toggle("xx-focus", Boolean(pref.focus));
    syncBarStates();
  }

  function syncBarStates() {
    document.querySelectorAll("[data-xx-size]").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-xx-size") === pref.size);
    });
    var sepBtn = document.getElementById("xx-btn-sepia");
    if (sepBtn) {
      sepBtn.classList.toggle("active", Boolean(pref.sepia));
      sepBtn.setAttribute("aria-pressed", String(Boolean(pref.sepia)));
    }
    var focBtn = document.getElementById("xx-btn-focus");
    if (focBtn) {
      focBtn.classList.toggle("active", Boolean(pref.focus));
      focBtn.setAttribute("aria-pressed", String(Boolean(pref.focus)));
      focBtn.textContent = pref.focus ? "📖 退出专注" : "📖 专注阅读";
    }
  }

  function closeZoom() {
    if (overlay) {
      overlay.remove();
      overlay = null;
      document.documentElement.style.overflow = "";
    }
  }

  document.addEventListener("click", function (event) {
    if (overlay) {
      closeZoom();
      return;
    }
    var img = event.target.closest(".md-content .md-typeset p > img:only-child");
    if (!img || img.closest("a")) return;
    overlay = document.createElement("div");
    overlay.className = "site-lightbox";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-label", img.alt || "figure");
    var big = document.createElement("img");
    big.src = img.currentSrc || img.src;
    big.alt = img.alt;
    overlay.appendChild(big);
    if (img.alt) {
      var cap = document.createElement("div");
      cap.className = "site-lightbox-cap";
      cap.textContent = img.alt + "（轻点任意处关闭）";
      overlay.appendChild(cap);
    }
    document.body.appendChild(overlay);
    document.documentElement.style.overflow = "hidden";
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeZoom();
  });

  if (typeof document$ !== "undefined") document$.subscribe(closeZoom);

  // Subtle top reading-progress ribbon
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

  // Compact single-line eye-care & A4 reading toolbar under H1
  function injectComfortBar() {
    var content = document.querySelector(".md-content__inner.md-typeset");
    if (!content || content.querySelector(".site-a4-bar")) return;
    var h1 = content.querySelector("h1");
    if (!h1) return;
    var barEl = document.createElement("div");
    barEl.className = "site-a4-bar site-comfort-bar";
    var baseLink = document.querySelector(".pg-announce-cta");
    var pgHref = baseLink ? baseLink.getAttribute("href") : "playground/";
    var printCenterHref = pgHref.replace(/#.*$/, "") + "#print";
    barEl.innerHTML =
      '<div class="xx-comfort-group" role="group" aria-label="护眼与阅读调节">' +
      '<button type="button" class="xx-mini-btn" data-xx-size="sm" title="标准字号">A-</button>' +
      '<button type="button" class="xx-mini-btn" data-xx-size="md" title="舒适大字">A</button>' +
      '<button type="button" class="xx-mini-btn" data-xx-size="lg" title="绘本特大字">A+</button>' +
      '<button type="button" class="xx-mini-btn" id="xx-btn-sepia" aria-pressed="false">📜 暖杏护眼</button>' +
      '<button type="button" class="xx-mini-btn" id="xx-btn-focus" aria-pressed="false">📖 专注阅读</button>' +
      "</div>" +
      '<div class="site-a4-actions">' +
      '<button type="button" class="site-a4-btn" id="site-btn-print-page">🖨️ 打印本页 A4</button>' +
      '<a class="site-a4-btn site-a4-btn-ghost" href="' + printCenterHref + '">🗺️ 寻宝/闪卡打印</a>' +
      "</div>";
    h1.insertAdjacentElement("afterend", barEl);

    barEl.querySelectorAll("[data-xx-size]").forEach(function (b) {
      b.addEventListener("click", function () {
        pref.size = b.getAttribute("data-xx-size") || "md";
        savePref(pref);
        applyPref();
      });
    });
    var sepBtn = barEl.querySelector("#xx-btn-sepia");
    if (sepBtn) {
      sepBtn.addEventListener("click", function () {
        pref.sepia = !pref.sepia;
        savePref(pref);
        applyPref();
      });
    }
    var focBtn = barEl.querySelector("#xx-btn-focus");
    if (focBtn) {
      focBtn.addEventListener("click", function () {
        pref.focus = !pref.focus;
        savePref(pref);
        applyPref();
      });
    }
    var printBtn = barEl.querySelector("#site-btn-print-page");
    if (printBtn) {
      printBtn.addEventListener("click", function () {
        window.print();
      });
    }
    syncBarStates();
  }

  // Gentle 15-minute 20-20-20 eye-rest reminder (non-blocking, dismissible)
  function scheduleEyeReminder() {
    var INTERVAL_MS = 15 * 60 * 1000;
    window.setTimeout(function showRestBanner() {
      if (document.querySelector(".xx-eye-banner")) return;
      var el = document.createElement("div");
      el.className = "xx-eye-banner";
      el.setAttribute("role", "status");
      el.innerHTML =
        '<span>🌿 <strong>护眼小提醒</strong>：已经一起看 15 分钟啦！抱想想看看 6 米外远处 20 秒，或切到「睡前熄屏电台 / 打印 A4 纸卡」吧。</span>' +
        '<button type="button" class="xx-mini-btn">休息好了，再看 15 分钟</button>';
      el.querySelector("button").addEventListener("click", function () {
        el.remove();
        scheduleEyeReminder();
      });
      document.body.appendChild(el);
    }, INTERVAL_MS);
  }

  applyPref();
  injectComfortBar();
  scheduleEyeReminder();
  if (typeof document$ !== "undefined") {
    document$.subscribe(function () {
      applyPref();
      injectComfortBar();
    });
  }
})();
