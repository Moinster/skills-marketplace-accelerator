/* Sign-in for the web app.
   entra: OAuth 2.0 authorization code + PKCE against Microsoft Entra ID (SPA platform), no library needed.
   dev:   local-only persona switcher (the server refuses dev mode on Azure). */
(function () {
  const KEY = "smk.tokens";
  const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const rand = (n) => b64url(crypto.getRandomValues(new Uint8Array(n)));
  const sha256 = async (s) => b64url(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)));
  const decode = (jwt) => { try { return JSON.parse(atob(jwt.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))); } catch { return {}; } };

  const Auth = {
    cfg: null, tokens: null,
    redirectUri() { return window.location.origin + "/"; },
    load() { try { this.tokens = JSON.parse(sessionStorage.getItem(KEY) || "null"); } catch { this.tokens = null; } },
    save(t) { this.tokens = t; sessionStorage.setItem(KEY, JSON.stringify(t)); },

    async init(cfg) {
      this.cfg = cfg;
      if (cfg.authMode === "dev") return true;
      this.load();
      const params = new URLSearchParams(window.location.search);
      if (params.get("code")) { await this.redeem(params.get("code"), params.get("state")); return true; }
      if (params.get("error")) throw new Error(params.get("error_description") || params.get("error"));
      if (this.tokens && this.tokens.expiresAt > Date.now() + 60000) return true;
      if (this.tokens && this.tokens.refresh) { try { await this.refresh(); return true; } catch { /* fall through */ } }
      return false;
    },

    async login() {
      const verifier = rand(48), state = rand(16);
      sessionStorage.setItem("smk.pkce", JSON.stringify({ verifier, state, hash: window.location.hash }));
      const q = new URLSearchParams({
        client_id: this.cfg.clientId, response_type: "code", redirect_uri: this.redirectUri(), response_mode: "query",
        scope: `${this.cfg.scope} openid profile offline_access`, state, code_challenge: await sha256(verifier),
        code_challenge_method: "S256", prompt: "select_account",
      });
      window.location.assign(`${this.cfg.authority}/oauth2/v2.0/authorize?${q}`);
    },

    async token(body) {
      const res = await fetch(`${this.cfg.authority}/oauth2/v2.0/token`, {
        method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ client_id: this.cfg.clientId, scope: `${this.cfg.scope} openid profile offline_access`, ...body }),
      });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error_description || j.error || "Sign-in failed");
      this.save({ access: j.access_token, refresh: j.refresh_token || (this.tokens && this.tokens.refresh), expiresAt: Date.now() + j.expires_in * 1000 });
    },

    async redeem(code, state) {
      const saved = JSON.parse(sessionStorage.getItem("smk.pkce") || "{}");
      sessionStorage.removeItem("smk.pkce");
      if (!saved.state || saved.state !== state) throw new Error("Sign-in state did not match. Please try again.");
      await this.token({ grant_type: "authorization_code", code, redirect_uri: this.redirectUri(), code_verifier: saved.verifier });
      window.history.replaceState(null, "", "/" + (saved.hash || "#/"));
    },

    async refresh() { await this.token({ grant_type: "refresh_token", refresh_token: this.tokens.refresh }); },

    async headers() {
      if (this.cfg.authMode === "dev") return { "X-Dev-User": localStorage.getItem("smk.devUser") || "admin@contoso.dev" };
      if (!this.tokens) return {};
      if (this.tokens.expiresAt < Date.now() + 60000 && this.tokens.refresh) { try { await this.refresh(); } catch { this.logout(true); } }
      return { Authorization: `Bearer ${this.tokens.access}` };
    },

    user() {
      if (this.cfg.authMode === "dev") {
        const upn = localStorage.getItem("smk.devUser") || "admin@contoso.dev";
        const p = (this.cfg.devPersonas || []).find((x) => x.upn === upn) || { name: upn, upn };
        return { name: p.name, upn: p.upn };
      }
      const c = decode((this.tokens || {}).access || "");
      return { name: c.name || c.preferred_username || "Signed in", upn: c.preferred_username || "" };
    },

    setDevUser(upn) { localStorage.setItem("smk.devUser", upn); },
    logout(silent) {
      sessionStorage.removeItem(KEY); this.tokens = null;
      if (!silent && this.cfg.authMode !== "dev") window.location.assign(`${this.cfg.authority}/oauth2/v2.0/logout?post_logout_redirect_uri=${encodeURIComponent(this.redirectUri())}`);
    },
  };
  window.Auth = Auth;
})();
