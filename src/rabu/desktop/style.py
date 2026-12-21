"""Shared native dialog theme."""

DIALOG_STYLE = """
QDialog { background: #111e2b; }
QLabel, QLineEdit, QListWidget, QComboBox, QPushButton, QTabBar, QDateEdit { font-family: "Segoe UI"; }
QCheckBox { color:#e7f7ff; }
QLabel, QLineEdit, QPlainTextEdit, QListWidget, QComboBox { color: #e7f7ff; font-size: 13px; }
QLabel#heading { font-size: 19px; font-weight: 700; color: #9ffff0; }
QLineEdit, QPlainTextEdit, QListWidget, QComboBox {
    background: #203341; border: 1px solid #285268; border-radius: 8px; padding: 8px;
    selection-background-color: #18596a; selection-color: white;
}
QListWidget::item { padding: 9px; border-bottom: 1px solid #285268; }
QListWidget::item:selected { background: #18596a; }
QPushButton { padding: 9px; background: #83f1cf; color: #06151b; border-radius: 8px; font-weight: 700; }
QPushButton:hover { background: #a5f9e4; }
QPushButton[secondary="true"] { background:#203341; color:#e7f7ff; border:1px solid #557388; }
QPushButton[secondary="true"]:hover { background:#285268; }
QPushButton:disabled, QPushButton[secondary="true"]:disabled { background:#314654; color:#b2c8d6; }
QPushButton:focus, QPushButton[secondary="true"]:focus, QComboBox:focus, QDateEdit:focus,
QLineEdit:focus, QListWidget:focus, QPlainTextEdit:focus { border:2px solid #ffbd68; }
"""
