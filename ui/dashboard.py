import time

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.app_settings import ReportStore, SettingsStore
from core.energy import EnergyTracker, PowerModel
from core.system_monitor import get_system_snapshot
from core.version import APP_PHASE, APP_VERSION
from ui.pages.energy import EnergyPage
from ui.pages.overview import OverviewPage
from ui.pages.processes import ProcessesPage
from ui.pages.reports import ReportsPage
from ui.pages.scheduler import SchedulerPage
from ui.pages.settings import SettingsPage
from ui.styles import build_stylesheet


class EcoSchedWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_store = SettingsStore()
        self.settings = self.settings_store.load()
        self.report_store = ReportStore(limit=int(self.settings["history_limit"]))
        self.power_model = PowerModel.from_settings(self.settings)
        self.energy_tracker = EnergyTracker()
        self.latest_snapshot = None
        self.latest_energy_stats = None

        self.setWindowTitle("EcoSched | Intelligent Energy-Aware Process Scheduler")
        self.resize(1250, 820)
        self.setMinimumSize(1000, 650)
        self.setStyleSheet(build_stylesheet(self.settings["accent"]))

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(235)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 22, 14, 18)
        brand = QLabel("EcoSched")
        brand.setObjectName("Brand")
        side.addWidget(brand)
        tagline = QLabel("ENERGY-AWARE SYSTEM")
        tagline.setObjectName("Muted")
        tagline.setStyleSheet("font-size:8pt;letter-spacing:1px;padding-left:8px;")
        side.addWidget(tagline)
        side.addSpacing(28)

        self.stack = QStackedWidget()
        self.pages = [
            OverviewPage(),
            ProcessesPage(self.settings),
            SchedulerPage(self.report_store, self.settings),
            EnergyPage(self.settings),
            ReportsPage(self.report_store, self.settings),
            SettingsPage(self.settings_store, self.report_store, self.settings),
        ]
        labels = [
            "◈  Overview",
            "▤  Processes",
            "◷  Scheduler",
            "♧  Energy Optimization",
            "▥  Reports",
            "⚙  Settings",
        ]
        self.nav_buttons = []
        for index, label in enumerate(labels):
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.clicked.connect(
                lambda checked=False, page_index=index: self.navigate(page_index)
            )
            side.addWidget(button)
            self.nav_buttons.append(button)
            self.stack.addWidget(self._wrap_in_scroll(self.pages[index]))
        side.addStretch()
        footer = QLabel(f"EcoSched  •  v{APP_VERSION}\nPhase 5 complete")
        footer.setObjectName("Muted")
        footer.setStyleSheet("font-size:8pt;")
        side.addWidget(footer)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 22, 28, 20)
        content_layout.addWidget(self.stack)
        root.addWidget(sidebar)
        root.addWidget(content, 1)

        self.pages[1].refresh_requested.connect(self.refresh_system)
        self.pages[3].reset_requested.connect(self.reset_energy_session)
        self.pages[5].settings_saved.connect(self.apply_settings)
        self.pages[5].history_cleared.connect(self.pages[4].refresh)

        for index in range(len(self.pages)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(
                lambda page_index=index: self.navigate(page_index)
            )
        refresh_shortcut = QShortcut(QKeySequence("Ctrl+R"), self)
        refresh_shortcut.activated.connect(self.refresh_system)

        self.statusBar().showMessage("Starting live monitoring...")
        self.navigate(0)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_system)
        self.timer.start(int(self.settings["refresh_interval_ms"]))
        self.refresh_system()

    @staticmethod
    def _wrap_in_scroll(page: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        return scroll

    def navigate(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for button_index, button in enumerate(self.nav_buttons):
            button.setChecked(button_index == index)

        if index == 0 and self.latest_snapshot is not None:
            self.pages[0].update_snapshot(self.latest_snapshot, self.latest_energy_stats)
        elif index == 1 and self.latest_snapshot is not None:
            self.pages[1].update_processes(self.latest_snapshot["processes"])
        elif index == 2 and self.latest_snapshot is not None:
            self.pages[2].set_live_processes(self.latest_snapshot["processes"])
        elif (
            index == 3
            and self.latest_snapshot is not None
            and self.latest_energy_stats is not None
        ):
            self.pages[3].update_stats(self.latest_energy_stats, self.latest_snapshot)
        elif index == 4:
            self.pages[4].refresh()

    def refresh_system(self) -> None:
        try:
            snapshot = get_system_snapshot()
            self.latest_snapshot = snapshot
            self.latest_energy_stats = self.energy_tracker.update(snapshot, self.power_model)
            current = self.stack.currentIndex()
            if current == 0:
                self.pages[0].update_snapshot(snapshot, self.latest_energy_stats)
            elif current == 1:
                self.pages[1].update_processes(snapshot["processes"])
            elif current == 2:
                self.pages[2].set_live_processes(snapshot["processes"])
            elif current == 3:
                self.pages[3].update_stats(self.latest_energy_stats, snapshot)
            self.statusBar().showMessage(
                f"Last update {time.strftime('%H:%M:%S')}  •  "
                f"CPU {snapshot['cpu_percent']:.0f}%  •  "
                f"RAM {snapshot['memory_percent']:.0f}%  •  "
                f"Estimated power {self.latest_energy_stats['power_watts']:.0f} W  •  "
                f"{snapshot['process_count']} processes"
            )
        except Exception as exc:
            self.statusBar().showMessage(f"Monitoring warning: {exc}", 5000)

    def apply_settings(self, settings: dict) -> None:
        self.settings = dict(settings)
        self.power_model = PowerModel.from_settings(settings)
        self.report_store.limit = int(settings["history_limit"])
        self.timer.setInterval(int(settings["refresh_interval_ms"]))
        self.setStyleSheet(build_stylesheet(str(settings["accent"])))
        for page in self.pages:
            if hasattr(page, "apply_settings"):
                page.apply_settings(settings)
        self.statusBar().showMessage("Settings saved and applied.", 4000)
        self.refresh_system()

    def reset_energy_session(self) -> None:
        self.energy_tracker.reset()
        self.latest_energy_stats = None
        self.statusBar().showMessage("Energy session reset.", 3000)
        self.refresh_system()
