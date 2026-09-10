"""Exercise both servers through real local MCP connections."""
from pathlib import Path
import sys
import unittest

from mcp import Client, StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]


def server_at(folder):
    return StdioServerParameters(command=sys.executable, args=[str(ROOT / folder / "server.py")])


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_github_capabilities(self):
        async with Client(server_at("01_github_assistant")) as client:
            names = {tool.name for tool in (await client.list_tools()).tools}
            self.assertIn("search_repositories", names)
            self.assertIn("search_issues", names)
            self.assertIn("inspect_pull_request", names)
            self.assertTrue((await client.read_resource("github://assistant/guide")).contents)
            prompt = await client.get_prompt("repository_review", {"owner": "python", "repo": "cpython"})
            self.assertTrue(prompt.messages)
            # Invalid input is rejected before any network request.
            result = await client.call_tool("read_readme", {"owner": "../bad", "repo": "test"})
            self.assertTrue(result.is_error)

    async def test_quality_evidence(self):
        async with Client(server_at("02_data_quality_investigator")) as client:
            result = await client.call_tool("check_quality", {"snapshot": "recent"})
            self.assertFalse(result.is_error)
            data = result.structured_content
            self.assertEqual(data["rows"], 10)
            self.assertEqual(data["missing"]["amount"], 1)
            self.assertEqual(data["duplicate_ids"][0]["order_id"], "R008")
            comparison = await client.call_tool("compare_snapshots", {"column": "amount"})
            self.assertTrue(comparison.structured_content["flagged"])
            report = await client.call_tool("investigation_report", {})
            self.assertEqual(len(report.structured_content["follow_up"]), 3)
            invalid = await client.call_tool("compare_snapshots", {"column": "amount", "threshold": -1})
            self.assertTrue(invalid.is_error)


if __name__ == "__main__":
    unittest.main()
