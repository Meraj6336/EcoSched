from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.energy import (
    PowerModel,
    build_recommendations,
    format_duration,
    top_consumers,
)
from ui.widgets import metric_card, panel_heading


class EnergyPage(QWidget):
    reset_requested = pyqtSignal()

    def __init__(self, settings: dict):
        super().__init__()
        self.model = PowerModel.from_settings(settings)
        self.switch_overhead_joules = float(
            settings.get("power_switch_overhead_joules", 2.0)
        )
        self.latest_stats: dict | None = None
        self.latest_snapshot: dict | None = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Energy Optimization")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Model-based power insight, session energy, battery state and energy-saving suggestions."
        )
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        reset_button = QPushButton("Reset session")
        reset_button.setObjectName("GhostButton")
        reset_button.clicked.connect(self.reset_requested.emit)
        header.addWidget(reset_button)
        layout.addLayout(header)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.power_card = metric_card("ESTIMATED POWER", "-- W", "CPU + RAM model")
        self.energy_card = metric_card("SESSION ENERGY", "--", "Integrated estimated power")
        self.battery_card = metric_card("BATTERY", "—", "No battery detected")
        self.average_card = metric_card("AVERAGE POWER", "-- W", "Since session start")
        for card in (
            self.power_card,
            self.energy_card,
            self.battery_card,
            self.average_card,
        ):
            cards.addWidget(card)
        layout.addLayout(cards)

        tabs = QTabWidget()
        tabs.setDocumentMode(False)
        layout.addWidget(tabs, 1)

        # ------------------------------------------------------ power history
        history_tab = QWidget()
        history_box = QVBoxLayout(history_tab)
        history_box.setContentsMargins(12, 12, 12, 12)
        history_box.setSpacing(8)
        history_panel = QFrame()
        history_panel.setObjectName("Panel")
        history_panel_box = QVBoxLayout(history_panel)
        history_panel_box.setContentsMargins(14, 12, 14, 10)
        history_panel_box.addWidget(panel_heading("Estimated power over this session"))
        self.figure = Figure(figsize=(8, 4.2), facecolor="#17232D")
        self.canvas = FigureCanvas(self.figure)
        history_panel_box.addWidget(self.canvas, 1)
        history_box.addWidget(history_panel, 1)
        note = QLabel(
            "Power is estimated from CPU and RAM utilization using the model configured in Settings. "
            "It is not a hardware power-meter reading."
        )
        note.setObjectName("TinyMuted")
        note.setWordWrap(True)
        history_box.addWidget(note)
        tabs.addTab(history_tab, "Power history")

        # --------------------------------------------------- recommendations
        recommendations_tab = QWidget()
        recommendations_box = QVBoxLayout(recommendations_tab)
        recommendations_box.setContentsMargins(12, 12, 12, 12)
        self.recommendations = QTextBrowser()
        self.recommendations.setOpenExternalLinks(False)
        recommendations_box.addWidget(self.recommendations, 1)
        tabs.addTab(recommendations_tab, "Recommendations")

        # ----------------------------------------------------- top consumers
        consumers_tab = QWidget()
        consumers_box = QVBoxLayout(consumers_tab)
        consumers_box.setContentsMargins(12, 12, 12, 12)
        consumers_box.setSpacing(8)
        consumers_panel = QFrame()
        consumers_panel.setObjectName("Panel")
        consumers_panel_box = QVBoxLayout(consumers_panel)
        consumers_panel_box.setContentsMargins(14, 12, 14, 10)
        consumers_panel_box.addWidget(
            panel_heading("Processes with the highest estimated CPU power")
        )
        self.consumers_table = QTableWidget(0, 6)
        self.consumers_table.setHorizontalHeaderLabels(
            ["Process", "PID", "CPU %", "Memory %", "Est. power (W)", "CPU power share"]
        )
        self.consumers_table.setAlternatingRowColors(True)
        self.consumers_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.consumers_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.consumers_table.verticalHeader().setVisible(False)
        self.consumers_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        for column in range(1, 6):
            self.consumers_table.horizontalHeader().setSectionResizeMode(
                column, QHeaderView.ResizeMode.ResizeToContents
            )
        consumers_panel_box.addWidget(self.consumers_table, 1)
        consumers_box.addWidget(consumers_panel, 1)
        consumers_note = QLabel(
            "CPU power is shared among processes in proportion to their reported CPU usage. "
            "Values are estimates and may not include GPU or disk power."
        )
        consumers_note.setObjectName("TinyMuted")
        consumers_note.setWordWrap(True)
        consumers_box.addWidget(consumers_note)
        tabs.addTab(consumers_tab, "Top consumers")

        # --------------------------------------------------------- method
        method_tab = QWidget()
        method_box = QVBoxLayout(method_tab)
        method_box.setContentsMargins(12, 12, 12, 12)
        self.method_text = QTextBrowser()
        method_box.addWidget(self.method_text, 1)
        tabs.addTab(method_tab, "Method")

        self._show_empty_chart()
        self._update_method_text()

    def apply_settings(self, settings: dict) -> None:
        self.model = PowerModel.from_settings(settings)
        self.switch_overhead_joules = float(
            settings.get("power_switch_overhead_joules", 2.0)
        )
        self._update_method_text()

    def update_stats(self, stats: dict, snapshot: dict) -> None:
        self.latest_stats = stats
        self.latest_snapshot = snapshot

        power = float(stats.get("power_watts", 0.0))
        energy = float(stats.get("energy_wh", 0.0))
        elapsed = float(stats.get("elapsed_seconds", 0.0))
        self.power_card.value_label.setText(f"{power:.1f} W")
        self.energy_card.value_label.setText(self._format_energy(energy))
        self.energy_card.note_label.setText(
            f"Session duration: {format_duration(elapsed)}"
        )
        self.average_card.value_label.setText(
            f"{float(stats.get('avg_power_watts', power)):.1f} W"
        )
        self.average_card.note_label.setText(
            f"Peak: {float(stats.get('peak_power_watts', power)):.1f} W"
        )

        battery = stats.get("battery")
        if battery is None:
            self.battery_card.value_label.setText("—")
            self.battery_card.note_label.setText("No battery detected (desktop)")
        else:
            self.battery_card.value_label.setText(f"{battery.percent:.0f}%")
            if battery.plugged:
                state = "Charging"
            else:
                state = f"{format_duration(battery.seconds_left)} left"
            self.battery_card.note_label.setText(state)

        self._draw_history(stats.get("history", []))
        self._render_recommendations(
            build_recommendations(snapshot, stats, self.model)
        )
        self._fill_consumers(top_consumers(snapshot, stats, self.model))

    @staticmethod
    def _format_energy(energy_wh: float) -> str:
        if energy_wh < 1.0:
            return f"{energy_wh * 1000.0:.1f} mWh"
        return f"{energy_wh:.2f} Wh"

    def _show_empty_chart(self) -> None:
        self.figure.clear()
        axis = self.figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        axis.text(
            0.5,
            0.5,
            "Waiting for the first energy sample...",
            ha="center",
            va="center",
            color="#91A2AE",
            transform=axis.transAxes,
        )
        axis.set_axis_off()
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def _draw_history(self, history: list) -> None:
        self.figure.clear()
        axis = self.figure.add_subplot(111)
        axis.set_facecolor("#17232D")
        if len(history) < 2:
            axis.text(
                0.5,
                0.5,
                "Collecting samples for the power chart...",
                ha="center",
                va="center",
                color="#91A2AE",
                transform=axis.transAxes,
            )
            axis.set_axis_off()
            self.figure.tight_layout()
            self.canvas.draw_idle()
            return

        points = list(history)[-180:]
        times = [point[0] for point in points]
        watts = [point[1] for point in points]
        axis.plot(times, watts, color="#65D6A6", linewidth=2.0)
        axis.fill_between(times, watts, color="#65D6A6", alpha=0.15)
        average = sum(watts) / len(watts)
        axis.axhline(
            average,
            color="#5CC8E8",
            linewidth=1.1,
            linestyle="--",
            alpha=0.85,
            label=f"Average {average:.1f} W",
        )
        axis.set_ylim(0, max(25.0, max(watts) * 1.18))
        axis.set_xlabel("Session time (s)", color="#AFC0CA", fontsize=8)
        axis.set_ylabel("Estimated power (W)", color="#AFC0CA", fontsize=8)
        axis.tick_params(colors="#AFC0CA", labelsize=8)
        for spine in axis.spines.values():
            spine.set_color("#405563")
        axis.grid(True, alpha=0.15)
        axis.legend(
            facecolor="#20313D", labelcolor="#E8EEF2", fontsize=8, framealpha=0.9
        )
        self.figure.tight_layout(pad=0.8)
        self.canvas.draw_idle()

    def _render_recommendations(self, recommendations: list[dict[str, str]]) -> None:
        colors = {
            "warning": ("#F5C36E", "#453517"),
            "info": ("#7FDDF5", "#123F52"),
            "good": ("#78E0B4", "#174A3A"),
        }
        labels = {"warning": "ATTENTION", "info": "INSIGHT", "good": "GOOD"}
        parts = [
            "<div style='font-family:Segoe UI, Arial; font-size:10pt;'>",
            "<p style='color:#91A2AE;margin:0 0 14px 0;'>"
            "Live observations from the current system sample. EcoSched never stops or "
            "modifies processes automatically.</p>",
        ]
        for item in recommendations:
            color, background = colors.get(item["severity"], colors["info"])
            label = labels.get(item["severity"], "INFO")
            parts.append(
                f"<div style='background-color:{background}; padding:10px 12px; margin:0 0 10px 0;'>"
                f"<span style='color:{color}; font-size:8pt; font-weight:bold;'>{label}</span><br>"
                f"<span style='color:#E8EEF2; font-size:11pt; font-weight:600;'>"
                f"{item['title']}</span><br>"
                f"<span style='color:#B9C7D0;'>{item['detail']}</span>"
                "</div>"
            )
        parts.append("</div>")
        self.recommendations.setHtml("".join(parts))

    def _fill_consumers(self, consumers: list[dict]) -> None:
        self.consumers_table.setUpdatesEnabled(False)
        self.consumers_table.setRowCount(len(consumers))
        for row, item in enumerate(consumers):
            values = [
                str(item["name"]),
                str(item["pid"]),
                f"{item['cpu_percent']:.1f}",
                f"{item['memory_percent']:.1f}",
                f"{item['estimated_watts']:.2f}",
                f"{item['power_share'] * 100.0:.1f}%",
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column > 0:
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.consumers_table.setItem(row, column, cell)
        self.consumers_table.setUpdatesEnabled(True)

    def _update_method_text(self) -> None:
        html = f"""
        <div style="font-family:'Segoe UI',Arial; font-size:10pt; color:#C7D3DA;">
        <h2 style="color:#E8EEF2;">How EcoSched estimates energy</h2>
        <p>EcoSched reads CPU and memory utilization with psutil. It does not have access to a
        hardware power meter on a typical Windows desktop, so power is estimated with a transparent
        linear model:</p>
        <p style="background:#0D171E; padding:10px 12px; color:#78E0B4;">
        power&nbsp;=&nbsp;{self.model.idle_watts:.1f}&nbsp;W&nbsp;+&nbsp;
        {self.model.cpu_watts:.1f}&nbsp;W&nbsp;×&nbsp;(CPU%&nbsp;/&nbsp;100)&nbsp;+&nbsp;
        {self.model.ram_watts:.1f}&nbsp;W&nbsp;×&nbsp;(RAM%&nbsp;/&nbsp;100)
        </p>
        <p>Session energy integrates the estimated power over time. The scheduler simulator uses
        process power × burst time, idle power × idle time, and a context-switch energy overhead of
        <b>{self.switch_overhead_joules:.1f} J</b> per switch (configurable in Settings).</p>
        <p>Adjust the model values in <b>Settings → Energy model</b> to match your hardware. Battery
        percentage and charging state come from psutil when a battery is present.</p>
        <h3 style="color:#E8EEF2;">What EcoSched does not do</h3>
        <p>It does not terminate processes, change Windows priorities, or control the Windows kernel
        scheduler. Scheduling experiments run in the built-in simulator. Recommendations are
        advisory only.</p>
        <p style="color:#91A2AE;">Tip: a laptop with a 45 W CPU and 15 W idle draw might use
        idle=15 W, CPU=45 W, RAM=5 W. A desktop with a 125 W CPU might use CPU=125 W.</p>
        </div>
        """
        self.method_text.setHtml(html)
