/* 想想的自然博物馆 v2.0 · 零广告离线 PWA 交互引擎 */
(function () {
  "use strict";

  const DATA = window.ENCYCLOPEDIA_DATA;
  if (!DATA || !Array.isArray(DATA.entries)) return;

  const ENTRIES = DATA.entries;
  const LOOKALIKES = DATA.lookalikes || [];
  const SCENES = DATA.scenes || [];
  const ECOSYSTEMS = DATA.ecosystems || [];
  const SCENE_LABELS = DATA.sceneLabels || {};
  const SVG_ASSETS = DATA.svgAssets || [];
  const RESTORATION_ASSETS = DATA.restorationAssets || [];
  const BY_ID = Object.fromEntries(ENTRIES.map((e) => [e.id, e]));

  const SHELL_CACHE = "xiangxiang-encyclopedia-shell-v12";
  const MEDIA_CACHE = "xiangxiang-encyclopedia-media-v1";
  const CHUNK_FILES = DATA.chunkFiles || [];
  const loadedChunks = new Set();
  async function ensureEntryDetail(entry) {
    if (!entry || entry.age4 !== undefined || !entry.chunk) return entry;
    if (!loadedChunks.has(entry.chunk)) {
      try {
        const res = await fetch(`./chunks/${entry.chunk}`);
        if (res.ok) {
          const map = await res.json();
          Object.entries(map).forEach(([id, extra]) => {
            if (BY_ID[id]) Object.assign(BY_ID[id], extra);
          });
          loadedChunks.add(entry.chunk);
        }
      } catch (_) {
        /* fallback gracefully if offline and chunk not yet cached */
      }
    }
    return entry;
  }
  const STORAGE_KEY = "xiangxiang_encyclopedia_profile_v1";
  const IDB_NAME = "xiangxiang_encyclopedia_photos_v1";
  const IDB_STORE = "kid_photos";

  const SEASON_META = {
    spring: { label: "🌸 春季", desc: "赏樱花玉兰油菜花、看燕子菜粉蝶与蚕宝宝" },
    summer: { label: "☀️ 夏季", desc: "听蝉鸣蛙叫、赏荷花栀子、看雷雨彩虹与萤火虫" },
    autumn: { label: "🍂 秋季", desc: "捡银杏枫叶、闻桂花、逛菜场吃板栗石榴与红薯" },
    winter: { label: "❄️ 冬季", desc: "赏梅花水仙、认识雪花冰川、看企鹅雪豹与北极熊" },
  };

  function detectCurrentSeason() {
    const m = new Date().getMonth() + 1;
    if (m >= 3 && m <= 5) return "spring";
    if (m >= 6 && m <= 8) return "summer";
    if (m >= 9 && m <= 11) return "autumn";
    return "winter";
  }

  const defaultProfile = () => ({
    child_name: "想想",
    height_cm: 100,
    age_band: "age3",
    spotted_entries: {},
    quiz_done: [],
    eco_done: [],
    night_mode: false,
    sfx_enabled: true,
  });

  function loadProfile() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaultProfile();
      return { ...defaultProfile(), ...JSON.parse(raw) };
    } catch {
      return defaultProfile();
    }
  }

  let profile = loadProfile();
  function saveProfile() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
    } catch {
      // Ignore quota errors on restricted browsing modes
    }
  }

  // ---------- Zero-Asset Web Audio Chimes ----------
  let audioCtx = null;
  function playChime(kind) {
    if (!profile.sfx_enabled) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    try {
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const notes =
        kind === "win"
          ? [523.25, 659.25, 783.99, 1046.5]
          : kind === "stamp"
            ? [587.33, 880]
            : kind === "err"
              ? [260, 220]
              : [660];
      notes.forEach((freq, idx) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = kind === "err" ? "triangle" : "sine";
        osc.frequency.setValueAtTime(freq, now + idx * 0.08);
        gain.gain.setValueAtTime(0.0001, now + idx * 0.08);
        gain.gain.exponentialRampToValueAtTime(0.11, now + idx * 0.08 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.08 + 0.22);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + idx * 0.08);
        osc.stop(now + idx * 0.08 + 0.24);
      });
    } catch {
      // Ignore Web Audio policy errors
    }
  }

  // ---------- Real MP3 Nature Sound Player ----------
  const realAudio = new Audio();
  function stopRealAudio() {
    realAudio.pause();
    realAudio.currentTime = 0;
  }

  // ---------- IndexedDB for Xiangxiang's Own Photos (100% Local) ----------
  function openPhotoDB() {
    return new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error("IndexedDB unavailable"));
        return;
      }
      const req = indexedDB.open(IDB_NAME, 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(IDB_STORE)) {
          db.createObjectStore(IDB_STORE);
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function getKidPhoto(entryId) {
    try {
      const db = await openPhotoDB();
      return await new Promise((resolve) => {
        const tx = db.transaction(IDB_STORE, "readonly");
        const req = tx.objectStore(IDB_STORE).get(entryId);
        req.onsuccess = () => resolve(req.result || null);
        req.onerror = () => resolve(null);
      });
    } catch {
      return null;
    }
  }

  async function getAllKidPhotos() {
    try {
      const db = await openPhotoDB();
      return await new Promise((resolve) => {
        const tx = db.transaction(IDB_STORE, "readonly");
        const store = tx.objectStore(IDB_STORE);
        const out = {};
        const req = store.openCursor();
        req.onsuccess = () => {
          const cursor = req.result;
          if (cursor) {
            out[String(cursor.key)] = cursor.value;
            cursor.continue();
          } else {
            resolve(out);
          }
        };
        req.onerror = () => resolve(out);
      });
    } catch {
      return {};
    }
  }

  async function saveKidPhoto(entryId, dataUrl) {
    const db = await openPhotoDB();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).put(dataUrl, entryId);
      tx.oncomplete = () => resolve(true);
      tx.onerror = () => reject(tx.error);
    });
  }

  async function deleteKidPhoto(entryId) {
    const db = await openPhotoDB();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(IDB_STORE, "readwrite");
      tx.objectStore(IDB_STORE).delete(entryId);
      tx.oncomplete = () => resolve(true);
      tx.onerror = () => reject(tx.error);
    });
  }

  function resizeFileToDataUrl(file, maxW = 640) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("读取图片失败"));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error("图片解码失败"));
        img.onload = () => {
          const scale = Math.min(1, maxW / Math.max(img.width, img.height));
          const canvas = document.createElement("canvas");
          canvas.width = Math.round(img.width * scale);
          canvas.height = Math.round(img.height * scale);
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL("image/jpeg", 0.82));
        };
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  // ---------- Helpers ----------
  function esc(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  // ---------- Gentle Neural Voice + Smart Speech Engine ----------
  let voicePlayer = null;
  let cachedVoices = [];
  let speakSeq = 0;
  function refreshVoices() {
    if (!("speechSynthesis" in window)) return;
    try { cachedVoices = window.speechSynthesis.getVoices() || []; } catch (_) { cachedVoices = []; }
  }
  if ("speechSynthesis" in window) {
    refreshVoices();
    try { window.speechSynthesis.addEventListener("voiceschanged", refreshVoices); } catch (_) {}
  }
  function pickGentleVoice(lang) {
    if (!cachedVoices.length) refreshVoices();
    const pref = (lang || "zh-CN").toLowerCase().slice(0, 2);
    const pool = cachedVoices.filter((v) => (v.lang || "").toLowerCase().startsWith(pref));
    if (!pool.length) return null;
    const ranks = pref === "zh"
      ? [/xiaoxiao/i, /yunxi/i, /tingting.*enhanced|tingting.*premium/i, /ting-?ting/i, /siri/i, /google.*普通话|google.*中文/i]
      : [/jenny/i, /aria/i, /samantha.*enhanced|samantha/i, /siri/i, /google us english/i];
    for (const rx of ranks) {
      const hit = pool.find((v) => rx.test(v.name || ""));
      if (hit) return hit;
    }
    return pool.find((v) => !/compact|novelty|bad|boing|albert/i.test(v.name || "")) || pool[0];
  }
  function playVoiceClip(stem, onEnd = null) {
    if (voicePlayer) { try { voicePlayer.pause(); voicePlayer.currentTime = 0; } catch (_) {} voicePlayer = null; }
    try {
      voicePlayer = new Audio(`./audio/voice/${stem}.mp3`);
      voicePlayer.volume = 0.92;
      if (onEnd) { voicePlayer.onended = onEnd; voicePlayer.onerror = onEnd; }
      voicePlayer.play().catch(() => { if (onEnd) onEnd(); });
    } catch (_) { if (onEnd) onEnd(); }
  }
  function splitChunks(text) {
    const clean = String(text || "").replace(/\s+/g, " ").trim();
    if (!clean) return [];
    const parts = clean.split(/(?<=[。！？!?；;\n])/).map((s) => s.trim()).filter(Boolean);
    const out = [];
    for (const p of parts) {
      if (p.length <= 85) out.push(p);
      else for (let i = 0; i < p.length; i += 80) out.push(p.slice(i, i + 80));
    }
    return out.length ? out : [clean];
  }
  function speakText(text, lang = "zh-CN", rate = 0.88, onEnd = null) {
    speakSeq += 1;
    if (voicePlayer) { try { voicePlayer.pause(); voicePlayer.currentTime = 0; } catch (_) {} voicePlayer = null; }
    if (!("speechSynthesis" in window)) {
      if (onEnd) onEnd();
      return;
    }
    window.speechSynthesis.cancel();
    const chunks = splitChunks(text);
    if (!chunks.length) { if (onEnd) onEnd(); return; }
    const seq = speakSeq;
    const chosen = pickGentleVoice(lang);
    let idx = 0;
    const next = () => {
      if (seq !== speakSeq) return;
      if (idx >= chunks.length) { if (onEnd) onEnd(); return; }
      const u = new SpeechSynthesisUtterance(chunks[idx++]);
      u.lang = lang;
      if (chosen) u.voice = chosen;
      u.rate = rate;
      u.pitch = 1.0;
      u.onend = next;
      u.onerror = next;
      window.speechSynthesis.speak(u);
    };
    next();
  }

  function stopAllAudio() {
    speakSeq += 1;
    if (voicePlayer) { try { voicePlayer.pause(); voicePlayer.currentTime = 0; } catch (_) {} voicePlayer = null; }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    stopRealAudio();
    radioRunning = false;
  }

  function dynamicRatioText(entry) {
    const h = Math.max(70, Math.min(140, Number(profile.height_cm) || 100));
    if (entry.size_mode === "cosmic") {
      return `${entry.size_label}（宏观自然/宇宙尺度）— ${entry.xiangxiang_compare}`;
    }
    const ratio = entry.size_cm / h;
    let ratioLabel = "";
    if (ratio >= 1.8) {
      ratioLabel = `大约相当于 ${ratio.toFixed(1)} 个现在的想想（${h} cm）叠起来！`;
    } else if (ratio >= 0.85) {
      ratioLabel = `差不多和现在的想想（${h} cm）一样高/一样长！`;
    } else if (ratio >= 0.15) {
      ratioLabel = `大约只有现在想想身高的 ${Math.round(ratio * 100)}%！`;
    } else {
      ratioLabel = `比现在想想的小手掌还要迷你得多！`;
    }
    return `${entry.size_label} · ${ratioLabel} ${entry.xiangxiang_compare}`;
  }

  // ---------- 1-Click Full Offline Zoo Cache Pack ----------
  const btnOffline = document.getElementById("btn-offline-pack");
  let offlineBusy = false;
  btnOffline.addEventListener("click", async () => {
    if (offlineBusy) return;
    offlineBusy = true;
    const shellUrls = [
      "./",
      "./index.html",
      "./style.css",
      "./xx_core.css",
      "./xx_core.js",
      "./data-lite.js",
      "./app.js",
      "./manifest.json",
      "./icons/icon-192.png",
      "./icons/apple-touch-icon.png",
    ];
    const mediaUrls = [
      ...CHUNK_FILES,
      ...ENTRIES.map((e) => e.photo),
      ...ENTRIES.filter((e) => e.audio).map((e) => e.audio),
      ...SVG_ASSETS,
      ...RESTORATION_ASSETS,
    ];
    try {
      if (window.XXCore) {
        await window.XXCore.downloadOfflinePack({
          shellCacheName: SHELL_CACHE,
          mediaCacheName: MEDIA_CACHE,
          shellUrls,
          mediaUrls,
          button: btnOffline,
          onDone: () => playChime("win"),
        });
      }
    } finally {
      offlineBusy = false;
    }
  });

  // ---------- Bedtime Screen-Free Radio ----------
  const radioBar = document.getElementById("radio-bar");
  const radioStatus = document.getElementById("radio-status");
  let radioRunning = false;

  document.getElementById("btn-radio-toggle").addEventListener("click", () => {
    radioBar.classList.toggle("open");
  });

  document.getElementById("btn-radio-stop").addEventListener("click", () => {
    stopAllAudio();
    radioStatus.textContent = "电台已暂停，祝小想想好梦 🌙";
  });

  document.getElementById("btn-radio-start").addEventListener("click", () => {
    stopAllAudio();
    const topic = document.getElementById("radio-topic").value;
    const count = Number(document.getElementById("radio-count").value) || 3;
    const pool = topic === "all" ? [...ENTRIES] : ENTRIES.filter((e) => e.volume === topic);
    const playlist = pool.sort(() => Math.random() - 0.5).slice(0, count);
    if (!playlist.length) return;
    radioRunning = true;

    let idx = 0;
    async function playNext() {
      if (!radioRunning) return;
      if (idx >= playlist.length) {
        radioRunning = false;
        radioStatus.textContent = "✨ 今晚的自然电台播完啦，晚安小想想！";
        speakText("今晚的自然小电台播完啦，祝可爱的小想想做个甜甜的梦，晚安。", "zh-CN", 0.85);
        return;
      }
      const e = playlist[idx];
      await ensureEntryDetail(e);
      if (!radioRunning) return;
      radioStatus.textContent = `📻 正在播第 ${idx + 1}/${playlist.length} 条：${e.name}（${e.en}）`;
      if (window.XXCore) {
        window.XXCore.setMediaSession({
          title: `${e.name}（${e.en}）`,
          artist: "想想的自然熄屏电台",
          album: "自然万物大百科",
          onPause: () => stopAllAudio(),
          onNext: () => { if (radioRunning) playNext(); },
        });
      }
      const script = `第 ${idx + 1} 位自然好朋友：${e.name}。${e[profile.age_band] || e.age3}。哇，原来如此：${e.fact_wow}。`;
      idx += 1;
      speakText(script, "zh-CN", 0.86, () => {
        if (radioRunning) setTimeout(playNext, 700);
      });
    }
    playNext();
  });

  // ---------- UI State ----------
  const currentSeason = detectCurrentSeason();
  const state = {
    tab: "explore",
    season: "all",
    scene: "all",
    volume: "all",
    trait: "all",
    audioOnly: false,
    quizMode: "clue",
    query: "",
    lkCategory: "all",
    rulerIds: ["giraffe", "asian-elephant", "giant-panda", "emperor-penguin"],
    ecoIdx: 0,
    ecoProgress: [],
    ecoShuffled: [],
    printMode: "bingo",
    printScene: SCENES[0]?.id || "zoo",
    printFlashVolume: "动物王国",
    printFlashSeed: 0,
    currentModalId: null,
    modalMediaMode: "photo",
    quizCurrent: null,
    quizStreak: 0,
  };

  // ---------- Eye-Care Theme (Day / Sepia / Night), Font Size & SFX ----------
  const btnNight = document.getElementById("btn-night");
  const THEMES = ["day", "sepia", "night"];
  const THEME_LABELS = { day: "☀️ 暖纸", sepia: "📜 暖杏护眼", night: "🌙 柔和暗夜" };
  function currentTheme() {
    if (window.XXCore) return window.XXCore.getShared().theme;
    if (profile.theme_mode && THEMES.includes(profile.theme_mode)) return profile.theme_mode;
    return profile.night_mode ? "night" : "day";
  }
  function applyTheme() {
    const mode = currentTheme();
    document.body.classList.toggle("sepia", mode === "sepia");
    document.body.classList.toggle("night", mode === "night");
    btnNight.textContent = THEME_LABELS[mode];
  }
  btnNight.addEventListener("click", () => {
    const idx = THEMES.indexOf(currentTheme());
    const next = THEMES[(idx + 1) % THEMES.length];
    profile.theme_mode = next;
    profile.night_mode = next === "night";
    saveProfile();
    if (window.XXCore) window.XXCore.setShared({ theme: next });
    applyTheme();
  });
  applyTheme();

  const btnFont = document.getElementById("btn-font-size");
  const FONTS = ["md", "lg", "xl"];
  const FONT_LABELS = { md: "A 标准字", lg: "A+ 大字", xl: "A++ 特大字" };
  function applyFont() {
    const raw = window.XXCore ? window.XXCore.getShared().font : profile.font_size;
    const sz = FONTS.includes(raw) ? raw : "md";
    document.body.classList.toggle("font-lg", sz === "lg");
    document.body.classList.toggle("font-xl", sz === "xl");
    if (btnFont) btnFont.textContent = FONT_LABELS[sz];
  }
  if (btnFont) {
    btnFont.addEventListener("click", () => {
      const cur = window.XXCore ? window.XXCore.getShared().font : profile.font_size;
      const idx = FONTS.indexOf(FONTS.includes(cur) ? cur : "md");
      profile.font_size = FONTS[(idx + 1) % FONTS.length];
      saveProfile();
      if (window.XXCore) window.XXCore.setShared({ font: profile.font_size });
      applyFont();
    });
  }
  applyFont();

  // Tonight 3-min quick pick strip (zero decision fatigue)
  (function renderTonightPick() {
    const box = document.getElementById("tonight-strip");
    if (!box || !ENTRIES.length) return;
    const seasonal = ENTRIES.filter((e) => e.seasons && e.seasons.includes(currentSeason));
    const pool = seasonal.length ? seasonal : ENTRIES;
    const daySeed = Math.floor(Date.now() / 86400000);
    const pick = pool[daySeed % pool.length];
    box.innerHTML = `
      <span>✨ <strong>今晚 3 分钟轻松看</strong>：${esc(pick.name)}（${esc(pick.en)}）${pick.audio ? " · 含真实声音" : ""}</span>
      <span style="display:flex;gap:0.45rem;flex-wrap:wrap;">
        <button id="btn-tonight-open" class="primary-btn" type="button" style="padding:0.34rem 0.78rem;font-size:0.8rem;">立刻打开看 →</button>
        <button id="btn-tonight-quiz" class="pill-btn" type="button" style="padding:0.34rem 0.72rem;font-size:0.8rem;">🐾 听声音猜一题</button>
      </span>`;
    document.getElementById("btn-tonight-open").addEventListener("click", () => openDetailModal(pick.id));
    document.getElementById("btn-tonight-quiz").addEventListener("click", () => {
      switchTab("quiz");
      setQuizMode("audio");
    });
  })();

  // Cross-museum cumulative 15-min eye-rest reminder
  if (window.XXCore) {
    window.XXCore.startEyeTimer({
      pillContainer: document.querySelector(".topbar-actions"),
      tip: "抱想想看看窗外远处 20 秒，或切到「📻 睡前熄屏电台」用耳朵听吧。",
    });
  }

  const btnSfx = document.getElementById("btn-sfx");
  function applySfx() {
    btnSfx.textContent = profile.sfx_enabled ? "🔔 音效：开" : "🔕 音效：关";
  }
  btnSfx.addEventListener("click", () => {
    profile.sfx_enabled = !profile.sfx_enabled;
    saveProfile();
    applySfx();
    if (profile.sfx_enabled) playChime("tap");
  });
  applySfx();

  const ageBtns = [...document.querySelectorAll(".age-pill")];
  function applyAgeUI() {
    ageBtns.forEach((b) => b.classList.toggle("active", b.dataset.age === profile.age_band));
  }
  ageBtns.forEach((b) => {
    b.addEventListener("click", () => {
      profile.age_band = b.dataset.age;
      saveProfile();
      applyAgeUI();
      playChime("tap");
      renderExplore();
      if (state.currentModalId) openDetailModal(state.currentModalId);
    });
  });
  applyAgeUI();

  const heightInput = document.getElementById("height-cm");
  heightInput.value = profile.height_cm;
  heightInput.addEventListener("change", () => {
    const v = Math.max(70, Math.min(140, Number(heightInput.value) || 100));
    profile.height_cm = v;
    heightInput.value = v;
    saveProfile();
    renderRuler();
    if (state.currentModalId) openDetailModal(state.currentModalId);
  });

  // ---------- Tabs ----------
  const tabBtns = [...document.querySelectorAll(".tab-btn")];
  const panels = {
    explore: document.getElementById("panel-explore"),
    ruler: document.getElementById("panel-ruler"),
    lookalikes: document.getElementById("panel-lookalikes"),
    ecosystem: document.getElementById("panel-ecosystem"),
    quiz: document.getElementById("panel-quiz"),
    passport: document.getElementById("panel-passport"),
    print: document.getElementById("panel-print"),
  };

  function switchTab(tab) {
    if (!panels[tab]) tab = "explore";
    state.tab = tab;
    tabBtns.forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    Object.entries(panels).forEach(([k, el]) => el.classList.toggle("active", k === tab));
    if (tab === "ruler") renderRuler();
    if (tab === "lookalikes") renderLookalikes();
    if (tab === "ecosystem") renderEcosystem();
    if (tab === "quiz" && !state.quizCurrent) nextQuizQuestion();
    if (tab === "passport") renderPassport();
    if (tab === "print") renderPrintPreview();
  }
  tabBtns.forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));

  // ---------- TAB 1: Explore + Season Radar ----------
  const ALL_VOLUMES = [...new Set(ENTRIES.map((e) => e.volume))];
  const ALL_TRAITS = [...new Set(ENTRIES.flatMap((e) => e.traits))];
  const ALL_SCENE_KEYS = ["zoo", "park", "market", "aquarium", "dino", "sky", "home"];

  function renderSeasonRadar() {
    const meta = SEASON_META[currentSeason];
    document.getElementById("season-radar-title").textContent = `🌿 当季自然雷达（现在是${meta.label}）`;
    document.getElementById("season-radar-desc").textContent = meta.desc;
    const wrap = document.getElementById("season-chips");
    const opts = [
      ["all", "四季全看"],
      ["spring", "🌸 春季精选"],
      ["summer", "☀️ 夏季精选"],
      ["autumn", "🍂 秋季精选"],
      ["winter", "❄️ 冬季精选"],
    ];
    wrap.innerHTML = opts
      .map(
        ([k, lbl]) =>
          `<button class="chip ${state.season === k ? "active" : ""}" data-season="${k}" type="button">${lbl}</button>`
      )
      .join("");
    wrap.querySelectorAll("[data-season]").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.season = btn.dataset.season;
        renderSeasonRadar();
        renderExplore();
      })
    );
  }

  function buildFilterChips() {
    const scWrap = document.getElementById("scene-chips");
    scWrap.innerHTML = [
      `<button class="chip ${state.scene === "all" ? "active" : ""}" data-scene="all" type="button">全部场景</button>`,
      ...ALL_SCENE_KEYS.map(
        (k) =>
          `<button class="chip ${state.scene === k ? "active" : ""}" data-scene="${k}" type="button">${esc(SCENE_LABELS[k] || k)}</button>`
      ),
    ].join("");
    scWrap.querySelectorAll(".chip").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.scene = btn.dataset.scene;
        buildFilterChips();
        renderExplore();
      })
    );

    const volWrap = document.getElementById("volume-chips");
    volWrap.innerHTML = [
      `<button class="chip ${state.volume === "all" ? "active" : ""}" data-vol="all" type="button">全部分卷</button>`,
      ...ALL_VOLUMES.map(
        (v) =>
          `<button class="chip ${state.volume === v ? "active" : ""}" data-vol="${esc(v)}" type="button">${esc(v)}</button>`
      ),
    ].join("");
    volWrap.querySelectorAll(".chip").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.volume = btn.dataset.vol;
        buildFilterChips();
        renderExplore();
      })
    );

    const trWrap = document.getElementById("trait-chips");
    trWrap.innerHTML = [
      `<button class="chip ${state.trait === "all" ? "active" : ""}" data-trait="all" type="button">不限特征</button>`,
      ...ALL_TRAITS.map(
        (t) =>
          `<button class="chip ${state.trait === t ? "active" : ""}" data-trait="${esc(t)}" type="button">${esc(t)}</button>`
      ),
    ].join("");
    trWrap.querySelectorAll(".chip").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.trait = btn.dataset.trait;
        buildFilterChips();
        renderExplore();
      })
    );
  }

  const btnAudioOnly = document.getElementById("btn-audio-only");
  btnAudioOnly.addEventListener("click", () => {
    state.audioOnly = !state.audioOnly;
    btnAudioOnly.classList.toggle("active", state.audioOnly);
    renderExplore();
  });

  const searchInput = document.getElementById("search-input");
  searchInput.addEventListener("input", () => {
    state.query = searchInput.value.trim().toLowerCase();
    renderExplore();
  });
  document.getElementById("btn-reset-filter").addEventListener("click", () => {
    state.season = "all";
    state.scene = "all";
    state.volume = "all";
    state.trait = "all";
    state.audioOnly = false;
    state.query = "";
    searchInput.value = "";
    btnAudioOnly.classList.remove("active");
    renderSeasonRadar();
    buildFilterChips();
    renderExplore();
  });

  function filteredEntries() {
    return ENTRIES.filter((e) => {
      if (state.season !== "all") {
        // Show seasonal highlights (strictly matched season AND not generic 4-season unless matching)
        const ss = e.seasons || [];
        if (!ss.includes(state.season) || ss.length === 4) return false;
      }
      if (state.scene !== "all" && !e.scenes.includes(state.scene)) return false;
      if (state.volume !== "all" && e.volume !== state.volume) return false;
      if (state.trait !== "all" && !e.traits.includes(state.trait)) return false;
      if (state.audioOnly && !e.audio) return false;
      if (state.query) {
        const hay = `${e.code} ${e.name} ${e.pinyin} ${e.en} ${e.category} ${e.age3} ${e.age4} ${e.fact_wow} ${e.traits.join(" ")}`.toLowerCase();
        if (!hay.includes(state.query)) return false;
      }
      return true;
    });
  }

  function renderExplore() {
    const list = filteredEntries();
    const spottedCount = Object.keys(profile.spotted_entries).length;
    document.getElementById("explore-count").textContent = `当前显示 ${list.length} / ${ENTRIES.length} 个自然词条`;
    document.getElementById("passport-mini-stat").textContent = `🏅 探险护照已点亮 ${spottedCount} / ${ENTRIES.length} 枚印章`;

    const grid = document.getElementById("entry-grid");
    if (!list.length) {
      grid.innerHTML = `<div class="filter-box" style="grid-column:1/-1;text-align:center;">没有找到匹配的词条，点「重置筛选」看看全部 ${ENTRIES.length} 个自然好朋友吧！</div>`;
      return;
    }

    grid.innerHTML = list
      .map((e) => {
        const spotted = Boolean(profile.spotted_entries[e.id]);
        const snippet = e[profile.age_band] || e.age3;
        return `
          <button class="entry-card" data-open="${esc(e.id)}" type="button">
            <div class="entry-thumb-wrap">
              <img class="entry-thumb" src="${esc(e.photo)}" alt="${esc(e.name)}" loading="lazy" width="480" height="360">
              <span class="code-badge">${esc(e.code)}</span>
              ${spotted ? '<span class="stamp-badge">✓ 见过啦</span>' : ""}
              ${e.audio ? '<span class="audio-badge">🔊 真声音</span>' : ""}
              ${e.restoration_img ? '<span class="dino-badge">🎨 博物馆复原</span>' : ""}
            </div>
            <div class="entry-body">
              <div class="entry-title-row">
                <span class="entry-name">${esc(e.name)}</span>
                <span class="entry-pinyin">${esc(e.pinyin)}</span>
              </div>
              <div class="entry-en">${esc(e.en)} · ${esc(e.size_label)}</div>
              <div class="entry-snippet">${esc(snippet)}</div>
            </div>
          </button>`;
      })
      .join("");

    grid.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
  }

  // ---------- Detail Modal ----------
  const modal = document.getElementById("detail-modal");
  const modalTitle = document.getElementById("modal-title");
  const modalSub = document.getElementById("modal-sub");
  const modalBody = document.getElementById("modal-body");
  const btnPlayRealAudio = document.getElementById("btn-play-real-audio");

  function closeModal() {
    stopAllAudio();
    modal.classList.remove("open");
    state.currentModalId = null;
  }
  document.getElementById("btn-close-modal").addEventListener("click", closeModal);
  modal.addEventListener("click", (ev) => {
    if (ev.target === modal) closeModal();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && modal.classList.contains("open")) closeModal();
  });

  document.getElementById("btn-stop-speak").addEventListener("click", stopAllAudio);
  document.getElementById("btn-speak-card").addEventListener("click", () => {
    const e = BY_ID[state.currentModalId];
    if (!e) return;
    stopRealAudio();
    const text = `${e.name}。${e[profile.age_band] || e.age3}。哇，原来如此：${e.fact_wow}。安全小提醒：${e.safety}`;
    speakText(text, "zh-CN", 0.9);
  });
  document.getElementById("btn-speak-en").addEventListener("click", () => {
    const e = BY_ID[state.currentModalId];
    if (!e) return;
    stopRealAudio();
    speakText(`${e.en}. ${e.en}.`, "en-US", 0.8);
  });
  btnPlayRealAudio.addEventListener("click", () => {
    const e = BY_ID[state.currentModalId];
    if (!e || !e.audio) return;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    realAudio.src = e.audio;
    realAudio.currentTime = 0;
    realAudio.play().catch(() => {});
  });

  async function openDetailModal(entryId, keepMediaMode = false) {
    const e = BY_ID[entryId];
    if (!e) return;
    await ensureEntryDetail(e);
    state.currentModalId = entryId;
    if (!keepMediaMode) state.modalMediaMode = "photo";

    modalTitle.textContent = `${e.code} · ${e.name}（${e.pinyin}）`;
    modalSub.textContent = `${e.en} ｜ ${e.volume} · ${e.category}`;
    btnPlayRealAudio.style.display = e.audio ? "inline-flex" : "none";

    const spot = profile.spotted_entries[entryId] || null;
    const kidPhoto = await getKidPhoto(entryId);
    const today = new Date().toISOString().slice(0, 10);

    const showingRest = state.modalMediaMode === "svg" && e.restoration_img;
    const mediaToggleHtml = e.restoration_img
      ? `<div class="media-toggle">
          <button class="chip ${!showingRest ? "active" : ""}" id="btn-mode-photo" type="button">🦴 博物馆化石实拍</button>
          <button class="chip ${showingRest ? "active" : ""}" id="btn-mode-svg" type="button">🎨 活着长啥样（博物馆复原画）</button>
        </div>`
      : "";

    const cl = e.cross_links;
    let crossHtml = "";
    if (cl && ((cl.vocab && cl.vocab.length) || (cl.hanzi && cl.hanzi.length))) {
      const badges = [
        ...(cl.vocab || []).map(
          (v) =>
            `<a class="mini-tag" style="background:#fff;text-decoration:none;color:inherit;" href="https://zyaochen.github.io/xiangxiang-3to6/playground/?tab=words&q=${encodeURIComponent(v.word)}" target="_blank" rel="noopener">🔤 英语 ${esc(v.id)} · ${esc(v.word)}（${esc(v.meaning)}）</a>`
        ),
        ...(cl.hanzi || []).map(
          (h) =>
            `<a class="mini-tag" style="background:#fff;text-decoration:none;color:inherit;" href="https://zyaochen.github.io/xiangxiang-3to6/playground/?tab=hanzi&q=${encodeURIComponent(h.char)}" target="_blank" rel="noopener">🀄 象形字 ${esc(h.id)}「${esc(h.char)}」（${esc(h.pictograph)}）</a>`
        ),
      ].join(" ");
      const firstDeep =
        cl.vocab && cl.vocab.length
          ? `https://zyaochen.github.io/xiangxiang-3to6/playground/?tab=words&q=${encodeURIComponent(cl.vocab[0].word)}`
          : `https://zyaochen.github.io/xiangxiang-3to6/playground/?tab=hanzi&q=${encodeURIComponent(cl.hanzi[0].char)}`;
      crossHtml = `
        <div class="cross-box">
          <strong>📚 姐妹馆《想想的 3–6 岁成长手账》直达联动：</strong>
          <div style="display:flex;flex-wrap:wrap;gap:0.4rem;margin:0.4rem 0;">${badges}</div>
          <a href="${firstDeep}" target="_blank" rel="noopener" style="font-weight:700;color:var(--blue);">直达姐妹馆对应词卡 / 象形字 →</a>
        </div>`;
    }

    modalBody.innerHTML = `
      <div class="modal-hero">
        <div>
          ${mediaToggleHtml}
          <img class="modal-photo" src="${esc(showingRest ? e.restoration_img : e.photo)}" alt="${esc(e.name)}" style="${showingRest ? "aspect-ratio:16/10;object-fit:contain;background:#ffffff;" : ""}">
          <div class="credit-line">
            ${showingRest ? `古生物科学复原画：${esc(e.restoration_credit)}（<a href="${esc(e.restoration_url)}" target="_blank" rel="noopener">原图页面</a>）` : `实拍图源：${esc(e.credit)}（<a href="${esc(e.source_url)}" target="_blank" rel="noopener">原图页面</a>）`}
            ${e.audio ? `<br>🔊 实录音频：${esc(e.audio_credit)}` : ""}
          </div>
        </div>
        <div>
          ${(() => {
            const bands = [
              { key: "age3", label: "👶 3 岁 · 指着看 + 学动作", text: e.age3 },
              { key: "age4", label: "🤔 4 岁 · 神奇为什么", text: e.age4 },
              { key: "age5", label: "🔬 5–6 岁 · 小小科学家", text: e.age5 },
            ];
            const activeBand = bands.find((b) => b.key === profile.age_band) || bands[0];
            const others = bands.filter((b) => b.key !== activeBand.key);
            return `
              <div class="age-box highlight" style="font-size:1.02rem;line-height:1.88;padding:0.95rem 1.05rem;">
                <strong>${activeBand.label}（当前朗读版）：</strong><br>${esc(activeBand.text)}
              </div>
              <details class="other-ages">
                <summary>👀 展开另外两个年龄段怎么讲 ▾</summary>
                ${others
                  .map(
                    (b) => `<div class="age-box" style="margin-bottom:0.45rem;"><strong>${b.label}：</strong>${esc(b.text)}</div>`
                  )
                  .join("")}
              </details>`;
          })()}
        </div>
      </div>

      <div class="info-tile" style="margin-bottom:0.8rem;">
        <strong>📏 和想想比一比：</strong>${esc(dynamicRatioText(e))}
      </div>

      <div class="info-grid">
        <div class="info-tile">
          <strong>🔎 放大镜 3 个特征</strong>
          <ul style="margin:0.35rem 0 0;padding-left:1.15rem;">
            ${e.clues.map((c) => `<li>${esc(c)}</li>`).join("")}
          </ul>
        </div>
        <div class="info-tile">
          <strong>🎵 声音与动作模仿</strong>
          <p style="margin:0.35rem 0 0;">${esc(e.sound_mimic)}</p>
        </div>
        <div class="info-tile">
          <strong>✨ 哇！原来如此</strong>
          <p style="margin:0.35rem 0 0;">${esc(e.fact_wow)}</p>
        </div>
        <div class="info-tile">
          <strong>👀 容易认混的好朋友</strong>
          <p style="margin:0.35rem 0 0;">${esc(e.lookalike_hint)}</p>
        </div>
        <div class="info-tile" style="grid-column:1/-1;">
          <strong>🗺️ 出门真能找到吗：</strong>${esc(e.where_to_find)}
        </div>
      </div>

      ${crossHtml}

      <div class="safety-box">
        <strong>🛡️ 安全红线与文明观察：</strong>${esc(e.safety)}
      </div>

      <div class="quiz-box">
        <strong>🎯 亲子小问答：${esc(e.quiz.q)}</strong>
        <div class="quiz-opts">
          ${e.quiz.options.map((opt, idx) => `<button class="quiz-opt" data-qidx="${idx}" type="button">${"ABC"[idx]}. ${esc(opt)}</button>`).join("")}
        </div>
        <div id="modal-quiz-explain" style="margin-top:0.55rem;font-size:0.85rem;font-weight:700;"></div>
      </div>

      <div class="passport-box">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:0.5rem;">
          <strong>🏅 想想的探险家护照印章（纯本机保存，绝不上传）</strong>
          <button id="btn-toggle-spot" class="${spot ? "pill-btn" : "coral-btn"}" type="button">
            ${spot ? "✓ 已盖章（点此撤销）" : "🌟 亲眼见过！盖章点亮"}
          </button>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:0.5rem;margin-top:0.65rem;">
          <input id="spot-date" class="search-input" type="date" value="${esc(spot?.date || today)}">
          <input id="spot-place" class="search-input" type="text" placeholder="在哪里见到的？（如：动物园、小区花园）" value="${esc(spot?.place || "")}">
          <input id="spot-quote" class="search-input" type="text" placeholder="想想当时说了一句什么可爱的话？" value="${esc(spot?.quote || "")}">
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;margin-top:0.65rem;">
          <button id="btn-save-spot-note" class="pill-btn" type="button">💾 保存足迹笔记</button>
          <label class="pill-btn" style="display:inline-flex;align-items:center;gap:0.3rem;">
            📷 贴上想想自己拍的照片
            <input id="input-kid-photo" type="file" accept="image/*" style="display:none;">
          </label>
          ${kidPhoto ? '<button id="btn-del-kid-photo" class="pill-btn" type="button">🗑️ 移除本地照片</button>' : ""}
        </div>
        ${kidPhoto ? `<img class="kid-photo-preview" src="${kidPhoto}" alt="想想的实拍纪念">` : ""}
      </div>
    `;

    // Dino dual-view toggle
    const bPhoto = document.getElementById("btn-mode-photo");
    const bSvg = document.getElementById("btn-mode-svg");
    if (bPhoto && bSvg) {
      bPhoto.addEventListener("click", () => {
        state.modalMediaMode = "photo";
        openDetailModal(entryId, true);
      });
      bSvg.addEventListener("click", () => {
        state.modalMediaMode = "svg";
        playChime("tap");
        openDetailModal(entryId, true);
      });
    }

    // Quiz bindings
    modalBody.querySelectorAll(".quiz-opt").forEach((btn) => {
      btn.addEventListener("click", () => {
        const picked = Number(btn.dataset.qidx);
        const ok = picked === e.quiz.answer;
        modalBody.querySelectorAll(".quiz-opt").forEach((b, i) => {
          b.classList.remove("correct", "wrong");
          if (i === e.quiz.answer) b.classList.add("correct");
          else if (i === picked) b.classList.add("wrong");
        });
        playChime(ok ? "win" : "err");
        const expEl = document.getElementById("modal-quiz-explain");
        expEl.textContent = (ok ? "🎉 答对啦！" : "💡 差一点点，记住啦：") + e.quiz.explain;
        if (ok && !profile.quiz_done.includes(e.id)) {
          profile.quiz_done.push(e.id);
          saveProfile();
        }
      });
    });

    // Passport bindings
    document.getElementById("btn-toggle-spot").addEventListener("click", () => {
      if (profile.spotted_entries[entryId]) {
        delete profile.spotted_entries[entryId];
      } else {
        playChime("stamp");
        profile.spotted_entries[entryId] = {
          date: document.getElementById("spot-date").value || today,
          place: document.getElementById("spot-place").value.trim() || "实地探索",
          quote: document.getElementById("spot-quote").value.trim(),
        };
      }
      saveProfile();
      renderExplore();
      if (state.tab === "passport") renderPassport();
      openDetailModal(entryId, true);
    });

    document.getElementById("btn-save-spot-note").addEventListener("click", () => {
      playChime("stamp");
      profile.spotted_entries[entryId] = {
        date: document.getElementById("spot-date").value || today,
        place: document.getElementById("spot-place").value.trim() || "实地探索",
        quote: document.getElementById("spot-quote").value.trim(),
      };
      saveProfile();
      renderExplore();
      if (state.tab === "passport") renderPassport();
      openDetailModal(entryId, true);
    });

    document.getElementById("input-kid-photo").addEventListener("change", async (ev) => {
      const file = ev.target.files?.[0];
      if (!file) return;
      try {
        const dataUrl = await resizeFileToDataUrl(file);
        await saveKidPhoto(entryId, dataUrl);
        playChime("win");
        if (!profile.spotted_entries[entryId]) {
          profile.spotted_entries[entryId] = {
            date: document.getElementById("spot-date").value || today,
            place: document.getElementById("spot-place").value.trim() || "想想亲手拍摄",
            quote: document.getElementById("spot-quote").value.trim(),
          };
          saveProfile();
        }
        renderExplore();
        openDetailModal(entryId, true);
      } catch {
        // Ignore broken image uploads
      }
    });

    const delPhotoBtn = document.getElementById("btn-del-kid-photo");
    if (delPhotoBtn) {
      delPhotoBtn.addEventListener("click", async () => {
        await deleteKidPhoto(entryId);
        openDetailModal(entryId, true);
      });
    }

    modal.classList.add("open");
  }

  document.getElementById("btn-random").addEventListener("click", () => {
    playChime("tap");
    const pick = ENTRIES[Math.floor(Math.random() * ENTRIES.length)];
    openDetailModal(pick.id);
  });

  // ---------- TAB 2: Height Ruler ----------
  const RULER_PRESETS = [
    { label: "🦒 动物园大明星", ids: ["giraffe", "asian-elephant", "giant-panda", "emperor-penguin"] },
    { label: "🐼 中国国宝队", ids: ["giant-panda", "snow-leopard", "milu-deer", "red-panda"] },
    { label: "🦕 恐龙巨无霸", ids: ["brachiosaurus", "tyrannosaurus-rex", "triceratops", "velociraptor"] },
    { label: "🐋 江河与海洋", ids: ["blue-whale", "orca", "yangtze-finless-porpoise", "green-sea-turtle"] },
    { label: "🐿️ 小巧萌物", ids: ["domestic-cat", "hedgehog", "red-squirrel", "garden-snail"] },
    { label: "🚒 酷炫大机械", ids: ["high-speed-rail", "fire-engine", "excavator", "elevator"] },
  ];

  const humanEntries = ENTRIES.filter((e) => e.size_mode === "human");
  const rulerSel = document.getElementById("ruler-add-select");
  rulerSel.innerHTML = humanEntries
    .map((e) => `<option value="${esc(e.id)}">${esc(e.code)} ${esc(e.name)}（${esc(e.size_label)}）</option>`)
    .join("");

  document.getElementById("ruler-add-btn").addEventListener("click", () => {
    const id = rulerSel.value;
    if (!id) return;
    if (!state.rulerIds.includes(id)) {
      state.rulerIds = [...state.rulerIds.slice(-3), id];
      playChime("tap");
      renderRuler();
    }
  });

  function renderRuler() {
    const presetWrap = document.getElementById("ruler-presets");
    presetWrap.innerHTML = RULER_PRESETS.map(
      (p, idx) => `<button class="chip" data-rpreset="${idx}" type="button">${esc(p.label)}</button>`
    ).join("");
    presetWrap.querySelectorAll("[data-rpreset]").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.rulerIds = [...RULER_PRESETS[Number(btn.dataset.rpreset)].ids];
        playChime("tap");
        renderRuler();
      })
    );

    const kidH = Math.max(70, Math.min(140, Number(profile.height_cm) || 100));
    document.getElementById("ruler-kid-h").textContent = String(kidH);

    const items = [
      { id: "__kid__", name: "想想", cm: kidH, label: `${kidH} cm`, isKid: true },
      ...state.rulerIds
        .map((id) => BY_ID[id])
        .filter(Boolean)
        .map((e) => ({ id: e.id, name: e.name, cm: e.size_cm, label: e.size_label, photo: e.photo, isKid: false, entry: e })),
    ];

    const maxCm = Math.max(...items.map((x) => x.cm), kidH);
    const barsEl = document.getElementById("ruler-bars");
    barsEl.innerHTML = items
      .map((it) => {
        const px = Math.max(26, Math.round((it.cm / maxCm) * 230));
        return `
          <div class="ruler-col">
            ${
              it.isKid
                ? '<div style="font-size:2rem;line-height:1;">👧</div>'
                : `<img class="ruler-thumb" src="${esc(it.photo)}" alt="${esc(it.name)}" data-open="${esc(it.id)}" style="cursor:pointer;">`
            }
            <div class="ruler-bar ${it.isKid ? "kid" : ""}" style="height:${px}px;">
              <span>${esc(it.label)}</span>
            </div>
            <strong style="font-size:0.88rem;">${esc(it.name)}</strong>
          </div>`;
      })
      .join("");

    barsEl.querySelectorAll("[data-open]").forEach((img) =>
      img.addEventListener("click", () => openDetailModal(img.dataset.open))
    );

    document.getElementById("ruler-notes").innerHTML = items
      .filter((x) => !x.isKid)
      .map((x) => `<p style="margin:0.35rem 0;">• <strong>${esc(x.name)}</strong>：${esc(dynamicRatioText(x.entry))}</p>`)
      .join("");
  }

  // ---------- TAB 3: Lookalikes ----------
  const LK_CATS = ["all", ...new Set(LOOKALIKES.map((x) => x.category))];
  function renderLookalikes() {
    const chips = document.getElementById("lk-cat-chips");
    chips.innerHTML = LK_CATS.map(
      (cat) =>
        `<button class="chip ${state.lkCategory === cat ? "active" : ""}" data-lkcat="${esc(cat)}" type="button">${cat === "all" ? "全部 24 对" : esc(cat)}</button>`
    ).join("");
    chips.querySelectorAll("[data-lkcat]").forEach((b) =>
      b.addEventListener("click", () => {
        state.lkCategory = b.dataset.lkcat;
        renderLookalikes();
      })
    );

    const list = state.lkCategory === "all" ? LOOKALIKES : LOOKALIKES.filter((x) => x.category === state.lkCategory);
    const grid = document.getElementById("lk-grid");
    grid.innerHTML = list
      .map((lk) => {
        const lE = BY_ID[lk.left_id];
        const rE = BY_ID[lk.right_id];
        return `
          <article class="lk-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
              <h3 style="margin:0;font-size:1.05rem;">${esc(lk.id)} · ${esc(lk.title)}</h3>
              <span class="mini-tag">${esc(lk.category)}</span>
            </div>
            <div class="lk-photos">
              <div class="lk-side">
                <img src="${esc(lE.photo)}" alt="${esc(lk.left_name)}" data-open="${esc(lk.left_id)}" style="cursor:pointer;" loading="lazy">
                <div style="font-weight:800;font-size:0.86rem;margin-top:0.25rem;">左：${esc(lk.left_name)}</div>
                <ul style="margin:0.25rem 0 0;padding-left:1rem;font-size:0.78rem;color:var(--muted);">
                  ${lk.left_clues.map((c) => `<li>${esc(c)}</li>`).join("")}
                </ul>
              </div>
              <div class="lk-side">
                <img src="${esc(rE.photo)}" alt="${esc(lk.right_name)}" data-open="${esc(lk.right_id)}" style="cursor:pointer;" loading="lazy">
                <div style="font-weight:800;font-size:0.86rem;margin-top:0.25rem;">右：${esc(lk.right_name)}</div>
                <ul style="margin:0.25rem 0 0;padding-left:1rem;font-size:0.78rem;color:var(--muted);">
                  ${lk.right_clues.map((c) => `<li>${esc(c)}</li>`).join("")}
                </ul>
              </div>
            </div>
            <div class="lk-trick">✨ 一秒口诀：${esc(lk.one_second_trick)}</div>
            <p style="font-size:0.82rem;margin:0 0 0.55rem;color:var(--muted);">💬 ${esc(lk.kid_dialogue)}</p>
            <div style="background:var(--surface);border-radius:11px;padding:0.55rem 0.7rem;font-size:0.82rem;">
              <strong>考考想想：</strong>${esc(lk.quiz_q)}
              <div style="display:flex;gap:0.45rem;margin-top:0.45rem;">
                <button class="pill-btn lk-ans" data-lk="${esc(lk.id)}" data-pick="left" type="button">选左：${esc(lk.left_name)}</button>
                <button class="pill-btn lk-ans" data-lk="${esc(lk.id)}" data-pick="right" type="button">选右：${esc(lk.right_name)}</button>
              </div>
              <div class="lk-fb" data-lkfb="${esc(lk.id)}" style="margin-top:0.4rem;font-weight:700;"></div>
            </div>
          </article>`;
      })
      .join("");

    grid.querySelectorAll("[data-open]").forEach((img) =>
      img.addEventListener("click", () => openDetailModal(img.dataset.open))
    );
    grid.querySelectorAll(".lk-ans").forEach((btn) =>
      btn.addEventListener("click", () => {
        const lk = LOOKALIKES.find((x) => x.id === btn.dataset.lk);
        const fb = grid.querySelector(`[data-lkfb="${lk.id}"]`);
        const ok = btn.dataset.pick === lk.quiz_answer;
        playChime(ok ? "win" : "err");
        fb.textContent = (ok ? "🎉 慧眼如炬！" : "💡 再看一眼口诀哦：") + lk.quiz_explain;
        fb.style.color = ok ? "var(--accent)" : "var(--coral)";
      })
    );
  }

  // ---------- TAB 4: Ecosystem Sequence Puzzle ----------
  function initEcoLevel(idx) {
    state.ecoIdx = idx;
    const eco = ECOSYSTEMS[idx];
    state.ecoProgress = [];
    state.ecoShuffled = eco.steps
      .map((s, i) => ({ ...s, origIdx: i }))
      .sort(() => Math.random() - 0.5);
    renderEcosystem();
  }

  function renderEcosystem() {
    if (!ECOSYSTEMS.length) return;
    if (!state.ecoShuffled.length) {
      initEcoLevel(0);
      return;
    }
    const chips = document.getElementById("eco-level-chips");
    chips.innerHTML = ECOSYSTEMS.map((eco, i) => {
      const done = (profile.eco_done || []).includes(eco.id);
      return `<button class="chip ${state.ecoIdx === i ? "active" : ""}" data-eco="${i}" type="button">${esc(eco.title)}${done ? " ✓" : ""}</button>`;
    }).join("");
    chips.querySelectorAll("[data-eco]").forEach((b) =>
      b.addEventListener("click", () => initEcoLevel(Number(b.dataset.eco)))
    );

    const eco = ECOSYSTEMS[state.ecoIdx];
    const done = state.ecoProgress.length === eco.steps.length;
    const stage = document.getElementById("eco-stage");
    stage.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
        <div>
          <h2 style="margin:0;font-size:1.2rem;">${esc(eco.title)}</h2>
          <p style="margin:0.25rem 0 0;font-size:0.86rem;color:var(--muted);">${esc(eco.subtitle)}</p>
        </div>
        <button id="btn-eco-reset" class="pill-btn" type="button">🔄 重新排</button>
      </div>

      <div class="eco-slots">
        ${eco.steps
          .map((st, idx) => {
            const filled = idx < state.ecoProgress.length;
            const ent = BY_ID[st.entry_id];
            return `
              <div class="eco-slot ${filled ? "filled" : ""}">
                <strong>第 ${idx + 1} 步</strong>
                ${
                  filled
                    ? `<img src="${esc(ent.photo)}" alt="${esc(ent.name)}"><span>${esc(st.label)}</span>`
                    : `<span style="color:var(--muted);">点下面选出第 ${idx + 1} 步</span>`
                }
              </div>`;
          })
          .join("")}
      </div>

      ${
        done
          ? `<div class="quiz-box" style="text-align:center;">
              <strong style="font-size:1rem;">🎉 闯关成功！自然小科学家真厉害！</strong>
              <p style="margin:0.4rem 0 0.7rem;">${esc(eco.explain)}</p>
              <button id="btn-eco-next" class="primary-btn" type="button">玩下一关 →</button>
            </div>`
          : `<div class="eco-choices">
              ${state.ecoShuffled
                .map((ch) => {
                  const used = state.ecoProgress.includes(ch.origIdx);
                  const ent = BY_ID[ch.entry_id];
                  return `
                    <button class="eco-choice ${used ? "used" : ""}" data-pick-orig="${ch.origIdx}" type="button">
                      <img src="${esc(ent.photo)}" alt="${esc(ent.name)}">
                      <strong>${esc(ent.name)}</strong>
                      <span style="color:var(--muted);font-size:0.76rem;">${esc(ch.label.replace(/^[①②③④⑤第\d颗\s·]+/, ""))}</span>
                    </button>`;
                })
                .join("")}
            </div>
            <div id="eco-hint" style="margin-top:0.65rem;font-size:0.86rem;font-weight:700;color:var(--coral);"></div>`
      }
    `;

    document.getElementById("btn-eco-reset").addEventListener("click", () => initEcoLevel(state.ecoIdx));
    const nextBtn = document.getElementById("btn-eco-next");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => initEcoLevel((state.ecoIdx + 1) % ECOSYSTEMS.length));
    }

    stage.querySelectorAll("[data-pick-orig]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const picked = Number(btn.dataset.pickOrig);
        const expected = state.ecoProgress.length;
        if (picked === expected) {
          state.ecoProgress.push(picked);
          const finished = state.ecoProgress.length === eco.steps.length;
          playChime(finished ? "win" : "stamp");
          if (finished) {
            if (!profile.eco_done) profile.eco_done = [];
            if (!profile.eco_done.includes(eco.id)) {
              profile.eco_done.push(eco.id);
              saveProfile();
            }
            speakText(`太棒啦！${eco.explain}`, "zh-CN", 0.9);
          }
          renderEcosystem();
        } else {
          playChime("err");
          btn.classList.add("shake");
          const hint = document.getElementById("eco-hint");
          if (hint) hint.textContent = `💡 再想想哦：第 ${expected + 1} 步应该是「${eco.steps[expected].label.split("（")[0]}」相关的那一位！`;
          setTimeout(() => btn.classList.remove("shake"), 500);
        }
      })
    );
  }

  // ---------- TAB 5: Quiz Game (Clue Mode + Real Audio Mode) ----------
  const quizScope = document.getElementById("quiz-scope");
  const btnQuizModeClue = document.getElementById("btn-quiz-mode-clue");
  const btnQuizModeAudio = document.getElementById("btn-quiz-mode-audio");
  const btnQuizSpeak = document.getElementById("btn-quiz-speak");
  const AUDIO_ENTRIES = ENTRIES.filter((e) => Boolean(e.audio));

  function playQuizRealAudio() {
    if (!state.quizCurrent || !state.quizCurrent.target.audio) return;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    realAudio.src = state.quizCurrent.target.audio;
    realAudio.currentTime = 0;
    realAudio.play().catch(() => {});
  }

  function setQuizMode(mode) {
    state.quizMode = mode === "audio" ? "audio" : "clue";
    stopAllAudio();
    btnQuizModeClue.classList.toggle("active", state.quizMode === "clue");
    btnQuizModeAudio.classList.toggle("active", state.quizMode === "audio");
    btnQuizSpeak.textContent = state.quizMode === "audio" ? "🔊 再听真声音" : "🔊 读线索";
    nextQuizQuestion();
  }
  btnQuizModeClue.addEventListener("click", () => setQuizMode("clue"));
  btnQuizModeAudio.addEventListener("click", () => setQuizMode("audio"));

  function nextQuizQuestion() {
    stopAllAudio();
    const scope = quizScope.value;
    const isAudio = state.quizMode === "audio";
    let pool = isAudio
      ? scope === "all"
        ? AUDIO_ENTRIES
        : AUDIO_ENTRIES.filter((e) => e.volume === scope)
      : scope === "all"
        ? ENTRIES
        : ENTRIES.filter((e) => e.volume === scope);
    let fallbackNote = "";
    if (isAudio && pool.length < 3) {
      pool = AUDIO_ENTRIES;
      fallbackNote = "（该分卷真声音不足 3 条，已自动切到全部 60 段真声音题库）";
    }
    const target = pool[Math.floor(Math.random() * pool.length)];
    const distractors = [];
    const sameCat = pool.filter((e) => e.id !== target.id && e.category === target.category);
    const otherPool = pool.filter((e) => e.id !== target.id && e.category !== target.category);
    const pickPool = [...sameCat.sort(() => Math.random() - 0.5), ...otherPool.sort(() => Math.random() - 0.5)];
    while (distractors.length < 2 && pickPool.length) {
      distractors.push(pickPool.shift());
    }
    const opts = [target, ...distractors].sort(() => Math.random() - 0.5);
    state.quizCurrent = { target, opts, answered: false };

    document.getElementById("quiz-score-line").textContent = `当前连对：${state.quizStreak} 题 ｜ 累计答对不同词条：${profile.quiz_done.length} / ${ENTRIES.length} ${fallbackNote}`;
    const clueBox = document.getElementById("quiz-clue-box");
    if (isAudio) {
      clueBox.innerHTML = `
        <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0.75rem;">
          <div>
            <div style="font-size:1rem;font-weight:800;margin-bottom:0.25rem;">🐾 竖起小耳朵！听听这段真实声音，猜猜是谁？</div>
            <div style="font-size:0.84rem;color:var(--muted);">范围提示：${esc(target.volume)} · ${esc(target.category)}（点击右边大按钮可随时重听）</div>
          </div>
          <button id="btn-quiz-play-audio" class="coral-btn" type="button" style="font-size:0.95rem;padding:0.65rem 1.15rem;">🔊 播放 / 再听一遍真声音</button>
        </div>
      `;
      document.getElementById("btn-quiz-play-audio").addEventListener("click", playQuizRealAudio);
      playQuizRealAudio();
    } else {
      clueBox.innerHTML = `
        <div style="font-size:0.95rem;font-weight:800;margin-bottom:0.4rem;">🔎 听线索，点出正确的小伙伴：</div>
        <ul style="margin:0;padding-left:1.2rem;">
          ${target.clues.map((c) => `<li>${esc(c)}</li>`).join("")}
        </ul>
        <div style="margin-top:0.45rem;font-size:0.86rem;"><strong>提示：</strong>${esc(target.sound_mimic)}</div>
      `;
    }
    document.getElementById("quiz-feedback").textContent = "";

    const optsEl = document.getElementById("quiz-options");
    optsEl.innerHTML = opts
      .map(
        (o) => `
          <button class="game-opt" data-qid="${esc(o.id)}" type="button">
            <img src="${esc(o.photo)}" alt="${esc(o.name)}">
            <strong>${esc(o.name)}</strong>
            <span style="font-size:0.78rem;color:var(--muted);">${esc(o.en)}</span>
          </button>`
      )
      .join("");

    optsEl.querySelectorAll(".game-opt").forEach((btn) =>
      btn.addEventListener("click", () => {
        if (state.quizCurrent.answered) return;
        const picked = btn.dataset.qid;
        const ok = picked === target.id;
        state.quizCurrent.answered = true;
        stopRealAudio();
        optsEl.querySelectorAll(".game-opt").forEach((b) => {
          if (b.dataset.qid === target.id) b.classList.add("correct");
          else if (b.dataset.qid === picked) b.classList.add("wrong");
        });
        playChime(ok ? "win" : "err");
        if (ok) {
          state.quizStreak += 1;
          if (!profile.quiz_done.includes(target.id)) {
            profile.quiz_done.push(target.id);
            saveProfile();
          }
          const msg = `🎉 太棒啦，就是 ${target.name}！${target.fact_wow}`;
          document.getElementById("quiz-feedback").textContent = msg;
          playVoiceClip("praise");
        } else {
          state.quizStreak = 0;
          document.getElementById("quiz-feedback").textContent = `💡 这是 ${target.name}（${target.en}）哦！${target.fact_wow}`;
          playVoiceClip("try_again");
        }
        document.getElementById("quiz-score-line").textContent = `当前连对：${state.quizStreak} 题 ｜ 累计答对不同词条：${profile.quiz_done.length} / ${ENTRIES.length}`;
      })
    );
  }
  quizScope.addEventListener("change", nextQuizQuestion);
  document.getElementById("btn-quiz-next").addEventListener("click", nextQuizQuestion);
  btnQuizSpeak.addEventListener("click", () => {
    if (!state.quizCurrent) return;
    if (state.quizMode === "audio") {
      playQuizRealAudio();
      return;
    }
    const t = state.quizCurrent.target;
    speakText(`猜猜我是谁？第一条线索：${t.clues[0]}。第二条线索：${t.clues[1]}。声音和动作提示：${t.sound_mimic}`, "zh-CN", 0.88);
  });

  // ---------- TAB 6: Explorer Passport (with Full Photo Backup) ----------
  async function renderPassport() {
    const progEl = document.getElementById("passport-scene-progress");
    progEl.innerHTML = SCENES.map((sc) => {
      const total = ENTRIES.filter((e) => e.scenes.includes(sc.id)).length;
      const done = ENTRIES.filter((e) => e.scenes.includes(sc.id) && profile.spotted_entries[e.id]).length;
      const pct = total ? Math.round((done / total) * 100) : 0;
      return `
        <div class="info-tile">
          <div style="font-weight:800;">${esc(sc.emoji)} ${esc(sc.title)}</div>
          <div style="font-size:0.8rem;color:var(--muted);margin:0.2rem 0;">已点亮 ${done} / ${total}（${pct}%）</div>
          <div style="height:8px;border-radius:99px;background:var(--border);overflow:hidden;">
            <div style="width:${pct}%;height:100%;background:var(--accent);"></div>
          </div>
        </div>`;
    }).join("");

    const spottedIds = Object.keys(profile.spotted_entries);
    const listEl = document.getElementById("passport-list");
    if (!spottedIds.length) {
      listEl.innerHTML = `<div class="filter-box" style="grid-column:1/-1;text-align:center;">还没有盖章记录哦！去动物园、公园或菜市场亲眼见到某个小伙伴后，点开它的图鉴点击「亲眼见过！盖章点亮」吧 🌟</div>`;
      return;
    }

    const cards = await Promise.all(
      spottedIds.map(async (id) => {
        const e = BY_ID[id];
        if (!e) return "";
        const rec = profile.spotted_entries[id];
        const kidPhoto = await getKidPhoto(id);
        return `
          <button class="entry-card" data-open="${esc(id)}" type="button">
            <div class="entry-thumb-wrap">
              <img class="entry-thumb" src="${kidPhoto || esc(e.photo)}" alt="${esc(e.name)}" loading="lazy">
              <span class="stamp-badge">${kidPhoto ? "📷 想想实拍" : "✓ 已盖章"}</span>
            </div>
            <div class="entry-body">
              <div class="entry-name">${esc(e.name)}（${esc(e.en)}）</div>
              <div style="font-size:0.78rem;color:var(--accent);font-weight:700;">📅 ${esc(rec.date)} · 📍 ${esc(rec.place)}</div>
              ${rec.quote ? `<div class="entry-snippet">「${esc(rec.quote)}」</div>` : ""}
            </div>
          </button>`;
      })
    );
    listEl.innerHTML = cards.join("");
    listEl.querySelectorAll("[data-open]").forEach((btn) =>
      btn.addEventListener("click", () => openDetailModal(btn.dataset.open))
    );
  }

  document.getElementById("btn-export-passport").addEventListener("click", async () => {
    const kidPhotos = await getAllKidPhotos();
    const bundle = { version: "2.0", profile, kid_photos: kidPhotos };
    const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `xiangxiang-passport-full-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
    playChime("stamp");
  });

  document.getElementById("input-import-passport").addEventListener("change", (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const imported = JSON.parse(String(reader.result));
        if (imported && typeof imported === "object") {
          const profData = imported.profile && typeof imported.profile === "object" ? imported.profile : imported;
          profile = { ...defaultProfile(), ...profData };
          saveProfile();
          if (imported.kid_photos && typeof imported.kid_photos === "object") {
            for (const [k, dataUrl] of Object.entries(imported.kid_photos)) {
              if (typeof dataUrl === "string" && dataUrl.startsWith("data:image/")) {
                await saveKidPhoto(k, dataUrl);
              }
            }
          }
          playChime("win");
          applyNight();
          applySfx();
          applyAgeUI();
          heightInput.value = profile.height_cm;
          renderExplore();
          renderPassport();
        }
      } catch {
        // Ignore malformed backup JSON
      }
    };
    reader.readAsText(file);
  });

  // ---------- TAB 7: A4 Print Center (4 Modes) ----------
  const printModeBtns = [...document.querySelectorAll("[data-print-mode]")];
  const printSceneSel = document.getElementById("print-scene-select");
  const printFlashSel = document.getElementById("print-flash-volume");

  printSceneSel.innerHTML = SCENES.map((s) => `<option value="${esc(s.id)}">${esc(s.emoji)} ${esc(s.title)}</option>`).join("");
  printFlashSel.innerHTML = ALL_VOLUMES.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("");

  printModeBtns.forEach((b) =>
    b.addEventListener("click", () => {
      state.printMode = b.dataset.printMode;
      printModeBtns.forEach((x) => x.classList.toggle("active", x.dataset.printMode === state.printMode));
      document.getElementById("print-bingo-controls").style.display = state.printMode === "bingo" ? "flex" : "none";
      document.getElementById("print-flash-controls").style.display = state.printMode === "flash" ? "flex" : "none";
      document.getElementById("print-extra-controls").style.display =
        state.printMode === "wall" || state.printMode === "leaf" ? "flex" : "none";
      renderPrintPreview();
    })
  );
  printSceneSel.addEventListener("change", () => {
    state.printScene = printSceneSel.value;
    renderPrintPreview();
  });
  printFlashSel.addEventListener("change", () => {
    state.printFlashVolume = printFlashSel.value;
    state.printFlashSeed = 0;
    renderPrintPreview();
  });
  document.getElementById("btn-shuffle-flash").addEventListener("click", () => {
    state.printFlashSeed += 1;
    renderPrintPreview();
  });
  document.getElementById("btn-do-print").addEventListener("click", () => window.print());
  document.getElementById("btn-do-print-2").addEventListener("click", () => window.print());
  document.getElementById("btn-do-print-3").addEventListener("click", () => window.print());

  async function renderPrintPreview() {
    const el = document.getElementById("print-preview");
    if (state.printMode === "bingo") {
      const sc = SCENES.find((s) => s.id === state.printScene) || SCENES[0];
      el.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px dashed #94a3b8;padding-bottom:0.6rem;">
          <h2 style="margin:0;font-size:1.35rem;">${esc(sc.emoji)} 想想的「${esc(sc.title)}」3×3 寻宝 Bingo 卡</h2>
          <span style="font-size:0.85rem;">探险日期：____ 年 __ 月 __ 日</span>
        </div>
        <p style="font-size:0.86rem;margin:0.6rem 0 0.4rem;"><strong>玩法：</strong>亲眼找到一个就在格子里画一颗星星 ★ 或打勾 ✓；连成横、竖或斜着 3 格就是「自然小探险家」！</p>
        <p style="font-size:0.82rem;margin:0 0 0.8rem;color:#475569;"><strong>🎒 小背包准备：</strong>${esc(sc.packing_list.join(" · "))}</p>
        <div class="bingo-grid">
          ${sc.bingo_items
            .map(
              (item, i) => `
              <div class="bingo-cell">
                <div style="font-weight:800;color:#1f6e4a;">第 ${i + 1} 格</div>
                <div>${esc(item)}</div>
                <div style="text-align:right;font-size:0.8rem;color:#64748b;">找到啦 □</div>
              </div>`
            )
            .join("")}
        </div>
        <div style="border:1.5px solid #dc2626;background:#fef2f2;border-radius:10px;padding:0.6rem 0.8rem;font-size:0.82rem;">
          <strong>🛡️ 安全红线提醒：</strong>${esc(sc.safety_tip)}
        </div>
        <p style="font-size:0.8rem;color:#475569;margin:0.65rem 0 0;">💬 爸妈启发金句：${esc(sc.parent_prompt)}</p>
      `;
    } else if (state.printMode === "flash") {
      const pool = ENTRIES.filter((e) => e.volume === state.printFlashVolume);
      const offset = (state.printFlashSeed * 9) % Math.max(1, pool.length);
      const picked = [];
      for (let i = 0; i < Math.min(9, pool.length); i++) {
        picked.push(pool[(offset + i) % pool.length]);
      }
      el.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px dashed #94a3b8;padding-bottom:0.5rem;">
          <h2 style="margin:0;font-size:1.25rem;">🃏 想想的自然科普闪卡 · ${esc(state.printFlashVolume)}（沿虚线剪开）</h2>
          <span style="font-size:0.8rem;">无屏随身带 · 保护小眼睛</span>
        </div>
        <div class="flash-grid">
          ${picked
            .map(
              (e) => `
              <div class="flash-card">
                <img src="${esc(e.photo)}" alt="${esc(e.name)}">
                <div style="font-weight:800;font-size:0.95rem;margin-top:0.35rem;">${esc(e.name)} <span style="font-weight:500;font-size:0.75rem;color:#64748b;">${esc(e.pinyin)}</span></div>
                <div style="font-size:0.74rem;color:#1f6e4a;font-weight:700;">${esc(e.en)} · ${esc(e.size_label)}</div>
                <div style="font-size:0.76rem;margin-top:0.25rem;line-height:1.45;">${esc(e.age3)}</div>
              </div>`
            )
            .join("")}
        </div>
      `;
    } else if (state.printMode === "wall") {
      const spottedIds = Object.keys(profile.spotted_entries);
      const kidPhotos = await getAllKidPhotos();
      const showIds = spottedIds.length ? spottedIds.slice(0, 6) : ["giant-panda", "giraffe", "ginkgo", "sunflower"];
      el.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px dashed #94a3b8;padding-bottom:0.55rem;">
          <h2 style="margin:0;font-size:1.3rem;">🖼️ 想想的自然探险纪念照片墙</h2>
          <span style="font-size:0.82rem;">${spottedIds.length ? `已收录 ${spottedIds.length} 枚真实足迹` : "示例预览：在探险护照盖章贴照后会自动替换成想想的真照片！"}</span>
        </div>
        <div class="polaroid-grid">
          ${showIds
            .map((id) => {
              const e = BY_ID[id];
              if (!e) return "";
              const rec = profile.spotted_entries[id] || { date: "____-__-__", place: "等你出门打卡！", quote: e.age3 };
              const imgSrc = kidPhotos[id] || e.photo;
              return `
                <div class="polaroid-card">
                  <img src="${imgSrc}" alt="${esc(e.name)}">
                  <div style="font-weight:800;font-size:1rem;margin-top:0.45rem;">${esc(e.name)} · ${esc(e.en)}</div>
                  <div style="font-size:0.78rem;color:#1f6e4a;font-weight:700;">📅 ${esc(rec.date)} ｜ 📍 ${esc(rec.place)}</div>
                  <div style="font-size:0.82rem;color:#334155;margin-top:0.25rem;">「${esc(rec.quote || "今天亲眼见到它真开心！")}」</div>
                </div>`;
            })
            .join("")}
        </div>
      `;
    } else {
      el.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px dashed #94a3b8;padding-bottom:0.55rem;">
          <h2 style="margin:0;font-size:1.3rem;">🍂 想想的小区树叶拓印收集页</h2>
          <span style="font-size:0.82rem;">日期：____ 年 __ 月 __ 日 · 地点：____________</span>
        </div>
        <p style="font-size:0.84rem;margin:0.5rem 0 0.8rem;"><strong>无屏玩法：</strong>只捡掉在地上的落叶（不采活枝、不碰夹竹桃！），把叶子叶脉朝上垫在这张纸背面，用蜡笔侧面轻轻来回涂抹，叶脉花纹就会神奇浮现！</p>
        <div class="leaf-grid">
          ${[1, 2, 3, 4]
            .map(
              (n) => `
              <div class="leaf-box">
                <div style="font-weight:800;color:#1f6e4a;">第 ${n} 片落叶拓印区</div>
                <div style="font-size:0.78rem;color:#64748b;">
                  形状：□ 小扇子(银杏) □ 小手掌(枫/梧桐) □ 细长条(柳) □ 针状(松) □ 其他<br>
                  颜色：________ ｜ 猜猜它是谁的叶子：____________
                </div>
              </div>`
            )
            .join("")}
        </div>
      `;
    }
  }

  // ---------- Boot ----------
  renderSeasonRadar();
  buildFilterChips();
  renderExplore();
  if (window.XXCore) {
    window.XXCore.initKidMode({ container: document.querySelector(".topbar-actions") });
    window.XXCore.initMinimalChrome({ slug: "encyclopedia", primaryTabs: ["explore", "quiz", "ruler"] });
    const dl = window.XXCore.parseDeepLink();
    if (dl.tab && document.querySelector(`.tab-btn[data-tab="${dl.tab}"]`)) {
      switchTab(dl.tab);
      if (dl.tab === "quiz" && dl.mode === "audio") {
        setQuizMode("audio");
      }
    }
    if (dl.radio && radioBar) {
      radioBar.classList.add("open");
    }
    if (dl.id && BY_ID[dl.id]) {
      openDetailModal(dl.id);
    }
  } else if (window.location.hash === "#print") {
    switchTab("print");
  } else if (window.location.hash === "#lookalikes") {
    switchTab("lookalikes");
  } else if (window.location.hash === "#ruler") {
    switchTab("ruler");
  } else if (window.location.hash === "#ecosystem") {
    switchTab("ecosystem");
  } else if (window.location.hash === "#passport") {
    switchTab("passport");
  }

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    });
  }
})();
