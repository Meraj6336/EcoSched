# EcoSched: Seeing Performance Through an Energy Lens

**Author:** Meraj · [@Meraj6336](https://github.com/Meraj6336)  
**Repository:** [github.com/Meraj6336/EcoSched](https://github.com/Meraj6336/EcoSched)  
**Demo video:** [Watch the narrated walkthrough (4:23)](demo/EcoSched_Demo.mp4) · [HTML report with embedded player](PROJECT_REPORT.html) · [PDF report](PROJECT_REPORT.pdf)  
**Stack:** Python 3.13 · PyQt6 · psutil · Matplotlib · JSON · Git/GitHub

> Most performance tools tell you what your computer is doing. EcoSched asks a harder question: **what should it do next — and at what energy cost?**

---

## 1. Project Introduction

EcoSched is a Windows desktop application that combines **read-only live system monitoring** with an **energy-aware CPU scheduling simulator**. It gives users two views of the same machine: the real system, observed safely in real time, and a controlled laboratory where scheduling decisions can be tested without touching a single live process.

The application has six integrated pages:

| Page | What it does |
|---|---|
| **Overview** | Live CPU/RAM utilization, process count, uptime, estimated power, and a rolling usage chart |
| **Processes** | Searchable, sortable process explorer with status filters, details, CSV export, and row limits |
| **Scheduler** | Workload editor, five scheduling algorithms, Gantt charts, metrics, and an all-algorithm comparison |
| **Energy** | Transparent power model, session energy integration, battery state, top consumers, and recommendations |
| **Reports** | Persistent simulation history, algorithm trends, run details, and HTML/CSV exports |
| **Settings** | Refresh interval, row limits, energy model, context-switch overhead, history limits, and three accent themes (Emerald, Ocean, Amber) |

The simulator implements **FCFS, SJF, Round Robin, Priority, and EcoSched**. EcoSched is an energy-weighted policy: it prioritizes short jobs while accounting for each process's estimated power draw, then adds priority bonuses and aging so low-priority work is not starved.

**The headline result:** on the built-in sample workload, EcoSched matched SJF's **14.20 s average waiting time** while reducing weighted energy cost to **2,470 J** — **37.8% lower than FCFS** (3,970 J) — with only **4 context switches**, compared with 21 for Round Robin.

Everything is safe by design: EcoSched **never terminates processes, changes priorities, or controls the Windows kernel scheduler**. Scheduling experiments happen entirely in memory.

![EcoSched Overview page showing live utilization, estimated power, and resource history](demo/screenshots/01_overview.png)

*The Overview page: live readings and model-estimated power, with the read-only status line visible at the bottom.*

---

## 2. Skills Spotlight

This project is intentionally more than a dashboard. It combines several disciplines in one coherent product:

- **Desktop engineering:** multi-page PyQt6 application, layouts, signals/slots, QTimer-driven refresh, QSS theming, scroll-safe responsive pages.
- **Algorithm design:** five scheduling policies, weighted energy heuristics, aging, Gantt reconstruction, and comparative metrics.
- **Data modeling:** typed dataclasses for processes, schedule results, power models, settings, and report records.
- **Data visualization:** Matplotlib Gantt charts, comparison bars, live power history, embedded report charts.
- **Reliability engineering:** validated JSON persistence, history limits, atomic report storage, export error handling.
- **Product thinking:** read-only safety guarantees, transparent methodology, clear units, tooltips, and accessible labels.
- **Communication:** README, in-app methodology page, report exports, and a narrated demo.

---

## 3. Challenges — STAR Format

### STAR 1 — From placeholder pages to a working scheduling laboratory

**Situation**  
The first version of EcoSched could monitor CPU and memory, but the Scheduler, Energy, Reports, and Settings pages were placeholders. The application looked complete on the surface but had no real workflow behind four of its six pages.

**Task**  
I needed to turn those placeholders into a coherent product: a workload editor, a simulation engine, energy analysis, persistent reports, and live settings — without breaking the existing monitoring features.

**Action**  
I separated the application into a pure `core` layer and a PyQt6 `ui` layer. I designed dataclasses for `SimProcess`, `ScheduleResult`, and `PowerModel`; implemented the five algorithms as testable functions; built a workload editor with validation; rendered Gantt charts and comparison charts with Matplotlib; and connected every page through the dashboard. I added settings persistence, report storage, and CSV/HTML exports, then tested the full flow on the real Windows Qt platform rather than relying only on offscreen rendering.

**Result**  
EcoSched grew from a monitoring demo into a complete v0.5 application with **six working pages, five algorithms, three accent themes, and two export formats**. The original live monitoring remained intact, and simulation results became reproducible and exportable.

---

### STAR 2 — Measuring energy without a hardware power meter

**Situation**  
A typical Windows desktop does not expose wall-power consumption to an ordinary application. Claiming “energy savings” without a measurement method would be misleading and technically weak.

**Task**  
I needed an energy model that was transparent, configurable, and honest about its limits — and a scheduling policy that could be compared fairly against classic algorithms.

**Action**  
I built a linear model: `power = idle_watts + cpu_watts × CPU% + ram_watts × RAM%`. The Energy page integrates this estimate over the session, shows the formula in its Method tab, and lets users tune the values in Settings. For the simulator, I separated **busy energy** (power × burst), **idle energy** (idle watts × idle time), and **switch overhead** (joules per context switch). I also added a weighted cost, `Σ(power × completion time)`, to capture the real benefit of finishing high-power work sooner. The EcoSched policy orders work by power-per-burst with a priority bonus and aging. Finally, I excluded Windows' PID 0 “System Idle Process” from power attribution so recommendations reflect actionable processes.

**Result**  
The simulator can now explain *why* one schedule is better, not just *that* it is. On the sample workload, EcoSched reduced weighted energy cost by **37.8% versus FCFS** while matching SJF's waiting time. The methodology is visible in the app, and the UI clearly labels every value as a model estimate rather than a hardware measurement.

---

### STAR 3 — Making dense technical data readable on real screens

**Situation**  
Early screenshots revealed classic desktop UI problems: metric values such as `15.40` were clipped to `15.4`, table headers like “Priority” and “Response” were cut off, chart labels such as “Round Robin” and “EcoSched” overlapped, and report timestamps were truncated. The layouts worked in theory but not on a real 1250×820 window.

**Task**  
I needed to polish the interface across different data densities and window sizes without hiding information or rewriting the pages.

**Action**  
I audited the application through automated screenshots at both 1250×820 and 1024×700. I reduced metric-card font sizes and margins, shortened headers while keeping units explicit (`Arr.`, `Prio.`, `Resp. (s)`), resized table columns, introduced compact chart labels (`RR`, `Prio`, `Eco`), and gave tables enough minimum height to show all five rows. I wrapped pages in scroll areas, reduced header padding globally, formatted timestamps as `YYYY-MM-DD HH:MM` with full values in tooltips, and re-tested every page after each change.

**Result**  
The interface now renders cleanly at the target size: all metric values, comparison columns, and algorithm rows are visible; chart labels no longer collide; and smaller windows remain usable through scrolling. The polish pass turned a functional prototype into something that feels like a finished desktop product.

---

### STAR 4 — Making results persistent, portable, and trustworthy

**Situation**  
Simulation results initially disappeared when the app closed, settings were not applied consistently, and there was no way to share a run with someone who did not have EcoSched installed.

**Task**  
I wanted settings and history to survive restarts, changes to apply live, and reports to be exportable in formats that open anywhere.

**Action**  
I created validated JSON stores under `%APPDATA%\EcoSched` for settings and simulation history, with defaults, bounds checking, and a configurable history limit. I connected settings changes to the refresh timer, process row limit, energy model, auto-save behavior, history limit, and theme. For sharing, I generated standalone HTML reports with an embedded Matplotlib chart and CSV exports for spreadsheet analysis. I also added tests for the simulation metrics, report aggregation, settings round-trips, energy attribution, and export file generation.

**Result**  
Settings and simulation history now persist across sessions, theme and model changes apply immediately, and a complete run can be shared as a single HTML file. The report export in testing produced a **~29 KB HTML report with an embedded chart** and a clean CSV, and the six saved runs were restored correctly on the next launch.

---

## 4. Technical Architecture

```mermaid
flowchart TD
    A[main.py] --> B[ui/dashboard.py]
    B --> C[Overview page]
    B --> D[Processes page]
    B --> E[Scheduler page]
    B --> F[Energy page]
    B --> G[Reports page]
    B --> H[Settings page]

    C --> I[core/system_monitor.py]
    D --> I
    I -->|psutil, read-only| J[Live Windows snapshot]

    E --> K[core/scheduler.py]
    F --> L[core/energy.py]
    G --> M[core/reports.py]
    H --> N[core/app_settings.py]

    K --> O[Gantt + comparison charts]
    L --> O
    M --> P[HTML / CSV exports]
    N --> Q[JSON persistence]
    M --> Q

    O --> R[Matplotlib]
    Q --> S[%APPDATA%/EcoSched]
```

The same architecture as illustrated in the demo video:

![EcoSched architecture: UI layer, pure Python core, and outputs/persistence](demo/architecture.png)

**Key design decisions:**

- **Pure core, thin UI.** Scheduling, energy, reporting, and settings logic live outside the widgets, so they can be tested without a GUI.
- **Typed models.** Dataclasses make process specifications, results, and power models explicit and serializable.
- **Read-only monitoring.** psutil snapshots are collected without mutating process state; the UI never offers destructive actions.
- **Transparent estimation.** The energy formula and its assumptions are visible in the app, not hidden in code.
- **Local-first persistence.** No account, server, or database is required; JSON files live in the user's AppData folder.
- **Defensive UI.** Validation messages, export error handling, scroll areas, and settings bounds keep the app usable with unusual input or small windows.

---

## 5. Results and Validation

The built-in sample workload contains five processes with different arrival times, burst lengths, priorities, and power draws. Running all five algorithms produced:

| Algorithm | Avg wait (s) | Avg turnaround (s) | Avg response (s) | Context switches | Weighted energy cost (J) | System energy (mWh) |
|---|---:|---:|---:|---:|---:|---:|
| FCFS | 15.40 | 23.20 | 15.40 | 4 | 3,970 | 302.22 |
| SJF | 14.20 | 22.00 | 14.20 | 4 | 4,000 | 302.22 |
| Round Robin | 27.80 | 35.60 | 3.00 | 21 | 5,270 | 311.67 |
| Priority | 14.60 | 22.40 | 14.60 | 4 | 4,330 | 302.22 |
| **EcoSched** | **14.20** | **22.00** | **14.20** | **4** | **2,470** | **302.22** |

**Interpretation:**

- EcoSched matches SJF on waiting time and turnaround while cutting weighted energy cost by **1,530 J** relative to SJF.
- Round Robin achieves the best response time (3.00 s) but pays for it with **21 context switches** and much higher waiting time — a useful demonstration of the responsiveness/overhead trade-off.
- System energy is nearly identical for the non-preemptive algorithms because total busy work is fixed; the difference appears in **when** high-power work completes, which is exactly what the weighted cost captures. Round Robin adds idle and switch overhead.

![EcoSched algorithm comparison screen with charts and metrics table](demo/screenshots/04_comparison.png)

*The comparison screen from the demo: average time metrics beside energy cost, with every algorithm's row visible.*

Additional validation:

- Simulation metrics matched expected values across all five algorithms.
- Settings round-tripped through JSON with bounds and defaults.
- Energy attribution excluded PID 0 and produced actionable recommendations.
- HTML and CSV exports opened correctly and contained the expected records.
- The full UI was exercised at 1250×820 and 1024×700 on the real Windows Qt platform.

---

## 6. Video Demo

[![Watch the 4:23 narrated EcoSched demo](demo/poster.png)](demo/EcoSched_Demo.mp4)

**Direct link:** [demo/EcoSched_Demo.mp4](demo/EcoSched_Demo.mp4) — **4:23 · 1280×840 · H.264/AAC · ~9.7 MB**

The narrated walkthrough uses real captures of the application, custom title, architecture, and outro cards, and Windows text-to-speech narration. It covers the overview, process monitor, scheduler, algorithm comparison, energy analysis, reports, settings, and architecture. The HTML version of this report embeds the video player directly, with clickable chapter markers:

> Open [`PROJECT_REPORT.html`](PROJECT_REPORT.html) in a browser to watch the demo without leaving the report.

**Storyboard (actual timestamps):**

| Time | Scene | Focus |
|---|---|---|
| 0:00 | Title | Project identity, purpose, and stack |
| 0:20 | Overview | Live CPU, RAM, power estimate, and history |
| 0:46 | Process monitor | Search, filter, details, CSV export |
| 1:09 | Scheduler | Workload editor and FCFS simulation |
| 1:35 | Comparison | Five algorithms: wait time vs. weighted energy |
| 2:07 | Power history | Energy model, session integration, battery, Method tab |
| 2:34 | Recommendations | Actionable guidance and top consumers |
| 2:49 | Reports | Persistent history and comparison chart |
| 3:09 | Run details | Saved run breakdown and CSV export |
| 3:22 | Settings | Live configuration, energy model, accent themes |
| 3:42 | Architecture | UI layer vs. pure Python core and outputs |
| 4:06 | Outro | Summary, GitHub link, and thanks |
| 4:23 | End | — |

---

## 7. What I Would Build Next

- **Per-core scheduling simulation** with affinity and migration overhead.
- **GPU and disk power terms** in the energy model, with calibration profiles for common hardware.
- **Packaging** as a signed Windows installer with a system-tray mode.
- **Automated CI** running simulation and export tests on every push.
- **More algorithms**, including multilevel feedback queues and deadline-aware policies.
- **Interactive what-if analysis** comparing user-defined power profiles and workloads.

---

## 8. Links

- **GitHub repository:** [github.com/Meraj6336/EcoSched](https://github.com/Meraj6336/EcoSched)
- **Demo video (MP4, 4:23):** [demo/EcoSched_Demo.mp4](demo/EcoSched_Demo.mp4)
- **HTML report (embedded video player with chapters):** [PROJECT_REPORT.html](PROJECT_REPORT.html)
- **PDF report (13 pages):** [PROJECT_REPORT.pdf](PROJECT_REPORT.pdf)
- **README:** [README.md](README.md)
- **Plain-text guide:** [README.txt](README.txt)

---

*EcoSched is a read-only monitoring and simulation tool. Power and energy values are transparent estimates produced by a configurable model, not hardware measurements.*
