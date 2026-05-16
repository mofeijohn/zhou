"""Sheet 选择弹窗"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox,
    QPushButton, QHBoxLayout
)


class SheetSelectorDialog(QDialog):
    def __init__(self, sheet_names, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📑 选择工作表")
        self.setMinimumWidth(380)
        self.setStyleSheet("""
            QDialog {
                background: #ffffff;
                border-radius: 16px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("📑 该文件包含多个工作表")
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #0f172a;")
        layout.addWidget(title)

        desc = QLabel("请选择要读取的工作表：")
        desc.setStyleSheet("color: #64748b; font-size: 13px;")
        layout.addWidget(desc)

        self.combo = QComboBox()
        self.combo.addItems(sheet_names)
        self.combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                padding: 8px 12px;
                background: #ffffff;
                min-height: 36px;
                font-size: 13px;
            }
            QComboBox:hover {
                border-color: #94a3b8;
            }
            QComboBox:focus {
                border-color: #3b82f6;
            }
            QComboBox::drop-down {
                border-left: 1px solid #e2e8f0;
                border-top-right-radius: 10px;
                border-bottom-right-radius: 10px;
                width: 32px;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                background: #ffffff;
                selection-background-color: #dbeafe;
                selection-color: #1e40af;
                padding: 4px;
                outline: none;
            }
        """)
        layout.addWidget(self.combo)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #e2e8f0;
            }
        """)
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        self.ok_btn = QPushButton("确定")
        self.ok_btn.setDefault(True)
        self.ok_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3b82f6, stop:1 #2563eb);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 22px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2563eb, stop:1 #1d4ed8);
            }
        """)
        self.ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.ok_btn)
        layout.addLayout(btn_layout)

        self.selected_sheet = None

    def accept(self):
        self.selected_sheet = self.combo.currentText()
        super().accept()

    def get_selected_sheet(self):
        return self.selected_sheet
