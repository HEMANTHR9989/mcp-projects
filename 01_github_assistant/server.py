"""Read-only GitHub tools for an MCP host."""
import base64
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("GitHub Repository Assistant", instructions="Explore public GitHub repositories.")
API = "https://api.github.com"


def github_get(path, params=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "mcp-repository-assistant"}
    # A token is optional for public data and increases the available rate limit.
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    url = API + path + ("?" + urlencode(params) if params else "")
    try:
        with urlopen(Request(url, headers=headers), timeout=20) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code == 403:
            raise ToolError("GitHub denied the request or the rate limit was reached.") from error
        if error.code == 404:
            raise ToolError("GitHub repository or item was not found.") from error
        raise ToolError(f"GitHub returned HTTP {error.code}.") from error
    except (URLError, TimeoutError) as error:
        raise ToolError("Could not reach GitHub. Check your network connection.") from error


def repo_path(owner, repo):
    # Only accept names, so a caller cannot inject another API path.
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", value) and value not in {".", ".."}
               for value in (owner, repo)):
        raise ToolError("Use a valid GitHub owner and repository name.")
    return f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"


def public_repo_path(owner, repo):
    path = repo_path(owner, repo)
    if github_get(path).get("private", True):
        raise ToolError("This assistant only reads public repositories.")
    return path


@mcp.tool()
def search_repositories(query: str, limit: int = 5) -> list[dict[str, object]]:
    """Search public repositories by keyword."""
    if not query.strip() or not 1 <= limit <= 10:
        raise ToolError("Provide a query and a limit from 1 to 10.")
    data = github_get("/search/repositories", {"q": f"{query} is:public", "per_page": limit, "sort": "stars"})
    return [{"name": item["full_name"], "description": item["description"],
             "stars": item["stargazers_count"], "url": item["html_url"]}
            for item in data["items"]]


@mcp.tool()
def read_readme(owner: str, repo: str) -> dict[str, object]:
    """Read the beginning of a repository's default README."""
    data = github_get(public_repo_path(owner, repo) + "/readme")
    text = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    return {"url": data["html_url"], "text": text[:12000], "truncated": len(text) > 12000}


@mcp.tool()
def list_issues(owner: str, repo: str, limit: int = 5) -> list[dict[str, object]]:
    """List recent open issues, excluding pull requests."""
    if not 1 <= limit <= 10:
        raise ToolError("Limit must be from 1 to 10.")
    data = github_get(public_repo_path(owner, repo) + "/issues",
                      {"state": "open", "per_page": 100, "sort": "updated"})
    issues = [item for item in data if "pull_request" not in item][:limit]
    return [{"number": item["number"], "title": item["title"], "url": item["html_url"]}
            for item in issues]


@mcp.tool()
def search_issues(owner: str, repo: str, query: str, limit: int = 5) -> list[dict[str, object]]:
    """Search issues in a public repository."""
    if not query.strip() or not 1 <= limit <= 10:
        raise ToolError("Provide a query and a limit from 1 to 10.")
    public_repo_path(owner, repo)
    data = github_get("/search/issues", {
        "q": f"repo:{owner}/{repo} is:issue is:public {query}", "per_page": limit})
    return [{"number": item["number"], "title": item["title"], "url": item["html_url"]}
            for item in data["items"] if "pull_request" not in item
            and item["repository_url"].lower() == (API + repo_path(owner, repo)).lower()]


@mcp.tool()
def inspect_pull_request(owner: str, repo: str, number: int) -> dict[str, object]:
    """Read a pull request's description and status."""
    if number < 1:
        raise ToolError("Pull request number must be positive.")
    item = github_get(public_repo_path(owner, repo) + f"/pulls/{number}")
    return {"number": number, "title": item["title"], "state": item["state"],
            "description": (item.get("body") or "")[:8000], "url": item["html_url"],
            "changed_files": item["changed_files"]}


@mcp.resource("github://assistant/guide")
def guide() -> str:
    """Describe the available read-only operations."""
    return ("Search repositories, read a README, list open issues, or inspect a pull request. "
            "Use owner and repository names from the search results.")


@mcp.prompt()
def repository_review(owner: str, repo: str) -> str:
    """Provide a prompt for reviewing a repository."""
    return (f"Review {owner}/{repo}. Read its README and recent open issues. "
            "Summarize its purpose, setup, and maintenance concerns. Cite GitHub links.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
