from __future__ import annotations

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.app_settings import ACCENTS, SettingsStore, data_dir
from core.version import APP_PHASE, APP_VERSION
from ui.widgets import panel_heading


class SettingsPage(QWidget):
    settings_saved = pyqtSignal(dict)
    history_cleared = pyqtSignal()

    def __init__(self, settings_store: SettingsStore, report_store, settings: dict):
        super().__init__()
        self.settings_store = settings_store
        self.report_store = report_store
        self.settings = dict(settings)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Tune monitoring, the energy model, appearance and report storage. Changes apply immediately."
        )
        subtitle.setObjectName("Muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        self.reset_button = QPushButton("Restore defaults")
        self.reset_button.setObjectName("GhostButton")
        self.reset_button.clicked.connect(self.restore_defaults)
        self.save_button = QPushButton("Save settings")
        self.save_button.setObjectName("PrimaryButton")
        self.save_button.clicked.connect(self.save_settings)
        header.addWidget(self.reset_button)
        header.addWidget(self.save_button)
        layout.addLayout(header)

        panels = QHBoxLayout()
        panels.setSpacing(12)

        # ------------------------------------------------------ monitoring
        monitoring_panel = QFrame()
        monitoring_panel.setObjectName("Panel")
        monitoring_box = QVBoxLayout(monitoring_panel)
        monitoring_box.setContentsMargins(16, 14, 16, 14)
        monitoring_box.setSpacing(8)
        monitoring_box.addWidget(panel_heading("Monitoring"))
        monitoring_form = QFormLayout()
        monitoring_form.setSpacing(9)
        monitoring_form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        self.refresh_spin = QSpinBox()
        self.refresh_spin.setRange(500, 10000)
        self.refresh_spin.setSingleStep(250)
        self.refresh_spin.setSuffix(" ms")
        self.refresh_spin.setToolTip("How often the live system snapshot is refreshed.")
        monitoring_form.addRow("Refresh interval", self.refresh_spin)

        self.max_rows_spin = QSpinBox()
        self.max_rows_spin.setRange(25, 2000)
        self.max_rows_spin.setSingleStep(25)
        self.max_rows_spin.setToolTip(
            "Maximum number of process rows shown on the Processes page."
        )
        monitoring_form.addRow("Process row limit", self.max_rows_spin)

        self.history_spin = QSpinBox()
        self.history_spin.setRange(10, 1000)
        self.history_spin.setSingleStep(10)
        self.history_spin.setToolTip(
            "How many simulation runs are kept in the Reports history."
        )
        monitoring_form.addRow("Report history limit", self.history_spin)

        self.auto_save_check = QCheckBox("Save every simulation run automatically")
        self.auto_save_check.setToolTip(
            "When off, simulation results are shown but not written to Reports."
        )
        monitoring_form.addRow("", self.auto_save_check)
        monitoring_box.addLayout(monitoring_form)
        note = QLabel(
            "A 1000-2000 ms refresh is a good balance between live detail and CPU use. "
            "Lower values update faster but sample the system more often."
        )
        note.setObjectName("TinyMuted")
        note.setWordWrap(True)
        monitoring_box.addWidget(note)
        monitoring_box.addStretch()
        panels.addWidget(monitoring_panel, 1)

        # ----------------------------------------------------- energy model
        energy_panel = QFrame()
        energy_panel.setObjectName("Panel")
        energy_box = QVBoxLayout(energy_panel)
        energy_box.setContentsMargins(16, 14, 16, 14)
        energy_box.setSpacing(8)
        energy_box.addWidget(panel_heading("Energy model"))
        energy_form = QFormLayout()
        energy_form.setSpacing(9)
        energy_form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        self.idle_spin = QDoubleSpinBox()
        self.idle_spin.setRange(5.0, 250.0)
        self.idle_spin.setDecimals(1)
        self.idle_spin.setSingleStep(5.0)
        self.idle_spin.setSuffix(" W")
        self.idle_spin.setToolTip("Estimated system power with the CPU and RAM idle.")
        energy_form.addRow("Idle draw", self.idle_spin)

        self.cpu_spin = QDoubleSpinBox()
        self.cpu_spin.setRange(5.0, 400.0)
        self.cpu_spin.setDecimals(1)
        self.cpu_spin.setSingleStep(5.0)
        self.cpu_spin.setSuffix(" W")
        self.cpu_spin.setToolTip("Additional power at 100% CPU utilization.")
        energy_form.addRow("CPU full-load power", self.cpu_spin)

        self.ram_spin = QDoubleSpinBox()
        self.ram_spin.setRange(0.0, 80.0)
        self.ram_spin.setDecimals(1)
        self.ram_spin.setSingleStep(1.0)
        self.ram_spin.setSuffix(" W")
        self.ram_spin.setToolTip("Additional power at 100% memory utilization.")
        energy_form.addRow("RAM full-load power", self.ram_spin)

        self.switch_spin = QDoubleSpinBox()
        self.switch_spin.setRange(0.0, 100.0)
        self.switch_spin.setDecimals(1)
        self.switch_spin.setSingleStep(0.5)
        self.switch_spin.setSuffix(" J")
        self.switch_spin.setToolTip(
            "Extra energy charged for every context switch in the scheduling simulator."
        )
        energy_form.addRow("Switch overhead", self.switch_spin)
        energy_box.addLayout(energy_form)
        energy_note = QLabel(
            "These values feed the live power estimate and simulator energy totals. "
            "They are model inputs, not measured hardware values."
        )
        energy_note.setObjectName("TinyMuted")
        energy_note.setWordWrap(True)
        energy_box.addWidget(energy_note)
        energy_box.addStretch()
        panels.addWidget(energy_panel, 1)
        layout.addLayout(panels)

        # ---------------------------------------------------- appearance/data
        data_panel = QFrame()
        data_panel.setObjectName("Panel")
        data_box = QVBoxLayout(data_panel)
        data_box.setContentsMargins(16, 14, 16, 14)
        data_box.setSpacing(9)
        data_box.addWidget(panel_heading("Appearance and data"))

        accent_row = QHBoxLayout()
        accent_row.addWidget(QLabel("Accent theme"))
        self.accent_combo = QComboBox()
        self.accent_combo.addItems(ACCENTS)
        self.accent_combo.setMinimumWidth(180)
        accent_row.addWidget(self.accent_combo)
        accent_row.addStretch()
        version = QLabel(f"EcoSched v{APP_VERSION}")
        version.setObjectName("Muted")
        accent_row.addWidget(version)
        data_box.addLayout(accent_row)

        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("Data folder"))
        self.path_edit = QLineEdit(str(data_dir()))
        self.path_edit.setReadOnly(True)
        self.path_edit.setToolTip("Settings and report history are stored here.")
        self.path_edit.setCursorPosition(0)
        path_row.addWidget(self.path_edit, 1)
        open_button = QPushButton("Open folder")
        open_button.setObjectName("GhostButton")
        open_button.clicked.connect(self.open_data_folder)
        path_row.addWidget(open_button)
        data_box.addLayout(path_row)

        action_row = QHBoxLayout()
        self.clear_history_button = QPushButton("Clear simulation history")
        self.clear_history_button.setObjectName("DangerButton")
        self.clear_history_button.clicked.connect(self.clear_history)
        action_row.addWidget(self.clear_history_button)
        self.status_label = QLabel(
            "Settings are saved to disk and applied without restarting."
        )
        self.status_label.setObjectName("TinyMuted")
        self.status_label.setWordWrap(True)
        action_row.addWidget(self.status_label, 1)
        data_box.addLayout(action_row)

        about = QLabel(
            f"{APP_PHASE}. EcoSched monitors processes read-only; scheduling and energy "
            "experiments run in the built-in simulator. No live process is terminated or reprioritized."
        )
        about.setObjectName("TinyMuted")
        about.setWordWrap(True)
        data_box.addWidget(about)
        layout.addWidget(data_panel)
        layout.addStretch()

        self._set_fields(self.settings)

    # --------------------------------------------------------------- fields
    def _set_fields(self, settings: dict) -> None:
        self.settings = dict(settings)
        self.refresh_spin.setValue(int(settings["refresh_interval_ms"]))
        self.max_rows_spin.setValue(int(settings["max_process_rows"]))
        self.history_spin.setValue(int(settings["history_limit"]))
        self.auto_save_check.setChecked(bool(settings["auto_save_simulations"]))
        self.idle_spin.setValue(float(settings["power_idle_watts"]))
        self.cpu_spin.setValue(float(settings["power_cpu_watts"]))
        self.ram_spin.setValue(float(settings["power_ram_watts"]))
        self.switch_spin.setValue(float(settings["power_switch_overhead_joules"]))
        index = self.accent_combo.findText(str(settings["accent"]))
        self.accent_combo.setCurrentIndex(index if index >= 0 else 0)

    def _collect_fields(self) -> dict:
        return {
            "refresh_interval_ms": self.refresh_spin.value(),
            "max_process_rows": self.max_rows_spin.value(),
            "history_limit": self.history_spin.value(),
            "auto_save_simulations": self.auto_save_check.isChecked(),
            "power_idle_watts": self.idle_spin.value(),
            "power_cpu_watts": self.cpu_spin.value(),
            "power_ram_watts": self.ram_spin.value(),
            "power_switch_overhead_joules": self.switch_spin.value(),
            "accent": self.accent_combo.currentText(),
        }

    # -------------------------------------------------------------- actions
    def save_settings(self) -> None:
        try:
            saved = self.settings_store.save(self._collect_fields())
        except OSError as exc:
            QMessageBox.critical(self, "Save settings", f"Could not save settings:\n{exc}")
            return
        self._set_fields(saved)
        self.report_store.limit = int(saved["history_limit"])
        self.settings_saved.emit(dict(saved))
        self.status_label.setText("Settings saved and applied.")
        self.status_label.setStyleSheet("color: #78E0B4;")

    def restore_defaults(self) -> None:
        answer = QMessageBox.question(
            self,
            "Restore defaults",
            "Reset every setting to its default value?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            defaults = self.settings_store.reset()
        except OSError as exc:
            QMessageBox.critical(self, "Restore defaults", f"Could not save defaults:\n{exc}")
            return
        self._set_fields(defaults)
        self.report_store.limit = int(defaults["history_limit"])
        self.settings_saved.emit(dict(defaults))
        self.status_label.setText("Default settings restored and applied.")
        self.status_label.setStyleSheet("color: #78E0B4;")

    def open_data_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_dir())))

    def clear_history(self) -> None:
        try:
            count = len(self.report_store.load())
        except OSError:
            count = 0
        if count == 0:
            QMessageBox.information(
                self, "Clear history", "There are no saved simulation runs to clear."
            )
            return
        answer = QMessageBox.question(
            self,
            "Clear simulation history",
            f"Delete {count} saved simulation run(s)? This cannot be undone.",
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
        self.history_cleared.emit()
        self.status_label.setText("Simulation history cleared.")
        self.status_label.setStyleSheet("color: #F5C36E;")
