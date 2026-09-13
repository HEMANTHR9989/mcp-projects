# MCP Projects

Two small Python projects demonstrating the Model Context Protocol. Each includes a server, a client that launches it over stdio, and a guide.

| Project | What it demonstrates |
| --- | --- |
| [GitHub Repository Assistant](01_github_assistant/) | Read-only GitHub API tools, a resource, a review prompt, validation and error handling |
| [Data Quality Investigator](02_data_quality_investigator/) | Structured evidence from CSV data loaded into SQLite, missing values, duplicates and mean-shift screening |

The GitHub assistant helps a host inspect a public repository and prepare a sourced review. The data investigator helps a host compare order snapshots and assemble evidence for follow-up. Both projects expose tools, a resource and a prompt through MCP.

## Setup

Use Python 3.13 from this folder.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Try the clients

```bash
python 01_github_assistant/client.py --offline
python 01_github_assistant/client.py --repo python/cpython
python 02_data_quality_investigator/client.py
```

The first command lists MCP capabilities without contacting GitHub. The second reads a public README and needs internet access. The quality investigation uses the bundled sample and runs offline. GitHub's unauthenticated API has rate limits. Optionally set `GITHUB_TOKEN` in the server's environment to use a token with public read access. Keep tokens out of source control.

## How the pieces fit

The client starts `server.py` as a subprocess and communicates over the MCP stdio transport. The server exposes typed tools, a resource and a prompt. Tools return structured results. The client can read those results directly.

To connect an MCP host, configure its command to use the virtual environment's Python executable and pass the absolute path to the desired `server.py` as its argument. See the host's MCP configuration instructions for its exact format.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests start both servers over stdio. They cover capability discovery, input rejection and quality evidence without requiring GitHub access.

The sample order data is synthetic. A mean shift is a screening signal and cannot establish distribution drift on its own.
