"""The GitHub Pages demo must show each persona exactly what the real service shows them."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class PagesDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "site")
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_pages.py"), "--out", cls.out],
                       check=True, capture_output=True)
        with open(os.path.join(cls.out, "demo", "config.json"), encoding="utf-8") as fh:
            cls.config = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def bundle(self, upn):
        with open(os.path.join(self.out, self.config["demoBundles"][upn]), encoding="utf-8") as fh:
            return json.load(fh)

    def visible(self, upn):
        return {s["slug"] for s in self.bundle(upn)["GET /api/skills"]["body"]["results"]}

    def test_site_files(self):
        for name in ("index.html", "app.js", "demo.js", "styles.css", ".nojekyll"):
            self.assertTrue(os.path.exists(os.path.join(self.out, name)), name)
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as fh:
            self.assertIn('<script src="demo.js"></script>', fh.read())
        self.assertTrue(self.config["demo"])
        self.assertEqual(self.config["authMode"], "dev")

    def test_permissions_per_persona(self):
        self.assertEqual(self.visible("jordan.newhire@contoso.dev"),
                         {"meeting-follow-up", "inbox-triage", "pto-handoff", "weekly-status-report"})
        self.assertIn("month-end-close-checklist", self.visible("maria.finance@contoso.dev"))
        self.assertIn("board-update-drafter", self.visible("sam.seller@contoso.dev"))
        self.assertEqual(len(self.visible("admin@contoso.dev")), 7)

    def test_hidden_skill_not_in_bundle(self):
        b = self.bundle("jordan.newhire@contoso.dev")
        self.assertNotIn("GET /api/skills/board-update-drafter", b)

    def test_install_answers_for_every_app(self):
        b = self.bundle("jordan.newhire@contoso.dev")
        for app in ("vscode", "m365-copilot", "copilot-cowork", "copilot-studio", "autopilot"):
            self.assertEqual(b[f"POST /api/skills/meeting-follow-up/install {app}"]["status"], 200, app)


if __name__ == "__main__":
    unittest.main()
