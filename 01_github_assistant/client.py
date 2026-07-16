"""Connect to the GitHub MCP server over stdio."""
import argparse
import asyncio
from pathlib import Path
import sys

from mcp import Client, StdioServerParameters


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="python/cpython", help="Public owner/repository")
    parser.add_argument("--offline", action="store_true", help="List capabilities without calling GitHub")
    args = parser.parse_args()
    owner, separator, repo = args.repo.partition("/")
    if not separator or not owner or not repo or "/" in repo:
        parser.error("--repo must look like owner/repository")
    server = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("server.py"))])
    async with Client(server) as client:
        tools = await client.list_tools()
        print("Tools:", ", ".join(tool.name for tool in tools.tools))
        print("Guide:", (await client.read_resource("github://assistant/guide")).model_dump_json(indent=2))
        print("Review prompt:", (await client.get_prompt(
            "repository_review", {"owner": owner, "repo": repo})).model_dump_json(indent=2))
        if not args.offline:
            result = await client.call_tool("read_readme", {"owner": owner, "repo": repo})
            if result.is_error:
                raise RuntimeError(result.content[0].text)
            readme = result.structured_content
            print("README URL:", readme["url"])
            print("README preview:", readme["text"][:600])


if __name__ == "__main__":
    asyncio.run(main())
