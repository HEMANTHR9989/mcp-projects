# Data Quality Investigator

Investigate the bundled order snapshots through MCP. The server loads the CSV into an in-memory SQLite database and exposes read-only, parameterized checks.

## Tools

| Tool | Result |
| --- | --- |
| `describe_dataset` | Row count and column descriptions for a snapshot |
| `check_quality` | Missing counts and duplicate order IDs |
| `compare_snapshots` | Baseline and recent means, sample counts and a relative-change flag |
| `investigation_report` | Combined evidence and follow-up checks for the recent snapshot |

The catalog resource describes the dataset. The investigation prompt guides an MCP host through the checks.

```bash
python 02_data_quality_investigator/client.py
```

The recent snapshot contains a duplicate order ID and missing values. The client requests row counts, missing-value counts, duplicate IDs, and mean comparisons for amount and delivery days. The report tool combines the evidence with suggested follow-up checks. The client also reads the catalog resource and investigation prompt.

The comparison flags a relative mean change of at least 20 percent by default. The tool accepts a different threshold. This is a screening check, and the small synthetic sample cannot establish statistical drift.

Run `python 02_data_quality_investigator/server.py` to start the stdio server for an MCP host.
