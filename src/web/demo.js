/* Read-only demo mode for GitHub Pages (added only by scripts/build_pages.py).
 * Answers the web app's /api calls from responses the real service produced at build time,
 * one bundle per demo persona. Writes are declined with a friendly message. */
(function () {
  "use strict";
  const realFetch = window.fetch.bind(window);
  let config = null;
  const bundles = {};
  const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
  const READ_ONLY = { error: "read_only_demo", message: "This is a read-only demo. Deploy the marketplace to Azure to like, contribute, review and manage access." };

  async function getConfig() {
    if (!config) config = await (await realFetch("demo/config.json")).json();
    return config;
  }
  async function bundleFor(headers) {
    const cfg = await getConfig();
    const h = new Headers(headers || {});
    const upn = h.get("X-Dev-User") || "admin@contoso.dev";
    const file = cfg.demoBundles[upn] || Object.values(cfg.demoBundles)[0];
    if (!bundles[file]) bundles[file] = await (await realFetch(file)).json();
    return bundles[file];
  }
  const words = (t) => (t || "").toLowerCase().split(/[^a-z0-9]+/).filter(Boolean).map((w) => (w.length > 3 && w.endsWith("s") ? w.slice(0, -1) : w));

  function listSkills(all, q) {
    let items = all.results.slice();
    const eq = (a, b) => (a || "").toLowerCase() === (b || "").toLowerCase();
    if (q.get("category")) items = items.filter((s) => eq(s.category, q.get("category")));
    if (q.get("agent")) items = items.filter((s) => (s.agents || []).includes(q.get("agent")));
    if (q.get("marketplace")) items = items.filter((s) => s.marketplaceSlug === q.get("marketplace") || eq(s.marketplace, q.get("marketplace")));
    if (q.get("tag")) items = items.filter((s) => (s.tags || []).some((t) => eq(t, q.get("tag"))));
    if (q.get("author")) items = items.filter((s) => eq(s.author, q.get("author")));
    if (q.get("certified") === "true") items = items.filter((s) => s.certified);
    if (q.get("q")) {
      const terms = new Set(words(q.get("q")));
      const score = (s) => {
        const hit = (text, w) => words(text).filter((x) => terms.has(x)).length * w;
        return hit(s.name, 3) + hit((s.tags || []).join(" "), 2) + hit(s.description, 1) + hit(s.category, 1) + hit(s.author, 0.5);
      };
      items = items.map((s) => [score(s), s]).filter(([n]) => n > 0).sort((a, b) => b[0] - a[0]).map(([, s]) => s);
    } else {
      const sort = q.get("sort") || "popular";
      const by = { popular: (a, b) => b.installs - a.installs, likes: (a, b) => b.likes - a.likes, name: (a, b) => a.name.localeCompare(b.name),
        newest: (a, b) => (b.updatedAt || "").localeCompare(a.updatedAt || "") }[sort] || ((a, b) => b.installs - a.installs);
      items.sort(by);
    }
    return { ...all, total: items.length, count: items.length, offset: 0, results: items };
  }

  window.fetch = async function (input, init) {
    const url = new URL(typeof input === "string" ? input : input.url, window.location.href);
    const path = url.pathname.replace(/^.*?(\/api\/)/, "/api/");
    if (!path.startsWith("/api/")) return realFetch(input, init);
    const method = ((init && init.method) || "GET").toUpperCase();
    if (path === "/api/config") return json(200, await getConfig());
    const b = await bundleFor(init && init.headers);
    const decoded = decodeURIComponent(path);
    if (method === "POST" && /\/install$/.test(decoded)) {
      const agent = JSON.parse((init && init.body) || "{}").agent;
      const hit = b[`POST ${decoded} ${agent}`];
      return hit ? json(hit.status, hit.body) : json(404, { error: "not_found", message: "Skill not found." });
    }
    if (method !== "GET") return json(400, READ_ONLY);
    const dl = decoded.match(/^\/api\/skills\/([^/]+)\/download$/);
    if (dl) {
      if (!b[`GET /api/skills/${dl[1]}`] || b[`GET /api/skills/${dl[1]}`].status !== 200) return json(404, { error: "not_found", message: "Skill not found." });
      const res = await realFetch(`demo/zips/${dl[1]}.zip`);
      return new Response(await res.blob(), { status: res.status, headers: { "Content-Type": "application/zip" } });
    }
    if (decoded === "/api/skills") return json(200, listSkills(b["GET /api/skills"].body, url.searchParams));
    const key = `GET ${decoded}${url.search && decoded === "/api/audit" ? url.search : ""}`;
    const hit = b[key];
    if (hit) return json(hit.status, hit.body);
    if (decoded === "/api/activity") return json(200, (b["GET /api/home"].body || {}).activity ? { events: b["GET /api/home"].body.activity } : { events: [] });
    return json(404, { error: "not_found", message: "Not found." });
  };
})();
