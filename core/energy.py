"""Model-based energy estimation and energy-saving recommendations.

EcoSched cannot read wall power from an ordinary Windows desktop without
hardware support, so the values here are transparent estimates derived from CPU
and memory utilization. The model is configurable in the Settings page.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Any

import psutil


@dataclass
class PowerModel:
    idle_watts: float = 35.0
    cpu_watts: float = 65.0
    ram_watts: float = 8.0

    @classmethod
    def from_settings(cls, settings: dict[str, Any]) -> "PowerModel":
        return cls(
            idle_watts=float(settings.get("power_idle_watts", 35.0)),
            cpu_watts=float(settings.get("power_cpu_watts", 65.0)),
            ram_watts=float(settings.get("power_ram_watts", 8.0)),
        )

    def estimate(self, cpu_percent: float, memory_percent: float) -> float:
        cpu = max(0.0, min(100.0, float(cpu_percent)))
        memory = max(0.0, min(100.0, float(memory_percent)))
        return self.idle_watts + self.cpu_watts * (cpu / 100.0) + self.ram_watts * (
            memory / 100.0
        )


@dataclass
class BatteryStatus:
    percent: float
    plugged: bool
    seconds_left: int | None


def get_battery_status() -> BatteryStatus | None:
    try:
        battery = psutil.sensors_battery()
    except (AttributeError, OSError):
        return None
    if battery is None:
        return None
    seconds = battery.secsleft
    if seconds is not None and int(seconds) < 0:
        seconds = None
    return BatteryStatus(
        percent=float(battery.percent),
        plugged=bool(battery.power_plugged),
        seconds_left=int(seconds) if seconds is not None else None,
    )


class EnergyTracker:
    """Accumulates estimated energy across the current application session."""

    def __init__(self, history_limit: int = 240) -> None:
        self.history: deque[tuple[float, float]] = deque(maxlen=history_limit)
        self.session_start = time.monotonic()
        self.last_sample_time: float | None = None
        self.energy_wh = 0.0
        self.peak_power_watts = 0.0
        self.samples = 0
        self.battery: BatteryStatus | None = None

    def reset(self) -> None:
        self.history.clear()
        self.session_start = time.monotonic()
        self.last_sample_time = None
        self.energy_wh = 0.0
        self.peak_power_watts = 0.0
        self.samples = 0
        self.battery = get_battery_status()

    def update(self, snapshot: dict[str, Any], model: PowerModel) -> dict[str, Any]:
        now = time.monotonic()
        power = model.estimate(snapshot.get("cpu_percent", 0.0), snapshot.get("memory_percent", 0.0))

        if self.last_sample_time is not None:
            # Guard against the app being suspended or the machine sleeping.
            elapsed = min(30.0, max(0.0, now - self.last_sample_time))
            self.energy_wh += power * elapsed / 3600.0
        self.last_sample_time = now
        self.samples += 1
        self.peak_power_watts = max(self.peak_power_watts, power)
        self.battery = get_battery_status()

        elapsed_session = max(0.001, now - self.session_start)
        self.history.append((elapsed_session, power))
        average_power = (self.energy_wh / (elapsed_session / 3600.0)) if elapsed_session > 1 else power

        return {
            "power_watts": power,
            "energy_wh": self.energy_wh,
            "elapsed_seconds": elapsed_session,
            "avg_power_watts": average_power,
            "peak_power_watts": self.peak_power_watts,
            "samples": self.samples,
            "battery": self.battery,
            "history": list(self.history),
        }


def _is_idle_process(process: dict[str, Any]) -> bool:
    """Windows exposes the idle CPU as PID 0 / System Idle Process."""
    name = str(process.get("name", "")).strip().lower()
    return process.get("pid") == 0 or name == "system idle process"


def _share_process_power(
    snapshot: dict[str, Any], total_power_watts: float, model: PowerModel
) -> list[dict[str, Any]]:
    """Attribute the estimated CPU portion of system power to processes."""
    processes = [
        process for process in snapshot.get("processes", []) if not _is_idle_process(process)
    ]
    cpu_power = max(
        0.0,
        total_power_watts
        - model.idle_watts
        - model.ram_watts * (float(snapshot.get("memory_percent", 0.0)) / 100.0),
    )
    total_cpu = sum(max(0.0, float(p.get("cpu_percent", 0.0))) for p in processes)
    rows: list[dict[str, Any]] = []
    for process in processes:
        cpu = max(0.0, float(process.get("cpu_percent", 0.0)))
        share = (cpu / total_cpu) if total_cpu > 0 else 0.0
        rows.append(
            {
                "pid": process.get("pid"),
                "name": process.get("name", "Unknown"),
                "cpu_percent": cpu,
                "memory_percent": float(process.get("memory_percent", 0.0)),
                "estimated_watts": cpu_power * share,
                "power_share": share,
            }
        )
    rows.sort(key=lambda row: row["estimated_watts"], reverse=True)
    return rows


def format_duration(seconds: float | int | None) -> str:
    if seconds is None:
        return "Unknown"
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    if minutes:
        return f"{minutes}m {secs:02d}s"
    return f"{secs}s"


def build_recommendations(
    snapshot: dict[str, Any],
    stats: dict[str, Any],
    model: PowerModel,
) -> list[dict[str, str]]:
    """Produce a short, prioritized list of energy observations."""
    recommendations: list[dict[str, str]] = []
    processes = snapshot.get("processes", [])
    cpu = float(snapshot.get("cpu_percent", 0.0))
    memory = float(snapshot.get("memory_percent", 0.0))
    power = float(stats.get("power_watts", 0.0))
    battery: BatteryStatus | None = stats.get("battery")

    consumers = _share_process_power(snapshot, power, model)
    top_consumer = consumers[0] if consumers else None

    if cpu >= 70:
        recommendations.append(
            {
                "severity": "warning",
                "title": "High CPU utilization",
                "detail": (
                    f"CPU usage is {cpu:.0f}%, pushing estimated power to {power:.0f} W. "
                    "Close or pause heavy background work you do not need right now."
                ),
            }
        )
    elif cpu <= 12:
        recommendations.append(
            {
                "severity": "good",
                "title": "System is near idle",
                "detail": (
                    f"Estimated draw is {power:.0f} W, close to the configured idle baseline. "
                    "This is a good window for scheduled maintenance or backups."
                ),
            }
        )

    if top_consumer and top_consumer["cpu_percent"] >= 8:
        recommendations.append(
            {
                "severity": "info",
                "title": f"Top CPU consumer: {top_consumer['name']}",
                "detail": (
                    f"PID {top_consumer['pid']} uses {top_consumer['cpu_percent']:.1f}% CPU and is "
                    f"responsible for roughly {top_consumer['estimated_watts']:.1f} W of the "
                    "estimated CPU power."
                ),
            }
        )

    if memory >= 85:
        recommendations.append(
            {
                "severity": "warning",
                "title": "Memory pressure is high",
                "detail": (
                    f"RAM is {memory:.0f}% full. Closing memory-heavy apps can reduce paging and "
                    "avoid extra disk activity and power use."
                ),
            }
        )

    if len(processes) > 250:
        recommendations.append(
            {
                "severity": "info",
                "title": "Many background processes",
                "detail": (
                    f"{len(processes)} processes are running. Review startup apps to keep "
                    "the baseline power draw and memory use lower."
                ),
            }
        )

    if battery is not None:
        if battery.percent <= 25 and not battery.plugged:
            recommendations.append(
                {
                    "severity": "warning",
                    "title": "Battery is low",
                    "detail": (
                        f"Battery is at {battery.percent:.0f}% and unplugged. Enable Windows Battery "
                        "Saver and close non-essential background apps."
                    ),
                }
            )
        elif battery.plugged and battery.percent < 95:
            recommendations.append(
                {
                    "severity": "good",
                    "title": "Battery is charging",
                    "detail": (
                        f"Battery is at {battery.percent:.0f}% and charging from AC power. "
                        "The estimated power draw still reflects current CPU and RAM usage."
                    ),
                }
            )
        else:
            recommendations.append(
                {
                    "severity": "info",
                    "title": "Battery status",
                    "detail": (
                        f"Battery is at {battery.percent:.0f}% "
                        f"({'plugged in' if battery.plugged else 'on battery'})."
                    ),
                }
            )
    else:
        recommendations.append(
            {
                "severity": "info",
                "title": "Desktop power profile",
                "detail": (
                    "No battery was detected. The power figures remain model estimates based on "
                    "CPU and RAM utilization."
                ),
            }
        )

    if not recommendations:
        recommendations.append(
            {
                "severity": "good",
                "title": "Nothing needs attention",
                "detail": "No high-impact energy issue was detected in the current sample.",
            }
        )

    order = {"warning": 0, "info": 1, "good": 2}
    recommendations.sort(key=lambda item: order.get(item["severity"], 3))
    return recommendations[:5]


def top_consumers(
    snapshot: dict[str, Any], stats: dict[str, Any], model: PowerModel
) -> list[dict[str, Any]]:
    consumers = _share_process_power(
        snapshot, float(stats.get("power_watts", 0.0)), model
    )
    return consumers[:10]
