from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.reports import make_record
from core.scheduler import (
    ALGORITHM_INFO,
    ALGORITHM_ORDER,
    SimProcess,
    compare_algorithms,
    make_sample_processes,
    short_algorithm_label,
    simulate,
)
from ui.styles import CHART_COLORS
from ui.widgets import metric_card, panel_heading


class SchedulerPage(QWidget):
    def __init__(self, report_store, settings: dict):
        super().__init__()
        self.report_store = report_store
        self.settings = dict(settings)
        self.live_processes: list[dict] = []
        self.current_result = None
        self.current_comparison = None

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("CPU Scheduling Simulator")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Build a workload, run scheduling algorithms, and compare waiting time and estimated energy."
        )
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        layout.addLayout(header)

        controls = QHBoxLayout()
        controls.setSpacing(9)
        controls.addWidget(QLabel("Algorithm:"))
        self.algorithm = QComboBox()
        self.algorithm.addItems(ALGORITHM_ORDER)
        self.algorithm.currentTextChanged.connect(self._update_algorithm_hint)
        controls.addWidget(self.algorithm)
        self.quantum_label = QLabel("Quantum:")
        controls.addWidget(self.quantum_label)
        self.quantum = QSpinBox()
        self.quantum.setRange(1, 20)
        self.quantum.setValue(2)
        self.quantum.setSuffix(" s")
        controls.addWidget(self.quantum)
        self.run_button = QPushButton("Run simulation")
        self.run_button.setObjectName("PrimaryButton")
        self.run_button.clicked.connect(self.run_simulation)
        controls.addWidget(self.run_button)
        self.compare_button = QPushButton("Compare all algorithms")
        self.compare_button.clicked.connect(self.compare_all)
        controls.addWidget(self.compare_button)
        controls.addStretch()
        layout.addLayout(controls)

        self.algorithm_hint = QLabel(ALGORITHM_INFO[ALGORITHM_ORDER[0]])
        self.algorithm_hint.setObjectName("TinyMuted")
        layout.addWidget(self.algorithm_hint)
        self._update_algorithm_hint(self.algorithm.currentText())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # ------------------------------------------------------------ editor
        editor = QFrame()
        editor.setObjectName("Panel")
        editor.setMinimumWidth(400)
        editor_box = QVBoxLayout(editor)
        editor_box.setContentsMargins(14, 14, 14, 14)
        editor_box.setSpacing(9)
        editor_box.addWidget(panel_heading("Workload editor"))
        hint = QLabel(
            "Edit cells directly. Priority uses 1 = highest. Power is the estimated active draw of the process."
        )
        hint.setObjectName("TinyMuted")
        hint.setWordWrap(True)
        editor_box.addWidget(hint)

        self.process_table = QTableWidget(0, 5)
        self.process_table.setHorizontalHeaderLabels(
            ["Name", "Arrival", "Burst", "Prio.", "Power W"]
        )
        self.process_table.setAlternatingRowColors(True)
        self.process_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.process_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.process_table.verticalHeader().setVisible(False)
        process_header = self.process_table.horizontalHeader()
        process_header.setMinimumSectionSize(42)
        process_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        column_widths = {1: 58, 2: 52, 3: 48, 4: 64}
        for column, width in column_widths.items():
            process_header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            process_header.resizeSection(column, width)
        editor_box.addWidget(self.process_table, 1)

        row_buttons = QHBoxLayout()
        add_button = QPushButton("+ Add")
        add_button.clicked.connect(self.add_process_row)
        remove_button = QPushButton("- Remove")
        remove_button.clicked.connect(self.remove_selected_rows)
        clear_button = QPushButton("Clear")
        clear_button.setObjectName("GhostButton")
        clear_button.clicked.connect(self.clear_workload)
        row_buttons.addWidget(add_button)
        row_buttons.addWidget(remove_button)
        row_buttons.addWidget(clear_button)
        editor_box.addLayout(row_buttons)

        load_buttons = QHBoxLayout()
        sample_button = QPushButton("Load sample")
        sample_button.clicked.connect(self.load_sample)
        self.live_button = QPushButton("Load live workload")
        self.live_button.setEnabled(False)
        self.live_button.setToolTip("Import the busiest live processes (approximate workload).")
        self.live_button.clicked.connect(self.load_live_workload)
        load_buttons.addWidget(sample_button)
        load_buttons.addWidget(self.live_button)
        editor_box.addLayout(load_buttons)

        self.workload_note = QLabel("Time unit = 1 simulated second.")
        self.workload_note.setObjectName("TinyMuted")
        self.workload_note.setWordWrap(True)
        editor_box.addWidget(self.workload_note)

        splitter.addWidget(editor)

        # ----------------------------------------------------------- results
        self.result_tabs = QTabWidget()
        result_tab = QWidget()
        result_box = QVBoxLayout(result_tab)
        result_box.setContentsMargins(12, 12, 12, 12)
        result_box.setSpacing(9)

        cards = QHBoxLayout()
        cards.setSpacing(9)
        self.wait_card = metric_card("AVG WAIT", "--", "seconds")
        self.wait_card.setToolTip(
            "Average time each process spends waiting in the ready queue."
        )
        self.turn_card = metric_card("AVG TURNAROUND", "--", "seconds")
        self.turn_card.setToolTip(
            "Average completion time minus arrival time."
        )
        self.energy_card = metric_card("ENERGY COST", "--", "joules")
        self.energy_card.setToolTip(
            "Sum of process power x completion time. Lower means high-power work "
            "finishes sooner."
        )
        self.system_energy_card = metric_card("SYSTEM ENERGY", "--", "mWh")
        self.system_energy_card.setToolTip(
            "Estimated busy energy + idle energy + context-switch overhead."
        )
        for card in (
            self.wait_card,
            self.turn_card,
            self.energy_card,
            self.system_energy_card,
        ):
            cards.addWidget(card)
        result_box.addLayout(cards)

        gantt_panel = QFrame()
        gantt_panel.setObjectName("Panel")
        gantt_layout = QVBoxLayout(gantt_panel)
        gantt_layout.setContentsMargins(12, 10, 12, 8)
        self.gantt_heading = panel_heading("Gantt chart")
        gantt_layout.addWidget(self.gantt_heading)
        self.gantt_figure = Figure(figsize=(7, 2.6), facecolor="#17232D")
        self.gantt_canvas = FigureCanvas(self.gantt_figure)
        self.gantt_canvas.setMinimumHeight(175)
        gantt_layout.addWidget(self.gantt_canvas, 1)
        result_box.addWidget(gantt_panel, 1)

        self.results_table = QTableWidget(0, 8)
        self.results_table.setHorizontalHeaderLabels(
            [
                "Process",
                "Arr.",
                "Burst",
                "Prio.",
                "Start",
                "End",
                "Wait",
                "Turn",
            ]
        )
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.results_table.verticalHeader().setVisible(False)
        results_header = self.results_table.horizontalHeader()
        results_header.setMinimumSectionSize(38)
        results_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        result_widths = {1: 46, 2: 46, 3: 42, 4: 46, 5: 44, 6: 44, 7: 44}
        for column, width in result_widths.items():
            results_header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            results_header.resizeSection(column, width)
        self.results_table.setMinimumHeight(185)
        result_box.addWidget(self.results_table)

        self.save_note = QLabel("")
        self.save_note.setObjectName("TinyMuted")
        self.save_note.setWordWrap(True)
        result_box.addWidget(self.save_note)

        self.result_tabs.addTab(result_tab, "Gantt && metrics")

        comparison_tab = QWidget()
        comparison_box = QVBoxLayout(comparison_tab)
        comparison_box.setContentsMargins(12, 12, 12, 12)
        comparison_box.setSpacing(9)

        comparison_panel = QFrame()
        comparison_panel.setObjectName("Panel")
        comparison_panel_box = QVBoxLayout(comparison_panel)
        comparison_panel_box.setContentsMargins(12, 10, 12, 8)
        comparison_panel_box.addWidget(panel_heading("Algorithm comparison"))
        self.comparison_figure = Figure(figsize=(8, 2.9), facecolor="#17232D")
        self.comparison_canvas = FigureCanvas(self.comparison_figure)
        self.comparison_canvas.setMinimumHeight(225)
        comparison_panel_box.addWidget(self.comparison_canvas, 1)
        comparison_box.addWidget(comparison_panel, 1)

        self.comparison_table = QTableWidget(0, 7)
        self.comparison_table.setHorizontalHeaderLabels(
            [
                "Algorithm",
                "Wait (s)",
                "Turn (s)",
                "Resp. (s)",
                "Switches",
                "Cost (J)",
                "Energy (mWh)",
            ]
        )
        self.comparison_table.setAlternatingRowColors(True)
        self.comparison_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.comparison_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.comparison_table.verticalHeader().setVisible(False)
        comparison_header = self.comparison_table.horizontalHeader()
        comparison_header.setMinimumSectionSize(42)
        comparison_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        comparison_widths = {1: 60, 2: 60, 3: 64, 4: 64, 5: 60, 6: 92}
        for column, width in comparison_widths.items():
            comparison_header.setSectionResizeMode(
                column, QHeaderView.ResizeMode.Fixed
            )
            comparison_header.resizeSection(column, width)
        comparison_box.addWidget(self.comparison_table, 1)
        self.comparison_table.setMinimumHeight(185)

        comparison_note = QLabel(
            "Green values mark the best result for each metric. Energy cost weights each process by its "
            "power draw and completion time; system energy also includes idle and switch overhead."
        )
        comparison_note.setObjectName("TinyMuted")
        comparison_note.setWordWrap(True)
        comparison_box.addWidget(comparison_note)

        self.result_tabs.addTab(comparison_tab, "Compare algorithms")
        splitter.addWidget(self.result_tabs)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 6)
        splitter.setSizes([430, 600])
        layout.addWidget(splitter, 1)

        self._show_empty_results()
        self.load_sample()

    # ------------------------------------------------------------- settings
    def apply_settings(self, settings: dict) -> None:
        self.settings = dict(settings)
        self.report_store.limit = int(settings.get("history_limit", self.report_store.limit))

    # --------------------------------------------------------------- editor
    def _update_algorithm_hint(self, name: str) -> None:
        self.algorithm_hint.setText(ALGORITHM_INFO.get(name, ""))
        is_rr = name == "Round Robin"
        self.quantum_label.setEnabled(is_rr)
        self.quantum.setEnabled(is_rr)

    def _append_row(self, process: SimProcess) -> None:
        row = self.process_table.rowCount()
        self.process_table.insertRow(row)
        values = [
            process.name,
            str(process.arrival),
            str(process.burst),
            str(process.priority),
            f"{process.power_watts:.1f}",
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            if column > 0:
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.process_table.setItem(row, column, item)

    def add_process_row(self) -> None:
        number = self.process_table.rowCount() + 1
        self._append_row(SimProcess(f"P{number}", 0, 5, 3, 20.0))
        self.process_table.scrollToBottom()
        self.process_table.setCurrentCell(self.process_table.rowCount() - 1, 0)

    def remove_selected_rows(self) -> None:
        rows = sorted(
            {index.row() for index in self.process_table.selectionModel().selectedRows()},
            reverse=True,
        )
        if not rows:
            QMessageBox.information(self, "Remove process", "Select a row to remove first.")
            return
        for row in rows:
            self.process_table.removeRow(row)

    def clear_workload(self) -> None:
        self.process_table.setRowCount(0)
        self.workload_note.setText("Workload cleared. Add processes or load the sample.")

    def load_sample(self) -> None:
        self.process_table.setRowCount(0)
        for process in make_sample_processes():
            self._append_row(process)
        self.workload_note.setText(
            "Sample workload loaded. The time unit is 1 simulated second."
        )

    def _cell_text(self, row: int, column: int) -> str:
        item = self.process_table.item(row, column)
        return item.text().strip() if item else ""

    def _collect_processes(self) -> list[SimProcess]:
        processes: list[SimProcess] = []
        names: dict[str, int] = {}
        for row in range(self.process_table.rowCount()):
            raw_name = self._cell_text(row, 0) or f"P{row + 1}"
            name = raw_name
            if name in names:
                names[name] += 1
                name = f"{raw_name} #{names[name]}"
            else:
                names[name] = 1
            try:
                arrival = int(float(self._cell_text(row, 1)))
                burst = int(float(self._cell_text(row, 2)))
                priority = int(float(self._cell_text(row, 3)))
                power = float(self._cell_text(row, 4))
            except ValueError as exc:
                raise ValueError(
                    f"Row {row + 1}: arrival, burst and priority must be numbers, "
                    "and power must be a decimal number."
                ) from exc
            if arrival < 0:
                raise ValueError(f"Row {row + 1}: arrival cannot be negative.")
            if burst < 1:
                raise ValueError(f"Row {row + 1}: burst must be at least 1 second.")
            if priority < 1:
                raise ValueError(f"Row {row + 1}: priority must be at least 1.")
            if power <= 0:
                raise ValueError(f"Row {row + 1}: power must be greater than zero.")
            processes.append(SimProcess(name, arrival, burst, priority, power))
        if not processes:
            raise ValueError("Add at least one process before running the simulation.")
        return processes

    def set_live_processes(self, processes: list[dict]) -> None:
        self.live_processes = list(processes)
        self.live_button.setEnabled(bool(processes))
        if processes:
            self.live_button.setText(f"Load live workload ({min(10, len(processes))})")

    def load_live_workload(self) -> None:
        if not self.live_processes:
            QMessageBox.information(
                self, "Live workload", "No live process sample is available yet."
            )
            return
        top = sorted(
            [
                process
                for process in self.live_processes
                if process.get("pid") != 0
                and str(process.get("name", "")).strip().lower()
                != "system idle process"
            ],
            key=lambda process: (process.get("cpu_percent", 0), process.get("memory_percent", 0)),
            reverse=True,
        )[:10]
        self.process_table.setRowCount(0)
        used_names: dict[str, int] = {}
        for index, process in enumerate(top):
            raw_name = str(process.get("name", f"Process {index + 1}"))[:28]
            name = raw_name
            if name in used_names:
                used_names[name] += 1
                name = f"{raw_name} #{used_names[name]}"
            else:
                used_names[name] = 1

            cpu = float(process.get("cpu_percent", 0.0))
            memory = float(process.get("memory_percent", 0.0))
            burst = max(1, min(18, round(cpu / 4.0 + memory / 6.0)))
            priority = 1 + min(4, int(memory // 20))
            power = max(5.0, min(80.0, 10.0 + cpu * 0.5 + memory * 0.08))
            arrival = index // 5
            self._append_row(SimProcess(name, arrival, burst, priority, power))
        self.workload_note.setText(
            f"Imported {len(top)} busiest live processes. Burst, priority and power are approximations "
            "derived from the current CPU and memory readings."
        )

    # -------------------------------------------------------------- running
    def run_simulation(self) -> None:
        try:
            processes = self._collect_processes()
            self.report_store.limit = int(
                self.settings.get("history_limit", self.report_store.limit)
            )
            result = simulate(
                processes,
                algorithm=self.algorithm.currentText(),
                quantum=self.quantum.value(),
                idle_watts=float(self.settings.get("power_idle_watts", 35.0)),
                switch_overhead_joules=float(
                    self.settings.get("power_switch_overhead_joules", 2.0)
                ),
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Simulation input", str(exc))
            return
        except Exception as exc:  # pragma: no cover - defensive GUI guard
            QMessageBox.critical(self, "Simulation error", f"Could not run simulation:\n{exc}")
            return

        self.current_result = result
        self._display_result(result)
        saved = self._save_result(result)
        if saved:
            self.save_note.setText(
                f"Saved {result.algorithm} run to the Reports history."
            )
        elif self.settings.get("auto_save_simulations", True):
            self.save_note.setText("Result displayed, but the report history could not be saved.")
        else:
            self.save_note.setText(
                "Auto-save is off. Enable it in Settings to keep simulation runs in Reports."
            )
        self.result_tabs.setCurrentIndex(0)

    def compare_all(self) -> None:
        try:
            processes = self._collect_processes()
            self.report_store.limit = int(
                self.settings.get("history_limit", self.report_store.limit)
            )
            comparison = compare_algorithms(
                processes,
                quantum=self.quantum.value(),
                idle_watts=float(self.settings.get("power_idle_watts", 35.0)),
                switch_overhead_joules=float(
                    self.settings.get("power_switch_overhead_joules", 2.0)
                ),
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Simulation input", str(exc))
            return
        except Exception as exc:  # pragma: no cover - defensive GUI guard
            QMessageBox.critical(self, "Simulation error", f"Could not compare algorithms:\n{exc}")
            return

        self.current_comparison = comparison
        self._display_comparison(comparison)
        saved_count = sum(1 for result in comparison.values() if self._save_result(result))
        if saved_count:
            self.save_note.setText(
                f"Saved {saved_count} algorithm runs from the comparison to Reports."
            )
        self.result_tabs.setCurrentIndex(1)

    def _save_result(self, result) -> bool:
        if not self.settings.get("auto_save_simulations", True):
            return False
        try:
            self.report_store.add(make_record(result, len(result.processes)))
            return True
        except OSError:
            return False

    # ------------------------------------------------------------- rendering
    def _show_empty_results(self) -> None:
        self.wait_card.value_label.setText("--")
        self.turn_card.value_label.setText("--")
        self.energy_card.value_label.setText("--")
        self.system_energy_card.value_label.setText("--")
        self.results_table.setRowCount(0)
        self.gantt_figure.clear()
        axis = self.gantt_figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        axis.text(
            0.5,
            0.5,
            "Run a simulation to draw the Gantt chart.",
            ha="center",
            va="center",
            color="#91A2AE",
            transform=axis.transAxes,
        )
        axis.set_axis_off()
        self.gantt_figure.tight_layout()
        self.gantt_canvas.draw_idle()
        self.gantt_heading.setText("Gantt chart")
        self._show_empty_comparison()

    def _show_empty_comparison(self) -> None:
        self.comparison_figure.clear()
        axis = self.comparison_figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        axis.text(
            0.5,
            0.5,
            "Use “Compare all algorithms” to build a comparison.",
            ha="center",
            va="center",
            color="#91A2AE",
            transform=axis.transAxes,
        )
        axis.set_axis_off()
        self.comparison_figure.tight_layout()
        self.comparison_canvas.draw_idle()
        self.comparison_table.setRowCount(0)

    def _display_result(self, result) -> None:
        self.wait_card.value_label.setText(f"{result.avg_waiting:.2f}")
        self.turn_card.value_label.setText(f"{result.avg_turnaround:.2f}")
        self.energy_card.value_label.setText(f"{result.weighted_energy_j:.0f}")
        self.energy_card.note_label.setText(f"joules · {result.context_switches} switches")
        self.system_energy_card.value_label.setText(
            f"{result.energy_wh * 1000.0:.2f}"
        )
        self.gantt_heading.setText(f"Gantt chart · {result.algorithm}")
        self._draw_gantt(result)

        self.results_table.setUpdatesEnabled(False)
        self.results_table.setRowCount(len(result.processes))
        for row, process in enumerate(result.processes):
            values = [
                process.name,
                str(process.arrival),
                str(process.burst),
                str(process.priority),
                str(process.start),
                str(process.completion),
                str(process.waiting),
                str(process.turnaround),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.results_table.setItem(row, column, item)
        self.results_table.setUpdatesEnabled(True)

    def _draw_gantt(self, result) -> None:
        self.gantt_figure.clear()
        axis = self.gantt_figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        names: list[str] = []
        for process in result.processes:
            if process.name not in names:
                names.append(process.name)
        rows = names + (["Idle"] if result.idle_time > 0 else [])
        positions = {name: index for index, name in enumerate(rows)}

        for index, process in enumerate(result.processes):
            color = CHART_COLORS[index % len(CHART_COLORS)]
            segments = [
                (item.start, item.end - item.start)
                for item in result.slices
                if not item.idle and item.name == process.name
            ]
            if not segments:
                continue
            axis.broken_barh(
                segments,
                (positions[process.name] - 0.32, 0.64),
                facecolors=color,
                edgecolors="#0F1A22",
                linewidths=0.8,
            )
            for start, duration in segments:
                if duration >= 1:
                    axis.text(
                        start + duration / 2.0,
                        positions[process.name],
                        str(int(duration)),
                        ha="center",
                        va="center",
                        color="#0B1511",
                        fontsize=7,
                        fontweight="bold",
                    )

        if result.idle_time > 0:
            idle_segments = [
                (item.start, item.end - item.start)
                for item in result.slices
                if item.idle
            ]
            axis.broken_barh(
                idle_segments,
                (positions["Idle"] - 0.32, 0.64),
                facecolors="#3B4C58",
                edgecolors="#22303A",
                hatch="//",
            )

        axis.set_yticks(range(len(rows)), rows)
        axis.invert_yaxis()
        axis.set_xlim(0, max(1, result.makespan))
        axis.set_xlabel("Simulated time (s)", color="#AFC0CA", fontsize=8)
        axis.tick_params(colors="#AFC0CA", labelsize=8)
        axis.xaxis.set_major_locator(MaxNLocator(nbins=10, integer=True))
        for spine in axis.spines.values():
            spine.set_color("#405563")
        axis.grid(axis="x", alpha=0.15)
        axis.set_axisbelow(True)
        longest = max((len(name) for name in rows), default=8)
        left_margin = min(0.32, max(0.17, 0.012 * longest + 0.10))
        self.gantt_figure.subplots_adjust(
            left=left_margin, right=0.98, top=0.94, bottom=0.25
        )
        self.gantt_canvas.draw_idle()

    def _display_comparison(self, comparison: dict) -> None:
        algorithms = [name for name in ALGORITHM_ORDER if name in comparison]
        waits = [comparison[name].avg_waiting for name in algorithms]
        turns = [comparison[name].avg_turnaround for name in algorithms]
        energy_costs = [comparison[name].weighted_energy_j for name in algorithms]

        self.comparison_figure.clear()
        axis_left = self.comparison_figure.add_subplot(1, 2, 1)
        axis_right = self.comparison_figure.add_subplot(1, 2, 2)
        for axis in (axis_left, axis_right):
            axis.set_facecolor("#17232D")
            axis.tick_params(colors="#AFC0CA", labelsize=8)
            for spine in axis.spines.values():
                spine.set_color("#405563")
            axis.grid(axis="y", alpha=0.15)

        positions = list(range(len(algorithms)))
        width = 0.38
        axis_left.bar(
            [p - width / 2 for p in positions],
            waits,
            width,
            label="Avg wait",
            color="#65D6A6",
        )
        axis_left.bar(
            [p + width / 2 for p in positions],
            turns,
            width,
            label="Avg turnaround",
            color="#5CC8E8",
        )
        wrapped = [short_algorithm_label(name) for name in algorithms]
        axis_left.set_xticks(positions, wrapped, fontsize=7)
        axis_left.set_title("Average time metrics (s)", color="#DCE7ED", fontsize=9)
        axis_left.legend(
            facecolor="#20313D", labelcolor="#E8EEF2", fontsize=7, framealpha=0.9
        )

        best_energy = min(energy_costs) if energy_costs else 0.0
        energy_colors = [
            "#65D6A6" if value == best_energy else "#4A6373" for value in energy_costs
        ]
        axis_right.bar(positions, energy_costs, color=energy_colors)
        axis_right.set_xticks(positions, wrapped, fontsize=7)
        axis_right.set_title("Energy cost (J)", color="#DCE7ED", fontsize=9)

        self.comparison_figure.subplots_adjust(
            left=0.09, right=0.98, top=0.88, bottom=0.20, wspace=0.38
        )
        self.comparison_canvas.draw_idle()

        self.comparison_table.setUpdatesEnabled(False)
        self.comparison_table.setRowCount(len(algorithms))
        best = {
            "wait": min(waits),
            "turn": min(turns),
            "response": min(comparison[name].avg_response for name in algorithms),
            "switches": min(comparison[name].context_switches for name in algorithms),
            "cost": min(comparison[name].weighted_energy_j for name in algorithms),
            "energy": min(comparison[name].energy_wh for name in algorithms),
        }
        for row, name in enumerate(algorithms):
            result = comparison[name]
            values = [
                name,
                f"{result.avg_waiting:.2f}",
                f"{result.avg_turnaround:.2f}",
                f"{result.avg_response:.2f}",
                str(result.context_switches),
                f"{result.weighted_energy_j:.0f}",
                f"{result.energy_wh * 1000.0:.2f}",
            ]
            best_flags = [
                False,
                result.avg_waiting == best["wait"],
                result.avg_turnaround == best["turn"],
                result.avg_response == best["response"],
                result.context_switches == best["switches"],
                result.weighted_energy_j == best["cost"],
                result.energy_wh == best["energy"],
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if best_flags[column]:
                    item.setForeground(QBrush(QColor("#78E0B4")))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.comparison_table.setItem(row, column, item)
        self.comparison_table.setUpdatesEnabled(True)
