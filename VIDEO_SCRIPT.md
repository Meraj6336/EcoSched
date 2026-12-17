# EcoSched Demo Video — Narration Script & Shot List

**Video:** `demo/EcoSched_Demo.mp4` · **Runtime:** 4:23 · **Scenes:** 12 · **Words:** 598 · **Pace:** ≈146 wpm  
**Project:** [github.com/Meraj6336/EcoSched](https://github.com/Meraj6336/EcoSched) · **Report:** [PROJECT_REPORT.html](PROJECT_REPORT.html)

> Use this script to record your own narration or to rebuild the demo video. The timings come from the finished 4:23 cut. Each scene has a 0.6 s lead-in and 0.8 s tail; the spoken audio duration is listed separately.

## Timeline at a glance

| # | Scene | Time | Audio | Scene | Visual |
|---|---|---|---:|---:|---|
| 01 | Title | 0:00–0:20 | 18.9 s | 20.3 s | `Title card` |
| 02 | Overview | 0:20–0:46 | 24.6 s | 26.0 s | `Overview page` |
| 03 | Processes | 0:46–1:09 | 21.6 s | 22.9 s | `Process monitor` |
| 04 | Scheduler | 1:09–1:35 | 23.9 s | 25.4 s | `FCFS simulation result` |
| 05 | Comparison | 1:35–2:07 | 30.8 s | 32.2 s | `All-algorithm comparison` |
| 06 | Power history | 2:07–2:34 | 25.4 s | 26.8 s | `Energy Optimization, Power history tab` |
| 07 | Recommendations | 2:34–2:49 | 13.8 s | 15.2 s | `Energy Optimization, Recommendations tab` |
| 08 | Reports | 2:49–3:09 | 18.6 s | 20.0 s | `Reports, Comparison chart tab` |
| 09 | Run details | 3:09–3:22 | 11.4 s | 12.8 s | `Reports, Run details tab` |
| 10 | Settings | 3:22–3:42 | 18.9 s | 20.3 s | `Settings page` |
| 11 | Architecture | 3:42–4:06 | 22.7 s | 24.1 s | `Architecture card` |
| 12 | Outro | 4:06–4:23 | 15.3 s | 16.7 s | `Outro card` |

## Scene-by-scene script

### 01 · Title — 0:00–0:20

**Visual:** Title card — demo/title.png  
**Narration duration:** 18.9 s · **Scene duration:** 20.3 s

*Direction:* Hold on the title card. Let the name and tagline land before you start speaking; no cuts during this scene.

> EcoSched is an energy-aware system monitor and CPU scheduling simulator, built with Python, PyQt6, psutil, and Matplotlib. Most performance tools tell you what your computer is doing. EcoSched asks a harder question: what should it do next, and at what energy cost? Here's a short tour.

### 02 · Overview — 0:20–0:46

**Visual:** Overview page — demo/screenshots/01_overview.png  
**Narration duration:** 24.6 s · **Scene duration:** 26.0 s

*Direction:* Start on the four metric cards, then let the viewer settle on the resource history chart as you mention trends.

> This is the Overview page. EcoSched reads live data through psutil in read-only mode: CPU and memory utilization, process count, and estimated power draw from a transparent CPU-plus-RAM model. The rolling chart shows recent trends at a glance. EcoSched never terminates a process, changes a priority, or touches the Windows scheduler. And every energy value is clearly labeled as a model estimate.

### 03 · Processes — 0:46–1:09

**Visual:** Process monitor — demo/screenshots/02_processes.png  
**Narration duration:** 21.6 s · **Scene duration:** 22.9 s

*Direction:* Gesture toward search, the status filter, and the details panel as each is named. Finish on the Export CSV button.

> The Processes page is a read-only explorer. Search by name or PID, filter by status, sort columns, and select a row to inspect details like its executable path, memory usage, and timestamps. Row limits and refresh interval are configurable, and Export CSV shares the current view. No action here can modify or stop a live process.

### 04 · Scheduler — 1:09–1:35

**Visual:** FCFS simulation result — demo/screenshots/03_scheduler_result.png  
**Narration duration:** 23.9 s · **Scene duration:** 25.4 s

*Direction:* Show the five-process workload, then the Gantt chart and the average metrics row as you describe them.

> The Scheduler page is a scheduling laboratory. The built-in workload has five processes with different arrival times, bursts, priorities, and estimated power draws. You can edit the table or add your own processes. Running First Come First Served shows a Gantt chart with waiting, turnaround, and response times. This is a simulation in simulated seconds. Nothing runs on the real CPU.

### 05 · Comparison — 1:35–2:07

**Visual:** All-algorithm comparison — demo/screenshots/04_comparison.png  
**Narration duration:** 30.8 s · **Scene duration:** 32.2 s

*Direction:* Compare the time bars with the energy-cost bars. Slow down on the EcoSched row and the 2,470 J result.

> Compare all algorithms runs FCFS, SJF, Round Robin, Priority, and EcoSched on the same workload. Round Robin achieves the best response time, three seconds, but needs twenty-one context switches and has the highest waiting time. SJF and EcoSched tie at fourteen point two seconds average wait. Yet EcoSched cuts weighted energy cost to two thousand four hundred seventy joules. That is thirty-seven point eight percent below FCFS. It finishes high-power work sooner, not just faster.

### 06 · Power history — 2:07–2:34

**Visual:** Energy Optimization, Power history tab — demo/screenshots/05_energy_history.png  
**Narration duration:** 25.4 s · **Scene duration:** 26.8 s

*Direction:* Follow the power line across the session. When you mention the Method tab, glance toward the tab labels.

> Energy Optimization starts with Power history. It integrates the session energy model: idle watts, plus CPU watts times CPU utilization, plus RAM watts times memory utilization. The chart tracks estimated power over time alongside battery state. The Method tab shows the formula and its assumptions. Coefficients are adjustable in Settings, and values are always model estimates, not hardware measurements.

### 07 · Recommendations — 2:34–2:49

**Visual:** Energy Optimization, Recommendations tab — demo/screenshots/06_energy_recommendations.png  
**Narration duration:** 13.8 s · **Scene duration:** 15.2 s

*Direction:* Read the recommendation heading, then indicate the ranked consumers. Keep the tone practical, not alarmist.

> Recommendations turns the model into practical guidance, excluding the Windows System Idle Process so suggestions stay actionable. Top consumers ranks processes by estimated CPU power and share, showing where power is going at a glance.

### 08 · Reports — 2:49–3:09

**Visual:** Reports, Comparison chart tab — demo/screenshots/08_reports_chart.png  
**Narration duration:** 18.6 s · **Scene duration:** 20.0 s

*Direction:* Show the saved-run table, then the algorithm comparison chart. Point to Export HTML when mentioned.

> Reports makes simulation results persistent. Saved runs live in a local JSON store, and the Comparison chart aggregates them by algorithm for waiting time and energy cost. Export HTML creates a standalone report with an embedded chart that opens in any browser. No EcoSched install is required to read it.

### 09 · Run details — 3:09–3:22

**Visual:** Reports, Run details tab — demo/screenshots/09_reports_details.png  
**Narration duration:** 11.4 s · **Scene duration:** 12.8 s

*Direction:* Highlight the saved EcoSched run, its timestamp, and the per-process results table.

> Run details lets you revisit any saved simulation: its timestamp, algorithm, workload, and per-process metrics. Export CSV provides the underlying runs for spreadsheet analysis.

### 10 · Settings — 3:22–3:42

**Visual:** Settings page — demo/screenshots/10_settings.png  
**Narration duration:** 18.9 s · **Scene duration:** 20.3 s

*Direction:* Move from monitoring settings to the energy model, then the appearance section for the accent themes.

> Settings applies changes immediately: refresh interval, row limits, history size, auto-save, and three accent themes: Emerald, Ocean, and Amber. Energy model coefficients are editable, with validation and one-click defaults. Everything is stored locally. No account or server is needed.

### 11 · Architecture — 3:42–4:06

**Visual:** Architecture card — demo/architecture.png  
**Narration duration:** 22.7 s · **Scene duration:** 24.1 s

*Direction:* Follow the arrows: UI layer, pure Python core, then outputs and persistence. End on the read-only safety line.

> Under the hood, EcoSched separates a PyQt6 interface layer from a pure Python core: read-only system monitoring, the scheduler, the energy model, reporting, and validated settings. Keeping logic out of widgets makes the simulator testable without a GUI. Outputs are Matplotlib charts, HTML and CSV exports, and JSON persistence in AppData.

### 12 · Outro — 4:06–4:23

**Visual:** Outro card — demo/outro.png  
**Narration duration:** 15.3 s · **Scene duration:** 16.7 s

*Direction:* Hold on the GitHub URL for at least three seconds after the final sentence so viewers can note it.

> EcoSched shows how energy can become a first-class scheduling metric, while staying read-only in monitoring and honest about every estimate. Explore the code and documentation at github dot com slash Meraj six three three six slash EcoSched. Thanks for watching.

## Clean read-through (teleprompter)

Read continuously, pausing briefly at each scene number. This version removes the shot notes and timings.

**01 · Title.** EcoSched is an energy-aware system monitor and CPU scheduling simulator, built with Python, PyQt6, psutil, and Matplotlib. Most performance tools tell you what your computer is doing. EcoSched asks a harder question: what should it do next, and at what energy cost? Here's a short tour.

**02 · Overview.** This is the Overview page. EcoSched reads live data through psutil in read-only mode: CPU and memory utilization, process count, and estimated power draw from a transparent CPU-plus-RAM model. The rolling chart shows recent trends at a glance. EcoSched never terminates a process, changes a priority, or touches the Windows scheduler. And every energy value is clearly labeled as a model estimate.

**03 · Processes.** The Processes page is a read-only explorer. Search by name or PID, filter by status, sort columns, and select a row to inspect details like its executable path, memory usage, and timestamps. Row limits and refresh interval are configurable, and Export CSV shares the current view. No action here can modify or stop a live process.

**04 · Scheduler.** The Scheduler page is a scheduling laboratory. The built-in workload has five processes with different arrival times, bursts, priorities, and estimated power draws. You can edit the table or add your own processes. Running First Come First Served shows a Gantt chart with waiting, turnaround, and response times. This is a simulation in simulated seconds. Nothing runs on the real CPU.

**05 · Comparison.** Compare all algorithms runs FCFS, SJF, Round Robin, Priority, and EcoSched on the same workload. Round Robin achieves the best response time, three seconds, but needs twenty-one context switches and has the highest waiting time. SJF and EcoSched tie at fourteen point two seconds average wait. Yet EcoSched cuts weighted energy cost to two thousand four hundred seventy joules. That is thirty-seven point eight percent below FCFS. It finishes high-power work sooner, not just faster.

**06 · Power history.** Energy Optimization starts with Power history. It integrates the session energy model: idle watts, plus CPU watts times CPU utilization, plus RAM watts times memory utilization. The chart tracks estimated power over time alongside battery state. The Method tab shows the formula and its assumptions. Coefficients are adjustable in Settings, and values are always model estimates, not hardware measurements.

**07 · Recommendations.** Recommendations turns the model into practical guidance, excluding the Windows System Idle Process so suggestions stay actionable. Top consumers ranks processes by estimated CPU power and share, showing where power is going at a glance.

**08 · Reports.** Reports makes simulation results persistent. Saved runs live in a local JSON store, and the Comparison chart aggregates them by algorithm for waiting time and energy cost. Export HTML creates a standalone report with an embedded chart that opens in any browser. No EcoSched install is required to read it.

**09 · Run details.** Run details lets you revisit any saved simulation: its timestamp, algorithm, workload, and per-process metrics. Export CSV provides the underlying runs for spreadsheet analysis.

**10 · Settings.** Settings applies changes immediately: refresh interval, row limits, history size, auto-save, and three accent themes: Emerald, Ocean, and Amber. Energy model coefficients are editable, with validation and one-click defaults. Everything is stored locally. No account or server is needed.

**11 · Architecture.** Under the hood, EcoSched separates a PyQt6 interface layer from a pure Python core: read-only system monitoring, the scheduler, the energy model, reporting, and validated settings. Keeping logic out of widgets makes the simulator testable without a GUI. Outputs are Matplotlib charts, HTML and CSV exports, and JSON persistence in AppData.

**12 · Outro.** EcoSched shows how energy can become a first-class scheduling metric, while staying read-only in monitoring and honest about every estimate. Explore the code and documentation at github dot com slash Meraj six three three six slash EcoSched. Thanks for watching.

## Production notes

- **Canvas:** 1280×840 (3:2), 30 fps; H.264 video + AAC audio, MP4.
- **Pacing:** ≈146 words per minute. The original narration was generated with Windows SAPI “Microsoft Zira Desktop” at rate 1.
- **Scene padding:** 0.6 s of silence before each line and 0.8 s after; 0.4 s video/audio fades between scenes.
- **Recording:** record one scene at a time in a quiet room, keep 15–20 cm from the mic, and export 48 kHz WAV. Aim within ±10% of each audio duration; if a take runs long, trim pauses rather than rushing words.
- **Visuals:** use the listed screenshot or card for the full scene. Keep the cursor and notifications out of frame. The screenshots already hide usernames and mask the data path.
- **Disclosure:** energy values are model estimates, not hardware measurements. Keep that sentence if you adapt the script.

---

*EcoSched is a read-only monitoring and simulation tool. Scheduling experiments never touch live processes or the Windows scheduler.*
