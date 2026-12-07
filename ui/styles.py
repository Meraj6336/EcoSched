"""Application stylesheet and colour themes."""

from __future__ import annotations

from pathlib import Path

THEMES = {
    "Emerald": {
        "accent": "#65D6A6",
        "accent_soft": "#174A3A",
        "accent_bright": "#78E0B4",
        "accent_value": "#72DDB0",
        "accent_chunk": "#55C99A",
    },
    "Ocean": {
        "accent": "#5CC8E8",
        "accent_soft": "#123F52",
        "accent_bright": "#7FDDF5",
        "accent_value": "#69D3F0",
        "accent_chunk": "#48B8D8",
    },
    "Amber": {
        "accent": "#F0B45C",
        "accent_soft": "#4A3618",
        "accent_bright": "#FFD18A",
        "accent_value": "#F5C36E",
        "accent_chunk": "#E3A94C",
    },
}

CHART_COLORS = [
    "#65D6A6",
    "#5CC8E8",
    "#F0B45C",
    "#C99BF0",
    "#F0788A",
    "#8BD17C",
    "#7AA7F0",
    "#E8A0C8",
]

_STYLE_TEMPLATE = """
QWidget {
    background-color: #101820;
    color: #E8EEF2;
    font-family: "Segoe UI", "Segoe UI Variable", Arial, sans-serif;
    font-size: 10pt;
}
QMainWindow {
    background-color: #101820;
}
QFrame#Sidebar {
    background-color: #0B1218;
    border: none;
}
QLabel {
    background: transparent;
}
QLabel#Brand {
    color: %ACCENT%;
    font-size: 19pt;
    font-weight: 700;
    padding: 8px;
}
QLabel#PageTitle {
    font-size: 22pt;
    font-weight: 700;
    color: #F3F8FA;
}
QLabel#SectionTitle {
    font-size: 12pt;
    font-weight: 600;
    color: #E8EEF2;
}
QLabel#MetricValue {
    font-size: 19pt;
    font-weight: 700;
    color: %ACCENT_VALUE%;
}
QLabel#Muted {
    color: #91A2AE;
}
QLabel#TinyMuted {
    color: #6F8592;
    font-size: 8.5pt;
}
QLabel#TagGood {
    color: %ACCENT_BRIGHT%;
    background-color: %ACCENT_SOFT%;
    border: 1px solid %ACCENT%;
    border-radius: 10px;
    padding: 3px 9px;
    font-size: 8.5pt;
    font-weight: 600;
}
QLabel#TagWarn {
    color: #F5C36E;
    background-color: #453517;
    border: 1px solid #8A6A2B;
    border-radius: 10px;
    padding: 3px 9px;
    font-size: 8.5pt;
    font-weight: 600;
}
QPushButton#NavButton {
    text-align: left;
    padding: 12px 15px;
    border: none;
    border-radius: 8px;
    color: #B9C5CE;
    background: transparent;
}
QPushButton#NavButton:hover {
    background-color: #1B2B35;
    color: white;
}
QPushButton#NavButton:checked {
    background-color: %ACCENT_SOFT%;
    color: %ACCENT_BRIGHT%;
    font-weight: 600;
}
QFrame#Panel, QFrame#MetricCard {
    background-color: #17232D;
    border: 1px solid #263844;
    border-radius: 12px;
}
QFrame#MetricCard {
    border-top: 3px solid %ACCENT%;
}
QPushButton {
    background-color: #20313D;
    color: #E8EEF2;
    border: 1px solid #304654;
    border-radius: 8px;
    padding: 8px 14px;
}
QPushButton:hover {
    background-color: #29404E;
    border-color: #406074;
}
QPushButton:pressed {
    background-color: #17262F;
}
QPushButton:disabled {
    color: #61717C;
    background-color: #15212A;
    border-color: #21323D;
}
QPushButton#PrimaryButton {
    background-color: %ACCENT_SOFT%;
    color: %ACCENT_BRIGHT%;
    border: 1px solid %ACCENT%;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover {
    background-color: %ACCENT%;
    color: #08130E;
}
QPushButton#DangerButton {
    background-color: #3D1E23;
    color: #F4A8AE;
    border: 1px solid #6F3038;
}
QPushButton#DangerButton:hover {
    background-color: #57282F;
    color: #FFD5D9;
}
QPushButton#GhostButton {
    background-color: transparent;
    border: 1px solid #2E4351;
    color: #B9C7D0;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #0D171E;
    color: #E8EEF2;
    border: 1px solid #2A3F4D;
    border-radius: 7px;
    padding: 7px 9px;
    selection-background-color: %ACCENT_SOFT%;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid %ACCENT%;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #5D6E79;
    background-color: #111C24;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox::down-arrow {
    image: url("%ASSET_DIR%/chevron-down.svg");
    width: 10px;
    height: 6px;
}
QSpinBox::up-button, QDoubleSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 19px;
    border-left: 1px solid #2A3F4D;
    border-top-right-radius: 7px;
    background-color: #172630;
}
QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 19px;
    border-left: 1px solid #2A3F4D;
    border-bottom-right-radius: 7px;
    background-color: #172630;
}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #233845;
}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: url("%ASSET_DIR%/chevron-up.svg");
    width: 8px;
    height: 5px;
}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: url("%ASSET_DIR%/chevron-down.svg");
    width: 8px;
    height: 5px;
}
QComboBox QAbstractItemView {
    background-color: #13212A;
    border: 1px solid #2A3F4D;
    selection-background-color: %ACCENT_SOFT%;
    selection-color: %ACCENT_BRIGHT%;
    padding: 4px;
    outline: none;
}
QTableWidget, QTableView {
    background-color: #17232D;
    alternate-background-color: #1D2C37;
    gridline-color: #2A3C48;
    border: 1px solid #263844;
    border-radius: 8px;
    selection-background-color: %ACCENT_SOFT%;
    selection-color: #FFFFFF;
    outline: none;
}
QTableWidget::item, QTableView::item {
    padding: 5px;
}
QTableWidget::item:selected, QTableView::item:selected {
    background-color: %ACCENT_SOFT%;
    color: #FFFFFF;
}
QHeaderView::section {
    background-color: #20313D;
    color: #DCE7ED;
    padding: 5px 6px;
    border: none;
    border-right: 1px solid #2A3C48;
    font-size: 9pt;
    font-weight: 600;
}
QTableCornerButton::section {
    background-color: #20313D;
    border: none;
}
QTabWidget::pane {
    border: 1px solid #263844;
    border-radius: 10px;
    background-color: #17232D;
    top: -1px;
}
QTabBar::tab {
    background-color: transparent;
    color: #91A2AE;
    border: 1px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 9px 16px;
    margin-right: 3px;
}
QTabBar::tab:hover {
    color: #E8EEF2;
    background-color: #18262F;
}
QTabBar::tab:selected {
    background-color: #17232D;
    color: %ACCENT_BRIGHT%;
    border-color: #263844;
    font-weight: 600;
}
QCheckBox {
    spacing: 8px;
    background: transparent;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border: 1px solid #3A5160;
    border-radius: 4px;
    background-color: #0D171E;
}
QCheckBox::indicator:hover {
    border-color: %ACCENT%;
}
QCheckBox::indicator:checked {
    background-color: %ACCENT%;
    border-color: %ACCENT%;
    image: url("%ASSET_DIR%/check.svg");
}
QGroupBox {
    border: 1px solid #263844;
    border-radius: 10px;
    margin-top: 16px;
    padding: 12px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: #91A2AE;
}
QProgressBar {
    background-color: #263844;
    border: none;
    border-radius: 5px;
    text-align: center;
    height: 12px;
}
QProgressBar::chunk {
    background-color: %ACCENT_CHUNK%;
    border-radius: 5px;
}
QScrollBar:vertical {
    background: transparent;
    width: 11px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #2D4351;
    min-height: 26px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #3B5A6D;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 11px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #2D4351;
    min-width: 26px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #3B5A6D;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QSplitter::handle {
    background-color: transparent;
}
QSplitter::handle:horizontal {
    width: 10px;
}
QSplitter::handle:vertical {
    height: 10px;
}
QTextBrowser, QTextEdit, QPlainTextEdit {
    background-color: #17232D;
    border: 1px solid #263844;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: %ACCENT_SOFT%;
}
QToolTip {
    background-color: #20313D;
    color: #E8EEF2;
    border: 1px solid #3A5363;
    padding: 5px;
}
QStatusBar {
    background-color: #0B1218;
    color: #91A2AE;
    border-top: 1px solid #1E2E38;
}
QScrollArea {
    border: none;
    background: transparent;
}
"""


def build_stylesheet(accent_name: str = "Emerald") -> str:
    theme = THEMES.get(accent_name, THEMES["Emerald"])
    stylesheet = _STYLE_TEMPLATE
    replacements = {
        "%ACCENT%": theme["accent"],
        "%ACCENT_SOFT%": theme["accent_soft"],
        "%ACCENT_BRIGHT%": theme["accent_bright"],
        "%ACCENT_VALUE%": theme["accent_value"],
        "%ACCENT_CHUNK%": theme["accent_chunk"],
        "%ASSET_DIR%": Path(__file__).resolve().parent.as_posix(),
    }
    for token, value in replacements.items():
        stylesheet = stylesheet.replace(token, value)
    return stylesheet


APP_STYLE = build_stylesheet("Emerald")
