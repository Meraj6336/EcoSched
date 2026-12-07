"""Persistent application settings and report storage.

Everything is stored under the current user's application-data folder so the
application still works when the project directory is read-only.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "refresh_interval_ms": 2000,
    "max_process_rows": 300,
    "auto_save_simulations": True,
    "history_limit": 200,
    "power_idle_watts": 35.0,
    "power_cpu_watts": 65.0,
    "power_ram_watts": 8.0,
    "power_switch_overhead_joules": 2.0,
    "accent": "Emerald",
}

ACCENTS = ("Emerald", "Ocean", "Amber")


def data_dir() -> Path:
    """Return the per-user data directory, creating it when necessary."""
    base = os.environ.get("APPDATA")
    root = Path(base) if base else Path.home() / ".config"
    path = root / "EcoSched"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _bounded_int(value: Any, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


def _bounded_float(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


def normalize(values: dict[str, Any]) -> dict[str, Any]:
    """Validate incoming settings and fill in defaults for missing keys."""
    values = values or {}
    normalized = dict(DEFAULTS)
    normalized["refresh_interval_ms"] = _bounded_int(
        values.get("refresh_interval_ms"), DEFAULTS["refresh_interval_ms"], 500, 10000
    )
    normalized["max_process_rows"] = _bounded_int(
        values.get("max_process_rows"), DEFAULTS["max_process_rows"], 25, 2000
    )
    normalized["history_limit"] = _bounded_int(
        values.get("history_limit"), DEFAULTS["history_limit"], 10, 1000
    )
    normalized["power_idle_watts"] = _bounded_float(
        values.get("power_idle_watts"), DEFAULTS["power_idle_watts"], 5.0, 250.0
    )
    normalized["power_cpu_watts"] = _bounded_float(
        values.get("power_cpu_watts"), DEFAULTS["power_cpu_watts"], 5.0, 400.0
    )
    normalized["power_ram_watts"] = _bounded_float(
        values.get("power_ram_watts"), DEFAULTS["power_ram_watts"], 0.0, 80.0
    )
    normalized["power_switch_overhead_joules"] = _bounded_float(
        values.get("power_switch_overhead_joules"),
        DEFAULTS["power_switch_overhead_joules"],
        0.0,
        100.0,
    )
    normalized["auto_save_simulations"] = bool(
        values.get("auto_save_simulations", DEFAULTS["auto_save_simulations"])
    )
    accent = str(values.get("accent", DEFAULTS["accent"]))
    normalized["accent"] = accent if accent in ACCENTS else DEFAULTS["accent"]
    return normalized


class SettingsStore:
    """Reads and writes a validated JSON settings file."""

    def __init__(self) -> None:
        self.path = data_dir() / "settings.json"

    def load(self) -> dict[str, Any]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        return normalize(raw)

    def save(self, values: dict[str, Any]) -> dict[str, Any]:
        normalized = normalize(values)
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
        os.replace(tmp_path, self.path)
        return normalized

    def reset(self) -> dict[str, Any]:
        return self.save(dict(DEFAULTS))


class ReportStore:
    """Stores simulation summaries in a bounded JSON history file."""

    def __init__(self, limit: int = 200) -> None:
        self.path = data_dir() / "reports.json"
        self.limit = max(10, int(limit))

    def load(self) -> list[dict[str, Any]]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(raw, list):
            return []
        rows = [row for row in raw if isinstance(row, dict)]
        if len(rows) > self.limit:
            rows = rows[-self.limit :]
        return rows

    def add(self, record: dict[str, Any]) -> None:
        rows = self.load()
        rows.append(record)
        rows = rows[-self.limit :]
        self._write(rows)

    def clear(self) -> None:
        self._write([])

    def _write(self, rows: list[dict[str, Any]]) -> None:
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        os.replace(tmp_path, self.path)
