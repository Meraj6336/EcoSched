# EcoSched

Energy-aware Windows system monitor and CPU scheduling simulator built with Python, PyQt6, psutil, and Matplotlib.

EcoSched monitors system resources read-only and runs scheduling/energy experiments in a safe built-in simulator. It never terminates processes or changes Windows priorities.

## Features

- **Live overview** — CPU and RAM utilization, process count, uptime, estimated power, and a live utilization chart.
- **Process monitor** — searchable and sortable read-only process list with status filtering, process details, copy, CSV export, and a configurable row limit.
- **Scheduler simulator** — workload editor and five algorithms: FCFS, SJF, Round Robin, Priority, and EcoSched. Includes Gantt charts, per-process metrics, energy estimates, and an all-algorithm comparison.
- **Energy analysis** — configurable linear CPU/RAM power model, session energy integration, battery state, power history, top CPU power consumers, and energy-saving recommendations.
- **Reports** — automatic simulation history, per-algorithm averages, run details, HTML export with an embedded chart, CSV export, and history clearing.
- **Settings** — refresh interval, process row limit, energy model values, context-switch overhead, simulation auto-save, history limit, and three accent themes.

## Scheduling simulator

- Runs entirely in memory and does not change any real process.
- EcoSched ordering weights estimated power per burst, with a priority bonus and aging so low-priority work is not starved.
- Weighted energy cost = sum of process power × completion time.
- System energy adds idle power and a per-context-switch overhead in joules.

## Energy model

EcoSched cannot read a hardware power meter on a typical Windows desktop. Power is estimated as:

```text
power = idle_watts + cpu_watts × (CPU% / 100)
                  + ram_watts × (RAM% / 100)
```

Session energy integrates this estimate over time. Battery percentage and charging state come from psutil when a battery is present. All recommendations are advisory.

## Run

```powershell
cd EcoSched
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Data storage

- Settings: `%APPDATA%\EcoSched\settings.json`
- Simulation history: `%APPDATA%\EcoSched\reports.json`

Use **Settings → Data → Open folder** to view these files. Deleting them resets settings and history to defaults.

## Notes

- The simulator does not control the real Windows scheduler.
- Generated power and energy values are transparent model estimates, not hardware measurements.
- Per-process CPU can exceed 100% on multi-core systems.
- Some protected processes may be skipped because Windows denies access.

See `README.txt` for the same information in plain text.
