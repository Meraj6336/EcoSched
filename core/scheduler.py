"""Single-core CPU scheduling simulator used by the Scheduler page.

The time unit in the simulator is one simulated second. The energy results are
estimates based on: process power x busy time, idle power x idle time and a
small energy cost for every context switch.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Iterable

ALGORITHM_ORDER = ["FCFS", "SJF", "Round Robin", "Priority", "EcoSched"]

ALGORITHM_INFO: dict[str, str] = {
    "FCFS": "First Come First Served. Processes run in arrival order.",
    "SJF": "Shortest Job First (non-preemptive). Short jobs finish first.",
    "Round Robin": "Each process receives a fixed time quantum, then rotates.",
    "Priority": "Highest priority process runs first (lower number = higher priority).",
    "EcoSched": "Energy-weighted short-job policy with priority and aging to avoid starvation.",
}

SHORT_ALGORITHM_LABELS = {
    "Round Robin": "RR",
    "Priority": "Prio",
    "EcoSched": "Eco",
}


def short_algorithm_label(name: str) -> str:
    """Compact chart label that stays readable on narrow plots."""
    return SHORT_ALGORITHM_LABELS.get(name, name)


@dataclass
class SimProcess:
    name: str
    arrival: int
    burst: int
    priority: int = 1
    power_watts: float = 20.0


@dataclass
class GanttSlice:
    name: str
    start: int
    end: int
    power_watts: float
    idle: bool = False


@dataclass
class ProcessMetrics:
    name: str
    arrival: int
    burst: int
    priority: int
    power_watts: float
    start: int
    completion: int
    waiting: int
    turnaround: int
    response: int


@dataclass
class ScheduleResult:
    algorithm: str
    quantum: int
    slices: list[GanttSlice]
    processes: list[ProcessMetrics]
    makespan: int
    idle_time: int
    avg_waiting: float
    avg_turnaround: float
    avg_response: float
    cpu_utilization: float
    context_switches: int
    energy_wh: float
    weighted_energy_j: float

    def metrics_dict(self) -> dict[str, float | int]:
        return {
            "avg_waiting": self.avg_waiting,
            "avg_turnaround": self.avg_turnaround,
            "avg_response": self.avg_response,
            "makespan": self.makespan,
            "idle_time": self.idle_time,
            "cpu_utilization": self.cpu_utilization,
            "context_switches": self.context_switches,
            "energy_wh": self.energy_wh,
            "weighted_energy_j": self.weighted_energy_j,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "quantum": self.quantum,
            "slices": [asdict(item) for item in self.slices],
            "processes": [asdict(item) for item in self.processes],
            "metrics": self.metrics_dict(),
        }


def make_sample_processes() -> list[SimProcess]:
    return [
        SimProcess("Browser", 0, 9, 3, 10.0),
        SimProcess("Video editor", 0, 9, 3, 40.0),
        SimProcess("Sync", 2, 7, 2, 20.0),
        SimProcess("Game", 3, 7, 4, 60.0),
        SimProcess("Helper", 2, 7, 1, 10.0),
    ]


def _normalize(processes: Iterable[SimProcess | dict[str, Any]]) -> list[SimProcess]:
    normalized: list[SimProcess] = []
    for index, item in enumerate(processes):
        if isinstance(item, SimProcess):
            name = item.name
            arrival = item.arrival
            burst = item.burst
            priority = item.priority
            power = item.power_watts
        else:
            name = item.get("name", f"P{index + 1}")
            arrival = item.get("arrival", 0)
            burst = item.get("burst", 1)
            priority = item.get("priority", 1)
            power = item.get("power_watts", 20.0)

        name = str(name).strip() or f"P{index + 1}"
        try:
            arrival_i = max(0, int(arrival))
        except (TypeError, ValueError):
            arrival_i = 0
        try:
            burst_i = max(1, int(burst))
        except (TypeError, ValueError):
            burst_i = 1
        try:
            priority_i = max(1, int(priority))
        except (TypeError, ValueError):
            priority_i = 1
        try:
            power_f = max(1.0, float(power))
        except (TypeError, ValueError):
            power_f = 20.0
        normalized.append(SimProcess(name, arrival_i, burst_i, priority_i, power_f))
    return normalized


def _new_states(processes: list[SimProcess]) -> list[dict[str, Any]]:
    return [
        {
            "index": index,
            "spec": process,
            "remaining": process.burst,
            "start": None,
            "completion": None,
        }
        for index, process in enumerate(processes)
    ]


def _add_segment(
    timeline: list[tuple[int, int, dict[str, Any] | None]],
    start: int,
    end: int,
    state: dict[str, Any] | None,
) -> None:
    if end > start:
        timeline.append((start, end, state))


def _run_to_completion(
    timeline: list[tuple[int, int, dict[str, Any] | None]],
    state: dict[str, Any],
    start: int,
) -> int:
    spec: SimProcess = state["spec"]
    if state["start"] is None:
        state["start"] = start
    end = start + state["remaining"]
    state["remaining"] = 0
    state["completion"] = end
    _add_segment(timeline, start, end, state)
    return end


def _next_arrival(states: list[dict[str, Any]]) -> int | None:
    arrivals = [s["spec"].arrival for s in states if s["completion"] is None]
    return min(arrivals) if arrivals else None


def _fcfs(states: list[dict[str, Any]]) -> list[tuple[int, int, dict[str, Any] | None]]:
    timeline: list[tuple[int, int, dict[str, Any] | None]] = []
    time = 0
    for state in sorted(states, key=lambda item: (item["spec"].arrival, item["index"])):
        spec: SimProcess = state["spec"]
        if time < spec.arrival:
            _add_segment(timeline, time, spec.arrival, None)
            time = spec.arrival
        time = _run_to_completion(timeline, state, time)
    return timeline


def _shortest_job_first(
    states: list[dict[str, Any]],
) -> list[tuple[int, int, dict[str, Any] | None]]:
    timeline: list[tuple[int, int, dict[str, Any] | None]] = []
    time = 0
    completed = 0
    total = len(states)

    while completed < total:
        available = [
            state
            for state in states
            if state["completion"] is None and state["spec"].arrival <= time
        ]
        if not available:
            next_time = _next_arrival(states)
            if next_time is None:
                break
            _add_segment(timeline, time, next_time, None)
            time = next_time
            continue

        chosen = min(
            available,
            key=lambda state: (
                state["spec"].burst,
                state["spec"].arrival,
                state["index"],
            ),
        )
        time = _run_to_completion(timeline, chosen, time)
        completed += 1
    return timeline


def _priority(
    states: list[dict[str, Any]],
) -> list[tuple[int, int, dict[str, Any] | None]]:
    timeline: list[tuple[int, int, dict[str, Any] | None]] = []
    time = 0
    completed = 0
    total = len(states)

    while completed < total:
        available = [
            state
            for state in states
            if state["completion"] is None and state["spec"].arrival <= time
        ]
        if not available:
            next_time = _next_arrival(states)
            if next_time is None:
                break
            _add_segment(timeline, time, next_time, None)
            time = next_time
            continue

        chosen = min(
            available,
            key=lambda state: (
                state["spec"].priority,
                state["spec"].arrival,
                state["index"],
            ),
        )
        time = _run_to_completion(timeline, chosen, time)
        completed += 1
    return timeline


def _ecosched(
    states: list[dict[str, Any]],
) -> list[tuple[int, int, dict[str, Any] | None]]:
    """Energy-weighted shortest processing time with priority and aging.

    The score combines the process power-per-burst ratio (a proxy for the energy
    cost of letting it wait), a priority bonus and an aging term so lower
    priority jobs cannot be starved forever.
    """
    timeline: list[tuple[int, int, dict[str, Any] | None]] = []
    time = 0
    completed = 0
    total = len(states)
    max_priority = max((state["spec"].priority for state in states), default=1)

    while completed < total:
        available = [
            state
            for state in states
            if state["completion"] is None and state["spec"].arrival <= time
        ]
        if not available:
            next_time = _next_arrival(states)
            if next_time is None:
                break
            _add_segment(timeline, time, next_time, None)
            time = next_time
            continue

        def score(state: dict[str, Any]) -> float:
            spec: SimProcess = state["spec"]
            # Smith's rule: favour high power-per-second work so expensive
            # processes spend less time waiting in the system.
            ratio = spec.power_watts / max(1, spec.burst)
            priority_bonus = (max_priority - spec.priority + 1) / max_priority
            wait = max(0, time - spec.arrival)
            aging = wait / (wait + 8.0)
            return ratio + 0.4 * priority_bonus + 0.08 * aging

        chosen = max(
            available,
            key=lambda state: (score(state), -state["spec"].arrival, -state["index"]),
        )
        time = _run_to_completion(timeline, chosen, time)
        completed += 1
    return timeline


def _round_robin(
    states: list[dict[str, Any]], quantum: int
) -> list[tuple[int, int, dict[str, Any] | None]]:
    timeline: list[tuple[int, int, dict[str, Any] | None]] = []
    pending = sorted(states, key=lambda state: (state["spec"].arrival, state["index"]))
    queue: deque[dict[str, Any]] = deque()
    arrival_index = 0
    time = 0
    completed = 0
    total = len(states)

    def enqueue_arrivals(until: int) -> None:
        nonlocal arrival_index
        while arrival_index < len(pending) and pending[arrival_index]["spec"].arrival <= until:
            queue.append(pending[arrival_index])
            arrival_index += 1

    enqueue_arrivals(0)

    while completed < total:
        if not queue:
            if arrival_index >= len(pending):
                break
            next_time = pending[arrival_index]["spec"].arrival
            _add_segment(timeline, time, next_time, None)
            time = next_time
            enqueue_arrivals(time)
            continue

        state = queue.popleft()
        spec = state["spec"]
        run_time = min(quantum, state["remaining"])
        if state["start"] is None:
            state["start"] = time
        start = time
        time += run_time
        state["remaining"] -= run_time
        _add_segment(timeline, start, time, state)

        enqueue_arrivals(time)
        if state["remaining"] == 0:
            state["completion"] = time
            completed += 1
        else:
            queue.append(state)

    return timeline


def _finalize(
    algorithm: str,
    quantum: int,
    states: list[dict[str, Any]],
    timeline: list[tuple[int, int, dict[str, Any] | None]],
    idle_watts: float,
    switch_overhead_joules: float,
) -> ScheduleResult:
    slices: list[GanttSlice] = []
    busy_time = 0
    idle_time = 0
    context_switches = 0
    previous_name: str | None = None
    makespan = max((state["completion"] or 0 for state in states), default=0)

    for start, end, state in timeline:
        duration = end - start
        if state is None:
            idle_time += duration
            slices.append(GanttSlice("Idle", start, end, idle_watts, idle=True))
            continue

        spec: SimProcess = state["spec"]
        busy_time += duration
        slices.append(GanttSlice(spec.name, start, end, spec.power_watts))
        if previous_name is not None and previous_name != spec.name:
            context_switches += 1
        previous_name = spec.name

    process_metrics: list[ProcessMetrics] = []
    busy_energy_joules = 0.0
    weighted_energy_joules = 0.0
    for state in states:
        spec: SimProcess = state["spec"]
        start = state["start"] if state["start"] is not None else spec.arrival
        completion = state["completion"] if state["completion"] is not None else start
        waiting = max(0, completion - spec.arrival - spec.burst)
        turnaround = max(0, completion - spec.arrival)
        process_metrics.append(
            ProcessMetrics(
                name=spec.name,
                arrival=spec.arrival,
                burst=spec.burst,
                priority=spec.priority,
                power_watts=spec.power_watts,
                start=start,
                completion=completion,
                waiting=waiting,
                turnaround=turnaround,
                response=max(0, start - spec.arrival),
            )
        )
        busy_energy_joules += spec.power_watts * spec.burst
        weighted_energy_joules += spec.power_watts * completion

    idle_energy_joules = idle_watts * idle_time
    switch_energy_joules = context_switches * switch_overhead_joules
    total_energy_joules = busy_energy_joules + idle_energy_joules + switch_energy_joules

    count = max(1, len(process_metrics))
    avg_waiting = sum(item.waiting for item in process_metrics) / count
    avg_turnaround = sum(item.turnaround for item in process_metrics) / count
    avg_response = sum(item.response for item in process_metrics) / count
    cpu_utilization = (busy_time / makespan * 100.0) if makespan else 0.0

    return ScheduleResult(
        algorithm=algorithm,
        quantum=quantum,
        slices=slices,
        processes=process_metrics,
        makespan=makespan,
        idle_time=idle_time,
        avg_waiting=avg_waiting,
        avg_turnaround=avg_turnaround,
        avg_response=avg_response,
        cpu_utilization=cpu_utilization,
        context_switches=context_switches,
        energy_wh=total_energy_joules / 3600.0,
        weighted_energy_j=weighted_energy_joules,
    )


def simulate(
    processes: Iterable[SimProcess | dict[str, Any]],
    algorithm: str = "FCFS",
    quantum: int = 2,
    idle_watts: float = 35.0,
    switch_overhead_joules: float = 2.0,
) -> ScheduleResult:
    """Run one scheduling algorithm. Raises ValueError for invalid input."""
    normalized = _normalize(processes)
    if not normalized:
        raise ValueError("Add at least one process before running the simulation.")

    if algorithm not in ALGORITHM_INFO:
        raise ValueError(f"Unknown scheduling algorithm: {algorithm}")

    quantum = max(1, int(quantum))
    states = _new_states(normalized)

    if algorithm == "FCFS":
        timeline = _fcfs(states)
    elif algorithm == "SJF":
        timeline = _shortest_job_first(states)
    elif algorithm == "Round Robin":
        timeline = _round_robin(states, quantum)
    elif algorithm == "Priority":
        timeline = _priority(states)
    else:
        timeline = _ecosched(states)

    return _finalize(
        algorithm,
        quantum,
        states,
        timeline,
        max(0.0, float(idle_watts)),
        max(0.0, float(switch_overhead_joules)),
    )


def compare_algorithms(
    processes: Iterable[SimProcess | dict[str, Any]],
    quantum: int = 2,
    idle_watts: float = 35.0,
    switch_overhead_joules: float = 2.0,
) -> dict[str, ScheduleResult]:
    normalized = _normalize(processes)
    if not normalized:
        raise ValueError("Add at least one process before comparing algorithms.")
    results: dict[str, ScheduleResult] = {}
    for algorithm in ALGORITHM_ORDER:
        results[algorithm] = simulate(
            normalized,
            algorithm,
            quantum=quantum,
            idle_watts=idle_watts,
            switch_overhead_joules=switch_overhead_joules,
        )
    return results
