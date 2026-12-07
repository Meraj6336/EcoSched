from collections import deque

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.widgets import metric_card, panel_heading


class OverviewPage(QWidget):
    def __init__(self):
        super().__init__()
        self.cpu_history = deque([0.0] * 30, maxlen=30)
        self.ram_history = deque([0.0] * 30, maxlen=30)
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        title = QLabel("System Overview")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Live resource usage and estimated energy draw from this Windows computer.")
        subtitle.setObjectName("Muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.cpu_card = metric_card("CPU UTILIZATION", "--%", "Overall CPU usage")
        self.ram_card = metric_card("MEMORY UTILIZATION", "--%", "Physical memory")
        self.process_card = metric_card("RUNNING PROCESSES", "--", "Detected process IDs")
        self.power_card = metric_card("ESTIMATED POWER", "-- W", "CPU + RAM model estimate")
        for card in (self.cpu_card, self.ram_card, self.process_card, self.power_card):
            cards.addWidget(card)
        layout.addLayout(cards)

        panel = QFrame()
        panel.setObjectName("Panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(16, 14, 16, 12)
        panel_layout.addWidget(panel_heading("Resource usage history"))
        self.figure = Figure(figsize=(8, 3), facecolor="#17232D")
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        panel_layout.addWidget(self.canvas)
        layout.addWidget(panel, 1)

        self.memory_note = QLabel("Waiting for system sample...")
        self.memory_note.setObjectName("Muted")
        self.memory_note.setWordWrap(True)
        layout.addWidget(self.memory_note)

        self._draw_chart()

    def _draw_chart(self):
        self.ax.clear()
        self.ax.set_facecolor("#17232D")
        cpu = list(self.cpu_history)
        ram = list(self.ram_history)
        self.ax.plot(cpu, label="CPU", color="#65D6A6", linewidth=2.2)
        self.ax.plot(ram, label="RAM", color="#5CC8E8", linewidth=2.2)
        if len(cpu) > 1:
            self.ax.fill_between(range(len(cpu)), cpu, color="#65D6A6", alpha=0.08)
            self.ax.fill_between(range(len(ram)), ram, color="#5CC8E8", alpha=0.06)
        self.ax.set_ylim(0, 100)
        self.ax.set_ylabel("Usage (%)", color="#AFC0CA")
        self.ax.set_xlabel("Recent samples (2-second intervals)", color="#AFC0CA")
        self.ax.tick_params(colors="#AFC0CA", labelsize=8)
        for spine in self.ax.spines.values():
            spine.set_color("#405563")
        self.ax.grid(True, alpha=0.15)
        self.ax.legend(facecolor="#20313D", labelcolor="#E8EEF2", fontsize=8, framealpha=0.9)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def update_snapshot(self, snapshot, energy_stats=None):
        cpu = float(snapshot["cpu_percent"])
        ram = float(snapshot["memory_percent"])
        self.cpu_card.value_label.setText(f"{cpu:.1f}%")
        self.ram_card.value_label.setText(f"{ram:.1f}%")
        self.process_card.value_label.setText(str(snapshot["process_count"]))
        if energy_stats:
            self.power_card.value_label.setText(f'{energy_stats["power_watts"]:.1f} W')
        self.cpu_history.append(cpu)
        self.ram_history.append(ram)
        self._draw_chart()

        session = ""
        if energy_stats:
            session = (
                f' | Estimated session energy: {energy_stats["energy_wh"]:.2f} Wh'
                f' | Session: {energy_stats["elapsed_seconds"] / 60.0:.1f} min'
            )
        self.memory_note.setText(
            f'RAM used: {snapshot["memory_used_gb"]:.2f} GB / {snapshot["memory_total_gb"]:.2f} GB'
            f' | {snapshot["cpu_count"]} logical cores'
            f'{session}'
        )
