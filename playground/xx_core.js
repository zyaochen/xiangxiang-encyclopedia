/* ==========================================================================
   xx_core.js — Shared Family Foundation for Xiangxiang Hub & 6 Museums
   Byte-identical across xiangxiang/shared/ and all 6 playground/ directories.
   Features:
     1. Same-origin shared preferences bus (theme, font, stage, dob, voice, kidFocus)
     2. Cross-museum cumulative eye-care timer (15-min gentle rest + daily total)
     3. Kid Focus Mode + Parent Lock (2s long-press or quick math gate)
     4. Unified Deep Link parser (?tab=&id=&q=&radio=&mode= + #hash)
     5. Dual-cache Offline Pack downloader (shell + persistent media cache)
     6. Media Session API helper for lock-screen bedtime audio control
     7. Cross-museum Family Passport reader & 1-click full backup/restore (LS + 4 IDBs)
   ========================================================================== */
(function (global) {
  "use strict";

  const SHARED_KEY = "xiangxiang_shared_v1";
  const EYE_KEY = "xiangxiang_eye_v1";

  const DEFAULT_SHARED = {
    theme: "day", // "day" | "sepia" | "night"
    font: "md", // "md" | "lg" | "xl"
    stage: "k1", // "k1" | "k2" | "k3"
    dob: "2024-06",
    voiceOn: true,
    kidFocus: false,
  };

  const MUSEUM_LS_KEYS = [
    SHARED_KEY,
    EYE_KEY,
    "xiangxiang_hub_pref_v2",
    "xiangxiang_3to6_profile_v4",
    "xiangxiang_3to6_comfort_v1",
    "xiangxiang_encyclopedia_profile_v1",
    "xiangxiang_atlas_profile_v1",
    "xiangxiang_art_music_profile_v1",
    "xiangxiang_culture_time_profile_v1",
    "xiangxiang_city_life_profile_v1",
    "xiangxiang_city_life_habits_v1",
  ];

  const MUSEUM_IDBS = [
    { name: "xiangxiang_encyclopedia_photos_v1", store: "kid_photos" },
    { name: "xiangxiang_atlas_photos_v1", store: "kid_photos" },
    { name: "xiangxiang_art_music_photos_v1", store: "kid_photos" },
    { name: "xiangxiang_city_life_photos_v1", store: "kid_photos" },
  ];

  const THEMES = ["day", "sepia", "night"];
  const FONTS = ["md", "lg", "xl"];
  const STAGES = ["k1", "k2", "k3"];

  const THEME_LABELS = {
    day: "☀️ 暖纸",
    sepia: "📜 暖杏护眼",
    night: "🌙 柔和暗夜",
  };
  const FONT_LABELS = {
    md: "A 标准字",
    lg: "A+ 大字",
    xl: "A++ 特大字",
  };

  function safeJsonParse(raw, fallback) {
    try {
      const v = JSON.parse(raw);
      return v && typeof v === "object" ? v : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function todayKey() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function stageFromDob(dob) {
    if (!dob || !/^\d{4}-\d{2}$/.test(dob)) return null;
    const parts = dob.split("-");
    const now = new Date();
    const months =
      (now.getFullYear() - Number(parts[0])) * 12 + (now.getMonth() + 1 - Number(parts[1]));
    if (months < 48) return "k1";
    if (months < 60) return "k2";
    return "k3";
  }

  // ---------- 1. Shared Cross-Museum Preferences Bus ----------
  function bootstrapShared() {
    let cur = null;
    try {
      cur = safeJsonParse(localStorage.getItem(SHARED_KEY), null);
    } catch (_) {
      cur = null;
    }
    if (cur) {
      return Object.assign({}, DEFAULT_SHARED, cur);
    }
    // One-time gentle migration from legacy Hub / 3to6 prefs if present
    const migrated = Object.assign({}, DEFAULT_SHARED);
    try {
      const hub = safeJsonParse(localStorage.getItem("xiangxiang_hub_pref_v2"), null);
      if (hub) {
        if (THEMES.includes(hub.theme)) migrated.theme = hub.theme;
        if (FONTS.includes(hub.font)) migrated.font = hub.font;
        if (STAGES.includes(hub.stage)) migrated.stage = hub.stage;
        if (typeof hub.voiceOn === "boolean") migrated.voiceOn = hub.voiceOn;
      }
      const c36 = safeJsonParse(localStorage.getItem("xiangxiang_3to6_comfort_v1"), null);
      if (c36 && !hub) {
        if (THEMES.includes(c36.theme)) migrated.theme = c36.theme;
        if (FONTS.includes(c36.font)) migrated.font = c36.font;
      }
      const p36 = safeJsonParse(localStorage.getItem("xiangxiang_3to6_profile_v4"), null);
      if (p36 && typeof p36.dob === "string" && /^\d{4}-\d{2}$/.test(p36.dob)) {
        migrated.dob = p36.dob;
      }
      localStorage.setItem(SHARED_KEY, JSON.stringify(migrated));
    } catch (_) {
      /* ignore storage errors */
    }
    return migrated;
  }

  const listeners = new Set();

  function getShared() {
    return bootstrapShared();
  }

  function setShared(patch) {
    const next = Object.assign({}, getShared(), patch || {});
    if (!THEMES.includes(next.theme)) next.theme = "day";
    if (!FONTS.includes(next.font)) next.font = "md";
    if (!STAGES.includes(next.stage)) next.stage = "k1";
    try {
      localStorage.setItem(SHARED_KEY, JSON.stringify(next));
    } catch (_) {
      /* ignore */
    }
    listeners.forEach((fn) => {
      try {
        fn(next);
      } catch (_) {
        /* ignore */
      }
    });
    return next;
  }

  function onSharedChange(fn) {
    if (typeof fn === "function") listeners.add(fn);
    return () => listeners.delete(fn);
  }

  function applyComfort(opts) {
    const cfg = opts || {};
    const s = getShared();
    const body = document.body;
    if (body) {
      body.classList.toggle("sepia", s.theme === "sepia");
      body.classList.toggle("night", s.theme === "night");
      body.classList.toggle("font-lg", s.font === "lg");
      body.classList.toggle("font-xl", s.font === "xl");
      body.classList.toggle("xx-kid-mode", Boolean(s.kidFocus));
      body.dataset.xxStage = s.stage;
    }
    if (cfg.themeBtn) {
      const labels = cfg.themeLabels || THEME_LABELS;
      cfg.themeBtn.textContent = labels[s.theme] || labels.day;
    }
    if (cfg.fontBtn) {
      const labels = cfg.fontLabels || FONT_LABELS;
      cfg.fontBtn.textContent = labels[s.font] || labels.md;
    }
    return s;
  }

  function cycleTheme(opts) {
    const cur = getShared();
    const nextTheme = THEMES[(THEMES.indexOf(cur.theme) + 1) % THEMES.length];
    const s = setShared({ theme: nextTheme });
    applyComfort(opts);
    return s.theme;
  }

  function cycleFont(opts) {
    const cur = getShared();
    const nextFont = FONTS[(FONTS.indexOf(cur.font) + 1) % FONTS.length];
    const s = setShared({ font: nextFont });
    applyComfort(opts);
    return s.font;
  }

  global.addEventListener("storage", (ev) => {
    if (ev.key === SHARED_KEY) {
      const next = getShared();
      applyComfort();
      listeners.forEach((fn) => {
        try {
          fn(next);
        } catch (_) {
          /* ignore */
        }
      });
    }
  });

  // ---------- 2. Cross-Museum Cumulative Eye-Care Screen Timer ----------
  function readEyeState() {
    const today = todayKey();
    const fallback = { date: today, totalSec: 0, sinceBreakSec: 0 };
    try {
      const raw = safeJsonParse(localStorage.getItem(EYE_KEY), null);
      if (!raw || raw.date !== today) return fallback;
      return {
        date: today,
        totalSec: Math.max(0, Number(raw.totalSec) || 0),
        sinceBreakSec: Math.max(0, Number(raw.sinceBreakSec) || 0),
      };
    } catch (_) {
      return fallback;
    }
  }

  function writeEyeState(st) {
    try {
      localStorage.setItem(EYE_KEY, JSON.stringify(st));
    } catch (_) {
      /* ignore */
    }
  }

  let eyeInterval = null;
  function startEyeTimer(opts) {
    if (eyeInterval) return;
    const cfg = opts || {};
    const limitSec = Number(cfg.limitSec) || 15 * 60;
    const tipText =
      cfg.tip ||
      "抱想想看看窗外远处 20 秒、喝口温水，或用 A4 打印纸卡 / 睡前熄屏电台离屏玩吧。";

    let pillEl = null;
    if (cfg.pillContainer) {
      pillEl = document.createElement("span");
      pillEl.className = "xx-time-pill";
      pillEl.title = "今日全六馆累计用屏时长（每满 15 分钟温柔提醒远眺）";
      cfg.pillContainer.appendChild(pillEl);
    }

    function updatePill(st) {
      if (!pillEl) return;
      const mins = Math.floor(st.totalSec / 60);
      pillEl.textContent = `👀 今日 ${mins}m`;
      pillEl.classList.toggle("warn", st.sinceBreakSec >= limitSec);
    }

    function showBanner(st) {
      if (document.querySelector(".xx-eye-banner")) return;
      const totalMins = Math.max(15, Math.round(st.totalSec / 60));
      const el = document.createElement("div");
      el.className = "xx-eye-banner";
      el.setAttribute("role", "status");
      el.innerHTML =
        `<span>🌿 <strong>全馆护眼小提醒</strong>：跨馆已连续陪伴 15 分钟（今日累计 ${totalMins} 分钟）！${tipText}</span>` +
        `<button type="button" class="xx-eye-btn">休息好了，继续</button>`;
      el.querySelector("button").addEventListener("click", () => {
        const cur = readEyeState();
        cur.sinceBreakSec = 0;
        writeEyeState(cur);
        updatePill(cur);
        el.remove();
      });
      document.body.appendChild(el);
    }

    updatePill(readEyeState());

    eyeInterval = global.setInterval(() => {
      if (document.visibilityState !== "visible") return;
      const st = readEyeState();
      st.totalSec += 10;
      st.sinceBreakSec += 10;
      writeEyeState(st);
      updatePill(st);
      if (st.sinceBreakSec >= limitSec) {
        showBanner(st);
      }
    }, 10 * 1000);
  }

  // ---------- 3. Kid Focus Mode + Parent Lock ----------
  function openParentGate(onUnlock) {
    if (document.querySelector(".xx-gate-backdrop")) return;
    const a = 4 + Math.floor(Math.random() * 6);
    const b = 3 + Math.floor(Math.random() * 6);
    const answer = a + b;
    const bg = document.createElement("div");
    bg.className = "xx-gate-backdrop";
    bg.innerHTML = `
      <div class="xx-gate-dialog" role="dialog" aria-modal="true" aria-label="家长解锁">
        <h3>🔒 家长解锁 · 退出宝宝专注模式</h3>
        <p>为防止宝宝误触打印/外部链接，请爸爸妈妈算一题或直接长按右下角按钮 2 秒：</p>
        <div class="xx-gate-row">
          <strong style="font-size:1.05rem;white-space:nowrap;">${a} + ${b} =</strong>
          <input class="xx-gate-input" type="number" inputmode="numeric" placeholder="输入答案" aria-label="算术答案">
        </div>
        <div class="xx-gate-err" aria-live="polite"></div>
        <div class="xx-gate-actions">
          <button type="button" class="xx-kid-toggle" data-act="cancel">先留在宝宝模式</button>
          <button type="button" class="xx-eye-btn" data-act="ok" style="font:inherit;font-size:0.84rem;font-weight:800;border:none;border-radius:999px;padding:0.42rem 0.95rem;background:var(--accent,#c85a32);color:#fff;cursor:pointer;">解锁父母区</button>
        </div>
      </div>`;
    const input = bg.querySelector(".xx-gate-input");
    const err = bg.querySelector(".xx-gate-err");
    function close() {
      bg.remove();
    }
    function submit() {
      if (Number(input.value.trim()) === answer) {
        close();
        onUnlock();
      } else {
        err.textContent = "不对哦，再算一下～";
        input.focus();
      }
    }
    bg.querySelector('[data-act="cancel"]').addEventListener("click", close);
    bg.querySelector('[data-act="ok"]').addEventListener("click", submit);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") submit();
      if (e.key === "Escape") close();
    });
    bg.addEventListener("click", (e) => {
      if (e.target === bg) close();
    });
    document.body.appendChild(bg);
    input.focus();
  }

  function initKidMode(opts) {
    const cfg = opts || {};
    const container =
      cfg.container ||
      document.querySelector(".topbar-actions") ||
      document.querySelector(".controls");
    if (!container || document.getElementById("xx-btn-kid-mode")) return;

    const btn = document.createElement("button");
    btn.id = "xx-btn-kid-mode";
    btn.type = "button";
    btn.className = "xx-kid-toggle";
    btn.title = "开启后隐藏外部链接、A4 打印和备课区，防宝宝误触";

    function syncBtn() {
      const on = Boolean(getShared().kidFocus);
      document.body.classList.toggle("xx-kid-mode", on);
      btn.setAttribute("aria-pressed", String(on));
      btn.textContent = on ? "👶 宝宝模式中" : "👶 宝宝模式";
    }

    function enterKidMode() {
      setShared({ kidFocus: true });
      syncBtn();
      if (typeof cfg.onEnter === "function") cfg.onEnter();
    }

    function leaveKidMode() {
      setShared({ kidFocus: false });
      syncBtn();
      if (typeof cfg.onExit === "function") cfg.onExit();
    }

    btn.addEventListener("click", () => {
      if (getShared().kidFocus) {
        openParentGate(leaveKidMode);
      } else {
        enterKidMode();
      }
    });
    container.appendChild(btn);

    // Floating 2-second hold bar to unlock comfortably on iPad/phone
    const bar = document.createElement("div");
    bar.className = "xx-kid-exit-bar";
    bar.innerHTML =
      '<button type="button" class="xx-kid-exit-btn"><i class="xx-hold-fill"></i><span>🔒 长按 2 秒 / 点此算术解锁父母区</span></button>';
    const holdBtn = bar.querySelector("button");
    const fill = bar.querySelector(".xx-hold-fill");
    let holdTimer = null;
    let holdStart = 0;
    let unlockedByHold = false;

    function clearHold() {
      if (holdTimer) {
        global.clearInterval(holdTimer);
        holdTimer = null;
      }
      fill.style.width = "0%";
    }

    holdBtn.addEventListener("pointerdown", () => {
      unlockedByHold = false;
      holdStart = Date.now();
      clearHold();
      holdTimer = global.setInterval(() => {
        const pct = Math.min(100, ((Date.now() - holdStart) / 2000) * 100);
        fill.style.width = `${pct}%`;
        if (pct >= 100) {
          unlockedByHold = true;
          clearHold();
          leaveKidMode();
        }
      }, 50);
    });
    holdBtn.addEventListener("pointerup", clearHold);
    holdBtn.addEventListener("pointerleave", clearHold);
    holdBtn.addEventListener("pointercancel", clearHold);
    holdBtn.addEventListener("click", () => {
      if (unlockedByHold) {
        unlockedByHold = false;
        return;
      }
      openParentGate(leaveKidMode);
    });
    document.body.appendChild(bar);

    onSharedChange(syncBtn);
    syncBtn();
    if (getShared().kidFocus && typeof cfg.onEnter === "function") {
      cfg.onEnter();
    }
  }

  // ---------- 4. Unified Deep Link Parser ----------
  function parseDeepLink() {
    const sp = new URLSearchParams(global.location.search || "");
    const rawHash = (global.location.hash || "").replace(/^#/, "");
    let hashTab = "";
    let hashId = "";
    if (rawHash) {
      if (rawHash.includes("=")) {
        const hp = new URLSearchParams(rawHash);
        hashTab = hp.get("tab") || "";
        hashId = hp.get("id") || "";
      } else {
        hashTab = rawHash;
      }
    }
    return {
      tab: sp.get("tab") || hashTab || "",
      id: sp.get("id") || hashId || "",
      q: sp.get("q") || "",
      mode: sp.get("mode") || "",
      radio: sp.get("radio") === "1" || sp.get("tab") === "radio",
      print: sp.get("tab") === "print" || rawHash === "print",
    };
  }

  // ---------- 5. Dual-Cache Offline Pack Downloader ----------
  async function downloadOfflinePack(opts) {
    const cfg = opts || {};
    const btn = cfg.button;
    if (!("caches" in global)) {
      if (btn) btn.textContent = "⚠️ 当前环境不支持离线缓存";
      return { ok: false, count: 0 };
    }
    const shellUrls = [...new Set((cfg.shellUrls || []).filter(Boolean))];
    const mediaUrls = [...new Set((cfg.mediaUrls || []).filter(Boolean))];
    const total = shellUrls.length + mediaUrls.length;
    let done = 0;
    let failed = 0;

    function updateProgress() {
      if (btn) btn.textContent = `📥 缓存中 ${done}/${total}`;
    }
    updateProgress();

    async function cacheList(cacheName, urls, batchSize) {
      if (!urls.length) return;
      const cache = await caches.open(cacheName);
      for (let i = 0; i < urls.length; i += batchSize) {
        const slice = urls.slice(i, i + batchSize);
        await Promise.all(
          slice.map(async (u) => {
            try {
              const hit = await cache.match(u);
              if (!hit) {
                const res = await fetch(u);
                if (res.ok) await cache.put(u, res.clone());
                else failed += 1;
              }
            } catch (_) {
              failed += 1;
            } finally {
              done += 1;
            }
          })
        );
        updateProgress();
      }
    }

    try {
      await cacheList(cfg.shellCacheName, shellUrls, 8);
      await cacheList(cfg.mediaCacheName, mediaUrls, 10);
      const okCount = total - failed;
      if (btn) {
        btn.textContent =
          failed > 0
            ? `✓ 离线就绪（${okCount}/${total} 项）`
            : `✓ 全馆离线就绪（${okCount} 项）`;
      }
      if (typeof cfg.onDone === "function") cfg.onDone({ ok: true, okCount, total, failed });
      return { ok: true, okCount, total, failed };
    } catch (err) {
      if (btn) btn.textContent = "⚠️ 离线缓存中断，点此重试";
      return { ok: false, error: err };
    }
  }

  // ---------- 6. Media Session API Helper ----------
  function setMediaSession(meta) {
    if (!("mediaSession" in navigator) || !global.MediaMetadata) return;
    try {
      navigator.mediaSession.metadata = new global.MediaMetadata({
        title: meta.title || "想想的睡前电台",
        artist: meta.artist || "想想的家庭启蒙馆",
        album: meta.album || "零广告离线陪伴",
        artwork: meta.artwork || [],
      });
      if (typeof meta.onPlay === "function") {
        navigator.mediaSession.setActionHandler("play", meta.onPlay);
      }
      if (typeof meta.onPause === "function") {
        navigator.mediaSession.setActionHandler("pause", meta.onPause);
      }
      if (typeof meta.onPrev === "function") {
        navigator.mediaSession.setActionHandler("previoustrack", meta.onPrev);
      }
      if (typeof meta.onNext === "function") {
        navigator.mediaSession.setActionHandler("nexttrack", meta.onNext);
      }
    } catch (_) {
      /* Media Session optional */
    }
  }

  // ---------- 7. Cross-Museum Passport Aggregator & Full Backup/Restore ----------
  function countKeys(obj) {
    return obj && typeof obj === "object" ? Object.keys(obj).length : 0;
  }

  function countArr(arr) {
    return Array.isArray(arr) ? arr.length : 0;
  }

  function readAllPassports() {
    const hub = safeJsonParse(localStorage.getItem("xiangxiang_hub_pref_v2"), {});
    const p36 = safeJsonParse(localStorage.getItem("xiangxiang_3to6_profile_v4"), {});
    const enc = safeJsonParse(localStorage.getItem("xiangxiang_encyclopedia_profile_v1"), {});
    const atl = safeJsonParse(localStorage.getItem("xiangxiang_atlas_profile_v1"), {});
    const art = safeJsonParse(localStorage.getItem("xiangxiang_art_music_profile_v1"), {});
    const cul = safeJsonParse(localStorage.getItem("xiangxiang_culture_time_profile_v1"), {});
    const city = safeJsonParse(localStorage.getItem("xiangxiang_city_life_profile_v1"), {});
    const eye = readEyeState();

    const storiesRead = countArr(p36.storiesRead || p36.readStories);
    const wordsLearned = countArr(p36.wordsLearned || p36.knownWords);
    const hanziLearned = countArr(p36.hanziLearned || p36.knownHanzi);
    const quotes36 = countArr(p36.quotes);

    const encSpotted = countKeys(enc.spotted_entries) + countArr(enc.viewed);
    const atlVisited = countKeys(atl.visited || atl.visited_places) + countArr(atl.footprints);
    const artViewed = countKeys(art.favorites) + countArr(art.viewed || art.done_crafts);
    const culDone = countKeys(cul.learned || cul.visited) + countArr(cul.badges || cul.quiz_done);
    const cityDone = countKeys(city.visited || city.completed) + countArr(city.rainbows);

    const hubStars = Number(hub.score) || 0;
    const hubHabits = Object.values(hub.habits || {}).filter(Boolean).length;

    return {
      todayEyeMin: Math.floor(eye.totalSec / 60),
      hub: { stars: hubStars, habitsToday: hubHabits },
      museums: [
        {
          id: "3to6",
          name: "🎠 3–6 岁成长手账",
          url: "https://zyaochen.github.io/xiangxiang-3to6/playground/",
          summary: `已讲 ${storiesRead} 篇故事 · ${wordsLearned} 英语词 · ${hanziLearned} 象形字`,
          count: storiesRead + wordsLearned + hanziLearned + quotes36,
        },
        {
          id: "encyclopedia",
          name: "🌿 自然万物大百科",
          url: "https://zyaochen.github.io/xiangxiang-encyclopedia/playground/?tab=passport",
          summary: `探险打卡 ${encSpotted} 项 · 猜声音 ${Number(enc.quiz_correct) || 0} 题`,
          count: encSpotted + (Number(enc.quiz_correct) || 0),
        },
        {
          id: "atlas",
          name: "🌍 世界地图游历馆",
          url: "https://zyaochen.github.io/xiangxiang-atlas/playground/?tab=passport",
          summary: `点亮足迹 ${atlVisited} 处 · 问候语 ${countArr(atl.greetings_heard)} 种`,
          count: atlVisited,
        },
        {
          id: "art-music",
          name: "🎨 名画与古典乐馆",
          url: "https://zyaochen.github.io/xiangxiang-art-music/playground/",
          summary: `欣赏与手作 ${artViewed} 项 · 听辨 ${Number(art.quiz_correct) || 0} 题`,
          count: artViewed + (Number(art.quiz_correct) || 0),
        },
        {
          id: "culture-time",
          name: "🏮 中国文化时间馆",
          url: "https://zyaochen.github.io/xiangxiang-culture-time/playground/",
          summary: `已探索文化词条 ${culDone} 项`,
          count: culDone,
        },
        {
          id: "city-life",
          name: "🏙️ 城市生活社会馆",
          url: "https://zyaochen.github.io/xiangxiang-city-life/playground/",
          summary: `社区与彩虹餐盘 ${cityDone} 项`,
          count: cityDone,
        },
      ],
    };
  }

  function readIdbStore(dbName, storeName) {
    return new Promise((resolve) => {
      if (!("indexedDB" in global)) return resolve({});
      try {
        const req = indexedDB.open(dbName);
        req.onerror = () => resolve({});
        req.onupgradeneeded = () => {
          // Do not create empty DBs on export
        };
        req.onsuccess = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(storeName)) {
            db.close();
            return resolve({});
          }
          const tx = db.transaction(storeName, "readonly");
          const store = tx.objectStore(storeName);
          const out = {};
          const cur = store.openCursor();
          cur.onsuccess = (ev) => {
            const c = ev.target.result;
            if (c) {
              out[String(c.key)] = c.value;
              c.continue();
            } else {
              db.close();
              resolve(out);
            }
          };
          cur.onerror = () => {
            db.close();
            resolve(out);
          };
        };
      } catch (_) {
        resolve({});
      }
    });
  }

  function writeIdbStore(dbName, storeName, map) {
    return new Promise((resolve) => {
      if (!("indexedDB" in global) || !map || !Object.keys(map).length) return resolve(0);
      try {
        const req = indexedDB.open(dbName, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(storeName)) {
            db.createObjectStore(storeName);
          }
        };
        req.onerror = () => resolve(0);
        req.onsuccess = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(storeName)) {
            db.close();
            return resolve(0);
          }
          const tx = db.transaction(storeName, "readwrite");
          const store = tx.objectStore(storeName);
          const entries = Object.entries(map);
          entries.forEach(([k, v]) => {
            try {
              store.put(v, k);
            } catch (_) {
              /* ignore */
            }
          });
          tx.oncomplete = () => {
            db.close();
            resolve(entries.length);
          };
          tx.onerror = () => {
            db.close();
            resolve(0);
          };
        };
      } catch (_) {
        resolve(0);
      }
    });
  }

  async function exportFamilyBackup() {
    const ls = {};
    MUSEUM_LS_KEYS.forEach((k) => {
      try {
        const v = localStorage.getItem(k);
        if (v !== null) ls[k] = v;
      } catch (_) {
        /* ignore */
      }
    });
    const photos = {};
    for (const spec of MUSEUM_IDBS) {
      const data = await readIdbStore(spec.name, spec.store);
      if (Object.keys(data).length) photos[spec.name] = data;
    }
    const payload = {
      schema: "xiangxiang-family-backup-v1",
      exported_at: new Date().toISOString(),
      origin: global.location.origin,
      localStorage: ls,
      indexedDB: photos,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `xiangxiang-family-full-backup-${todayKey()}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    return {
      lsKeys: Object.keys(ls).length,
      photoCount: Object.values(photos).reduce((acc, m) => acc + Object.keys(m).length, 0),
    };
  }

  async function importFamilyBackup(file) {
    const text = await file.text();
    const data = JSON.parse(text);
    if (!data || data.schema !== "xiangxiang-family-backup-v1" || !data.localStorage) {
      throw new Error("不是有效的想想全馆备份文件（xiangxiang-family-backup-v1）");
    }
    let lsCount = 0;
    Object.entries(data.localStorage).forEach(([k, v]) => {
      if (MUSEUM_LS_KEYS.includes(k) && typeof v === "string") {
        try {
          localStorage.setItem(k, v);
          lsCount += 1;
        } catch (_) {
          /* ignore */
        }
      }
    });
    let photoCount = 0;
    if (data.indexedDB && typeof data.indexedDB === "object") {
      for (const spec of MUSEUM_IDBS) {
        if (data.indexedDB[spec.name]) {
          photoCount += await writeIdbStore(spec.name, spec.store, data.indexedDB[spec.name]);
        }
      }
    }
    applyComfort();
    return { lsCount, photoCount };
  }

  // ---------- 8. Minimalist Museum Chrome (1-Row Topbar + ⚙️ Drawer + Tab Overflow) ----------
  const ALL_MUSEUMS = [
    { slug: "3to6", label: "📖 睡前故事 & 词卡", url: "https://zyaochen.github.io/xiangxiang-3to6/" },
    { slug: "encyclopedia", label: "🐾 听声猜动物 & 自然", url: "https://zyaochen.github.io/xiangxiang-encyclopedia/" },
    { slug: "atlas", label: "🌍 世界地图 & 小钟", url: "https://zyaochen.github.io/xiangxiang-atlas/" },
    { slug: "art-music", label: "🎨 名画、古典乐 & 调色", url: "https://zyaochen.github.io/xiangxiang-art-music/" },
    { slug: "culture-time", label: "🏮 中国节日 & 成语故事", url: "https://zyaochen.github.io/xiangxiang-culture-time/" },
    { slug: "city-life", label: "🏙️ 小小商店 & 社区生活", url: "https://zyaochen.github.io/xiangxiang-city-life/" },
  ];

  function initMinimalChrome(opts) {
    const cfg = opts || {};
    document.body.classList.add("xx-minimal");

    const topbar = document.querySelector(".topbar");
    const actions = document.querySelector(".topbar-actions");
    const brandWrap = topbar ? topbar.querySelector(".brand") || topbar.firstElementChild : null;

    if (brandWrap && !brandWrap.querySelector(".xx-home-back")) {
      const back = document.createElement("a");
      back.className = "xx-home-back";
      back.href = cfg.homeUrl || "https://zyaochen.github.io/xiangxiang/";
      back.textContent = "← 首页";
      brandWrap.insertBefore(back, brandWrap.firstChild);
    }

    // Build slide-down ⚙️ Settings & Parent Drawer
    const backdrop = document.createElement("div");
    backdrop.className = "xx-drawer-backdrop";
    const notesUrl = cfg.notesUrl || (global.XX_ROOT_MODE ? "./notes/" : "../");
    const otherLinks = ALL_MUSEUMS.filter((m) => m.slug !== cfg.slug)
      .map((m) => `<a class="xx-drawer-link" href="${m.url}">${m.label}</a>`)
      .join("");

    backdrop.innerHTML = `
      <div class="xx-drawer" role="dialog" aria-modal="true" aria-label="设置与家长区">
        <div class="xx-drawer-head">
          <strong>⚙️ 设置与家长工具</strong>
          <button type="button" class="xx-gear-btn" data-xx-close>✕ 关闭</button>
        </div>
        <div>
          <p class="xx-drawer-sec-title">护眼、音效与离线</p>
          <div class="xx-drawer-row" id="xx-drawer-controls"></div>
        </div>
        <div>
          <p class="xx-drawer-sec-title">父母速查与打印</p>
          <div class="xx-drawer-links">
            <a class="xx-drawer-link" href="${notesUrl}">📖 父母速查手册</a>
            <a class="xx-drawer-link" href="https://zyaochen.github.io/xiangxiang/library.html#family-passport">🛂 全馆护照与备份</a>
          </div>
        </div>
        <div>
          <p class="xx-drawer-sec-title">去逛其他主题</p>
          <div class="xx-drawer-links">${otherLinks}</div>
        </div>
      </div>`;
    document.body.appendChild(backdrop);

    const drawerControls = backdrop.querySelector("#xx-drawer-controls");
    if (actions && drawerControls) {
      // Move secondary/parent buttons into the ⚙️ drawer while preserving all event listeners
      Array.from(actions.children).forEach((child) => {
        if (child.id === "xx-btn-kid-mode") return;
        drawerControls.appendChild(child);
      });
      const gearBtn = document.createElement("button");
      gearBtn.type = "button";
      gearBtn.className = "xx-gear-btn";
      gearBtn.id = "xx-btn-gear";
      gearBtn.textContent = "⚙️ 更多";
      gearBtn.addEventListener("click", () => backdrop.classList.add("open"));
      actions.appendChild(gearBtn);
    }

    const closeDrawer = () => backdrop.classList.remove("open");
    backdrop.querySelector("[data-xx-close]").addEventListener("click", closeDrawer);
    backdrop.addEventListener("click", (ev) => {
      if (ev.target === backdrop) closeDrawer();
    });

    // Trim overcrowded 7–10 Tab bar down to 3–4 Primary Play Tabs + "⋯ 更多" popover
    const primaryTabs = Array.isArray(cfg.primaryTabs) ? cfg.primaryTabs : [];
    const tabBar = document.querySelector(".tab-bar") || document.querySelector('[role="tablist"]');
    if (tabBar && primaryTabs.length) {
      const allTabs = Array.from(tabBar.querySelectorAll(".tab-btn[data-tab]"));
      const overflowTabs = allTabs.filter((b) => !primaryTabs.includes(b.dataset.tab));
      if (overflowTabs.length) {
        const moreWrap = document.createElement("div");
        moreWrap.className = "xx-more-wrap";
        const moreBtn = document.createElement("button");
        moreBtn.type = "button";
        moreBtn.className = "tab-btn";
        moreBtn.textContent = "⋯ 更多";
        const menu = document.createElement("div");
        menu.className = "xx-more-menu";
        overflowTabs.forEach((btn) => {
          btn.addEventListener("click", () => menu.classList.remove("open"));
          menu.appendChild(btn);
        });
        moreBtn.addEventListener("click", (ev) => {
          ev.stopPropagation();
          menu.classList.toggle("open");
        });
        document.addEventListener("click", (ev) => {
          if (!moreWrap.contains(ev.target)) menu.classList.remove("open");
        });
        moreWrap.appendChild(moreBtn);
        moreWrap.appendChild(menu);
        tabBar.appendChild(moreWrap);
      }
    }

    // If no deep link requested a specific tab, land on a clean play tab instead of parent radar
    if (cfg.defaultTab && !parseDeepLink().tab) {
      const targetBtn = document.querySelector(`.tab-btn[data-tab="${cfg.defaultTab}"]`);
      if (targetBtn) targetBtn.click();
    }
  }

  /* ---------------------------------------------------------------------- */
  /* 10. Mobile WebApp (PWA) Shell: Bottom Tab Bar + Install to Home Screen */
  /* ---------------------------------------------------------------------- */
  let deferredInstallPrompt = null;
  global.addEventListener("beforeinstallprompt", (ev) => {
    ev.preventDefault();
    deferredInstallPrompt = ev;
  });

  function getActiveInstallPrompt() {
    if (deferredInstallPrompt) return { prompt: deferredInstallPrompt, host: "self" };
    try {
      if (global.top && global.top !== global.self && global.top.__xxDeferredInstallPrompt) {
        return { prompt: global.top.__xxDeferredInstallPrompt, host: "top" };
      }
    } catch (_) {
      /* cross-origin frame */
    }
    return null;
  }

  function isStandalonePwa() {
    const checkWin = (w) =>
      Boolean(
        (w.matchMedia && w.matchMedia("(display-mode: standalone)").matches) ||
          (w.navigator && w.navigator.standalone === true)
      );
    if (checkWin(global)) return true;
    try {
      if (global.top && global.top !== global.self) return checkWin(global.top);
    } catch (_) {
      /* cross-origin frame */
    }
    return false;
  }

  function openInstallGuide() {
    const active = getActiveInstallPrompt();
    if (active && active.prompt) {
      active.prompt.prompt();
      active.prompt.userChoice.finally(() => {
        if (active.host === "self") deferredInstallPrompt = null;
        else {
          try {
            global.top.__xxDeferredInstallPrompt = null;
          } catch (_) {}
        }
      });
      return;
    }
    const ua = navigator.userAgent || "";
    const isIos = /iphone|ipad|ipod/i.test(ua);
    const isQuarkLike = /quark|ucbrowser|micromessenger|mqqbrowser|baiduboxapp|weibo/i.test(ua);
    const shareUrl = "https://zyaochen.github.io/xiangxiang/";
    const guideHtml = isIos
      ? "1. 点 Safari 底部中间的 <strong>分享按钮 ⬆️</strong><br>2. 往下滑点 <strong>「添加到主屏幕」➕</strong><br>3. 桌面就会出现想想水彩图标，点开全屏无地址栏、离线也能听故事！"
      : isQuarkLike
        ? "当前浏览器（夸克 / 微信 / QQ 等）<strong>不支持把网页安装成独立 App</strong>。<br><br><strong>推荐装法（全屏真 App）：</strong><br>1. 点下方「复制链接」，用 <strong>Edge、Chrome 或手机自带系统浏览器</strong> 打开<br>2. 点菜单 ⋮ → <strong>「安装应用 / 添加到主屏幕」</strong><br><br><small>若桌面没出现图标，请在手机「设置 → 应用管理 → 浏览器 → 权限」开启「创建桌面快捷方式」。</small>"
        : "1. 点浏览器右上角 <strong>菜单 ⋮</strong><br>2. 点 <strong>「安装应用 / 添加到主屏幕」</strong><br>3. 桌面直接生成独立 App 图标，全屏护眼离线畅玩！<br><br><small>若菜单里没有安装选项（如夸克等浏览器），可复制链接改用 <strong>Edge / Chrome / 手机自带浏览器</strong> 打开，并开启「创建桌面快捷方式」权限。</small>";
    const bg = document.createElement("div");
    bg.className = "xx-gate-backdrop";
    bg.innerHTML = `<div class="xx-gate-dialog" role="dialog" aria-modal="true">
      <h3>📲 把「想想启蒙馆」装到手机桌面</h3>
      <p>${guideHtml}</p>
      <div class="xx-gate-actions">
        ${isIos ? "" : '<button type="button" class="xx-gear-btn" data-xx-inst-copy>📋 复制链接</button>'}
        <button type="button" class="xx-kid-toggle" data-xx-inst-ok>知道啦</button>
      </div>
    </div>`;
    document.body.appendChild(bg);
    const close = () => bg.remove();
    const copyBtn = bg.querySelector("[data-xx-inst-copy]");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const done = () => {
          copyBtn.textContent = "✅ 已复制链接";
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(shareUrl).then(done).catch(() => {
            window.prompt("复制下方链接到 Edge / Chrome / 系统浏览器打开：", shareUrl);
          });
        } else {
          window.prompt("复制下方链接到 Edge / Chrome / 系统浏览器打开：", shareUrl);
        }
      });
    }
    bg.querySelector("[data-xx-inst-ok]").addEventListener("click", close);
    bg.addEventListener("click", (ev) => {
      if (ev.target === bg) close();
    });
  }

  function mountInstallButton() {
    if (isStandalonePwa()) return;
    const mount = () => {
      if (document.getElementById("xx-btn-install-pwa")) return;
      const box =
        document.getElementById("xx-drawer-controls") ||
        document.getElementById("pop-controls") ||
        document.querySelector(".topbar .controls");
      if (!box) return;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.id = "xx-btn-install-pwa";
      btn.className =
        box.id === "pop-controls"
          ? "pill"
          : box.id === "xx-drawer-controls"
            ? "xx-gear-btn"
            : "ctrl-btn";
      btn.textContent = "📲 安装到手机桌面";
      btn.addEventListener("click", openInstallGuide);
      box.appendChild(btn);
    };
    setTimeout(mount, 120);
  }

  function initMobileAppShell() {
    if (!document.body) return;
    // Always wire 1-tap Install button into ⚙️ settings / drawer when not yet standalone
    mountInstallButton();
    // When running inside single-app shell (xiangxiang/app.html), let outer shell own bottom nav
    if (global.self !== global.top) {
      document.body.classList.add("xx-embedded");
      return;
    }
    if (document.querySelector(".xx-bottom-nav")) return;
    const p = location.pathname || "";
    const isLittle = p.includes("/little");
    const isLibrary = p.includes("library.html");
    const is3to6 = p.includes("xiangxiang-3to6") || Boolean(global.STORIES_120);
    const isHubRoot =
      !isLibrary && !isLittle && !is3to6 && (/\/xiangxiang\/?(index\.html)?$/.test(p) || Boolean(document.getElementById("bedtime-radio")));

    const nav = document.createElement("nav");
    nav.className = "xx-bottom-nav";
    nav.setAttribute("aria-label", "手机底部快捷导航");
    const items = [
      { ico: "🏠", lbl: "首页", href: "https://zyaochen.github.io/xiangxiang/", active: isHubRoot },
      { ico: "🐰", lbl: "小绘本", href: "https://zyaochen.github.io/xiangxiang/little/", active: isLittle },
      { ico: "🌙", lbl: "故事馆", href: "https://zyaochen.github.io/xiangxiang-3to6/?tab=library", active: is3to6 },
      { ico: "📚", lbl: "全六馆", href: "https://zyaochen.github.io/xiangxiang/library.html", active: isLibrary || (!isHubRoot && !isLittle && !is3to6) },
    ];
    nav.innerHTML = items
      .map(
        (it) =>
          `<a class="xx-bnav-item${it.active ? " active" : ""}" href="${it.href}"><span class="xx-bnav-ico">${it.ico}</span><span>${it.lbl}</span></a>`
      )
      .join("");
    document.body.appendChild(nav);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initMobileAppShell);
  } else {
    initMobileAppShell();
  }

  global.XXCore = {
    SHARED_KEY,
    EYE_KEY,
    THEME_LABELS,
    FONT_LABELS,
    getShared,
    setShared,
    onSharedChange,
    stageFromDob,
    applyComfort,
    cycleTheme,
    cycleFont,
    readEyeState,
    startEyeTimer,
    initKidMode,
    openParentGate,
    parseDeepLink,
    downloadOfflinePack,
    setMediaSession,
    readAllPassports,
    exportFamilyBackup,
    importFamilyBackup,
    initMinimalChrome,
    openInstallGuide,
  };
})(window);
