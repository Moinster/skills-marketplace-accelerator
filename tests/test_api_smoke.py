"""End-to-end check of the REST API + web assets through the zero-dependency preview server."""
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
import io

import helpers  # noqa: F401  (sets sys.path)

os.environ["AUTH_MODE"] = "dev"
os.environ["STORE"] = "memory"
os.environ["QUIET"] = "1"
from http.server import ThreadingHTTPServer  # noqa: E402

from app import devserver  # noqa: E402

JORDAN, SAM, RILEY, ADMIN = ("jordan.newhire@contoso.dev", "sam.seller@contoso.dev",
                             "riley.reviewer@contoso.dev", "admin@contoso.dev")


class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), devserver.Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, method, path, user=JORDAN, body=None, raw=False):
        req = urllib.request.Request(self.base + path, method=method, headers={"X-Dev-User": user},
                                     data=json.dumps(body).encode() if body is not None else None)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as r:
                data = r.read()
                return r.status, (data if raw else json.loads(data))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_config_and_static(self):
        status, cfg = self.call("GET", "/api/config")
        self.assertEqual(status, 200)
        self.assertEqual(cfg["authMode"], "dev")
        self.assertEqual(len(cfg["devPersonas"]), 5)
        for path in ("/", "/app.js", "/styles.css", "/md.js", "/auth.js", "/logo.svg"):
            status, body = self.call("GET", path, raw=True)
            self.assertEqual(status, 200, path)
            self.assertTrue(body)

    def test_visibility_per_persona(self):
        seen = {u: {r["slug"] for r in self.call("GET", "/api/skills?limit=100", user=u)[1]["results"]}
                for u in (JORDAN, SAM, ADMIN)}
        restricted = {"board-update-drafter", "customer-meeting-prep", "month-end-close-checklist"}
        self.assertFalse(seen[JORDAN] & restricted)
        self.assertEqual(seen[SAM] & restricted, {"board-update-drafter", "customer-meeting-prep"})
        self.assertEqual(seen[ADMIN] & restricted, restricted)

    def test_hidden_is_404(self):
        self.assertEqual(self.call("GET", "/api/skills/board-update-drafter")[0], 404)
        self.assertEqual(self.call("GET", "/api/skills/board-update-drafter", user=SAM)[0], 200)

    def test_search_and_home(self):
        _, r = self.call("GET", "/api/skills?q=meeting%20follow-ups")
        self.assertEqual(r["results"][0]["slug"], "meeting-follow-up")
        _, home = self.call("GET", "/api/home")
        self.assertTrue(home["featured"])
        self.assertTrue(home["activity"])

    def test_download_zip(self):
        status, data = self.call("GET", "/api/skills/meeting-follow-up/download", raw=True)
        self.assertEqual(status, 200)
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertIn("SKILL.md", names)  # at the root, ready to upload
        self.assertIn("references/recap-template.md", names)

    def test_contribute_review_publish(self):
        files = {"SKILL.md": "---\nname: travel-planner\ndescription: Plans business travel from calendar and "
                 "confirmation emails. Use when the user says plan my trip.\nlicense: MIT\nmetadata:\n"
                 "  version: 1.0.0\n  agents: [copilot-cowork]\n---\n\n# Travel planner\n\n1. Find the trip.\n"}
        status, v = self.call("POST", "/api/contributions/validate", body={"marketplace": "global", "files": files})
        self.assertEqual(status, 200)
        self.assertTrue(v["ok"], v)
        status, sub = self.call("POST", "/api/contributions", body={"marketplace": "global", "files": files})
        self.assertEqual(status, 200, sub)
        self.assertEqual(self.call("GET", "/api/skills/travel-planner", user=SAM)[0], 404)
        _, q = self.call("GET", "/api/reviews", user=RILEY)
        self.assertIn(sub["id"], [s["id"] for s in q["submissions"]])
        status, out = self.call("POST", f"/api/reviews/{sub['id']}", user=RILEY, body={"decision": "approve"})
        self.assertEqual(status, 200, out)
        self.assertEqual(self.call("GET", "/api/skills/travel-planner", user=SAM)[0], 200)

    def test_audience_cannot_grant(self):
        status, body = self.call("POST", "/api/marketplaces/sales-excellence/grants", user=SAM,
                                 body={"principalType": "user", "principalName": JORDAN, "role": "audience"})
        self.assertEqual(status, 403, body)

    def test_unknown_persona_401_with_resource_metadata(self):
        status, body = self.call("GET", "/api/me/access", user="nobody@contoso.dev")
        self.assertEqual(status, 401)
        _, prm = self.call("GET", "/.well-known/oauth-protected-resource")
        self.assertTrue(prm["resource"].endswith("/mcp"))


if __name__ == "__main__":
    unittest.main()
