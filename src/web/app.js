/* Skills Marketplace web app. Vanilla JS, no build step. All server text is inserted as text nodes;
   only md.js output (which escapes HTML first) is inserted as HTML. */
(function () {
  "use strict";

  // ------------------------------------------------------------------ DOM helpers
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "text") el.textContent = v;
      else if (k === "html") el.innerHTML = v; // trusted strings only (icons, md.js output)
      else if (k.startsWith("on")) el.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === "value") el.value = v;
      else if (k === "checked" || k === "disabled" || k === "selected") el[k] = !!v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid === null || kid === undefined || kid === false) continue;
      el.appendChild(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }
  const P = {
    home: "M3 10.5 12 4l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
    start: "M5 19c2-5 6-9 14-14-1 6-4 11-9 13l-2-2m-3 3 2-2",
    skills: "M9 18h6m-5 3h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z",
    authors: "M16 19v-1a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v1M9.5 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6M21 19v-1a4 4 0 0 0-3-3.9M16 4.1a3 3 0 0 1 0 5.8",
    plus: "M12 5v14M5 12h14",
    plug: "M9 3v5m6-5v5M7 8h10v3a5 5 0 0 1-10 0zm5 8v5",
    key: "M14 10a4 4 0 1 1-1.2-2.8L21 15v3h-3v-2h-2v-2h-2z",
    inbox: "M4 13h4l2 3h4l2-3h4M5 5h14l2 8v6H3v-6z",
    check: "M5 12l5 5 9-10",
    shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    sun: "M12 4V2m0 20v-2m8-8h2M2 12h2m13.7-5.7 1.4-1.4M4.9 19.1l1.4-1.4m0-11.4L4.9 4.9m14.2 14.2-1.4-1.4M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8",
    help: "M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3m.1 4h.01M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20",
    search: "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16m10 2-4.3-4.3",
    back: "M15 18l-6-6 6-6",
    heart: "M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10",
    download: "M12 3v12m-5-5 5 5 5-5M5 21h14",
    share: "M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7M16 6l-4-4-4 4M12 2v14",
    star: "M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z",
    users: "M17 20v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2m7-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8",
    settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6m7.4-3a7.4 7.4 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 0 0-2-1.2L14.5 3h-5l-.4 2.6a7 7 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6a7.4 7.4 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1a7 7 0 0 0 2 1.2l.4 2.6h5l.4-2.6a7 7 0 0 0 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2",
    copy: "M9 9h11v11H9zM5 15H4V4h11v1",
    menu: "M4 6h16M4 12h16M4 18h16",
    eye: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12m10 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6",
    clock: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20m0-15v5l3 3",
  };
  const icon = (name, size) => {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("fill", "none"); s.setAttribute("stroke", "currentColor");
    s.setAttribute("stroke-width", "1.8"); s.setAttribute("stroke-linecap", "round"); s.setAttribute("stroke-linejoin", "round");
    s.setAttribute("aria-hidden", "true");
    if (size) { s.setAttribute("width", size); s.setAttribute("height", size); }
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", P[name] || ""); s.appendChild(p);
    return s;
  };
  const initials = (name) => (name || "?").split(/[\s.@_-]+/).filter(Boolean).slice(0, 2).map((x) => x[0].toUpperCase()).join("");
  const hue = (s) => { let n = 0; for (const c of s || "") n = (n * 31 + c.charCodeAt(0)) % 360; return n; };
  const fmtDate = (iso) => { if (!iso) return ""; const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: d.getFullYear() === new Date().getFullYear() ? undefined : "numeric" }); };
  const ago = (iso) => { const s = (Date.now() - new Date(iso)) / 1000; if (s < 3600) return `${Math.max(1, Math.round(s / 60))}m ago`; if (s < 86400) return `${Math.round(s / 3600)}h ago`; if (s < 86400 * 30) return `${Math.round(s / 86400)}d ago`; return fmtDate(iso); };
  const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;

  // ------------------------------------------------------------------ app state + API
  const S = { cfg: null, access: null, mps: [], reviews: 0, agents: [] };

  async function api(method, path, body) {
    const headers = { ...(await Auth.headers()) };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const res = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
    if (res.status === 401 && S.cfg.authMode === "entra") { Auth.logout(true); await Auth.login(); throw new Error("Signing in…"); }
    const ct = res.headers.get("content-type") || "";
    const data = ct.includes("json") ? await res.json() : await res.blob();
    if (!res.ok) { const e = new Error((data && data.message) || `Request failed (${res.status})`); e.data = data; e.status = res.status; throw e; }
    return data;
  }
  const get = (p) => api("GET", p);

  function toast(msg, bad) {
    const t = h("div", { class: "toast" + (bad ? " bad" : ""), role: "status", text: msg });
    document.body.appendChild(t); setTimeout(() => t.remove(), 3500);
  }
  async function copy(text, what) { try { await navigator.clipboard.writeText(text); toast(`${what || "Text"} copied`); } catch { toast("Copy failed: select and copy manually", true); } }

  function modal(title, body, actions) {
    const close = () => { back.remove(); document.removeEventListener("keydown", onKey); };
    const onKey = (e) => { if (e.key === "Escape") close(); };
    const back = h("div", { class: "modal-back", onclick: (e) => { if (e.target === back) close(); } },
      h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-label": title },
        h("h2", { text: title }), body,
        h("div", { class: "actions" }, h("span", { class: "spacer" }), ...(actions || []), h("button", { class: "btn", onclick: close, text: "Close" }))));
    document.body.appendChild(back); document.addEventListener("keydown", onKey);
    const f = back.querySelector("input, select, textarea, button"); if (f) f.focus();
    return close;
  }

  // ------------------------------------------------------------------ shared components
  const catStyle = (name) => `background:hsl(${hue(name)} 55% 30% / .55);color:hsl(${hue(name)} 85% 82%)`;
  const agentName = (id) => (S.agents.find((a) => a.id === id) || { name: id }).name;
  const agentShort = (id) => (S.agents.find((a) => a.id === id) || {}).short || initials(id.replace(/-/g, " "));
  function agentDots(ids) {
    return h("span", { class: "agents" }, (ids || []).slice(0, 4).map((a) =>
      h("span", { class: "agent-dot", style: `background:hsl(${hue(a)} 60% 45%)`, title: agentName(a), text: agentShort(a) })),
      (ids || []).length > 4 ? h("span", { class: "agent-dot", style: "background:#555", text: `+${ids.length - 4}` }) : null);
  }
  function iconTile(s, cls) {
    return h("span", { class: "icon-tile" + (cls ? " " + cls : "") }, s.icon || "🧩", s.featured ? h("span", { class: "star", title: "Featured", text: "★" }) : null);
  }
  function likeButton(s) {
    const btn = h("button", { class: "like-btn", "aria-pressed": String(!!s.likedByMe), title: s.likedByMe ? "Unlike" : "Like" });
    const paint = () => { btn.replaceChildren(icon("heart", 13), s.likes ? plural(s.likes, "like") : "Like"); btn.setAttribute("aria-pressed", String(!!s.likedByMe)); };
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      try { const r = await api("POST", `/api/skills/${encodeURIComponent(s.slug)}/like`, { liked: !s.likedByMe }); s.likes = r.likes; s.likedByMe = r.likedByMe; paint(); }
      catch (err) { toast(err.message, true); }
    });
    paint(); return btn;
  }
  function visibilityBadge(s) {
    if (s.visibility === "individuals") return h("span", { class: "lock", title: "Shared with named people only", text: "Shared" });
    if (s.visibility === "restricted") return h("span", { class: "lock", title: `Restricted to ${s.marketplace}`, text: "Restricted" });
    return null;
  }
  function skillCard(s) {
    const tags = (s.tags || []).slice(0, 2);
    const extra = (s.tags || []).length - tags.length;
    const open = () => go(`/skills/${s.slug}`);
    return h("article", { class: "card", tabindex: "0", role: "link", "aria-label": s.name, onclick: open, onkeydown: (e) => { if (e.key === "Enter") open(); } },
      h("div", { class: "corner" }, visibilityBadge(s), s.certified ? h("span", { class: "cert", title: "Certified", text: "✓" }) : null),
      h("div", { class: "card-head" }, iconTile(s),
        h("div", {}, h("h3", { text: s.name }), h("div", { class: "by", text: `by ${s.author}` }),
          h("div", { class: "meta-row" }, h("span", { class: "ver", text: `v${s.version}` }), fmtDate(s.updatedAt)))),
      h("p", { class: "desc", text: s.description }),
      h("div", { class: "tags" }, h("span", { class: "tag cat", style: catStyle(s.category), text: s.category }),
        tags.map((t) => h("span", { class: "tag", text: t })), extra > 0 ? h("span", { class: "tag", text: `+${extra}` }) : null),
      h("div", { class: "card-foot" }, likeButton(s), h("span", {}, `${s.installs.toLocaleString()} uses`), agentDots(s.agents)));
  }
  const skeletons = (n) => Array.from({ length: n }, () => h("div", { class: "skeleton" }));
  const errorPanel = (err) => h("div", { class: "empty", role: "alert" }, h("strong", { text: err.status === 404 ? "Not found or not accessible" : "Something went wrong" }), h("p", { text: err.message }));
  function codeBlock(text, label) {
    return h("div", { class: "code-block" }, h("button", { class: "btn small copy", onclick: () => copy(text, label), "aria-label": `Copy ${label || ""}` }, icon("copy", 12), "Copy"), text);
  }
  function seg(options, current, onPick) {
    const wrap = h("div", { class: "seg", role: "tablist" });
    const paint = (val) => wrap.replaceChildren(...options.map(([v, label]) => h("button", { class: v === val ? "on" : "", role: "tab", "aria-selected": String(v === val), onclick: () => { paint(v); onPick(v); }, text: label })));
    paint(current); return wrap;
  }

  // ------------------------------------------------------------------ router
  const routes = [];
  const route = (pattern, fn) => routes.push([new RegExp(`^${pattern}$`), fn]);
  const go = (path) => { window.location.hash = "#" + path; };
  function parseHash() {
    const raw = window.location.hash.replace(/^#/, "") || "/";
    const [path, qs] = raw.split("?");
    return { path: path || "/", query: new URLSearchParams(qs || "") };
  }
  let main;
  async function render() {
    const { path, query } = parseHash();
    document.querySelectorAll(".nav-item[data-path]").forEach((a) => {
      const p = a.getAttribute("data-path");
      a.classList.toggle("active", p === "/" ? path === "/" : path.startsWith(p));
      if (a.classList.contains("active")) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    for (const [rx, fn] of routes) {
      const m = path.match(rx);
      if (m) {
        const page = h("div", { class: "page" });
        main.replaceChildren(page); main.scrollTop = 0;
        try { await fn(page, m, query); } catch (err) { page.replaceChildren(errorPanel(err)); }
        return;
      }
    }
    main.replaceChildren(h("div", { class: "page" }, errorPanel({ status: 404, message: "That page does not exist." })));
  }

  // ------------------------------------------------------------------ pages: home
  route("/", async (page) => {
    const hero = h("section", { class: "hero" },
      h("h1", { text: S.cfg.orgName }),
      h("p", { text: `${S.cfg.productName}: find, share and install the agent skills approved for ${S.cfg.orgName}.` }),
      h("form", { class: "hero-search", role: "search", onsubmit: (e) => { e.preventDefault(); const q = e.target.q.value.trim(); go(q ? `/skills?q=${encodeURIComponent(q)}` : "/skills"); } },
        icon("search"), h("input", { name: "q", type: "search", placeholder: "Search skills by task, name or tag…", "aria-label": "Search skills" })));
    const ticker = h("div", { class: "ticker" }, skeletons(3));
    const featured = h("div", { class: "carousel" }, skeletons(4));
    const recent = h("div", { class: "grid" }, skeletons(3));
    const tiles = h("div", { class: "browse-tiles" });
    page.append(hero, ticker,
      h("section", { class: "section" }, h("div", { class: "section-head" }, h("span", { class: "round-ico", text: "★" }), h("h2", { text: "Featured" }), h("span", { class: "spacer" }),
        h("button", { class: "icon-btn", "aria-label": "Scroll left", onclick: () => featured.scrollBy({ left: -480, behavior: "smooth" }) }, icon("back")),
        h("button", { class: "icon-btn", "aria-label": "Scroll right", style: "transform:scaleX(-1)", onclick: () => featured.scrollBy({ left: 480, behavior: "smooth" }) }, icon("back")),
        h("a", { href: "#/skills?sort=popular", text: "See all →" })), featured),
      h("section", { class: "section" }, h("div", { class: "section-head" }, h("span", { class: "round-ico" }, icon("clock", 14)), h("h2", { text: "Recently updated" }), h("span", { class: "spacer" }), h("a", { href: "#/skills?sort=newest", text: "See all →" })), recent),
      h("section", { class: "section" }, h("div", { class: "section-head" }, h("h2", { text: "Browse" })), tiles));
    const d = await get("/api/home");
    // activity ticker
    const events = d.activity.length ? d.activity : [];
    let offset = 0, paused = false;
    const tick = (e, i) => {
      const what = e.type === "first_submission" ? "Submitted their first skill" : e.type === "skill_updated" ? `Updated ${e.skill ? e.skill.name : "a skill"}` : `Published ${e.skill ? e.skill.name : "a skill"}`;
      return h("div", { class: "tick" + (i === 1 ? " hl" : ""), role: e.skill ? "link" : null, tabindex: e.skill ? "0" : null, onclick: e.skill ? () => go(`/skills/${e.skill.slug}`) : null },
        h("span", { class: "ico", text: (e.skill && e.skill.icon) || initials(e.actor) }),
        h("div", { style: "min-width:0" }, h("div", { class: "who", text: e.actor || "Someone" }), h("div", { class: "what", text: `${what} · ${ago(e.at)}` })));
    };
    const pause = h("button", { class: "icon-btn", "aria-label": "Pause activity", onclick: () => { paused = !paused; pause.textContent = paused ? "▶" : "❚❚"; } , text: "❚❚" });
    const paintTicker = () => ticker.replaceChildren(...(events.length ? [0, 1, 2].map((i) => events[(offset + i) % events.length]).filter((v, i, a) => a.indexOf(v) === i).map(tick) : [h("div", { class: "tick" }, h("div", { class: "what", text: "No activity yet." }))]), pause);
    paintTicker();
    if (events.length > 3) { const t = setInterval(() => { if (!document.body.contains(ticker)) return clearInterval(t); if (!paused) { offset = (offset + 1) % events.length; paintTicker(); } }, 6000); }
    featured.replaceChildren(...(d.featured.length ? d.featured.map((s) =>
      h("button", { class: "feature-card", onclick: () => go(`/skills/${s.slug}`) },
        h("div", { class: "band" }, iconTile(s), h("span", { class: "type type-badge", text: "Skill" })),
        h("div", { class: "body" }, h("h3", { text: s.name }), h("p", { text: s.description })))) : [h("div", { class: "empty", text: "Reviewers can feature skills from a skill's page." })]));
    recent.replaceChildren(...(d.recent.length ? d.recent.map(skillCard) : [h("div", { class: "empty", text: "No skills yet. Be the first to contribute one." })]));
    const tile = (n, l, path) => h("button", { class: "tile", onclick: () => go(path) }, h("div", { class: "n", text: n.toLocaleString() }), h("div", { class: "l", text: l }));
    tiles.replaceChildren(tile(d.counts.skills, "Skills", "/skills"), tile(d.counts.authors, "Authors", "/authors"),
      tile(d.counts.marketplaces, "Marketplaces", "/access"), tile(d.counts.certified, "Certified", "/skills?certified=true"));
  });

  // ------------------------------------------------------------------ pages: catalog
  route("/skills", async (page, _m, query) => {
    const st = { q: query.get("q") || "", category: query.get("category") || "", marketplace: query.get("marketplace") || "",
      agent: query.get("agent") || "", sort: query.get("sort") || "popular", certified: query.get("certified") === "true", author: query.get("author") || "" };
    const cats = await get("/api/categories");
    const opt = (v, l, cur) => h("option", { value: v, selected: v === cur, text: l });
    const select = (key, label, items) => h("select", { class: "select", "aria-label": label, onchange: (e) => { st[key] = e.target.value; load(); } },
      opt("", label, st[key]), items.map(([v, l]) => opt(v, l, st[key])));
    const sortSel = h("select", { class: "select", "aria-label": "Sort", onchange: (e) => { st.sort = e.target.value; load(); } },
      [["popular", "Most used"], ["newest", "Newest"], ["likes", "Most liked"], ["name", "Name A–Z"]].map(([v, l]) => opt(v, l, st.sort)));
    let timer;
    const search = h("input", { class: "input", type: "search", value: st.q, placeholder: "Search skills by name, description, tag, or author…", "aria-label": "Search skills",
      oninput: (e) => { clearTimeout(timer); timer = setTimeout(() => { st.q = e.target.value.trim(); load(); }, 250); } });
    const certToggle = h("button", { class: "toggle", "aria-pressed": String(st.certified), onclick: () => { st.certified = !st.certified; certToggle.setAttribute("aria-pressed", String(st.certified)); load(); } },
      h("span", { class: "shield" }, icon("shield", 13)), h("span", { class: "tt" }, h("small", { text: "BUSINESS-REVIEWED" }), "Certified only"), h("span", { class: "knob" }));
    const countEl = h("span", { class: "count-chip" });
    const authorChip = h("span", {});
    const grid = h("div", { class: "grid" }, skeletons(6));
    page.append(
      h("div", { class: "filterbar" },
        h("div", { class: "filters" },
          select("category", "Categories", cats.categories.map((c) => [c.name, `${c.name} (${c.count})`])),
          select("marketplace", "Marketplaces", cats.marketplaces.map((m) => [m.slug, `${m.name} (${m.count})`])),
          select("agent", "Platforms", cats.supportedAgents.map((a) => [a.id, a.name]))),
        h("div", { class: "searchrow" }, search, h("span", { class: "label", text: "Sort by" }), sortSel)),
      h("div", { class: "page-title" }, "Skills", countEl, certToggle, authorChip), grid);
    async function load() {
      const p = new URLSearchParams();
      for (const k of ["q", "category", "marketplace", "agent", "author"]) if (st[k]) p.set(k, st[k]);
      if (st.sort !== "popular") p.set("sort", st.sort);
      if (st.certified) p.set("certified", "true");
      history.replaceState(null, "", `#/skills${p.toString() ? "?" + p : ""}`);
      sortSel.disabled = !!st.q; sortSel.title = st.q ? "Search results are sorted by relevance" : "";
      authorChip.replaceChildren(st.author ? h("button", { class: "tag", onclick: () => { st.author = ""; load(); }, text: `Author: ${st.author} ✕` }) : "");
      grid.replaceChildren(...skeletons(6));
      try {
        const r = await get(`/api/skills?${p}&limit=120`);
        let list = r.results;
        if (st.q && st.certified) list = list.filter((s) => s.certified);
        if (st.q && st.author) list = list.filter((s) => s.author.toLowerCase().includes(st.author.toLowerCase()));
        countEl.textContent = String(st.q ? list.length : r.total);
        grid.replaceChildren(...(list.length ? list.map(skillCard) : [h("div", { class: "empty", text: st.q ? `No skills match “${st.q}”.` : "No skills match these filters." })]));
      } catch (err) { grid.replaceChildren(errorPanel(err)); }
    }
    load();
  });

  // ------------------------------------------------------------------ pages: skill detail
  route("/skills/([^/]+)", async (page, m) => {
    const slug = decodeURIComponent(m[1]);
    const s = await get(`/api/skills/${encodeURIComponent(slug)}`);
    document.title = `${s.name} skill - ${S.cfg.productName}`;
    const { front, body } = Md.splitFrontmatter(s.content);
    const extraFront = []; let skipping = false;
    for (const line of front.split("\n")) {
      if (/^\S/.test(line)) skipping = /^(name|description|license):/.test(line);
      if (!skipping && line.trim()) extraFront.push(line);
    }
    const contentBox = h("div", {});
    const showPreview = () => contentBox.replaceChildren(
      h("table", { class: "kv" }, h("tbody", {},
        h("tr", {}, h("th", { text: "NAME" }), h("td", { class: "mono", text: s.slug })),
        h("tr", {}, h("th", { text: "DESCRIPTION" }), h("td", { text: s.description })),
        s.license ? h("tr", {}, h("th", { text: "LICENSE" }), h("td", { text: s.license })) : null,
        extraFront.length ? h("tr", {}, h("th", { text: "METADATA" }), h("td", {}, h("pre", { class: "raw", text: extraFront.join("\n").replace(/^metadata:\n?/, "") }))) : null)),
      mdBlock(body, s));
    const showRaw = () => contentBox.replaceChildren(h("pre", { class: "raw", text: s.content }));
    showPreview();

    const getBtn = h("button", { class: "btn primary", onclick: () => installDialog(s) }, icon("download", 14), "Get skill");
    page.append(
      h("button", { class: "back", onclick: () => (history.length > 1 ? history.back() : go("/skills")) }, icon("back", 12), "Back to ", h("strong", { text: "Marketplace" })),
      h("div", { class: "detail-head" }, iconTile(s, "lg"),
        h("div", {}, h("h1", {}, s.name, h("span", { class: "ver-pill", text: `● v${s.version}` })),
          h("div", { class: "stats" },
            h("span", { class: "author-pill" }, h("span", { class: "avatar", text: initials(s.author) }), h("span", {}, "by ", h("strong", { text: s.author }), h("br"), h("a", { href: `#/skills?author=${encodeURIComponent(s.author)}`, text: "View contributions →" }))),
            h("span", {}, `${s.installs.toLocaleString()} uses`), h("span", {}, `Updated ${ago(s.updatedAt)}`), h("span", {}, plural(s.likes, "like")), h("span", {}, `in ${s.marketplace}`)))),
      h("p", { class: "lead", text: s.description }),
      h("div", { class: "tags" }, h("span", { class: "tag cat", style: catStyle(s.category), text: s.category }), (s.tags || []).map((t) => h("span", { class: "tag", text: `◇ ${t}` }))),
      h("div", { class: "actions" },
        s.featured ? h("span", { class: "badge featured", text: "★ Featured" }) : null,
        s.certified ? h("span", { class: "badge certified", text: "✓ Certified" }) : null,
        s.visibility !== "public" ? h("span", { class: "badge restricted", text: s.visibility === "individuals" ? "🔒 Shared with named people" : `🔒 ${s.marketplace} only` }) : null,
        s.status !== "published" ? h("span", { class: "badge restricted", text: s.status }) : null,
        h("span", { class: "spacer" }), likeButton(s),
        h("button", { class: "btn", onclick: () => copy(window.location.href, "Link") }, icon("share", 14), "Share"), getBtn),
      h("div", { class: "two-col" },
        h("div", { class: "panel" }, h("div", { class: "actions", style: "margin:0 0 12px" }, h("span", { class: "spacer" }), seg([["md", "Markdown"], ["pv", "Preview"]], "pv", (v) => (v === "md" ? showRaw() : showPreview()))), contentBox),
        h("div", {}, aboutPanel(s), s.canShare ? sharePanel(s) : null, s.canReview ? curatePanel(s) : null)));
  });

  function mdBlock(text, s) {
    const div = h("div", { class: "md", html: Md.render(text) });
    div.addEventListener("click", (e) => { const b = e.target.closest("[data-file]"); if (b) openFile(s, b.getAttribute("data-file")); });
    return div;
  }
  async function openFile(s, path) {
    try {
      const f = await get(`/api/skills/${encodeURIComponent(s.slug)}/files/${path.split("/").map(encodeURIComponent).join("/")}`);
      modal(f.path, /\.md$/i.test(f.path) ? h("div", { class: "md", html: Md.render(f.content) }) : h("pre", { class: "raw", text: f.content }), [h("button", { class: "btn", onclick: () => copy(f.content, f.path), text: "Copy" })]);
    } catch (err) { toast(err.message, true); }
  }
  function aboutPanel(s) {
    return h("div", { class: "panel" }, h("h3", { text: "About" }),
      h("table", { class: "kv" }, h("tbody", {},
        h("tr", {}, h("th", { text: "MARKETPLACE" }), h("td", { text: s.marketplace })),
        h("tr", {}, h("th", { text: "WORKS WITH" }), h("td", { text: (s.agents || []).map(agentName).join(", ") || "Not specified by the author" })),
        s.roles && s.roles.length ? h("tr", {}, h("th", { text: "FOR ROLES" }), h("td", { text: s.roles.join(", ") })) : null,
        h("tr", {}, h("th", { text: "HISTORY" }), h("td", {}, (s.history || []).slice().reverse().map((v) => h("div", { text: `v${v.version} · ${fmtDate(v.at)}${v.approvedBy ? ` · approved by ${v.approvedBy.name}` : ""}` })))))),
      h("h3", { text: "Files" }),
      h("ul", { class: "file-list" }, s.files.map((f) => h("li", {}, h("button", { onclick: () => openFile(s, f.path), text: f.path }), h("span", { class: "by", text: `${(f.bytes / 1024).toFixed(1)} KB` })))));
  }
  function installDialog(s) {
    const listed = s.agents || [];
    const ids = [...listed, ...S.agents.map((a) => a.id).filter((a) => !listed.includes(a))];
    const agentSel = h("select", { class: "select", "aria-label": "App" },
      ids.map((a) => h("option", { value: a, text: agentName(a) + (listed.includes(a) ? "" : " (not listed by author)") })));
    const out = h("div", {});
    const download = async () => {
      try {
        const blob = await api("GET", `/api/skills/${encodeURIComponent(s.slug)}/download`);
        const a = h("a", { href: URL.createObjectURL(blob), download: `${s.slug}.zip` }); document.body.appendChild(a); a.click(); a.remove();
      } catch (err) { toast(err.message, true); }
    };
    const show = async () => {
      out.replaceChildren(h("p", { class: "by", text: "Preparing…" }));
      try {
        const r = await api("POST", `/api/skills/${encodeURIComponent(s.slug)}/install`, { agent: agentSel.value });
        const target = S.agents.find((a) => a.id === r.agent) || {};
        out.replaceChildren(
          h("h3", { text: `Install in ${r.agentName}` }), h("p", { text: r.instructions }),
          r.delivery === "zip"
            ? h("p", {}, h("button", { class: "btn primary", onclick: download }, icon("download", 14), `Download ${s.slug}.zip`))
            : h("p", { class: "by", text: `Folder: ${r.folder}/ · ${plural(r.files.length, "file")}: ${r.files.map((f) => f.path).join(", ")}` }),
          r.docs ? h("p", { class: "by" }, "Microsoft documentation: ", h("a", { href: r.docs, target: "_blank", rel: "noopener noreferrer", text: r.docs })) : null,
          target.mcp ? h("h3", { text: "Or ask your agent (MCP)" }) : null,
          target.mcp ? codeBlock(`Install the "${s.slug}" skill from ${S.cfg.productName} using install_skill with agent "${r.agent}".`, "Prompt") : null,
          h("p", { class: "by", text: r.note }));
      } catch (err) { out.replaceChildren(errorPanel(err)); }
    };
    modal(`Get ${s.name}`, h("div", {}, h("div", { class: "field" }, h("label", { text: "Where will you use it?" }), agentSel), out),
      [h("button", { class: "btn", onclick: download }, icon("download", 14), "Download .zip"), h("button", { class: "btn primary", onclick: show, text: "Show install steps" })]);
    agentSel.addEventListener("change", () => out.replaceChildren());
  }
  function grantForm(scopeRoles, onAdd) {
    const type = h("select", { class: "select" }, h("option", { value: "user", text: "Person" }), h("option", { value: "group", text: "Entra group" }));
    const who = h("input", { class: "input square", placeholder: "name@company.com or object id", "aria-label": "Who" });
    const role = h("select", { class: "select" }, scopeRoles.map((r) => h("option", { value: r, text: r })));
    const exp = h("input", { class: "input square", type: "date", "aria-label": "Expires (optional)" });
    type.addEventListener("change", () => { who.placeholder = type.value === "group" ? "Group object id (GUID)" : "name@company.com or object id"; });
    const submit = async () => {
      const v = who.value.trim(); if (!v) return toast("Enter a person or group", true);
      const isGuid = /^[0-9a-f-]{36}$/i.test(v);
      const body = { principalType: type.value, role: role.value, principalName: isGuid ? "" : v, principalId: isGuid ? v : "", expiresAt: exp.value || null };
      if (type.value === "group" && !isGuid) return toast("Use the group's object id (GUID) from Entra ID", true);
      try { await onAdd(body); who.value = ""; exp.value = ""; } catch (err) { toast(err.message, true); }
    };
    return h("div", { class: "form-grid" },
      h("div", { class: "field" }, h("label", { text: "Type" }), type), h("div", { class: "field", style: "grid-column: span 2" }, h("label", { text: "Who" }), who),
      scopeRoles.length > 1 ? h("div", { class: "field" }, h("label", { text: "Role" }), role) : null,
      h("div", { class: "field" }, h("label", { text: "Expires (optional)" }), exp),
      h("div", { class: "field" }, h("button", { class: "btn", onclick: submit }, icon("plus", 14), "Grant")));
  }
  function grantsTable(grants, onRemove) {
    if (!grants.length) return h("p", { class: "by", text: "No one has been added yet." });
    return h("table", { class: "table" }, h("thead", {}, h("tr", {}, ["Who", "Type", "Role", "Expires", ""].map((t) => h("th", { text: t })))),
      h("tbody", {}, grants.map((g) => h("tr", {},
        h("td", {}, h("div", { text: g.principalName || g.principalId }), g.principalId && g.principalName !== g.principalId ? h("div", { class: "by mono", text: g.principalId }) : null),
        h("td", { text: g.principalType === "group" ? "Group" : "Person" }), h("td", { text: g.role }),
        h("td", { text: g.expiresAt ? fmtDate(g.expiresAt) : "Never" }),
        h("td", {}, h("button", { class: "btn small danger", onclick: () => onRemove(g), text: "Remove" }))))));
  }
  function sharePanel(s) {
    const panel = h("div", { class: "panel" });
    const paint = async () => {
      const d = await get(`/api/skills/${encodeURIComponent(s.slug)}/grants`);
      const restricted = d.visibility === "restricted";
      panel.replaceChildren(h("h3", { text: "Who can see this skill" }),
        seg([["inherit", `Everyone in ${s.marketplace}`], ["restricted", "Only people I choose"]], restricted ? "restricted" : "inherit", async (v) => {
          try { await api("PATCH", `/api/skills/${encodeURIComponent(s.slug)}`, { visibility: v }); toast(v === "restricted" ? "Now limited to the people listed" : `Visible to everyone in ${s.marketplace}`); paint(); } catch (err) { toast(err.message, true); }
        }),
        h("p", { class: "by", text: restricted ? "Only the people and groups below (plus this marketplace's reviewers and admins) can find and install it." : "Add people below, then switch to “Only people I choose” to limit access." }),
        grantsTable(d.grants, async (g) => { try { await api("DELETE", `/api/grants/${g.id}`); paint(); } catch (err) { toast(err.message, true); } }),
        h("div", { style: "margin-top:10px" }, grantForm(["audience"], async (b) => { const r = await api("POST", `/api/skills/${encodeURIComponent(s.slug)}/grants`, b); if (r.note) toast(r.note); paint(); })));
    };
    paint().catch((err) => panel.replaceChildren(errorPanel(err)));
    return panel;
  }
  function curatePanel(s) {
    const patch = async (body, msg) => { try { await api("PATCH", `/api/skills/${encodeURIComponent(s.slug)}`, body); toast(msg); render(); } catch (err) { toast(err.message, true); } };
    return h("div", { class: "panel" }, h("h3", { text: "Curate (reviewers)" }),
      h("div", { class: "actions", style: "margin:0" },
        h("button", { class: "btn small", onclick: () => patch({ featured: !s.featured }, s.featured ? "Removed from Featured" : "Featured on the home page"), text: s.featured ? "Unfeature" : "Feature" }),
        h("button", { class: "btn small", onclick: () => patch({ certified: !s.certified }, s.certified ? "Certification removed" : "Marked as certified"), text: s.certified ? "Remove certification" : "Certify" }),
        h("button", { class: "btn small danger", onclick: () => patch({ status: s.status === "archived" ? "published" : "archived" }, s.status === "archived" ? "Restored" : "Archived: hidden from the catalog"), text: s.status === "archived" ? "Restore" : "Archive" })));
  }

  // ------------------------------------------------------------------ pages: authors
  route("/authors", async (page) => {
    page.append(h("div", { class: "page-title", text: "Authors" }), h("p", { class: "page-sub", text: "People who have published skills you can see." }));
    const d = await get("/api/authors");
    page.append(h("div", { class: "grid" }, d.authors.length ? d.authors.map((a) =>
      h("article", { class: "card", tabindex: "0", role: "link", onclick: () => go(`/skills?author=${encodeURIComponent(a.name)}`) },
        h("div", { class: "card-head" }, h("span", { class: "avatar", style: "width:44px;height:44px;font-size:15px", text: initials(a.name) }),
          h("div", {}, h("h3", { text: a.name }), h("div", { class: "by", text: `Mostly ${a.topCategory}` }))),
        h("div", { class: "card-foot" }, h("span", { text: plural(a.skills, "skill") }), h("span", { text: `${a.installs.toLocaleString()} uses` }), h("span", { text: plural(a.likes, "like") })))) : h("div", { class: "empty", text: "No authors yet." })));
  });

  // ------------------------------------------------------------------ pages: contribute
  const TEMPLATE = `---
name: my-new-skill
description: >-
  What the skill does, in one or two sentences, and when an agent should use it.
  Use when the user says "...". Do NOT use for ...
license: MIT
metadata:
  display_name: My New Skill
  version: 1.0.0
  category: Productivity
  icon: "✨"
  tags: [tag-one, tag-two]
  agents: [copilot-cowork, m365-copilot]
---

# My New Skill

## When to use
...

## Steps
1. ...
2. ...

## Rules
- Draft, never send, unless the user confirms.
`;
  route("/contribute", async (page) => {
    const d = await get("/api/marketplaces");
    const targets = d.marketplaces.filter((m) => m.canContribute);
    page.append(h("div", { class: "page-title", text: "Contribute a skill" }),
      h("p", { class: "page-sub", text: "Submit a new skill or a new version of one of yours. Every submission is checked automatically, then a reviewer approves it before others can see it." }));
    if (!targets.length) { page.append(h("div", { class: "empty", text: "You can't contribute to any marketplace yet. Ask a marketplace admin for access." })); return; }
    const files = {};
    const mpSel = h("select", { class: "select" }, targets.map((m) => h("option", { value: m.id, text: `${m.name}${m.visibility === "restricted" ? " (restricted)" : ""}` })));
    const editor = h("textarea", { class: "input", spellcheck: "false", "aria-label": "SKILL.md", value: TEMPLATE });
    const fileList = h("ul", { class: "file-list" });
    const report = h("div", {});
    const notes = h("textarea", { class: "input square", style: "min-height:70px;font-family:var(--font)", placeholder: "Notes for the reviewer (optional)", "aria-label": "Notes for the reviewer" });
    let mode = "write";
    const paintFiles = () => fileList.replaceChildren(...Object.keys(files).sort().map((p) => h("li", {}, h("span", { class: "mono", text: p }), h("button", { onclick: () => { delete files[p]; paintFiles(); }, text: "Remove" }))));
    const addFiles = async (list) => {
      for (const f of list) {
        let path = f.webkitRelativePath || f.name;
        if (f.webkitRelativePath && path.includes("/")) path = path.split("/").slice(1).join("/");
        if (f.size > 1_000_000) { toast(`${path} is too large`, true); continue; }
        files[path] = await f.text();
      }
      paintFiles();
    };
    const fileInput = h("input", { type: "file", multiple: true, class: "sr-only", onchange: (e) => addFiles(e.target.files) });
    const folderInput = h("input", { type: "file", webkitdirectory: true, class: "sr-only", onchange: (e) => { for (const k of Object.keys(files)) delete files[k]; addFiles(e.target.files); } });
    const drop = h("div", { class: "drop", ondragover: (e) => { e.preventDefault(); drop.classList.add("over"); }, ondragleave: () => drop.classList.remove("over"),
      ondrop: (e) => { e.preventDefault(); drop.classList.remove("over"); addFiles(e.dataTransfer.files); } },
      h("p", { text: "Drop SKILL.md and any reference files here" }), fileInput, folderInput,
      h("button", { class: "btn small", onclick: () => fileInput.click(), text: "Choose files" }), " ",
      h("button", { class: "btn small", onclick: () => folderInput.click(), text: "Choose a folder" }),
      h("p", { class: "by", text: "Text files only (.md, .json, .yaml, .py, .ps1, …). Paths keep their folders, e.g. references/guide.md." }));
    const body = h("div", {});
    const paintMode = () => body.replaceChildren(mode === "write" ? editor : h("div", {}, drop, fileList));
    paintMode();
    const pkg = () => (mode === "write" ? { "SKILL.md": editor.value } : { ...files });
    const showReport = (r) => {
      const items = [...r.errors.map((e) => h("li", { class: "e" }, h("strong", { text: "Error " }), e.path ? `${e.path}: ` : "", e.message)),
        ...r.warnings.map((w) => h("li", { class: "w" }, h("strong", { text: "Check " }), w.path ? `${w.path}: ` : "", w.message))];
      if (r.ok) items.unshift(h("li", { class: "ok" }, h("strong", { text: "Ready to submit. " }), `${r.submissionType === "update" ? "This updates your existing skill" : "New skill"} “${r.metadata.name}” v${r.metadata.version} in ${r.metadata.category}.`));
      report.replaceChildren(h("ul", { class: "issues" }, items));
      submitBtn.disabled = !r.ok;
    };
    const validate = async () => {
      try { showReport(await api("POST", "/api/contributions/validate", { marketplace: mpSel.value, files: pkg() })); } catch (err) { report.replaceChildren(errorPanel(err)); }
    };
    const submitBtn = h("button", { class: "btn primary", disabled: true, onclick: async () => {
      try { const r = await api("POST", "/api/contributions", { marketplace: mpSel.value, files: pkg(), notes: notes.value }); toast(`Submitted ${r.slug} for review`); go("/submissions"); }
      catch (err) { if (err.data && err.data.details && err.data.details.errors) showReport({ ...err.data.details, submissionType: "new" }); toast(err.message, true); }
    }, text: "Submit for review" });
    editor.addEventListener("input", () => { submitBtn.disabled = true; });
    page.append(h("div", { class: "panel" },
      h("div", { class: "form-grid", style: "margin-bottom:12px" }, h("div", { class: "field" }, h("label", { text: "Marketplace" }), mpSel),
        h("div", { class: "field" }, h("label", { text: "Package" }), seg([["write", "Write SKILL.md"], ["upload", "Upload files"]], mode, (v) => { mode = v; submitBtn.disabled = true; paintMode(); }))),
      body, h("div", { style: "margin-top:10px" }, notes), report,
      h("div", { class: "actions" }, h("span", { class: "spacer" }), h("button", { class: "btn", onclick: validate }, icon("check", 14), "Check package"), submitBtn)));
  });

  // ------------------------------------------------------------------ pages: my submissions
  route("/submissions", async (page) => {
    page.append(h("div", { class: "page-title", text: "My submissions" }));
    const d = await get("/api/contributions/mine");
    if (!d.submissions.length) { page.append(h("div", { class: "empty" }, "Nothing submitted yet. ", h("a", { href: "#/contribute", text: "Contribute a skill" }))); return; }
    page.append(h("div", { class: "panel" }, h("table", { class: "table" },
      h("thead", {}, h("tr", {}, ["Skill", "Marketplace", "Type", "Status", "Submitted", "Reviewer comment", ""].map((t) => h("th", { text: t })))),
      h("tbody", {}, d.submissions.map((s) => {
        const last = (s.reviews || []).slice(-1)[0];
        return h("tr", {},
          h("td", {}, s.status === "approved" ? h("a", { href: `#/skills/${s.slug}`, text: s.metadata.name || s.slug }) : h("span", { text: s.metadata.name || s.slug }), h("div", { class: "by mono", text: `v${s.metadata.version}` })),
          h("td", { text: s.marketplace }), h("td", { text: s.type }), h("td", {}, h("span", { class: `status ${s.status}`, text: s.status.replace(/_/g, " ") })),
          h("td", { text: fmtDate(s.submittedAt) }), h("td", { text: last ? `${last.by.name}: ${last.comment || last.decision}` : "—" }),
          h("td", {}, ["pending_review", "changes_requested"].includes(s.status) ? h("button", { class: "btn small", onclick: async () => { try { await api("POST", `/api/contributions/${s.id}/withdraw`); render(); } catch (err) { toast(err.message, true); } }, text: "Withdraw" }) : null));
      })))));
  });

  // ------------------------------------------------------------------ pages: reviews
  route("/reviews", async (page) => {
    page.append(h("div", { class: "page-title", text: "Review queue" }), h("p", { class: "page-sub", text: "Submissions waiting in marketplaces where you are a reviewer or admin. Read every file before approving: skills are instructions agents will follow." }));
    const d = await get("/api/reviews");
    S.reviews = d.submissions.length; paintReviewCount();
    if (!d.submissions.length) { page.append(h("div", { class: "empty", text: "Nothing to review. 🎉" })); return; }
    page.append(h("div", { class: "grid" }, d.submissions.map((s) =>
      h("article", { class: "card", tabindex: "0", onclick: () => reviewDialog(s) },
        h("div", { class: "card-head" }, h("span", { class: "icon-tile", text: s.metadata.icon || "🧩" }),
          h("div", {}, h("h3", { text: s.metadata.name || s.slug }), h("div", { class: "by", text: `by ${s.author.name} · ${s.marketplaceName}` }),
            h("div", { class: "meta-row" }, h("span", { class: "ver", text: `v${s.metadata.version}` }), `${s.type} · ${ago(s.submittedAt)}`))),
        h("p", { class: "desc", text: s.metadata.description }),
        h("div", { class: "card-foot" }, s.validation.warnings.length ? h("span", { class: "lock", text: plural(s.validation.warnings.length, "check") }) : h("span", { class: "status approved", text: "Checks passed" }),
          s.isMine ? h("span", { class: "lock", text: "Yours" }) : null, h("span", { style: "margin-left:auto", text: "Open →" }))))));
  });
  async function reviewDialog(summary) {
    const s = await get(`/api/contributions/${summary.id}`);
    const view = h("div", {});
    const skillMd = s.files["SKILL.md"] || "";
    const tabs = { preview: () => h("div", { class: "md", html: Md.render(Md.splitFrontmatter(skillMd).body) }),
      files: () => h("div", {}, Object.entries(s.files).map(([p, c]) => h("details", {}, h("summary", { class: "mono", text: p }), h("pre", { class: "raw", text: c })))),
      checks: () => h("ul", { class: "issues" }, s.validation.warnings.length ? s.validation.warnings.map((w) => h("li", { class: "w", text: `${w.path ? w.path + ": " : ""}${w.message}` })) : h("li", { class: "ok", text: "No warnings." })) };
    const tabBar = seg([["preview", "Preview"], ["files", `Files (${Object.keys(s.files).length})`], ["checks", `Checks (${s.validation.warnings.length})`]], "preview", (v) => view.replaceChildren(tabs[v]()));
    view.replaceChildren(tabs.preview());
    const comment = h("textarea", { class: "input square", style: "min-height:70px;font-family:var(--font)", placeholder: "Comment for the author (required to reject or request changes)", "aria-label": "Review comment" });
    const decide = async (decision) => {
      try { await api("POST", `/api/reviews/${s.id}`, { decision, comment: comment.value }); close(); toast(decision === "approve" ? "Approved and published" : "Sent back to the author"); render(); }
      catch (err) { toast(err.message, true); }
    };
    const close = modal(`Review ${s.metadata.name || s.slug}`, h("div", {},
      h("p", { class: "by", text: `${s.type === "update" ? "Update" : "New skill"} · v${s.metadata.version} · ${s.metadata.category} · by ${s.author.name} (${s.author.upn})` }),
      s.notes ? h("blockquote", { class: "md", text: s.notes }) : null,
      summary.isMine ? h("p", { class: "lock", text: "This is your own submission. Another reviewer should approve it." }) : null,
      tabBar, h("div", { style: "margin:12px 0" }, view), comment),
      [h("button", { class: "btn danger", onclick: () => decide("reject"), text: "Reject" }), h("button", { class: "btn", onclick: () => decide("request_changes"), text: "Request changes" }), h("button", { class: "btn primary", onclick: () => decide("approve"), text: "Approve & publish" })]);
  }

  // ------------------------------------------------------------------ pages: admin
  route("/admin", async (page, _m, query) => {
    const d = await get("/api/marketplaces");
    const manageable = d.marketplaces.filter((m) => m.canManage);
    page.append(h("div", { class: "page-title", text: "Marketplaces & access" }),
      h("p", { class: "page-sub", text: "Decide who can see each marketplace, down to individual people. Grants can go to a person (by sign-in name or object id) or an Entra group, and can expire." }));
    if (!manageable.length) { page.append(h("div", { class: "empty", text: "You don't administer any marketplace." })); return; }
    let current = query.get("mp") && manageable.find((m) => m.id === query.get("mp")) ? query.get("mp") : manageable[0].id;
    let tab = "access";
    const list = h("div", {});
    const detail = h("div", {});
    const paintList = () => list.replaceChildren(h("div", { class: "panel" }, h("h3", { text: "Marketplaces" }),
      manageable.map((m) => h("button", { class: "nav-item" + (m.id === current ? " active" : ""), onclick: () => { current = m.id; paintList(); paintDetail(); } },
        h("span", { text: m.name }), h("span", { class: "count", style: m.visibility === "public" ? "background:#2d6a3a" : "", text: m.visibility === "public" ? "public" : "restricted" }))),
      d.isGlobalAdmin ? h("button", { class: "btn small", style: "margin-top:10px", onclick: newMarketplace }, icon("plus", 12), "New marketplace") : null,
      d.isGlobalAdmin ? h("button", { class: "btn small", style: "margin:10px 0 0 6px", onclick: () => { tab = "audit"; paintDetail(); } }, "Audit log") : null));
    async function paintDetail() {
      const m = manageable.find((x) => x.id === current);
      if (tab === "audit") {
        const a = await get("/api/audit?limit=200");
        detail.replaceChildren(h("div", { class: "panel" }, h("div", { class: "actions", style: "margin:0 0 10px" }, h("h3", { style: "margin:0", text: "Audit log" }), h("span", { class: "spacer" }), h("button", { class: "btn small", onclick: () => { tab = "access"; paintDetail(); }, text: "Back" })),
          h("table", { class: "table" }, h("thead", {}, h("tr", {}, ["When", "Event", "By", "Details"].map((t) => h("th", { text: t })))),
            h("tbody", {}, a.events.map((e) => h("tr", {}, h("td", { text: new Date(e.at).toLocaleString() }), h("td", { text: e.type.replace(/_/g, " ") }), h("td", { text: (e.actor || {}).name || "system" }),
              h("td", { class: "by", text: [e.marketplace, e.principal, e.role, e.decision, e.agent].filter(Boolean).join(" · ") })))))));
        return;
      }
      const g = await get(`/api/marketplaces/${m.id}/grants`);
      const vis = h("select", { class: "select" }, [["public", "Public: everyone in the organization"], ["restricted", "Restricted: only people granted access"]].map(([v, l]) => h("option", { value: v, selected: m.visibility === v, text: l })));
      const contrib = h("select", { class: "select" }, [["open", "Anyone who can see it"], ["members", "Only people with a role here"], ["admins", "Admins only"]].map(([v, l]) => h("option", { value: v, selected: m.contribution === v, text: l })));
      const name = h("input", { class: "input square", value: m.name, "aria-label": "Name" });
      const desc = h("input", { class: "input square", value: m.description || "", "aria-label": "Description" });
      const save = async () => {
        try { const r = await api("PATCH", `/api/marketplaces/${m.id}`, { name: name.value, description: desc.value, visibility: vis.value, contribution: contrib.value }); Object.assign(m, r); toast("Saved"); paintList(); paintDetail(); }
        catch (err) { toast(err.message, true); }
      };
      detail.replaceChildren(
        h("div", { class: "panel" }, h("h3", { text: `${m.name} settings` }),
          h("div", { class: "form-grid" }, h("div", { class: "field" }, h("label", { text: "Name" }), name), h("div", { class: "field" }, h("label", { text: "Description" }), desc),
            h("div", { class: "field" }, h("label", { text: "Who can see it" }), vis), h("div", { class: "field" }, h("label", { text: "Who can contribute" }), contrib),
            h("div", { class: "field" }, h("button", { class: "btn", onclick: save, text: "Save" })))),
        h("div", { class: "panel" }, h("h3", { text: "People and groups" }),
          h("p", { class: "by", text: "audience: find and install · reviewer: also approve submissions · admin: also manage this page" }),
          grantsTable(g.grants, async (x) => { try { await api("DELETE", `/api/grants/${x.id}`); paintDetail(); } catch (err) { toast(err.message, true); } }),
          h("div", { style: "margin-top:12px" }, grantForm(["audience", "reviewer", "admin"], async (b) => { const r = await api("POST", `/api/marketplaces/${m.id}/grants`, b); if (r.note) toast(r.note); paintDetail(); }))));
    }
    function newMarketplace() {
      const id = h("input", { class: "input square", placeholder: "e.g. hr-skills", "aria-label": "Id" });
      const nm = h("input", { class: "input square", placeholder: "HR Skills", "aria-label": "Name" });
      const vis = h("select", { class: "select" }, h("option", { value: "restricted", text: "Restricted" }), h("option", { value: "public", text: "Public" }));
      const close = modal("New marketplace", h("div", { class: "form-grid" }, h("div", { class: "field" }, h("label", { text: "Id (used in URLs and MCP)" }), id), h("div", { class: "field" }, h("label", { text: "Name" }), nm), h("div", { class: "field" }, h("label", { text: "Visibility" }), vis)),
        [h("button", { class: "btn primary", onclick: async () => { try { const r = await api("POST", "/api/marketplaces", { id: id.value, name: nm.value, visibility: vis.value, contribution: "members" }); close(); toast(`Created ${r.name}`); go(`/admin?mp=${r.id}`); render(); } catch (err) { toast(err.message, true); } }, text: "Create" })]);
    }
    page.append(h("div", { class: "two-col", style: "grid-template-columns:260px 1fr" }, list, detail));
    paintList(); await paintDetail();
  });

  // ------------------------------------------------------------------ pages: connect / access / start
  route("/connect", async (page) => {
    const url = S.cfg.mcpUrl;
    const uploadSteps = (where) => h("div", {},
      h("p", { text: `${where} adds skills by upload. Open a skill, select Get skill, choose ${where}, and follow the steps. The download is an upload-ready .zip with SKILL.md at its root.` }),
      h("p", {}, h("a", { href: "#/skills", text: "Browse skills →" })));
    const panes = {
      vscode: () => h("div", {}, h("p", { text: "Add to .vscode/mcp.json (or your user MCP settings), then start the server from MCP: List Servers. VS Code signs you in with your work account when it first connects. In Copilot Chat, enable this server's tools and ask for a skill." }),
        codeBlock(JSON.stringify({ servers: { "skills-marketplace": { type: "http", url } } }, null, 2), "mcp.json")),
      studio: () => h("div", {}, h("p", { text: "Upload a skill to an agent: open the agent > Build tab > Skills > Add skill, and upload the .zip from Get skill. To let an agent search and fetch skills itself, add this server as a tool: agent > Tools > Add tool > Model Context Protocol, then enter:" }),
        h("table", { class: "kv" }, h("tbody", {}, [["Server URL", url], ["Authentication", "OAuth 2.0 (manual)"], ["Authorization URL", `${S.cfg.authority}/oauth2/v2.0/authorize`], ["Token URL", `${S.cfg.authority}/oauth2/v2.0/token`], ["Scope", S.cfg.scope || "(set ENTRA_CLIENT_ID)"], ["Client ID / secret", "From a client app registration your admin creates (see docs/connect-agents.md)"]].map(([k, v]) => h("tr", {}, h("th", { text: k.toUpperCase() }), h("td", { class: "mono", text: v })))))),
      m365: () => h("div", {}, uploadSteps("Microsoft 365 Copilot"),
        h("p", { class: "by", text: "Personal skills: Plugins > Add. Agent skills: Agent Builder > Configure > Skills > Add. An admin can also make this marketplace's MCP server available in Microsoft 365 Copilot experiences from the Microsoft 365 admin center and scope it to users or groups." }), codeBlock(url, "MCP URL")),
      cowork: () => h("div", {}, uploadSteps("Copilot Cowork"), h("p", { class: "by", text: "In Microsoft 365 Copilot, switch to Cowork and open Plugins > Add. To give everyone a skill, an admin packages it as a Copilot Cowork plugin and publishes it to the tenant." })),
      autopilot: () => h("div", {}, uploadSteps("Microsoft Autopilot"), h("p", { class: "by", text: "In Autopilot: Plugins > Add > Upload skill. Autopilot is a Frontier preview, so availability depends on your organization's settings." })),
    };
    const pane = h("div", {});
    page.append(h("div", { class: "page-title" }, "Connect your Microsoft apps", h("span", { class: "badge-mcp", text: "MCP" })),
      h("p", { class: "page-sub", text: "Use these skills in VS Code, Microsoft 365 Copilot, Copilot Cowork, Copilot Studio and Microsoft Autopilot. Each person signs in with their own work account, so they only ever see what they are allowed to see." }),
      h("div", { class: "panel" }, h("h3", { text: "MCP server URL (VS Code, Copilot Studio)" }), codeBlock(url, "MCP URL")),
      h("div", { class: "panel" }, seg([["vscode", "VS Code"], ["m365", "Microsoft 365 Copilot"], ["cowork", "Copilot Cowork"], ["studio", "Copilot Studio"], ["autopilot", "Autopilot"]], "vscode", (v) => pane.replaceChildren(panes[v]())), h("div", { style: "margin-top:12px" }, pane)),
      h("div", { class: "panel" }, h("h3", { text: "Tools this server offers" }), h("table", { class: "table" }, h("tbody", {},
        [["get_my_access", "Your identity, roles and the restricted marketplaces you can see"], ["list_skill_categories", "Catalog overview with counts"], ["list_skills", "Browse with filters"], ["search_skills", "Find a skill for a task"],
         ["get_skill / get_skill_content", "Review a skill and its files"], ["install_skill", "Files + install steps for your Microsoft app"], ["validate_skill_contribution", "Check a package (saves nothing)"],
         ["contribute_skill", "Submit for review"], ["get_contribution_status", "Track your submissions"], ["list_pending_reviews / review_submission", "Reviewers only"]].map(([n, d]) => h("tr", {}, h("td", { class: "mono", text: n }), h("td", { text: d })))))));
    pane.replaceChildren(panes.vscode());
  });

  route("/access", async (page) => {
    const a = await get("/api/me/access");
    S.access = a;
    page.append(h("div", { class: "page-title", text: "My access" }),
      h("p", { class: "page-sub" }, "Signed in as ", h("strong", { text: a.user.name }), ` (${a.user.upn})`),
      h("div", { class: "kpis" },
        [["Global admin", a.skillsAdmin ? "Yes" : "No"], ["Restricted marketplaces", a.restrictedMarketplaces.length], ["Skills shared with you individually", a.individualSkillGrants], ["Group membership checked via", a.groupMembership]].map(([l, n]) =>
          h("div", { class: "tile", style: "cursor:default" }, h("div", { class: "n", style: "font-size:20px", text: String(n) }), h("div", { class: "l", text: l })))),
      h("div", { class: "panel" }, h("h3", { text: "Restricted marketplaces" }),
        a.restrictedMarketplaces.length ? h("table", { class: "table" }, h("thead", {}, h("tr", {}, ["Marketplace", "Your roles", "Skills visible", "Can review"].map((t) => h("th", { text: t })))),
          h("tbody", {}, a.restrictedMarketplaces.map((m) => h("tr", {}, h("td", {}, m.name, " ", h("span", { class: "mono", text: `(${m.slug})` })), h("td", { text: m.roles.join(", ") || "—" }), h("td", { text: String(m.skills) }), h("td", { text: m.canReview ? "Yes" : "No" })))))
          : h("p", { class: "by", text: "None. If you expected one, ask its admin to add you." })),
      h("div", { class: "panel" }, h("h3", { text: "Public marketplaces" }), h("table", { class: "table" }, h("tbody", {}, a.publicMarketplaces.map((m) => h("tr", {}, h("td", { text: m.name }), h("td", { text: `${m.skills} skills` }), h("td", { text: m.canReview ? "You review here" : "" })))))),
      a.groupMembership === "unavailable" ? h("p", { class: "lock", text: "Group membership could not be read, so access given to your groups may be missing. Try again shortly." }) : null);
  });

  route("/start", async (page) => {
    const step = (n, t, d, link, label) => h("div", { class: "panel" }, h("div", { class: "round-ico", text: String(n) }), h("h3", { style: "margin-top:10px", text: t }), h("p", { class: "by", text: d }), h("a", { href: link, text: label }));
    page.append(h("div", { class: "page-title", text: "Get started" }), h("p", { class: "page-sub", text: `${S.cfg.productName} is where ${S.cfg.orgName} shares reusable instructions ("skills") that make AI agents better at specific tasks.` }),
      h("div", { class: "grid" },
        step(1, "Find a skill", "Search by task or browse by category, marketplace and platform. Certified skills have been reviewed by the business.", "#/skills", "Browse skills →"),
        step(2, "Install it", "Open a skill and choose Get skill for steps for VS Code, Microsoft 365 Copilot, Copilot Cowork, Copilot Studio or Autopilot.", "#/connect", "Connect your apps →"),
        step(3, "Share your own", "Write a SKILL.md (or upload a folder), check it, and submit. A reviewer approves it before others can see it.", "#/contribute", "Contribute →")),
      h("div", { class: "panel" }, h("h3", { text: "How access works" }), h("table", { class: "table" },
        h("thead", {}, h("tr", {}, ["", "Find & install", "Approve submissions", "Manage access"].map((t) => h("th", { text: t })))),
        h("tbody", {}, [["Everyone (public marketplaces)", "Yes", "", ""], ["audience", "Yes", "", ""], ["reviewer", "Yes", "Yes", ""], ["admin", "Yes", "Yes", "Yes"], ["Shared with you (one skill)", "That skill", "", ""]].map((r) => h("tr", {}, r.map((c) => h("td", { text: c }))))))));
  });

  // ------------------------------------------------------------------ shell
  function navItem(path, label, ic, extra) {
    return h("a", { class: "nav-item", href: `#${path}`, "data-path": path }, icon(ic), h("span", { text: label }), extra || null);
  }
  let reviewBadge;
  function paintReviewCount() { if (reviewBadge) { reviewBadge.textContent = String(S.reviews); reviewBadge.style.display = S.reviews ? "" : "none"; } }
  function userMenu(anchor) {
    const existing = document.querySelector(".menu"); if (existing) { existing.remove(); return; }
    const u = Auth.user();
    const menu = h("div", { class: "menu", role: "menu" }, h("div", { style: "padding:6px 8px 10px" }, h("strong", { text: u.name }), h("div", { class: "by", text: u.upn })));
    if (S.cfg.authMode === "dev") {
      menu.append(h("div", { class: "nav-section-title", text: "Switch demo persona" }), ...(S.cfg.devPersonas || []).map((p) =>
        h("button", { class: "persona" + (p.upn === u.upn ? " on" : ""), onclick: () => { Auth.setDevUser(p.upn); window.location.reload(); } }, h("strong", { text: p.name }), h("small", { text: p.about }))));
    } else {
      menu.append(h("button", { class: "persona", onclick: () => Auth.logout(), text: "Sign out" }));
    }
    document.body.appendChild(menu);
    setTimeout(() => document.addEventListener("click", function off(e) { if (!menu.contains(e.target) && e.target !== anchor) { menu.remove(); document.removeEventListener("click", off); } }), 0);
  }
  function shell() {
    const canReview = S.mps.some((m) => m.canReview);
    const canManage = S.mps.some((m) => m.canManage);
    reviewBadge = h("span", { class: "count" });
    const root = h("div", { class: "shell" });
    const u = Auth.user();
    const avatar = h("button", { class: "avatar", "aria-label": `Account: ${u.name}`, text: initials(u.name), onclick: () => userMenu(avatar) });
    const brandMark = S.cfg.logoUrl ? h("img", { src: S.cfg.logoUrl, alt: "" }) : h("img", { src: "logo.svg", alt: "" });
    root.append(
      h("header", { class: "topbar" },
        h("div", { class: "brand" }, brandMark, h("span", { text: S.cfg.productName }),
          h("button", { class: "icon-btn", "aria-label": "Collapse navigation", onclick: () => root.classList.toggle("collapsed") }, icon("menu", 16))),
        h("div", { class: "org-title", text: S.cfg.orgName }),
        h("div", { class: "top-actions" }, h("button", { class: "pill-btn", onclick: () => go("/skills") }, icon("search", 14), "Search skills"), avatar)),
      h("nav", { class: "sidebar", "aria-label": "Main" },
        navItem("/", "Home", "home"), navItem("/start", "Get Started", "start"), navItem("/skills", "Skills", "skills"), navItem("/authors", "Authors", "authors"),
        h("button", { class: "contribute-btn", onclick: () => go("/contribute") }, h("span", { class: "round-ico", style: "width:22px;height:22px;background:rgba(255,255,255,.25)" }, icon("plus", 14)), h("span", { text: "Contribute" })),
        h("div", { class: "nav-spacer" }),
        h("a", { class: "nav-item connect-item", href: "#/connect", "data-path": "/connect" }, icon("plug"), h("span", { text: "Connect your apps" }), h("span", { class: "badge-mcp", text: "MCP" })),
        navItem("/access", "My access", "key"), navItem("/submissions", "My submissions", "inbox"),
        canReview ? navItem("/reviews", "Reviews", "check", reviewBadge) : null,
        canManage ? navItem("/admin", "Marketplaces & access", "settings") : null,
        h("button", { class: "nav-item", onclick: () => { const t = document.documentElement.dataset.theme === "light" ? "dark" : "light"; document.documentElement.dataset.theme = t; localStorage.setItem("smk.theme", t); } }, icon("sun"), h("span", { text: "Appearance" })),
        h("a", { class: "nav-item", href: "#/start" }, icon("help"), h("span", { text: "Help" }))),
      main = h("main", { class: "main", id: "main", tabindex: "-1" }));
    if (S.cfg.authMode === "dev") root.prepend(h("div", { class: "dev-banner", text: S.cfg.demoBanner || "Local demo mode: sample data and demo personas. Use the avatar menu to switch persona." }));
    if (S.cfg.authMode === "dev") root.style.gridTemplateRows = "auto 52px 1fr";
    document.getElementById("root").replaceChildren(root);
    paintReviewCount();
  }

  function applyBrand(cfg) {
    const ok = /^#[0-9a-f]{6}$/i.test(cfg.brandColor || "");
    if (ok) {
      const n = parseInt(cfg.brandColor.slice(1), 16), mix = (c) => Math.round(c + (255 - c) * 0.4);
      const lighter = `rgb(${mix(n >> 16)}, ${mix((n >> 8) & 255)}, ${mix(n & 255)})`;
      document.documentElement.style.setProperty("--brand", cfg.brandColor);
      document.documentElement.style.setProperty("--brand-2", lighter);
    }
    document.title = `${cfg.productName} - ${cfg.orgName}`;
    const theme = localStorage.getItem("smk.theme"); if (theme) document.documentElement.dataset.theme = theme;
  }

  async function boot() {
    const root = document.getElementById("root");
    try {
      S.cfg = await (await fetch("/api/config")).json();
      applyBrand(S.cfg);
      const signedIn = await Auth.init(S.cfg);
      if (!signedIn) {
        root.replaceChildren(h("div", { class: "signin" }, h("div", { class: "box" }, h("img", { src: S.cfg.logoUrl || "logo.svg", alt: "", width: 56, height: 56 }),
          h("h1", { text: S.cfg.productName }), h("p", { class: "by", text: `Sign in with your ${S.cfg.orgName} work account to see the skills you have access to.` }),
          h("button", { class: "btn primary", onclick: () => Auth.login(), text: "Sign in" }))));
        return;
      }
      const [mps, cats] = await Promise.all([get("/api/marketplaces"), get("/api/categories")]);
      S.mps = mps.marketplaces; S.agents = cats.supportedAgents;
      shell();
      if (S.mps.some((m) => m.canReview)) get("/api/reviews").then((r) => { S.reviews = r.submissions.length; paintReviewCount(); }).catch(() => {});
      window.addEventListener("hashchange", render);
      render();
    } catch (err) {
      root.replaceChildren(h("div", { class: "signin" }, h("div", { class: "box" }, h("h1", { text: "Can't load the marketplace" }), h("p", { class: "by", text: err.message }),
        h("button", { class: "btn", onclick: () => { sessionStorage.clear(); window.location.assign(window.location.pathname); }, text: "Try again" }))));
    }
  }
  boot();
})();
