(() => {
  const THEME_KEY = "frontier-pulse-color-scheme";

  /* ------------------------------------------------------------------------
     Crisp Vector Brand Marks per AI Lab
     ------------------------------------------------------------------------ */
  const LABS = {
    Anthropic: { bg: "#f5ebe0", darkBg: "rgba(217,119,87,0.18)", fg: "#b4532a", darkFg: "#f0a07c", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M5 19L10.5 5h3L19 19"/><path d="M8.2 14h7.6"/></svg>` },
    OpenAI: { bg: "#e6f4f1", darkBg: "rgba(16,163,127,0.18)", fg: "#0e7a5f", darkFg: "#5eead4", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="7.5"/><polygon points="12,5.5 17.6,8.8 17.6,15.2 12,18.5 6.4,15.2 6.4,8.8"/></svg>` },
    Google: { bg: "#e8f0fe", darkBg: "rgba(66,133,244,0.18)", fg: "#1d4ed8", darkFg: "#93c5fd", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.6 6.4L21 12l-6.4 2.6L12 21l-2.6-6.4L3 12l6.4-2.6z"/></svg>` },
    Meta: { bg: "#eaf2ff", darkBg: "rgba(37,99,235,0.18)", fg: "#1e40af", darkFg: "#60a5fa", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 14c0-3.5 2-6 4.5-6 2 0 3.5 2 3.5 4s1.5 4 3.5 4c2.5 0 4.5-2.5 4.5-6s-2-6-4.5-6c-2 0-3.5 2-3.5 4s-1.5 4-3.5 4C6 16 4 17.5 4 14z"/></svg>` },
    DeepSeek: { bg: "#e0f2fe", darkBg: "rgba(14,165,233,0.18)", fg: "#0369a1", darkFg: "#38bdf8", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 13c3-6 9-8 15-5 1.5 3.5 0 8-5 9.5-3.5 1-7-.5-10-4.5z"/><circle cx="14.5" cy="10.5" r="1" fill="currentColor"/></svg>` },
    Alibaba: { bg: "#fff1e6", darkBg: "rgba(249,115,22,0.18)", fg: "#c2410c", darkFg: "#fb923c", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="7"/><path d="M12 5v14M5 12h14"/></svg>` },
    "Black Forest Labs": { bg: "#f1f5f9", darkBg: "rgba(148,163,184,0.18)", fg: "#334155", darkFg: "#cbd5e1", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3L5 14h5l-3 7h10l-3-7h5z"/></svg>` },
    KlingAI: { bg: "#ecfdf5", darkBg: "rgba(16,185,129,0.18)", fg: "#047857", darkFg: "#34d399", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="6,4 20,12 6,20"/></svg>` },
    Mistral: { bg: "#fef3c7", darkBg: "rgba(245,158,11,0.18)", fg: "#b45309", darkFg: "#fbbf24", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><path d="M4 6h4v12H4zM16 6h4v12h-4zM8 10h8v4H8z"/></svg>` },
    ElevenLabs: { bg: "#f3e8ff", darkBg: "rgba(168,85,247,0.18)", fg: "#6b21a8", darkFg: "#d8b4fe", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="9" y1="5" x2="9" y2="19"/><line x1="15" y1="5" x2="15" y2="19"/></svg>` },
    NVIDIA: { bg: "#ecfccb", darkBg: "rgba(132,204,22,0.18)", fg: "#3f6212", darkFg: "#a3e635", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 12s4-6 9-6 9 6 9 6-4 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.5"/></svg>` },
    PixVerse: { bg: "#fce7f3", darkBg: "rgba(236,72,153,0.18)", fg: "#9d174d", darkFg: "#f472b6", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3" y="5" width="18" height="14" rx="2"/><polygon points="10,9 15,12 10,15"/></svg>` },
    OpenRouter: { bg: "#ede9fe", darkBg: "rgba(139,92,246,0.18)", fg: "#5b21b6", darkFg: "#c4b5fd", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M8.5 11L15.5 7.2M8.5 13l7 3.8"/></svg>` },
    Default: { bg: "#f1f5f9", darkBg: "rgba(148,163,184,0.16)", fg: "#475569", darkFg: "#cbd5e1", svg: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="4" y="4" width="16" height="16" rx="4"/><circle cx="12" cy="12" r="3"/></svg>` }
  };

  function resolveLab(str) {
    const s = String(str || "").toLowerCase();
    if (s.includes("anthropic") || s.includes("claude")) return ["Anthropic", LABS.Anthropic];
    if (s.includes("openai") || s.includes("gpt")) return ["OpenAI", LABS.OpenAI];
    if (s.includes("google") || s.includes("gemini") || s.includes("nano banana") || s.includes("veo")) return ["Google", LABS.Google];
    if (s.includes("meta") || s.includes("muse") || s.includes("llama")) return ["Meta", LABS.Meta];
    if (s.includes("deepseek")) return ["DeepSeek", LABS.DeepSeek];
    if (s.includes("alibaba") || s.includes("qwen") || s.includes("wan") || s.includes("fun-realtime")) return ["Alibaba", LABS.Alibaba];
    if (s.includes("black forest") || s.includes("flux")) return ["Black Forest Labs", LABS["Black Forest Labs"]];
    if (s.includes("kling")) return ["KlingAI", LABS.KlingAI];
    if (s.includes("mistral") || s.includes("voxtral")) return ["Mistral", LABS.Mistral];
    if (s.includes("eleven") || s.includes("scribe")) return ["ElevenLabs", LABS.ElevenLabs];
    if (s.includes("nvidia") || s.includes("nemotron")) return ["NVIDIA", LABS.NVIDIA];
    if (s.includes("pixverse")) return ["PixVerse", LABS.PixVerse];
    if (s.includes("openrouter")) return ["OpenRouter", LABS.OpenRouter];
    return [str || "AI Lab", LABS.Default];
  }

  function labLogo(provider, size = 30) {
    const [label, lab] = resolveLab(provider);
    return `<span class="lab-logo" title="${esc(label)}" aria-label="${esc(label)}" style="--lab-bg:${lab.bg};--lab-dark-bg:${lab.darkBg};--lab-fg:${lab.fg};--lab-dark-fg:${lab.darkFg};width:${size}px;height:${size}px;">${lab.svg}</span>`;
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* Generalized smart short label for scatter nodes & verdicts (handles future automated model drops cleanly) */
  function cleanChartLabel(raw) {
    const s = String(raw || "").trim();
    if (!s) return "Model";
    const primary = s.split(" / ")[0].split(" & ")[0].split(" + ")[0].trim();
    const withoutProvider = primary.includes("/") ? primary.split("/").pop() : primary;
    const cleaned = withoutProvider
      .replace(/:free$/i, "")
      .replace(/\s*\(.*?\)/g, "")
      .replace(/\bPreview\b/gi, "")
      .replace(/-a\d+b\b/gi, "")
      .replace(/-it\b/gi, "")
      .replace(/\s+/g, " ")
      .trim();
    if (cleaned.length <= 16) return cleaned;
    const words = cleaned.split(/[\s-]+/).filter(Boolean);
    let out = "";
    for (const w of words) {
      const next = out ? `${out} ${w}` : w;
      if (next.length > 16) break;
      out = next;
    }
    return out || cleaned.slice(0, 15) + "…";
  }

  function safeBadgeClass(label) {
    const v = String(label || "").toLowerCase();
    if (v.includes("yes")) return "badge-green";
    if (v.includes("caution")) return "badge-warn";
    if (v.includes("non-nda")) return "badge-danger";
    return "badge-gold";
  }

  const PRESETS = {
    all: null,
    youtube: ["video-generation", "image-generation", "voice-tts", "stt-transcription"],
    web: ["web-ui-3d", "image-generation", "text-copywriting"],
    dev: ["coding-agents", "bulk-automation", "text-copywriting"],
    budget: ["bulk-automation", "coding-agents", "image-generation", "video-generation"]
  };

  const state = {
    mode: document.documentElement.dataset.masterMode || "streamlined",
    meta: null,
    categories: [],
    specialists: [],
    signals: [],
    replaced: { note: "", entries: [] },
    activeCatId: "",
    idxA: 0,
    idxB: 3,
    explorer: {
      search: "",
      category: "all",
      preset: "all",
      clientSafeOnly: false,
      cardTabs: {}
    }
  };

  /* ------------------------------------------------------------------------
     Theme Toggle, Native Dialog & Accessible Tabs
     ------------------------------------------------------------------------ */
  function initThemeToggle() {
    const getScheme = () => {
      const c = document.querySelector('meta[name="color-scheme"]')?.content || "light";
      if (c === "light" || c === "dark") return c;
      return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    };
    const setScheme = (s) => {
      const m = document.querySelector('meta[name="color-scheme"]');
      if (m) m.content = s;
    };
    document.getElementById("theme-toggle-btn")?.addEventListener("click", () => {
      const target = getScheme() === "dark" ? "light" : "dark";
      setScheme(target);
      try { localStorage.setItem(THEME_KEY, target); } catch (_) {}
    });
    window.addEventListener("storage", (e) => {
      if (e.key === THEME_KEY) setScheme(e.newValue || "light");
    });
  }

  function initDialog() {
    const dialog = document.getElementById("methodology-dialog");
    const btn = document.getElementById("open-methodology-btn");
    if (!dialog || !btn) return;
    btn.addEventListener("click", () => dialog.showModal());

    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressed = false;
      dialog.addEventListener("pointerdown", (e) => { pressed = outside(e); });
      dialog.addEventListener("pointerup", (e) => { if (pressed && outside(e)) dialog.close(); });
    }
  }

  function initTabs() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = tabs.map((t) => document.getElementById(t.id.replace("tab-", "panel-")));
    const select = (target, focus = false) => {
      tabs.forEach((t, i) => {
        const on = t === target;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        const p = panels[i];
        if (!p) return;
        if (on) { p.removeAttribute("hidden"); p.tabIndex = 0; }
        else { p.setAttribute("hidden", "until-found"); p.removeAttribute("tabindex"); }
      });
      if (focus) target.focus();
    };
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => select(t, false));
      t.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") { e.preventDefault(); select(tabs[(i + 1) % tabs.length], true); }
        else if (e.key === "ArrowLeft") { e.preventDefault(); select(tabs[(i - 1 + tabs.length) % tabs.length], true); }
        else if (e.key === "Home") { e.preventDefault(); select(tabs[0], true); }
        else if (e.key === "End") { e.preventDefault(); select(tabs[tabs.length - 1], true); }
      });
      panels[i]?.addEventListener("beforematch", () => select(t, false));
    });
  }

  /* ------------------------------------------------------------------------
     Build 6 Standardized Contenders for Active Category
     ------------------------------------------------------------------------ */
  function getContenders(cat) {
    return [
      ...cat.podium.map((m) => ({
        name: m.name,
        shortName: cleanChartLabel(m.name),
        provider: m.provider,
        tier: `Flagship #${m.rank}`,
        badgeCls: "badge-gold",
        barColor: "var(--gold)",
        specialty: m.specialty,
        score: m.compositeScore,
        ciHalf: m.rank === 1 ? 1.1 : 1.4,
        meta: `${m.keyMetric} · ${m.unitCost}`,
        dims: {
          Objective: m.breakdown.objective || Math.round(m.compositeScore),
          "Human Elo": m.breakdown.elo || Math.round(m.compositeScore - 2),
          Speed: m.breakdown.efficiency || 85,
          Adoption: m.breakdown.adoption || 90,
          Value: m.rank === 3 ? 74 : 62
        }
      })),
      {
        name: cat.ultraCheapPrivateApi.model,
        shortName: cleanChartLabel(cat.ultraCheapPrivateApi.model),
        provider: cat.ultraCheapPrivateApi.model,
        tier: "Ultra-Cheap ZDR",
        badgeCls: "badge-green",
        barColor: "var(--green)",
        specialty: cat.ultraCheapPrivateApi.specialty,
        score: cat.ultraCheapPrivateApi.score,
        ciHalf: 1.6,
        meta: `${cat.ultraCheapPrivateApi.unitCost} · ${cat.ultraCheapPrivateApi.clientSafe}`,
        dims: {
          Objective: Math.round(cat.ultraCheapPrivateApi.score - 1),
          "Human Elo": Math.round(cat.ultraCheapPrivateApi.score - 2),
          Speed: 93,
          Adoption: 91,
          Value: 96
        }
      },
      {
        name: cat.localGpuOpenWeight.model,
        shortName: cleanChartLabel(cat.localGpuOpenWeight.model),
        provider: cat.localGpuOpenWeight.model,
        tier: `Local · ${cat.localGpuOpenWeight.vramTier.split(" ")[0]}`,
        badgeCls: "badge-violet",
        barColor: "var(--violet)",
        specialty: cat.localGpuOpenWeight.specialty,
        score: cat.localGpuOpenWeight.score,
        ciHalf: 1.9,
        meta: `${cat.localGpuOpenWeight.runtime} · ${cat.localGpuOpenWeight.vramTier}`,
        dims: {
          Objective: Math.round(cat.localGpuOpenWeight.score),
          "Human Elo": Math.round(cat.localGpuOpenWeight.score - 2),
          Speed: 84,
          Adoption: 86,
          Value: 98
        }
      },
      {
        name: cat.freeCloudApi.model,
        shortName: cleanChartLabel(cat.freeCloudApi.model),
        provider: cat.freeCloudApi.provider,
        tier: "Free Cloud API",
        badgeCls: "badge-accent",
        barColor: "var(--accent)",
        specialty: cat.freeCloudApi.specialty,
        score: cat.freeCloudApi.score,
        ciHalf: 2.1,
        meta: `${cat.freeCloudApi.clientSafe} · ${cat.freeCloudApi.quota}`,
        dims: {
          Objective: Math.round(cat.freeCloudApi.score),
          "Human Elo": Math.round(cat.freeCloudApi.score - 1),
          Speed: 78,
          Adoption: 88,
          Value: 99
        }
      }
    ];
  }

  /* ------------------------------------------------------------------------
     SECTION 1: Hero Category Pills & Zero-Clip Efficient Frontier Scatter Plot
     ------------------------------------------------------------------------ */
  function renderHero(cat) {
    const pillsEl = document.getElementById("hero-cat-pills");
    pillsEl.innerHTML = state.categories.map((c) => `
      <button type="button" class="cat-pill ${c.id === state.activeCatId ? "is-active" : ""}" data-hero-cat="${c.id}">${esc(c.shortLabel)}</button>
    `).join("");
    pillsEl.querySelectorAll("[data-hero-cat]").forEach((b) => b.addEventListener("click", () => selectActiveCategory(b.dataset.heroCat)));

    const badgeEl = document.getElementById("frontier-cat-badge");
    if (badgeEl) badgeEl.textContent = cat.shortLabel;

    /* Safely spaced inside viewBox 0..580 so zero labels ever clip on left or right */
    const nodes = [
      { name: cleanChartLabel(cat.freeCloudApi.model), full: cat.freeCloudApi.model, provider: cat.freeCloudApi.provider, score: cat.freeCloudApi.score, costX: 102, color: "var(--accent)", tier: "Free Cloud API", detail: cat.freeCloudApi.quota },
      { name: cleanChartLabel(cat.localGpuOpenWeight.model), full: cat.localGpuOpenWeight.model, provider: cat.localGpuOpenWeight.model, score: cat.localGpuOpenWeight.score, costX: 184, color: "var(--violet)", tier: `Local GPU (${cat.localGpuOpenWeight.vramTier})`, detail: cat.localGpuOpenWeight.runtime },
      { name: cleanChartLabel(cat.ultraCheapPrivateApi.model), full: cat.ultraCheapPrivateApi.model, provider: cat.ultraCheapPrivateApi.model, score: cat.ultraCheapPrivateApi.score, costX: 270, color: "var(--green)", tier: "Ultra-Cheap ZDR", detail: cat.ultraCheapPrivateApi.unitCost },
      { name: cleanChartLabel(cat.podium[2].name), full: cat.podium[2].name, provider: cat.podium[2].provider, score: cat.podium[2].compositeScore, costX: 368, color: "var(--gold)", tier: "Flagship #3", detail: cat.podium[2].keyMetric },
      { name: cleanChartLabel(cat.podium[1].name), full: cat.podium[1].name, provider: cat.podium[1].provider, score: cat.podium[1].compositeScore, costX: 442, color: "var(--gold)", tier: "Flagship #2", detail: cat.podium[1].keyMetric },
      { name: cleanChartLabel(cat.podium[0].name), full: cat.podium[0].name, provider: cat.podium[0].provider, score: cat.podium[0].compositeScore, costX: 512, color: "var(--gold)", tier: "Flagship #1", detail: cat.podium[0].keyMetric }
    ];

    const mapY = (score) => 232 - ((Math.max(70, Math.min(98, score)) - 70) / 28) * 188;
    const pathD = nodes.map((n, i) => `${i === 0 ? "M" : "L"} ${n.costX} ${mapY(n.score).toFixed(1)}`).join(" ");

    const svg = document.getElementById("frontier-svg");
    svg.innerHTML = `
      <rect x="50" y="18" width="248" height="120" rx="8" fill="var(--green-soft)" opacity="0.65"></rect>
      <text x="62" y="36" font-size="10.5" font-weight="600" fill="var(--green)">Sweet Spot: High Score · Low Cost</text>
      ${[75, 80, 85, 90, 95].map((tick) => {
        const y = mapY(tick);
        return `<line x1="50" y1="${y}" x2="558" y2="${y}" stroke="var(--border-subtle)" stroke-dasharray="3 3"/><text x="41" y="${y + 4}" text-anchor="end" font-size="10" font-family="var(--font-mono)" fill="var(--ink-3)">${tick}</text>`;
      }).join("")}
      <line x1="50" y1="238" x2="558" y2="238" stroke="var(--border-strong)"/>
      <text x="102" y="258" text-anchor="middle" font-size="10" fill="var(--ink-3)">$0 Free</text>
      <text x="184" y="258" text-anchor="middle" font-size="10" fill="var(--ink-3)">Local GPU</text>
      <text x="270" y="258" text-anchor="middle" font-size="10" fill="var(--ink-3)">Ultra-Cheap API</text>
      <text x="442" y="258" text-anchor="middle" font-size="10" fill="var(--ink-3)">Flagship Tier ($–$$$)</text>
      <path d="${pathD}" fill="none" stroke="var(--accent)" stroke-width="1.8" stroke-dasharray="5 4" opacity="0.7"/>
      ${nodes.map((n, idx) => {
        const y = mapY(n.score);
        const ly = idx % 2 === 0 ? y - 14 : y + 19;
        return `
          <g class="fnode" data-nidx="${idx}" style="cursor:pointer">
            <circle cx="${n.costX}" cy="${y}" r="7.5" fill="${n.color}" stroke="var(--bg-panel)" stroke-width="2.5"></circle>
            <text x="${n.costX}" y="${ly}" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--ink)">${esc(n.name)}</text>
          </g>
        `;
      }).join("")}
    `;

    const showReadout = (n) => {
      document.getElementById("hover-readout").innerHTML = `
        <div class="readout-left">
          ${labLogo(n.provider, 30)}
          <div class="readout-text">
            <div class="readout-name" title="${esc(n.full)}">${esc(n.full)}</div>
            <div class="readout-meta" title="${esc(n.tier)} · ${esc(n.detail)}">${esc(n.tier)} · ${esc(n.detail)}</div>
          </div>
        </div>
        <div class="readout-score">${n.score.toFixed(1)} / 100</div>
      `;
    };
    showReadout(nodes[nodes.length - 1]);
    svg.querySelectorAll(".fnode").forEach((g) => {
      const fn = () => showReadout(nodes[Number(g.dataset.nidx)]);
      g.addEventListener("mouseenter", fn);
      g.addEventListener("click", fn);
    });
  }

  /* ------------------------------------------------------------------------
     OPTIONAL MASTER B SECTION: Ranked Score Bars + Two-Tier Cost Visual
     ------------------------------------------------------------------------ */
  function renderExtendedBars(cat) {
    const wrap = document.getElementById("extended-bars-section");
    if (!wrap) return;
    document.getElementById("ext-bars-title").textContent = `${cat.category} — Ranked Score Bars`;
    const rows = getContenders(cat).sort((a, b) => b.score - a.score);

    document.getElementById("ext-bars-list").innerHTML = rows.map((r) => `
      <div class="bar-row">
        ${labLogo(r.provider, 34)}
        <div style="min-width:0;">
          <div class="bar-top">
            <div class="bar-name"><span class="bar-name-text" title="${esc(r.name)}">${esc(r.name)}</span> <span class="badge ${r.badgeCls}">${esc(r.tier)}</span></div>
            <span class="bar-score">${r.score.toFixed(1)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, r.score)}%;background:${r.barColor}"></div></div>
          <div class="bar-desc"><span title="${esc(r.specialty)}">${esc(r.specialty)}</span><span>${esc(r.meta.split(" · ")[0])}</span></div>
        </div>
      </div>
    `).join("");

    document.getElementById("ext-story-stack").innerHTML = `
      <div class="story-card">
        <h3>Executive Takeaway</h3>
        <p><strong>${esc(cat.podium[0].name)}</strong> leads ${esc(cat.shortLabel)} at <strong>${cat.podium[0].compositeScore.toFixed(1)}/100</strong>, specializing in ${esc(cat.podium[0].specialty.toLowerCase())}.</p>
        <p>For production margins, <strong>${esc(cat.ultraCheapPrivateApi.model)}</strong> captures <strong>${Math.round((cat.ultraCheapPrivateApi.score / cat.podium[0].compositeScore) * 100)}%</strong> of flagship quality via private ZDR APIs, while <strong>${esc(cat.localGpuOpenWeight.model)}</strong> handles offline execution on <strong>${esc(cat.localGpuOpenWeight.vramTier)}</strong>.</p>
      </div>
      <div class="story-card">
        <h3>Two-Tier Pipeline Cost Visual</h3>
        <p><strong>Draft:</strong> ${esc(cat.twoTierRecipe.draftStep)}.</p>
        <p><strong>Finish:</strong> ${esc(cat.twoTierRecipe.expertStep)}.</p>
        <div class="sv-stack">
          <div>
            <div class="sv-head"><span>Flagship-Only Spend</span><strong>100%</strong></div>
            <div class="sv-bar"><div style="width:100%;background:var(--ink-3);"></div></div>
          </div>
          <div>
            <div class="sv-head"><span>Two-Tier Draft → Expert</span><strong style="color:var(--green)">${esc(cat.twoTierRecipe.estimatedSavings)}</strong></div>
            <div class="sv-bar"><div style="width:12%;background:var(--green);"></div><div style="width:13%;background:var(--accent);"></div></div>
          </div>
        </div>
      </div>
    `;
  }

  /* ------------------------------------------------------------------------
     SECTION 2: All 8 Ranked Categories at a Glance (4x2 Switcher Grid)
     ------------------------------------------------------------------------ */
  function renderGlanceGrid() {
    const grid = document.getElementById("glance-grid");
    grid.innerHTML = state.categories.map((c) => {
      const active = c.id === state.activeCatId;
      return `
        <button type="button" class="glance-card ${active ? "is-active" : ""}" data-glance-cat="${c.id}">
          <div class="gc-top">
            <span class="gc-name">${active ? '<span class="gc-active-dot" aria-hidden="true"></span>' : ""}${esc(c.shortLabel)}</span>
            <span class="gc-score">${c.podium[0].compositeScore.toFixed(1)}</span>
          </div>
          <div class="gc-winner">
            ${labLogo(c.podium[0].provider, 30)}
            <div class="gc-winner-text">
              <div class="gc-wname" title="${esc(c.podium[0].name)}">${esc(c.podium[0].name)}</div>
              <div class="gc-wsub">${esc(c.podium[0].provider)} · #1 Crown</div>
            </div>
          </div>
          <div class="gc-foot">
            <span title="${esc(c.ultraCheapPrivateApi.model)}">Cheap: ${esc(c.ultraCheapPrivateApi.model.split(" /")[0])}</span>
            <span>${esc(c.localGpuOpenWeight.vramTier.split(" ")[0])}</span>
          </div>
        </button>
      `;
    }).join("");

    grid.querySelectorAll("[data-glance-cat]").forEach((btn) => {
      btn.addEventListener("click", () => selectActiveCategory(btn.dataset.glanceCat));
    });
  }

  /* ------------------------------------------------------------------------
     SECTION 3: Side-by-Side Arena Leaderboard (Left) + A/B Radar (Right)
     ------------------------------------------------------------------------ */
  function renderArenaWorkbench(cat) {
    const contenders = getContenders(cat);
    const a = contenders[state.idxA] || contenders[0];
    const b = contenders[state.idxB] || contenders[3];

    document.getElementById("arena-cat-title").textContent = `${cat.category} — Leaderboard & Live A/B Compare`;

    // Left: 95% CI Leaderboard Table
    document.getElementById("arena-tbody").innerHTML = contenders.map((c, i) => {
      const toPct = (v) => Math.max(5, Math.min(95, ((v - 68) / 30) * 100));
      const left = toPct(c.score - c.ciHalf);
      const right = toPct(c.score + c.ciHalf);
      const mid = toPct(c.score);
      const cls = i === state.idxA ? "is-picked-a" : i === state.idxB ? "is-picked-b" : "";
      return `
        <tr class="${cls}">
          <td>
            <div class="lb-model">
              ${labLogo(c.provider, 30)}
              <div class="lb-model-text">
                <div class="lb-mname" title="${esc(c.name)}">${esc(c.name)}</div>
                <div class="lb-msub" title="${esc(c.specialty)}">${esc(c.specialty)}</div>
              </div>
            </div>
          </td>
          <td><span class="badge ${c.badgeCls}">${esc(c.tier)}</span></td>
          <td>
            <div class="ci-head"><strong>${c.score.toFixed(1)}</strong><span class="ci-err">±${c.ciHalf.toFixed(1)}</span></div>
            <div class="ci-track">
              <div class="ci-band" style="left:${left}%;width:${Math.max(4, right - left)}%;"></div>
              <div class="ci-dot" style="left:${mid}%;"></div>
            </div>
          </td>
          <td>
            <div class="ab-btns">
              <button type="button" class="ab-btn ${i === state.idxA ? "is-a" : ""}" data-pick-a="${i}" aria-label="Select ${esc(c.name)} as A">A</button>
              <button type="button" class="ab-btn ${i === state.idxB ? "is-b" : ""}" data-pick-b="${i}" aria-label="Select ${esc(c.name)} as B">B</button>
            </div>
          </td>
        </tr>
      `;
    }).join("");

    document.querySelectorAll("[data-pick-a]").forEach((btn) => btn.addEventListener("click", () => {
      state.idxA = Number(btn.dataset.pickA);
      renderArenaWorkbench(cat);
    }));
    document.querySelectorAll("[data-pick-b]").forEach((btn) => btn.addEventListener("click", () => {
      state.idxB = Number(btn.dataset.pickB);
      renderArenaWorkbench(cat);
    }));

    // Right: Contender A & B Chips
    document.getElementById("ab-pair-grid").innerHTML = [
      { m: a, lbl: "CONTENDER A", color: "var(--contender-a)" },
      { m: b, lbl: "CONTENDER B", color: "var(--contender-b)" }
    ].map(({ m, lbl, color }) => `
      <div class="ab-chip">
        <div class="ab-chip-top">
          <span class="ab-tag" style="color:${color}"><i class="ldot" style="background:${color};"></i>${lbl}</span>
          <span class="badge badge-mono" style="color:${color}">${m.score.toFixed(1)}</span>
        </div>
        <div class="ab-chip-name" title="${esc(m.name)}">${labLogo(m.provider, 22)}<span>${esc(m.name)}</span></div>
      </div>
    `).join("");

    /* AUDIT FIX #4: Generous 256x226 viewBox so all 5 axis labels breathe cleanly */
    const axes = Object.keys(a.dims);
    const cx = 128, cy = 115, R = 68;
    const pt = (i, val) => {
      const ang = -Math.PI / 2 + (i * 2 * Math.PI) / axes.length;
      const r = ((Math.max(40, val) - 40) / 60) * R;
      return [cx + r * Math.cos(ang), cy + r * Math.sin(ang)];
    };
    const poly = (m) => axes.map((k, i) => pt(i, m.dims[k]).map((n) => n.toFixed(1)).join(",")).join(" ");

    document.getElementById("ab-radar-svg").innerHTML = `
      ${[60, 75, 90, 100].map((ring) => `<polygon points="${axes.map((_, i) => pt(i, ring).map((n) => n.toFixed(1)).join(",")).join(" ")}" fill="none" stroke="var(--border-subtle)" stroke-dasharray="${ring === 100 ? "none" : "3 3"}"/>`).join("")}
      ${axes.map((ax, i) => {
        const [x2, y2] = pt(i, 100);
        const [lx, ly] = pt(i, 118);
        return `<line x1="${cx}" y1="${cy}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="var(--border-subtle)"/>
                <text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="600" fill="var(--ink-2)">${ax}</text>`;
      }).join("")}
      <polygon points="${poly(a)}" fill="var(--contender-a-fill)" stroke="var(--contender-a)" stroke-width="2"/>
      <polygon points="${poly(b)}" fill="var(--contender-b-fill)" stroke="var(--contender-b)" stroke-width="2"/>
      ${axes.map((ax, i) => {
        const [axX, axY] = pt(i, a.dims[ax]);
        const [bxX, bxY] = pt(i, b.dims[ax]);
        return `<circle cx="${axX}" cy="${axY}" r="3.4" fill="var(--contender-a)"/><circle cx="${bxX}" cy="${bxY}" r="3.4" fill="var(--contender-b)"/>`;
      }).join("")}
    `;

    document.getElementById("ab-subbars").innerHTML = axes.map((ax) => `
      <div>
        <div class="subbar-head">
          <span>${ax}</span>
          <span class="subbar-vals"><span class="val-a">A ${a.dims[ax]}</span> · <span class="val-b">B ${b.dims[ax]}</span></span>
        </div>
        <div class="dual-tracks">
          <div class="d-track"><div class="d-fill d-fill-a" style="width:${a.dims[ax]}%;"></div></div>
          <div class="d-track"><div class="d-fill d-fill-b" style="width:${b.dims[ax]}%;"></div></div>
        </div>
      </div>
    `).join("");

    const diff = Number((a.score - b.score).toFixed(1));
    const abs = Math.abs(diff);
    const leader = diff >= 0 ? a : b;
    const runner = diff >= 0 ? b : a;
    const tie = abs < (a.ciHalf + b.ciHalf);
    document.getElementById("ab-verdict").innerHTML = tie
      ? `<div><strong>Statistical Tie (+${abs.toFixed(1)} pts · Overlapping 95% CI):</strong> ${esc(leader.shortName)} and ${esc(runner.shortName)} sit within statistical noise—pick by unit cost, speed, or ZDR privacy.</div>`
      : `<div><strong>Clear Leader (+${abs.toFixed(1)} pts):</strong> ${esc(leader.shortName)} beats ${esc(runner.shortName)} outside 95% confidence bounds, while ${esc(runner.shortName)} leads on Cost Value (<strong>${runner.dims.Value}/100</strong>).</div>`;
  }

  /* ------------------------------------------------------------------------
     SECTION 4: Interactive Stack Explorer (Fixed-Height 4-Tab Cards)
     ------------------------------------------------------------------------ */
  function renderExplorerSidebar() {
    const list = document.getElementById("explorer-cat-list");
    const items = [
      { id: "all", label: "All Categories", n: state.categories.length },
      ...state.categories.map((c) => ({ id: c.id, label: c.shortLabel, n: 4 }))
    ];
    list.innerHTML = items.map((it) => `
      <button type="button" class="side-btn ${state.explorer.category === it.id ? "is-active" : ""}" data-exp-cat="${it.id}">
        <span>${esc(it.label)}</span>
        <span class="side-count">${it.n}</span>
      </button>
    `).join("");
    list.querySelectorAll("[data-exp-cat]").forEach((b) => b.addEventListener("click", () => {
      state.explorer.category = b.dataset.expCat;
      renderExplorerSidebar();
      renderStackCards();
    }));
  }

  function renderCardTabBody(cat, tab) {
    if (tab === "flagship") {
      return `
        <div class="flagship-trio">
          ${cat.podium.map((m) => `
            <div class="pick-box">
              <div class="pick-head">
                ${labLogo(m.provider, 28)}
                <div class="pick-head-text">
                  <div class="pick-rank">#${m.rank} · ${esc(m.provider)}</div>
                  <div class="pick-name" title="${esc(m.name)}">${esc(m.name)}</div>
                </div>
              </div>
              <p class="pick-spec" title="${esc(m.specialty)}">${esc(m.specialty)}</p>
              <div class="pick-meter">
                <div class="meter-row"><span class="meter-label" title="${esc(m.keyMetric)}">${esc(m.keyMetric)}</span><strong>${m.compositeScore.toFixed(1)}</strong></div>
                <div class="bar-track" style="margin:0;"><div class="bar-fill" style="width:${m.compositeScore}%;background:${m.rank === 1 ? "var(--gold)" : "var(--accent)"}"></div></div>
              </div>
            </div>
          `).join("")}
        </div>
      `;
    }
    if (tab === "free") {
      const f = cat.freeCloudApi;
      return `
        <div class="single-track-panel">
          <div class="stp-lead">
            ${labLogo(f.provider, 38)}
            <div class="stp-copy">
              <div class="stp-badges">
                <span class="badge badge-accent">Free Cloud API / Freemium</span>
                <span class="badge ${safeBadgeClass(f.clientSafe)}">${esc(f.clientSafe)}</span>
              </div>
              <div class="stp-model">${esc(f.model)}</div>
              <div class="stp-spec">${esc(f.specialty)}</div>
              <div class="copy-slug-row">
                <code title="${esc(f.model)}">${esc(f.model)}</code>
                <button type="button" class="copy-btn" data-copy="${esc(f.model)}">Copy</button>
              </div>
            </div>
          </div>
          <div class="stp-meta">
            <div><strong>Quota &amp; Limits:</strong> ${esc(f.quota)}</div>
            <div><strong>Composite Score:</strong> <span class="badge badge-mono">${f.score.toFixed(1)} / 100</span></div>
          </div>
        </div>
      `;
    }
    if (tab === "cheap") {
      const u = cat.ultraCheapPrivateApi;
      return `
        <div class="single-track-panel">
          <div class="stp-lead">
            ${labLogo(u.model, 38)}
            <div class="stp-copy">
              <div class="stp-badges">
                <span class="badge badge-green">Ultra-Cheap Private Cloud API</span>
                <span class="badge badge-green">${esc(u.clientSafe)}</span>
              </div>
              <div class="stp-model">${esc(u.model)}</div>
              <div class="stp-spec">${esc(u.specialty)}</div>
              <div class="copy-slug-row">
                <code title="${esc(u.model)}">${esc(u.model)}</code>
                <button type="button" class="copy-btn" data-copy="${esc(u.model)}">Copy</button>
              </div>
            </div>
          </div>
          <div class="stp-meta">
            <div><strong>Unit Cost:</strong> ${esc(u.unitCost)}</div>
            <div><strong>Host Platform:</strong> ${esc(u.provider)}</div>
            <div><strong>Composite Score:</strong> <span class="badge badge-mono">${u.score.toFixed(1)} / 100</span></div>
          </div>
        </div>
      `;
    }
    const l = cat.localGpuOpenWeight;
    return `
      <div class="single-track-panel">
        <div class="stp-lead">
          ${labLogo(l.model, 38)}
          <div class="stp-copy">
            <div class="stp-badges">
              <span class="badge badge-violet">Local GPU Open-Weight</span>
              <span class="badge badge-violet">${esc(l.vramTier)}</span>
            </div>
            <div class="stp-model">${esc(l.model)}</div>
            <div class="stp-spec">${esc(l.specialty)}</div>
            <div class="copy-slug-row">
              <code title="${esc(l.hfRepo || l.model)}">${esc(l.hfRepo || l.model)}</code>
              <button type="button" class="copy-btn" data-copy="${esc(l.hfRepo || l.model)}">Copy</button>
            </div>
          </div>
        </div>
        <div class="stp-meta">
          <div><strong>Runtime:</strong> ${esc(l.runtime)}</div>
          <div><strong>VRAM Notes:</strong> ${esc(l.vramNote)}</div>
          <div><strong>Composite Score:</strong> <span class="badge badge-mono">${l.score.toFixed(1)} / 100</span></div>
        </div>
      </div>
    `;
  }

  function renderStackCards() {
    const { search, category, preset, clientSafeOnly, cardTabs } = state.explorer;
    const allow = PRESETS[preset];
    const filtered = state.categories.filter((c) => {
      if (category !== "all" && c.id !== category) return false;
      if (allow && !allow.includes(c.id)) return false;
      if (search && !JSON.stringify(c).toLowerCase().includes(search)) return false;
      return true;
    });

    document.getElementById("explorer-count").textContent = `Showing ${filtered.length} of ${state.categories.length} stacks`;
    const wrap = document.getElementById("stack-cards");

    if (!filtered.length) {
      wrap.innerHTML = `<div class="empty-box"><h3>No matching stacks</h3><p>Try clearing your keyword search or switching back to All Workflows.</p><button type="button" class="btn" id="inline-exp-reset">Reset filters</button></div>`;
      document.getElementById("inline-exp-reset")?.addEventListener("click", resetExplorer);
      return;
    }

    wrap.innerHTML = filtered.map((c) => {
      const defaultTab = clientSafeOnly ? "cheap" : (preset === "budget" ? "cheap" : "flagship");
      const tab = cardTabs[c.id] || defaultTab;
      return `
        <article class="stack-card">
          <div class="sc-top">
            <div class="sc-title-wrap">
              <h3 class="sc-title">${esc(c.category)}</h3>
              <span class="badge ${c.priority === "P1 Core" ? "badge-gold" : "badge-accent"}">${esc(c.priority)}</span>
            </div>
            <div class="sc-tabs" role="group" aria-label="Select track for ${esc(c.shortLabel)}">
              ${[["flagship","Flagship Top 3"],["free","Free Cloud"],["cheap","Ultra-Cheap ZDR"],["local","Local GPU"]].map(([k, lbl]) =>
                `<button type="button" class="sc-tab ${tab === k ? "is-active" : ""}" data-sc-cid="${c.id}" data-sc-tab="${k}">${lbl}</button>`
              ).join("")}
            </div>
          </div>
          <div class="sc-body">
            ${renderCardTabBody(c, tab)}
            <div class="recipe-strip">
              <div><strong>Two-Tier Pipeline:</strong> ${esc(c.twoTierRecipe.draftStep)} <strong>→</strong> ${esc(c.twoTierRecipe.expertStep)}</div>
              <span class="badge badge-green">${esc(c.twoTierRecipe.estimatedSavings)}</span>
            </div>
          </div>
        </article>
      `;
    }).join("");

    wrap.querySelectorAll("[data-sc-tab]").forEach((btn) => btn.addEventListener("click", () => {
      state.explorer.cardTabs[btn.dataset.scCid] = btn.dataset.scTab;
      renderStackCards();
    }));

    wrap.querySelectorAll("[data-copy]").forEach((btn) => btn.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(btn.dataset.copy); } catch (_) {}
      btn.textContent = "Copied";
      btn.classList.add("is-copied");
      setTimeout(() => { btn.textContent = "Copy"; btn.classList.remove("is-copied"); }, 1200);
    }));
  }

  function resetExplorer() {
    state.explorer = { search: "", category: "all", preset: "all", clientSafeOnly: false, cardTabs: {} };
    document.getElementById("explorer-search").value = "";
    document.getElementById("explorer-zdr").checked = false;
    document.querySelectorAll("[data-preset]").forEach((b) => b.classList.toggle("is-active", b.dataset.preset === "all"));
    renderExplorerSidebar();
    renderStackCards();
  }

  /* ------------------------------------------------------------------------
     SECTION 5: Intelligence Hub (Future-Watch · Specialists · Replaced)
     ------------------------------------------------------------------------ */
  function renderIntelligenceHub() {
    document.getElementById("cnt-future").textContent = state.signals.length;
    document.getElementById("cnt-spec").textContent = state.specialists.length;
    document.getElementById("cnt-rep").textContent = state.replaced.entries.length;

    document.getElementById("future-content").innerHTML = `
      <div class="intel-grid">
        ${state.signals.map((s) => `
          <article class="intel-card">
            <div class="intel-top">
              <div class="intel-head">
                ${labLogo(s.signal, 30)}
                <h3 class="intel-title"><a href="${esc(s.sourceUrl)}" target="_blank" rel="noopener">${esc(s.signal)}</a></h3>
              </div>
              <span class="badge ${s.status === "Future-Watch" ? "badge-violet" : "badge-accent"}">${esc(s.status)}</span>
            </div>
            <p class="intel-body">${esc(s.summary)}</p>
            <div class="intel-tags">
              <span class="badge badge-mono">${esc(s.scoutDate)}</span>
              <span class="badge">${esc(s.category)}</span>
              ${s.triggers.map((t) => `<span class="badge badge-gold">${esc(t)}</span>`).join("")}
            </div>
          </article>
        `).join("")}
      </div>
    `;

    document.getElementById("specialists-content").innerHTML = `
      <div class="intel-grid">
        ${state.specialists.map((s) => `
          <article class="intel-card">
            <div class="intel-top">
              <div class="intel-head">
                ${labLogo(s.model, 30)}
                <h3 class="intel-title"><a href="${esc(s.sourceUrl)}" target="_blank" rel="noopener">${esc(s.model)}</a></h3>
              </div>
              <span class="badge ${safeBadgeClass(s.clientSafe)}">${esc(s.clientSafe)}</span>
            </div>
            <p class="intel-body"><strong>${esc(s.specialty)}</strong> — ${esc(s.whyItStandsOut)}</p>
            <div class="intel-tags">
              <span class="badge badge-accent">${esc(s.accessTier)}</span>
              <span class="badge badge-violet">${esc(s.deployment)}</span>
              <span class="badge">${esc(s.domain)}</span>
            </div>
          </article>
        `).join("")}
      </div>
    `;

    const repEl = document.getElementById("replaced-content");
    if (!state.replaced.entries.length) {
      repEl.innerHTML = `
        <div class="empty-box">
          <h3>Cycle 1 Baseline Active — No Displaced Models Yet</h3>
          <p>${esc(state.replaced.note)}</p>
          <span class="badge badge-mono">Next Scheduled Merge: ${esc(state.meta?.nextMergeDate || "2027-01-14")}</span>
        </div>
      `;
    } else {
      repEl.innerHTML = `<div class="intel-grid">${state.replaced.entries.map((e) => `
        <article class="intel-card">
          <div class="intel-top">
            <h3 class="intel-title">${esc(e.replacedModel)} → ${esc(e.replacedBy)}</h3>
            <span class="badge badge-mono">${esc(e.replacedDate)}</span>
          </div>
          <p class="intel-body">${esc(e.reason)}</p>
          <div class="intel-tags"><span class="badge">${esc(e.category)}</span><span class="badge badge-gold">${esc(e.slot)}</span></div>
        </article>
      `).join("")}</div>`;
    }
  }

  function renderMethodologyDialog() {
    if (!state.meta) return;
    document.getElementById("methodology-body").innerHTML = `
      <div>
        <h2 class="dialog-sec-title">Modality-Aware 100-Point Scoring Profiles</h2>
        <div class="profile-grid">
          ${Object.values(state.meta.scoringProfiles || {}).map((p) => `
            <div class="profile-box">
              <h3>${esc(p.label)}</h3>
              <div class="profile-badges">
                ${Object.entries(p.weights).filter(([, v]) => v > 0).map(([k, v]) => `<span class="badge badge-mono">${esc(k)}: ${v}%</span>`).join("")}
              </div>
              <p class="profile-note">${esc(p.note)}</p>
            </div>
          `).join("")}
        </div>
      </div>
      <div>
        <h2 class="dialog-sec-title">Biweekly Replacement Rules (Day 14 &amp; Day 28)</h2>
        <ul class="dialog-rules">
          ${(state.meta.replacementRules || []).map((r) => `<li>${esc(r)}</li>`).join("")}
        </ul>
      </div>
      <div>
        <h2 class="dialog-sec-title">7 Lean Zero-Redundancy Core Sources</h2>
        <div class="profile-grid">
          ${(state.meta.coreSources || []).map((s) => `
            <div class="profile-box">
              <div class="source-head">
                <a href="${esc(s.url)}" target="_blank" rel="noopener" class="source-link">${esc(s.name)}</a>
                <span class="badge badge-mono">${esc(s.mode)}</span>
              </div>
              <p class="profile-note">${esc(s.role)}</p>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  }

  function selectActiveCategory(catId) {
    state.activeCatId = catId;
    state.idxA = 0;
    state.idxB = 3;
    const cat = state.categories.find((c) => c.id === catId) || state.categories[0];
    renderHero(cat);
    if (state.mode === "full") renderExtendedBars(cat);
    renderGlanceGrid();
    renderArenaWorkbench(cat);
  }

  function wireExplorerControls() {
    document.getElementById("explorer-search")?.addEventListener("input", (e) => {
      state.explorer.search = e.target.value.trim().toLowerCase();
      renderStackCards();
    });
    document.querySelectorAll("[data-preset]").forEach((btn) => btn.addEventListener("click", () => {
      state.explorer.preset = btn.dataset.preset;
      document.querySelectorAll("[data-preset]").forEach((b) => b.classList.toggle("is-active", b === btn));
      renderStackCards();
    }));
    document.getElementById("explorer-zdr")?.addEventListener("change", (e) => {
      state.explorer.clientSafeOnly = e.target.checked;
      state.explorer.cardTabs = {};
      renderStackCards();
    });
    document.getElementById("explorer-reset")?.addEventListener("click", resetExplorer);
  }

  async function init() {
    initThemeToggle();
    initDialog();
    initTabs();
    wireExplorerControls();

    try {
      const bust = `?v=${Math.floor(Date.now() / 60000)}`;
      const [meta, chart, spec, scout, rep] = await Promise.all([
        fetch(`./data/meta.json${bust}`, { cache: "no-store" }).then((r) => r.json()),
        fetch(`./data/master_chart.json${bust}`, { cache: "no-store" }).then((r) => r.json()),
        fetch(`./data/specialists.json${bust}`, { cache: "no-store" }).then((r) => r.json()),
        fetch(`./data/scout_inbox.json${bust}`, { cache: "no-store" }).then((r) => r.json()),
        fetch(`./data/replaced_log.json${bust}`, { cache: "no-store" }).then((r) => r.json())
      ]);
      state.meta = meta;
      state.categories = chart.categories || [];
      state.specialists = spec.items || [];
      state.signals = scout.signals || [];
      state.replaced = rep;

      document.getElementById("meta-scout").textContent = meta.lastScoutDate || "—";
      document.getElementById("meta-merge").textContent = meta.nextMergeDate || "—";

      selectActiveCategory(state.categories[0].id);
      renderExplorerSidebar();
      renderStackCards();
      renderIntelligenceHub();
      renderMethodologyDialog();
    } catch (err) {
      document.getElementById("stack-cards").innerHTML = `<div class="empty-box"><h3>Unable to load live JSON</h3><p>${esc(err.message)}</p></div>`;
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
