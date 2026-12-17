"""MCP endpoint over Streamable HTTP. Needs the full dependencies: pip install -r src/requirements-dev.txt"""
import importlib.util
import json
import os
import unittest

import helpers  # noqa: F401

HAVE_DEPS = all(importlib.util.find_spec(m) for m in ("fastapi", "mcp", "httpx", "uvicorn"))
JORDAN, SAM = "jordan.newhire@contoso.dev", "sam.seller@contoso.dev"
HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
           "MCP-Protocol-Version": "2025-06-18"}


@unittest.skipUnless(HAVE_DEPS, "install src/requirements-dev.txt to run MCP integration tests")
class McpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.update(AUTH_MODE="dev", STORE="memory")
        from fastapi.testclient import TestClient
        from app import main
        cls._cm = TestClient(main.app)
        cls.client = cls._cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls._cm.__exit__(None, None, None)

    def rpc(self, method, params=None, user=JORDAN):
        r = self.client.post("/mcp", headers={**HEADERS, "X-Dev-User": user},
                             json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
        return r

    def call_tool(self, name, args, user=JORDAN):
        r = self.rpc("tools/call", {"name": name, "arguments": args}, user)
        self.assertEqual(r.status_code, 200, r.text)
        result = r.json()["result"]
        return result, json.loads(result["content"][0]["text"])

    def test_unknown_user_gets_401_with_resource_metadata(self):
        r = self.rpc("tools/list", user="nobody@contoso.dev")
        self.assertEqual(r.status_code, 401)
        self.assertIn("resource_metadata=", r.headers.get("www-authenticate", ""))

    def test_initialize_and_list_tools(self):
        r = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "test", "version": "1"}})
        self.assertEqual(r.status_code, 200, r.text)
        names = {t["name"] for t in self.rpc("tools/list").json()["result"]["tools"]}
        for expected in ("get_my_access", "list_skill_categories", "search_skills", "install_skill", "contribute_skill"):
            self.assertIn(expected, names)

    def test_search_respects_individual_grants(self):
        _, jordan = self.call_tool("search_skills", {"query": "board update"}, JORDAN)
        _, sam = self.call_tool("search_skills", {"query": "board update"}, SAM)
        self.assertNotIn("board-update-drafter", [r["slug"] for r in jordan["results"]])
        self.assertIn("board-update-drafter", [r["slug"] for r in sam["results"]])

    def test_get_my_access(self):
        _, access = self.call_tool("get_my_access", {}, SAM)
        self.assertEqual(access["user"]["upn"], SAM)
        self.assertEqual([m["slug"] for m in access["restrictedMarketplaces"]], ["sales-excellence"])

    def test_hidden_skill_is_tool_error(self):
        r = self.rpc("tools/call", {"name": "get_skill", "arguments": {"skill": "board-update-drafter"}}, JORDAN)
        self.assertTrue(r.json()["result"]["isError"])
        self.assertIn("not_found", r.json()["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
