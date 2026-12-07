from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QSignalBlocker, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.widgets import panel_heading


class ProcessesPage(QWidget):
    refresh_requested = pyqtSignal()

    def __init__(self, settings: dict):
        super().__init__()
        self.process_data: list[dict] = []
        self.row_pids: dict[int, int] = {}
        self.max_rows = int(settings.get("max_process_rows", 300))
        self.refresh_seconds = max(0.5, float(settings.get("refresh_interval_ms", 2000)) / 1000.0)
        self._matched_count = 0

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Process Monitor")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Live, read-only information about running Windows processes. EcoSched never stops or reprioritizes them."
        )
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        self.refresh_button = QPushButton("Refresh now")
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        self.export_button = QPushButton("Export CSV")
        self.export_button.clicked.connect(self.export_csv)
        header.addWidget(self.refresh_button)
        header.addWidget(self.export_button)
        layout.addLayout(header)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by process name or PID...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_filters)
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All statuses", "Running", "Sleeping", "Other"])
        self.status_filter.currentIndexChanged.connect(self.apply_filters)
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(
            [
                "CPU usage (highest)",
                "Memory usage (highest)",
                "Memory MB (highest)",
                "Name (A-Z)",
                "PID",
            ]
        )
        self.sort_combo.currentIndexChanged.connect(self.apply_filters)
        controls.addWidget(self.search_input, 2)
        controls.addWidget(QLabel("Status:"))
        controls.addWidget(self.status_filter, 1)
        controls.addWidget(QLabel("Sort by:"))
        controls.addWidget(self.sort_combo, 1)
        layout.addLayout(controls)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["PID", "Process name", "CPU %", "Memory %", "Memory (MB)", "Status", "User"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.itemSelectionChanged.connect(self.show_selected_details)
        layout.addWidget(self.table, 1)

        panel = QFrame()
        panel.setObjectName("Panel")
        panel_box = QVBoxLayout(panel)
        panel_box.setContentsMargins(14, 12, 14, 12)
        detail_header = QHBoxLayout()
        detail_header.addWidget(panel_heading("Selected process details"))
        detail_header.addStretch()
        self.copy_button = QPushButton("Copy details")
        self.copy_button.setObjectName("GhostButton")
        self.copy_button.clicked.connect(self.copy_details)
        detail_header.addWidget(self.copy_button)
        panel_box.addLayout(detail_header)
        self.detail_label = QLabel("Select a process row to inspect its details.")
        self.detail_label.setObjectName("Muted")
        self.detail_label.setWordWrap(True)
        self.detail_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        panel_box.addWidget(self.detail_label)
        layout.addWidget(panel)

        self.count_label = QLabel("Waiting for process data...")
        self.count_label.setObjectName("TinyMuted")
        self.count_label.setWordWrap(True)
        layout.addWidget(self.count_label)

    def apply_settings(self, settings: dict) -> None:
        self.max_rows = int(settings.get("max_process_rows", self.max_rows))
        self.refresh_seconds = max(
            0.5, float(settings.get("refresh_interval_ms", self.refresh_seconds * 1000)) / 1000.0
        )
        if self.process_data:
            self.apply_filters()

    def update_processes(self, processes: list[dict]) -> None:
        self.process_data = list(processes)
        self.apply_filters()

    def _selected_pid(self) -> int | None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return None
        return self.row_pids.get(selected[0].row())

    def _matching_rows(self, apply_limit: bool = True) -> list[dict]:
        query = self.search_input.text().strip().lower()
        rows = [
            process
            for process in self.process_data
            if query in str(process.get("name", "")).lower()
            or query in str(process.get("pid", ""))
        ]

        filter_index = self.status_filter.currentIndex()
        if filter_index == 1:
            rows = [p for p in rows if str(p.get("status", "")).lower() == "running"]
        elif filter_index == 2:
            rows = [p for p in rows if "sleep" in str(p.get("status", "")).lower()]
        elif filter_index == 3:
            rows = [
                p
                for p in rows
                if str(p.get("status", "")).lower() != "running"
                and "sleep" not in str(p.get("status", "")).lower()
            ]

        mode = self.sort_combo.currentIndex()
        if mode == 0:
            rows.sort(key=lambda p: p.get("cpu_percent", 0.0), reverse=True)
        elif mode == 1:
            rows.sort(key=lambda p: p.get("memory_percent", 0.0), reverse=True)
        elif mode == 2:
            rows.sort(key=lambda p: p.get("memory_mb", 0.0), reverse=True)
        elif mode == 3:
            rows.sort(key=lambda p: str(p.get("name", "")).lower())
        else:
            rows.sort(key=lambda p: p.get("pid", 0))

        self._matched_count = len(rows)
        if apply_limit:
            return rows[: self.max_rows]
        return rows

    def apply_filters(self) -> None:
        selected_pid = self._selected_pid()
        rows = self._matching_rows()

        blocker = QSignalBlocker(self.table)
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(rows))
        self.row_pids.clear()
        for row, process in enumerate(rows):
            pid = int(process.get("pid", 0))
            self.row_pids[row] = pid
            values = [
                str(pid),
                str(process.get("name", "Unknown")),
                f'{float(process.get("cpu_percent", 0.0)):.1f}',
                f'{float(process.get("memory_percent", 0.0)):.2f}',
                f'{float(process.get("memory_mb", 0.0)):.1f}',
                str(process.get("status", "unknown")),
                str(process.get("username", "")),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in (0, 2, 3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)
        self.table.setUpdatesEnabled(True)
        del blocker

        restored = False
        if selected_pid is not None:
            for row, pid in self.row_pids.items():
                if pid == selected_pid:
                    self.table.selectRow(row)
                    restored = True
                    break
        if not restored:
            self.detail_label.setText("Select a process row to inspect its details.")

        self.count_label.setText(
            f"Showing {len(rows)} of {self._matched_count} matching processes "
            f"({len(self.process_data)} detected) · Row limit {self.max_rows} · "
            f"Refresh every {self.refresh_seconds:.1f}s · Read-only"
        )

    def _selected_process(self) -> dict | None:
        pid = self._selected_pid()
        if pid is None:
            return None
        return next((p for p in self.process_data if int(p.get("pid", 0)) == pid), None)

    def show_selected_details(self) -> None:
        process = self._selected_process()
        if not process:
            return
        created = process.get("create_time", 0)
        try:
            started = (
                datetime.fromtimestamp(float(created)).strftime("%Y-%m-%d %H:%M:%S")
                if float(created) > 0
                else "Unknown"
            )
        except (OSError, OverflowError, ValueError):
            started = "Unknown"
        self.detail_label.setText(
            f"Name: {process.get('name', '')}   |   PID: {process.get('pid', '')}   |   "
            f"CPU: {float(process.get('cpu_percent', 0.0)):.1f}%   |   "
            f"Memory: {float(process.get('memory_percent', 0.0)):.2f}% "
            f"({float(process.get('memory_mb', 0.0)):.1f} MB)\n"
            f"Status: {process.get('status', '')}   |   Threads: {process.get('threads', 0)}   |   "
            f"User: {process.get('username', '')}   |   Started: {started}"
        )

    def copy_details(self) -> None:
        text = self.detail_label.text()
        if not text or text.startswith("Select a process"):
            return
        QApplication.clipboard().setText(text)

    def export_csv(self) -> None:
        rows = self._matching_rows(apply_limit=True)
        if not rows:
            QMessageBox.information(self, "Export CSV", "There are no process rows to export.")
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        documents = Path.home() / "Documents"
        folder = documents if documents.exists() else Path.home()
        default = str(folder / f"EcoSched-processes-{stamp}.csv")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export process list", default, "CSV files (*.csv)"
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(
                    [
                        "PID",
                        "Process name",
                        "CPU percent",
                        "Memory percent",
                        "Memory MB",
                        "Status",
                        "User",
                        "Threads",
                        "Started",
                    ]
                )
                for process in rows:
                    created = process.get("create_time", 0)
                    try:
                        started = (
                            datetime.fromtimestamp(float(created)).strftime("%Y-%m-%d %H:%M:%S")
                            if float(created) > 0
                            else ""
                        )
                    except (OSError, OverflowError, ValueError):
                        started = ""
                    writer.writerow(
                        [
                            process.get("pid", ""),
                            process.get("name", ""),
                            f'{float(process.get("cpu_percent", 0.0)):.2f}',
                            f'{float(process.get("memory_percent", 0.0)):.2f}',
                            f'{float(process.get("memory_mb", 0.0)):.1f}',
                            process.get("status", ""),
                            process.get("username", ""),
                            process.get("threads", 0),
                            started,
                        ]
                    )
        except OSError as exc:
            QMessageBox.critical(self, "Export CSV", f"Could not export the process list:\n{exc}")
            return
        QMessageBox.information(self, "Export complete", f"Process list saved to:\n{path}")
