EcoSched v0.5
=============

EcoSched is a PyQt6 desktop dashboard for read-only Windows performance
monitoring plus a CPU scheduling simulator and model-based energy analysis.

Project report and demo:
- GitHub repository: https://github.com/Meraj6336/EcoSched
- HTML report (embedded video player): PROJECT_REPORT.html
- Markdown report: PROJECT_REPORT.md
- PDF report: PROJECT_REPORT.pdf
- Demo video (4:23): demo\EcoSched_Demo.mp4

Run:
  1. Open Command Prompt in the EcoSched folder.
  2. Activate: venv\Scripts\activate
  3. Install: pip install -r requirements.txt
  4. Start: python main.py

Included features:
- Live dashboard: CPU and RAM utilization, process count, uptime, estimated
  power, live utilization chart, and quick navigation.
- Process monitor: searchable and sortable read-only process list with status
  filtering, details, copy, CSV export, and a configurable row limit.
- Scheduler simulator: workload editor and five algorithms (FCFS, SJF,
  Round Robin, Priority, EcoSched), Gantt chart, per-process metrics, energy
  estimates, and an all-algorithm comparison chart/table.
- Energy page: configurable linear CPU/RAM power model, session energy
  integration, battery state, power history chart, top CPU power consumers,
  recommendation list, and method explanation.
- Reports: automatic simulation history, per-algorithm averages, run details,
  HTML export with an embedded chart, CSV export, and history clearing.
- Settings: refresh interval, process row limit, energy model values,
  context-switch overhead, simulation auto-save, history limit, accent theme,
  data folder shortcut, and history clearing.

Scheduling simulator:
- The simulator runs entirely in memory and does not change any real process.
- EcoSched ordering weights estimated power per burst, with a priority bonus
  and aging so low-priority work is not starved.
- Weighted energy cost = sum(process power x completion time). System energy
  adds idle power and a per-context-switch overhead in joules.

Energy model:
- EcoSched cannot read a hardware power meter on a typical Windows desktop.
  Power is estimated as:
      power = idle_watts + cpu_watts * (CPU% / 100)
                        + ram_watts * (RAM% / 100)
- Session energy integrates this estimate over time. Battery percentage and
  charging state come from psutil when a battery is present.
- All recommendations are advisory. EcoSched never terminates processes or
  changes Windows priorities.

Data storage:
- Settings: %APPDATA%\EcoSched\settings.json
- Simulation history: %APPDATA%\EcoSched\reports.json
- Use Settings > Data > Open data folder to view these files. Deleting them
  resets settings/history to defaults.

Important:
EcoSched monitors Windows processes but does not replace or control the
Windows kernel scheduler. Scheduling experiments run in the built-in
simulator. Generated power and energy values are transparent estimates, not
hardware measurements.
