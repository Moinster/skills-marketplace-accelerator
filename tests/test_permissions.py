import unittest
from datetime import datetime, timedelta, timezone

from helpers import ADMIN, JORDAN, MARIA, RILEY, SAM, make_service, who

from app.permissions import grant_matches
from app.principal import Principal


def slugs(svc, upn):
    return {r["slug"] for r in svc.list_skills(who(upn), limit=200)["results"]}


PUBLIC = {"meeting-follow-up", "inbox-triage", "pto-handoff", "weekly-status-report"}


class VisibilityTests(unittest.TestCase):
    def setUp(self):
        self.svc, self.store = make_service()

    def test_no_grants_sees_public_only(self):
        self.assertEqual(slugs(self.svc, JORDAN), PUBLIC)

    def test_group_grant_opens_restricted_marketplace(self):
        self.assertEqual(slugs(self.svc, MARIA), PUBLIC | {"month-end-close-checklist"})

    def test_individual_grants_marketplace_and_single_skill(self):
        self.assertEqual(slugs(self.svc, SAM), PUBLIC | {"customer-meeting-prep", "board-update-drafter"})

    def test_reviewer_sees_restricted_skill_in_marketplace_they_review(self):
        self.assertEqual(slugs(self.svc, RILEY), PUBLIC | {"customer-meeting-prep", "board-update-drafter"})

    def test_global_admin_sees_everything(self):
        self.assertEqual(len(slugs(self.svc, ADMIN)), 7)

    def test_hidden_skill_is_not_found_not_forbidden(self):
        from app.errors import NotFound
        with self.assertRaises(NotFound):
            self.svc.get_skill(who(JORDAN), "board-update-drafter")
        with self.assertRaises(NotFound):
            self.svc.get_skill(who(JORDAN), "does-not-exist")

    def test_get_my_access_shape(self):
        a = self.svc.get_my_access(who(SAM))
        self.assertFalse(a["skillsAdmin"])
        self.assertEqual([m["slug"] for m in a["restrictedMarketplaces"]], ["sales-excellence"])
        self.assertEqual(a["restrictedMarketplaces"][0]["roles"], ["audience"])
        self.assertFalse(a["restrictedMarketplaces"][0]["canReview"])
        self.assertEqual(a["individualSkillGrants"], 1)

    def test_share_skill_with_one_person_then_revoke(self):
        admin = who(ADMIN)
        skill = self.svc.get_skill(admin, "board-update-drafter")
        g = self.svc.add_grant(admin, "skill", skill["id"], "user", "audience", principal_name=JORDAN)
        self.assertIn("board-update-drafter", slugs(self.svc, JORDAN))
        self.svc.remove_grant(admin, g["grant"]["id"])
        self.assertNotIn("board-update-drafter", slugs(self.svc, JORDAN))

    def test_audience_cannot_manage_access(self):
        from app.errors import Forbidden
        with self.assertRaises(Forbidden):
            self.svc.add_grant(who(SAM), "marketplace", "sales-excellence", "user", "audience",
                               principal_name=JORDAN)

    def test_marketplace_admin_can_grant_but_not_create_marketplaces(self):
        from app.errors import Forbidden
        self.svc.add_grant(who(RILEY), "marketplace", "sales-excellence", "user", "audience", principal_name=JORDAN)
        self.assertIn("customer-meeting-prep", slugs(self.svc, JORDAN))
        with self.assertRaises(Forbidden):
            self.svc.create_marketplace(who(RILEY), "hr", "HR")


class GrantMatchTests(unittest.TestCase):
    p = Principal(oid="abc", upn="pat@contoso.com", name="Pat", groups=frozenset({"g1"}))

    def test_upn_match_is_case_insensitive(self):
        self.assertTrue(grant_matches({"principalType": "user", "principalName": "PAT@contoso.com"}, self.p))

    def test_expired_grant_does_not_match(self):
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        self.assertFalse(grant_matches({"principalType": "user", "principalId": "abc", "expiresAt": past}, self.p))

    def test_unreadable_expiry_fails_closed(self):
        self.assertFalse(grant_matches({"principalType": "user", "principalId": "abc", "expiresAt": "soon"}, self.p))

    def test_group_match(self):
        self.assertTrue(grant_matches({"principalType": "group", "principalId": "G1"}, self.p))

    def test_group_overage_without_lookup_fails_closed(self):
        svc, _ = make_service()
        maria = who(MARIA)
        overage = Principal(maria.oid, maria.upn, maria.name, group_source="overage")
        resolved = svc.resolve_principal(overage)
        self.assertEqual(resolved.group_source, "unavailable")
        self.assertNotIn("month-end-close-checklist",
                         {r["slug"] for r in svc.list_skills(resolved, limit=200)["results"]})

    def test_group_overage_with_directory_lookup(self):
        svc, _ = make_service()
        svc.group_resolver = lambda oid, ids: set(ids)
        maria = who(MARIA)
        resolved = svc.resolve_principal(Principal(maria.oid, maria.upn, maria.name, group_source="overage"))
        self.assertEqual(resolved.group_source, "directory")
        self.assertIn("month-end-close-checklist", {r["slug"] for r in svc.list_skills(resolved, limit=200)["results"]})


if __name__ == "__main__":
    unittest.main()
