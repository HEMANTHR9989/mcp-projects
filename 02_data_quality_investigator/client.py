"""Run a sample investigation through the MCP protocol."""
import asyncio
import json
from pathlib import Path
import sys

from mcp import Client, StdioServerParameters


async def main():
    server = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("server.py"))])
    async with Client(server) as client:
        tools = await client.list_tools()
        print("Tools:", ", ".join(tool.name for tool in tools.tools))
        print("Catalog:", (await client.read_resource("quality://catalog")).model_dump_json(indent=2))
        for name, arguments in [
            ("describe_dataset", {"snapshot": "recent"}),
            ("check_quality", {"snapshot": "recent"}),
            ("compare_snapshots", {"column": "amount"}),
            ("compare_snapshots", {"column": "delivery_days"}),
            ("investigation_report", {}),
        ]:
            result = await client.call_tool(name, arguments)
            if result.is_error:
                raise RuntimeError(result.content[0].text)
            print(name, json.dumps(result.structured_content, indent=2))
        prompt = await client.get_prompt("investigate", {"snapshot": "recent"})
        print("Investigation prompt:", prompt.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
