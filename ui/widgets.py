from PyQt6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout


def metric_card(title: str, value: str, note: str) -> QFrame:
    card = QFrame()
    card.setObjectName("MetricCard")
    card.setMinimumHeight(90)
    box = QVBoxLayout(card)
    box.setContentsMargins(12, 10, 12, 10)
    box.setSpacing(3)
    title_label = QLabel(title)
    title_label.setObjectName("Muted")
    title_label.setWordWrap(True)
    value_label = QLabel(value)
    value_label.setObjectName("MetricValue")
    value_label.setMinimumWidth(0)
    value_label.setSizePolicy(
        QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
    )
    note_label = QLabel(note)
    note_label.setObjectName("TinyMuted")
    note_label.setWordWrap(True)
    box.addWidget(title_label)
    box.addWidget(value_label)
    box.addWidget(note_label)
    card.value_label = value_label
    card.note_label = note_label
    return card


def panel_heading(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("SectionTitle")
    return label
