import unittest

from helpers import ADMIN, JORDAN, RILEY, SAM, make_service, skill_files, who

from app.errors import BadRequest, Conflict, Forbidden, NotFound


class ContributionFlowTests(unittest.TestCase):
    def setUp(self):
        self.svc, self.store = make_service(allow_admin_self_approval=False)

    def test_submit_review_publish(self):
        sub = self.svc.contribute_skill(who(JORDAN), "global", skill_files())
        self.assertEqual(sub["status"], "pending_review")
        self.assertNotIn("team-standup-notes", {r["slug"] for r in self.svc.list_skills(who(SAM))["results"]})
        queue = self.svc.review_queue(who(RILEY))["submissions"]
        self.assertEqual([s["id"] for s in queue], [sub["id"]])
        out = self.svc.review_submission(who(RILEY), sub["id"], "approve")
        self.assertEqual(out["submission"]["status"], "approved")
        self.assertIn("team-standup-notes", {r["slug"] for r in self.svc.list_skills(who(SAM), limit=200)["results"]})

    def test_no_self_approval(self):
        sub = self.svc.contribute_skill(who(RILEY), "global", skill_files())
        with self.assertRaises(Forbidden):
            self.svc.review_submission(who(RILEY), sub["id"], "approve")

    def test_audience_cannot_review(self):
        sub = self.svc.contribute_skill(who(JORDAN), "global", skill_files())
        with self.assertRaises(NotFound):
            self.svc.review_submission(who(SAM), sub["id"], "approve")

    def test_reject_needs_comment(self):
        sub = self.svc.contribute_skill(who(JORDAN), "global", skill_files())
        with self.assertRaises(BadRequest):
            self.svc.review_submission(who(RILEY), sub["id"], "reject")

    def test_cannot_contribute_to_marketplace_you_cannot_see(self):
        with self.assertRaises(NotFound):
            self.svc.contribute_skill(who(JORDAN), "finance-ops", skill_files())

    def test_members_marketplace_accepts_members(self):
        sub = self.svc.contribute_skill(who(SAM), "sales-excellence", skill_files("deal-recap"))
        self.assertEqual(sub["marketplace"], "sales-excellence")

    def test_duplicate_pending_submission(self):
        self.svc.contribute_skill(who(JORDAN), "global", skill_files())
        with self.assertRaises(Conflict):
            self.svc.contribute_skill(who(JORDAN), "global", skill_files())

    def test_name_taken_by_other_author(self):
        report = self.svc.validate_contribution(who(JORDAN), "global", skill_files("meeting-follow-up", "9.0.0"))
        self.assertIn("name_taken", [e["code"] for e in report["errors"]])

    def test_update_requires_higher_version(self):
        sub = self.svc.contribute_skill(who(JORDAN), "global", skill_files())
        self.svc.review_submission(who(RILEY), sub["id"], "approve")
        report = self.svc.validate_contribution(who(JORDAN), "global", skill_files(version="1.0.0"))
        self.assertIn("version_not_increased", [e["code"] for e in report["errors"]])
        report = self.svc.validate_contribution(who(JORDAN), "global", skill_files(version="1.1.0"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["submissionType"], "update")

    def test_install_returns_files_and_counts(self):
        before = self.svc.get_skill(who(SAM), "meeting-follow-up")["installs"]
        out = self.svc.install_skill(who(SAM), "meeting-follow-up", "vscode")
        self.assertIn(".github/skills/meeting-follow-up/", out["instructions"])
        self.assertEqual(out["delivery"], "folder")
        self.assertIn("SKILL.md", [f["path"] for f in out["files"]])
        self.assertEqual(self.svc.get_skill(who(SAM), "meeting-follow-up")["installs"], before + 1)

    def test_unknown_agent_rejected(self):
        with self.assertRaises(BadRequest):
            self.svc.install_skill(who(SAM), "meeting-follow-up", "not-an-agent")

    def test_only_microsoft_apps_supported(self):
        from app.agents import agent_ids
        self.assertEqual(sorted(agent_ids()),
                         ["autopilot", "copilot-cowork", "copilot-studio", "m365-copilot", "vscode"])
        for app in ("autopilot", "copilot-cowork", "copilot-studio", "m365-copilot"):
            out = self.svc.install_skill(who(SAM), "meeting-follow-up", app)
            self.assertEqual(out["delivery"], "zip", app)
            self.assertIn("meeting-follow-up.zip", out["instructions"], app)
            self.assertTrue(out["docs"].startswith("https://"), app)

    def test_sample_skills_target_only_known_apps(self):
        from app.agents import agent_ids
        known = set(agent_ids())
        for s in self.svc.list_skills(who(ADMIN), limit=100)["results"]:
            self.assertTrue(set(s["agents"]) <= known, (s["slug"], s["agents"]))

    def test_archived_skill_hidden_from_audience(self):
        self.svc.update_skill(who(ADMIN), "inbox-triage", status="archived")
        self.assertNotIn("inbox-triage", {r["slug"] for r in self.svc.list_skills(who(JORDAN))["results"]})

    def test_search_meeting_follow_ups(self):
        res = self.svc.search_skills(who(JORDAN), "meeting follow-ups", agent="copilot-cowork")
        self.assertEqual(res["results"][0]["slug"], "meeting-follow-up")


if __name__ == "__main__":
    unittest.main()
