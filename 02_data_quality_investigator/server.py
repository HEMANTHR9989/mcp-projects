"""Investigate a small order dataset through read-only MCP tools."""
from contextlib import closing
import csv
from pathlib import Path
import sqlite3
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Data Quality Investigator", instructions="Inspect evidence before reporting a quality issue.")
DATA = Path(__file__).with_name("orders.csv")
Snapshot = Literal["baseline", "recent"]
NumericColumn = Literal["amount", "delivery_days"]
COLUMNS = ("order_id", "region", "amount", "delivery_days")


def open_dataset():
    # Load the bundled CSV into a fresh in-memory database for each request.
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE orders (snapshot TEXT, order_id TEXT, region TEXT, amount REAL, delivery_days REAL)")
    with DATA.open(encoding="utf-8", newline="") as file:
        rows = csv.DictReader(file)
        connection.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", [
            (row["snapshot"], row["order_id"] or None, row["region"] or None,
             float(row["amount"]) if row["amount"] else None,
             float(row["delivery_days"]) if row["delivery_days"] else None) for row in rows])
    return connection


@mcp.tool()
def describe_dataset(snapshot: Snapshot) -> dict[str, object]:
    """Describe columns and row count for a snapshot."""
    with closing(open_dataset()) as db:
        count = db.execute("SELECT COUNT(*) FROM orders WHERE snapshot = ?", (snapshot,)).fetchone()[0]
    return {"snapshot": snapshot, "rows": count, "columns": {
        "order_id": "text identifier", "region": "text",
        "amount": "numeric order amount", "delivery_days": "numeric delivery time"}}


@mcp.tool()
def check_quality(snapshot: Snapshot) -> dict[str, object]:
    """Count missing values and duplicate order IDs in one snapshot."""
    with closing(open_dataset()) as db:
        total = db.execute("SELECT COUNT(*) FROM orders WHERE snapshot = ?", (snapshot,)).fetchone()[0]
        missing = {}
        # Column names come only from our fixed allowlist. Values use SQL parameters.
        for column in COLUMNS:
            count = db.execute(
                f"SELECT COUNT(*) FROM orders WHERE snapshot = ? AND {column} IS NULL",
                (snapshot,)).fetchone()[0]
            missing[column] = count
        duplicates = db.execute(
            "SELECT order_id, COUNT(*) AS copies FROM orders WHERE snapshot = ? "
            "AND order_id IS NOT NULL GROUP BY order_id HAVING COUNT(*) > 1 ORDER BY order_id",
            (snapshot,)).fetchall()
    return {"snapshot": snapshot, "rows": total, "missing": missing,
            "duplicate_ids": [dict(row) for row in duplicates]}


@mcp.tool()
def compare_snapshots(column: NumericColumn, threshold: float = 0.2) -> dict[str, object]:
    """Compare numeric means and flag relative changes above a threshold."""
    if not 0 < threshold <= 10:
        raise ToolError("Threshold must be greater than 0 and at most 10.")
    # Restrict SQL identifiers even when calling the function outside MCP.
    if column not in ("amount", "delivery_days"):
        raise ToolError("Choose amount or delivery_days.")
    with closing(open_dataset()) as db:
        rows = db.execute(
            f"SELECT snapshot, AVG({column}) AS mean, COUNT({column}) AS count "
            "FROM orders GROUP BY snapshot").fetchall()
    stats = {row["snapshot"]: {"mean": row["mean"], "count": row["count"]} for row in rows}
    baseline, recent = stats["baseline"]["mean"], stats["recent"]["mean"]
    change = None if not baseline or recent is None else (recent - baseline) / abs(baseline)
    return {"column": column, "statistics": stats, "relative_change": change,
            "threshold": threshold, "flagged": None if change is None else abs(change) >= threshold,
            "note": "Mean shifts are screening signals, not proof of distribution drift."}


@mcp.tool()
def investigation_report() -> dict[str, object]:
    """Collect recent quality evidence and baseline comparisons in one report."""
    quality = check_quality("recent")
    comparisons = [compare_snapshots(column) for column in ("amount", "delivery_days")]
    follow_up = []
    if any(quality["missing"].values()):
        follow_up.append("Inspect records with missing fields.")
    if quality["duplicate_ids"]:
        follow_up.append("Verify whether duplicate order IDs are repeated records.")
    if any(item["flagged"] for item in comparisons):
        follow_up.append("Review distributions and sample sizes before drawing conclusions.")
    return {"quality_evidence": quality, "comparisons": comparisons, "follow_up": follow_up}


@mcp.resource("quality://catalog")
def catalog() -> str:
    """Describe the available sample snapshots."""
    return ("Orders CSV: baseline and recent snapshots. Columns: order_id, region, amount, "
            "delivery_days. Use check_quality and compare_snapshots to collect evidence.")


@mcp.prompt()
def investigate(snapshot: Snapshot) -> str:
    """Provide a checklist for a structured quality investigation."""
    return (f"Investigate the {snapshot} orders snapshot. Run describe_dataset and check_quality. "
            "Compare amount and delivery_days against the baseline. Report counts, observed "
            "changes, limitations and suggested follow-up checks.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
