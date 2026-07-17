# GitHub Repository Assistant

Explore public repositories through read-only MCP tools. Search repositories and issues, read a README, list open issues, and inspect a pull request.

## Tools

| Tool | Input | Result |
| --- | --- | --- |
| `search_repositories` | Search query and optional limit | Repository names, descriptions, stars and links |
| `read_readme` | Owner and repository | README text, source link and truncation flag |
| `list_issues` | Owner, repository and optional limit | Recent open issues |
| `search_issues` | Owner, repository and query | Matching issues in the public repository |
| `inspect_pull_request` | Owner, repository and pull request number | PR description, status and changed-file count |

The guide resource describes the server. The review prompt gives a host a checklist for reviewing a repository with source links.

```bash
python 01_github_assistant/client.py --offline
python 01_github_assistant/client.py --repo python/cpython
```

The client also reads the guide resource and requests a repository-review prompt. GitHub requests can fail when the network is unavailable or the API rate limit is reached.

Run `python 01_github_assistant/server.py` to start the stdio server for an MCP host. The server waits for protocol messages on stdin.
