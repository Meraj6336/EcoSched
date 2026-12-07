"""Simulation history, aggregation and report export helpers."""

from __future__ import annotations

import base64
import csv
import html
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from core.scheduler import short_algorithm_label

METRIC_KEYS = (
    "avg_waiting",
    "avg_turnaround",
    "avg_response",
    "makespan",
    "idle_time",
    "cpu_utilization",
    "context_switches",
    "energy_wh",
    "weighted_energy_j",
)


def timestamp_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def make_record(result: Any, process_count: int) -> dict[str, Any]:
    data = result.to_dict()
    return {
        "timestamp": timestamp_now(),
        "algorithm": data["algorithm"],
        "quantum": data["quantum"],
        "process_count": int(process_count),
        "metrics": data["metrics"],
        "processes": data["processes"],
        "slices": data["slices"],
    }


def aggregate_by_algorithm(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        algorithm = str(row.get("algorithm", "Unknown"))
        metrics = row.get("metrics")
        if isinstance(metrics, dict):
            groups.setdefault(algorithm, []).append(metrics)

    aggregate: dict[str, dict[str, float]] = {}
    for algorithm, items in groups.items():
        summary: dict[str, float] = {"runs": float(len(items))}
        for key in METRIC_KEYS:
            values = []
            for metrics in items:
                try:
                    values.append(float(metrics.get(key, 0.0)))
                except (TypeError, ValueError):
                    continue
            summary[key] = sum(values) / len(values) if values else 0.0
        aggregate[algorithm] = summary
    return aggregate


def best_algorithms(rows: list[dict[str, Any]]) -> dict[str, tuple[str, float] | None]:
    aggregate = aggregate_by_algorithm(rows)
    result: dict[str, tuple[str, float] | None] = {}
    if not aggregate:
        result["waiting"] = None
        result["energy"] = None
        return result
    waiting_name = min(aggregate, key=lambda name: aggregate[name]["avg_waiting"])
    energy_name = min(aggregate, key=lambda name: aggregate[name]["weighted_energy_j"])
    result["waiting"] = (waiting_name, aggregate[waiting_name]["avg_waiting"])
    result["energy"] = (energy_name, aggregate[energy_name]["weighted_energy_j"])
    return result


def export_csv(rows: list[dict[str, Any]], path: str | Path) -> Path:
    path = Path(path)
    fields = [
        "timestamp",
        "algorithm",
        "process_count",
        "avg_waiting",
        "avg_turnaround",
        "avg_response",
        "makespan",
        "idle_time",
        "cpu_utilization",
        "context_switches",
        "energy_wh",
        "weighted_energy_j",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            metrics = row.get("metrics", {})
            writer.writerow(
                {
                    "timestamp": row.get("timestamp", ""),
                    "algorithm": row.get("algorithm", ""),
                    "process_count": row.get("process_count", ""),
                    "avg_waiting": metrics.get("avg_waiting", ""),
                    "avg_turnaround": metrics.get("avg_turnaround", ""),
                    "avg_response": metrics.get("avg_response", ""),
                    "makespan": metrics.get("makespan", ""),
                    "idle_time": metrics.get("idle_time", ""),
                    "cpu_utilization": metrics.get("cpu_utilization", ""),
                    "context_switches": metrics.get("context_switches", ""),
                    "energy_wh": metrics.get("energy_wh", ""),
                    "weighted_energy_j": metrics.get("weighted_energy_j", ""),
                }
            )
    return path


def _build_chart_png(aggregate: dict[str, dict[str, float]]) -> bytes | None:
    if not aggregate:
        return None

    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    algorithms = list(aggregate.keys())
    figure = Figure(figsize=(10.5, 3.8), facecolor="white")
    canvas = FigureCanvasAgg(figure)
    axis_left = figure.add_subplot(1, 2, 1)
    axis_right = figure.add_subplot(1, 2, 2)

    positions = list(range(len(algorithms)))
    wrapped = [short_algorithm_label(name) for name in algorithms]
    width = 0.38
    waiting = [aggregate[name]["avg_waiting"] for name in algorithms]
    turnaround = [aggregate[name]["avg_turnaround"] for name in algorithms]
    energy_cost = [aggregate[name]["weighted_energy_j"] for name in algorithms]

    axis_left.bar(
        [p - width / 2 for p in positions], waiting, width, label="Avg waiting", color="#3E9E7C"
    )
    axis_left.bar(
        [p + width / 2 for p in positions],
        turnaround,
        width,
        label="Avg turnaround",
        color="#5A9CC7",
    )
    axis_left.set_xticks(positions, wrapped, fontsize=8)
    axis_left.set_title("Average time metrics (simulated seconds)", fontsize=10)
    axis_left.legend(fontsize=7, frameon=False)
    axis_left.grid(axis="y", alpha=0.25)
    axis_left.tick_params(labelsize=8)

    axis_right.bar(positions, energy_cost, color="#D39A4A")
    axis_right.set_xticks(positions, wrapped, fontsize=8)
    axis_right.set_title("Average energy cost (J)", fontsize=10)
    axis_right.grid(axis="y", alpha=0.25)
    axis_right.tick_params(labelsize=8)

    for axis in (axis_left, axis_right):
        for spine in ("top", "right"):
            axis.spines[spine].set_visible(False)

    figure.tight_layout()
    buffer = io.BytesIO()
    canvas.print_png(buffer)
    return buffer.getvalue()


def export_html(rows: list[dict[str, Any]], path: str | Path) -> Path:
    path = Path(path)
    aggregate = aggregate_by_algorithm(rows)
    chart_png = _build_chart_png(aggregate)
    chart_tag = ""
    if chart_png:
        encoded = base64.b64encode(chart_png).decode("ascii")
        chart_tag = (
            '<img class="chart" alt="Algorithm comparison" '
            f'src="data:image/png;base64,{encoded}">'
        )

    aggregate_rows = []
    for algorithm, summary in aggregate.items():
        aggregate_rows.append(
            "<tr>"
            f"<td>{html.escape(algorithm)}</td>"
            f"<td>{summary['runs']:.0f}</td>"
            f"<td>{summary['avg_waiting']:.2f}</td>"
            f"<td>{summary['avg_turnaround']:.2f}</td>"
            f"<td>{summary['avg_response']:.2f}</td>"
            f"<td>{summary['context_switches']:.1f}</td>"
            f"<td>{summary['weighted_energy_j']:.0f}</td>"
            f"<td>{summary['energy_wh'] * 1000.0:.2f}</td>"
            "</tr>"
        )

    history_rows = []
    for row in reversed(rows[-25:]):
        metrics = row.get("metrics", {})
        history_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row.get('timestamp', '')))}</td>"
            f"<td>{html.escape(str(row.get('algorithm', '')))}</td>"
            f"<td>{int(row.get('process_count', 0))}</td>"
            f"<td>{float(metrics.get('avg_waiting', 0)):.2f}</td>"
            f"<td>{float(metrics.get('avg_turnaround', 0)):.2f}</td>"
            f"<td>{float(metrics.get('energy_wh', 0)) * 1000.0:.2f}</td>"
            "</tr>"
        )

    latest_process_rows = []
    if rows:
        latest = rows[-1]
        for process in latest.get("processes", []):
            latest_process_rows.append(
                "<tr>"
                f"<td>{html.escape(str(process.get('name', '')))}</td>"
                f"<td>{int(process.get('arrival', 0))}</td>"
                f"<td>{int(process.get('burst', 0))}</td>"
                f"<td>{int(process.get('priority', 0))}</td>"
                f"<td>{int(process.get('start', 0))}</td>"
                f"<td>{int(process.get('completion', 0))}</td>"
                f"<td>{int(process.get('waiting', 0))}</td>"
                "</tr>"
            )

    generated = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    document = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>EcoSched Simulation Report</title>
<style>
  body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1E2A32; margin: 32px; background: #FFFFFF; }}
  h1 {{ color: #176B4F; margin-bottom: 4px; }}
  h2 {{ color: #214253; margin-top: 32px; }}
  .meta {{ color: #5C6B74; margin-bottom: 24px; }}
  .chart {{ width: 100%; max-width: 1050px; border: 1px solid #DDE5E9; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 12px; font-size: 9.5pt; }}
  th {{ background: #EAF3EF; color: #214253; text-align: left; }}
  th, td {{ border: 1px solid #DDE5E9; padding: 7px 9px; }}
  tr:nth-child(even) td {{ background: #F7FAF9; }}
  .note {{ background: #F4F7F8; border-left: 4px solid #3E9E7C; padding: 12px 16px; margin-top: 28px; font-size: 9.5pt; color: #4B5D67; }}
</style>
</head>
<body>
<h1>EcoSched Simulation Report</h1>
<div class="meta">Generated {html.escape(generated)} · {len(rows)} saved simulation run(s)</div>
{chart_tag}
<h2>Algorithm comparison (averages)</h2>
<table>
<thead><tr><th>Algorithm</th><th>Runs</th><th>Avg wait (s)</th><th>Avg turnaround (s)</th><th>Avg response (s)</th><th>Switches</th><th>Energy cost (J)</th><th>Est. energy (mWh)</th></tr></thead>
<tbody>{''.join(aggregate_rows) or '<tr><td colspan="8">No simulation data.</td></tr>'}</tbody>
</table>
<h2>Latest run process breakdown</h2>
<table>
<thead><tr><th>Process</th><th>Arrival</th><th>Burst</th><th>Priority</th><th>Start</th><th>Completion</th><th>Wait</th></tr></thead>
<tbody>{''.join(latest_process_rows) or '<tr><td colspan="7">No simulation data.</td></tr>'}</tbody>
</table>
<h2>Recent history</h2>
<table>
<thead><tr><th>Timestamp</th><th>Algorithm</th><th>Processes</th><th>Avg wait (s)</th><th>Avg turnaround (s)</th><th>Energy (mWh)</th></tr></thead>
<tbody>{''.join(history_rows) or '<tr><td colspan="6">No simulation data.</td></tr>'}</tbody>
</table>
<div class="note">
Energy values are model estimates based on process power, busy time, idle time and context-switch overhead.
The simulator does not control the real Windows scheduler, and EcoSched remains read-only toward live processes.
</div>
</body>
</html>"""
    path.write_text(document, encoding="utf-8")
    return path


def records_to_json(rows: list[dict[str, Any]]) -> str:
    return json.dumps(rows, indent=2)
