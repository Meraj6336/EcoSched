from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import QSignalBlocker, Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.reports import (
    aggregate_by_algorithm,
    best_algorithms,
    export_csv,
    export_html,
)
from core.scheduler import ALGORITHM_ORDER, short_algorithm_label
from ui.widgets import metric_card, panel_heading


def _format_timestamp(value: str) -> str:
    text = str(value).strip()
    if not text:
        return ""
    try:
        return datetime.fromisoformat(text).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return text.replace("T", " ").split("+")[0][:16]


class ReportsPage(QWidget):
    def __init__(self, report_store, settings: dict):
        super().__init__()
        self.report_store = report_store
        self.settings = dict(settings)
        self.rows: list[dict] = []
        self.visible_records: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Performance Reports")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Saved simulation history, algorithm trends, and exportable performance reports."
        )
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        self.html_button = QPushButton("Export HTML")
        self.html_button.setObjectName("PrimaryButton")
        self.html_button.clicked.connect(self.export_report_html)
        self.csv_button = QPushButton("Export CSV")
        self.csv_button.clicked.connect(self.export_report_csv)
        self.clear_button = QPushButton("Clear history")
        self.clear_button.setObjectName("DangerButton")
        self.clear_button.clicked.connect(self.clear_history)
        header.addWidget(self.html_button)
        header.addWidget(self.csv_button)
        header.addWidget(self.clear_button)
        layout.addLayout(header)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.runs_card = metric_card("SAVED RUNS", "0", "Simulation history")
        self.wait_card = metric_card("BEST AVG WAIT", "-- s", "No data yet")
        self.energy_card = metric_card("LOWEST ENERGY COST", "-- J", "No data yet")
        self.latest_card = metric_card("LATEST RUN", "—", "No simulations saved")
        for card in (self.runs_card, self.wait_card, self.energy_card, self.latest_card):
            cards.addWidget(card)
        layout.addLayout(cards)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        history_panel = QFrame()
        history_panel.setObjectName("Panel")
        history_box = QVBoxLayout(history_panel)
        history_box.setContentsMargins(14, 12, 14, 12)
        history_box.setSpacing(8)
        history_box.addWidget(panel_heading("Simulation history"))
        history_note = QLabel(
            "Every saved run is listed newest first. Select a run to inspect its metrics and process breakdown."
        )
        history_note.setObjectName("TinyMuted")
        history_note.setWordWrap(True)
        history_box.addWidget(history_note)

        self.history_table = QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(
            ["Saved", "Algorithm", "Proc.", "Wait (s)", "Turn (s)", "Energy (J)"]
        )
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.history_table.verticalHeader().setVisible(False)
        history_header = self.history_table.horizontalHeader()
        history_header.setMinimumSectionSize(38)
        history_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        history_widths = {1: 100, 2: 40, 3: 50, 4: 50, 5: 72}
        for column, width in history_widths.items():
            history_header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            history_header.resizeSection(column, width)
        self.history_table.itemSelectionChanged.connect(self._selection_changed)
        history_box.addWidget(self.history_table, 1)
        splitter.addWidget(history_panel)

        details_tabs = QTabWidget()
        chart_tab = QWidget()
        chart_box = QVBoxLayout(chart_tab)
        chart_box.setContentsMargins(12, 12, 12, 12)
        chart_panel = QFrame()
        chart_panel.setObjectName("Panel")
        chart_panel_box = QVBoxLayout(chart_panel)
        chart_panel_box.setContentsMargins(14, 12, 14, 10)
        chart_panel_box.addWidget(panel_heading("Average performance by algorithm"))
        self.figure = Figure(figsize=(7, 3.6), facecolor="#17232D")
        self.canvas = FigureCanvas(self.figure)
        chart_panel_box.addWidget(self.canvas, 1)
        chart_box.addWidget(chart_panel, 1)
        self.chart_note = QLabel("Run simulations from the Scheduler page to build trends.")
        self.chart_note.setObjectName("TinyMuted")
        self.chart_note.setWordWrap(True)
        chart_box.addWidget(self.chart_note)
        details_tabs.addTab(chart_tab, "Comparison chart")

        details_tab = QWidget()
        details_box = QVBoxLayout(details_tab)
        details_box.setContentsMargins(12, 12, 12, 12)
        self.details = QTextBrowser()
        details_box.addWidget(self.details, 1)
        details_tabs.addTab(details_tab, "Run details")

        splitter.addWidget(details_tabs)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([490, 490])
        layout.addWidget(splitter, 1)

        self._show_empty_chart()
        self.refresh()

    def apply_settings(self, settings: dict) -> None:
        self.settings = dict(settings)
        self.report_store.limit = int(settings.get("history_limit", self.report_store.limit))

    def refresh(self) -> None:
        self.report_store.limit = int(
            self.settings.get("history_limit", self.report_store.limit)
        )
        self.rows = self.report_store.load()
        self._update_cards()
        self._fill_history()
        self._draw_comparison()
        self._update_buttons()

    def _update_buttons(self) -> None:
        has_rows = bool(self.rows)
        self.html_button.setEnabled(has_rows)
        self.csv_button.setEnabled(has_rows)
        self.clear_button.setEnabled(has_rows)

    def _update_cards(self) -> None:
        self.runs_card.value_label.setText(str(len(self.rows)))
        self.runs_card.note_label.setText(
            f"History limit: {int(self.settings.get('history_limit', 200))}"
        )
        best = best_algorithms(self.rows)
        if best["waiting"]:
            algorithm, waiting = best["waiting"]
            self.wait_card.value_label.setText(f"{waiting:.2f} s")
            self.wait_card.note_label.setText(f"Best average: {algorithm}")
        else:
            self.wait_card.value_label.setText("-- s")
            self.wait_card.note_label.setText("No data yet")
        if best["energy"]:
            algorithm, energy = best["energy"]
            self.energy_card.value_label.setText(f"{energy:.0f} J")
            self.energy_card.note_label.setText(f"Lowest average: {algorithm}")
        else:
            self.energy_card.value_label.setText("-- J")
            self.energy_card.note_label.setText("No data yet")
        if self.rows:
            latest = self.rows[-1]
            self.latest_card.value_label.setText(str(latest.get("algorithm", "—")))
            timestamp = _format_timestamp(str(latest.get("timestamp", "")))
            self.latest_card.note_label.setText(timestamp)
        else:
            self.latest_card.value_label.setText("—")
            self.latest_card.note_label.setText("No simulations saved")

    def _fill_history(self) -> None:
        self.visible_records = list(reversed(self.rows))
        blocker = QSignalBlocker(self.history_table)
        self.history_table.setUpdatesEnabled(False)
        self.history_table.setRowCount(len(self.visible_records))
        for row, record in enumerate(self.visible_records):
            metrics = record.get("metrics", {})
            full_timestamp = str(record.get("timestamp", "")).replace("T", " ")
            timestamp = _format_timestamp(full_timestamp)
            values = [
                timestamp,
                str(record.get("algorithm", "")),
                str(record.get("process_count", "")),
                f"{float(metrics.get('avg_waiting', 0)):.2f}",
                f"{float(metrics.get('avg_turnaround', 0)):.2f}",
                f"{float(metrics.get('weighted_energy_j', 0)):.0f}",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setToolTip(full_timestamp)
                else:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.history_table.setItem(row, column, item)
        self.history_table.setUpdatesEnabled(True)
        del blocker

        if self.visible_records:
            self.history_table.selectRow(0)
            self._show_details(self.visible_records[0])
        else:
            self.details.setHtml(
                "<div style='font-family:Segoe UI; color:#91A2AE;'>"
                "<h3 style='color:#E8EEF2;'>No simulations yet</h3>"
                "<p>Open the Scheduler page, build a workload and run an algorithm. "
                "Runs are saved here automatically when auto-save is enabled in Settings.</p>"
                "</div>"
            )

    def _selection_changed(self) -> None:
        selected = self.history_table.selectionModel().selectedRows()
        if not selected:
            return
        row = selected[0].row()
        if 0 <= row < len(self.visible_records):
            self._show_details(self.visible_records[row])

    def _show_details(self, record: dict) -> None:
        metrics = record.get("metrics", {})
        processes = record.get("processes", [])
        process_rows = []
        for process in processes:
            process_rows.append(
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
        timestamp = _format_timestamp(str(record.get("timestamp", "")))
        document = f"""
        <div style="font-family:'Segoe UI',Arial; color:#C7D3DA; font-size:10pt;">
        <h2 style="color:#E8EEF2;margin-bottom:4px;">{html.escape(str(record.get('algorithm', 'Run')))}</h2>
        <p style="color:#91A2AE;margin-top:0;">{html.escape(timestamp)} · {len(processes)} processes</p>
        <table cellpadding="6" cellspacing="0" style="border-collapse:collapse; width:100%;">
        <tr><td style="color:#91A2AE;">Average wait</td><td>{float(metrics.get('avg_waiting', 0)):.2f} s</td>
            <td style="color:#91A2AE;">Average turnaround</td><td>{float(metrics.get('avg_turnaround', 0)):.2f} s</td></tr>
        <tr><td style="color:#91A2AE;">Average response</td><td>{float(metrics.get('avg_response', 0)):.2f} s</td>
            <td style="color:#91A2AE;">Makespan</td><td>{int(metrics.get('makespan', 0))} s</td></tr>
        <tr><td style="color:#91A2AE;">Context switches</td><td>{int(metrics.get('context_switches', 0))}</td>
            <td style="color:#91A2AE;">CPU utilization</td><td>{float(metrics.get('cpu_utilization', 0)):.1f}%</td></tr>
        <tr><td style="color:#91A2AE;">Estimated energy</td><td>{float(metrics.get('energy_wh', 0)) * 1000.0:.2f} mWh</td>
            <td style="color:#91A2AE;">Weighted energy</td><td>{float(metrics.get('weighted_energy_j', 0)):.0f} J</td></tr>
        </table>
        <h3 style="color:#E8EEF2; margin-top:18px;">Process results</h3>
        <table cellpadding="5" cellspacing="0" style="border-collapse:collapse; width:100%; font-size:9pt;">
        <tr style="background-color:#20313D; color:#DCE7ED;">
            <th align="left">Process</th><th>Arrival</th><th>Burst</th><th>Priority</th>
            <th>Start</th><th>Completion</th><th>Wait</th>
        </tr>
        {''.join(process_rows)}
        </table>
        </div>
        """
        self.details.setHtml(document)

    def _show_empty_chart(self) -> None:
        self.figure.clear()
        axis = self.figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        axis.text(
            0.5,
            0.5,
            "No saved simulations yet.",
            ha="center",
            va="center",
            color="#91A2AE",
            transform=axis.transAxes,
        )
        axis.set_axis_off()
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def _draw_comparison(self) -> None:
        aggregate = aggregate_by_algorithm(self.rows)
        if not aggregate:
            self._show_empty_chart()
            self.chart_note.setText(
                "Run simulations from the Scheduler page to build algorithm trends."
            )
            return

        algorithms = [name for name in ALGORITHM_ORDER if name in aggregate]
        algorithms += [name for name in aggregate if name not in algorithms]
        waits = [aggregate[name]["avg_waiting"] for name in algorithms]
        turns = [aggregate[name]["avg_turnaround"] for name in algorithms]
        energy_costs = [aggregate[name]["weighted_energy_j"] for name in algorithms]

        self.figure.clear()
        axis_left = self.figure.add_subplot(1, 2, 1)
        axis_right = self.figure.add_subplot(1, 2, 2)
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
        axis_left.set_xticks(positions, wrapped, fontsize=6.5)
        axis_left.set_title("Average time metrics (s)", color="#DCE7ED", fontsize=9)
        axis_left.legend(
            facecolor="#20313D", labelcolor="#E8EEF2", fontsize=7, framealpha=0.9
        )

        best_energy = min(energy_costs)
        colors = [
            "#65D6A6" if value == best_energy else "#4A6373" for value in energy_costs
        ]
        axis_right.bar(positions, energy_costs, color=colors)
        axis_right.set_xticks(positions, wrapped, fontsize=6.5)
        axis_right.set_title("Average energy cost (J)", color="#DCE7ED", fontsize=9)

        self.figure.subplots_adjust(
            left=0.09, right=0.98, top=0.86, bottom=0.20, wspace=0.42
        )
        self.canvas.draw_idle()
        best = best_algorithms(self.rows)
        note = f"{len(self.rows)} saved run(s)."
        if best["waiting"]:
            note += f" Best average wait: {best['waiting'][0]} ({best['waiting'][1]:.2f} s)."
        if best["energy"]:
            note += f" Lowest energy cost: {best['energy'][0]} ({best['energy'][1]:.0f} J)."
        self.chart_note.setText(note)

    # -------------------------------------------------------------- exports
    def _default_path(self, suffix: str) -> str:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        documents = Path.home() / "Documents"
        folder = documents if documents.exists() else Path.home()
        return str(folder / f"EcoSched-report-{stamp}.{suffix}")

    def export_report_html(self) -> None:
        if not self.rows:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export HTML report", self._default_path("html"), "HTML files (*.html)"
        )
        if not path:
            return
        if not path.lower().endswith(".html"):
            path += ".html"
        try:
            export_html(self.rows, path)
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", f"Could not export the report:\n{exc}")
            return
        self._offer_to_open(path)

    def export_report_csv(self) -> None:
        if not self.rows:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export CSV", self._default_path("csv"), "CSV files (*.csv)"
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            export_csv(self.rows, path)
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", f"Could not export the CSV:\n{exc}")
            return
        self._offer_to_open(path)

    def _offer_to_open(self, path: str) -> None:
        answer = QMessageBox.question(
            self,
            "Export complete",
            f"Report saved to:\n{path}\n\nOpen it now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def clear_history(self) -> None:
        if not self.rows:
            return
        answer = QMessageBox.question(
            self,
            "Clear simulation history",
            "Delete all saved simulation runs? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.report_store.clear()
        except OSError as exc:
            QMessageBox.critical(self, "Clear history", f"Could not clear history:\n{exc}")
            return
        self.refresh()
