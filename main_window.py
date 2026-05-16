"""主窗口：步骤向导"""

import sys
import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStackedWidget, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

# 导入步骤 widget
from widgets.step1_base import Step1Base
from widgets.step2_target import Step2Target
from widgets.step3_match import Step3Match


class StepIndicator(QWidget):
    """顶部步骤指示条 — 圆环数字 + 连线 + 文字"""

    def __init__(self, steps, parent=None):
        super().__init__(parent)
        self.steps = steps
        self._step_widgets = []
        self._lines = []
        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(40, 16, 40, 16)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        for i, name in enumerate(self.steps):
            # 步骤项容器（垂直：数字在上，文字在下）
            container = QWidget()
            vlayout = QVBoxLayout(container)
            vlayout.setSpacing(4)
            vlayout.setContentsMargins(0, 0, 0, 0)
            vlayout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            # 数字圆环
            num_lbl = QLabel(str(i + 1))
            num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num_lbl.setFixedSize(36, 36)
            num_lbl.setStyleSheet("""
                QLabel {
                    border: 2px solid #cbd5e1;
                    border-radius: 18px;
                    font-size: 14px;
                    font-weight: bold;
                    color: #64748b;
                    background: #ffffff;
                }
            """)
            vlayout.addWidget(num_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

            # 步骤名称
            name_lbl = QLabel(name)
            name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_lbl.setStyleSheet("font-size: 12px; color: #64748b; font-weight: 500;")
            vlayout.addWidget(name_lbl)

            self._step_widgets.append((num_lbl, name_lbl))
            layout.addWidget(container)

            # 连线（最后一个不加）
            if i < len(self.steps) - 1:
                line = QFrame()
                line.setFrameShape(QFrame.Shape.HLine)
                line.setFixedWidth(80)
                line.setStyleSheet("color: #e2e8f0; background: #e2e8f0; border: none; max-height: 2px;")
                layout.addWidget(line, alignment=Qt.AlignmentFlag.AlignVCenter)
                self._lines.append(line)

    def set_current(self, index):
        for i, (num_lbl, name_lbl) in enumerate(self._step_widgets):
            if i == index:
                num_lbl.setStyleSheet("""
                    QLabel {
                        border: 2px solid #3b82f6;
                        border-radius: 18px;
                        font-size: 14px;
                        font-weight: bold;
                        color: #ffffff;
                        background: #3b82f6;
                    }
                """)
                name_lbl.setStyleSheet("font-size: 12px; color: #3b82f6; font-weight: 700;")
            elif i < index:
                num_lbl.setStyleSheet("""
                    QLabel {
                        border: 2px solid #10b981;
                        border-radius: 18px;
                        font-size: 14px;
                        font-weight: bold;
                        color: #ffffff;
                        background: #10b981;
                    }
                """)
                name_lbl.setStyleSheet("font-size: 12px; color: #10b981; font-weight: 600;")
            else:
                num_lbl.setStyleSheet("""
                    QLabel {
                        border: 2px solid #cbd5e1;
                        border-radius: 18px;
                        font-size: 14px;
                        font-weight: bold;
                        color: #64748b;
                        background: #ffffff;
                    }
                """)
                name_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; font-weight: 500;")

        for line in self._lines:
            line.setStyleSheet("color: #cbd5e1; background: #cbd5e1; border: none; max-height: 2px;")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Excel 表格匹配工具")
        self.setMinimumSize(1100, 780)
        self.resize(1280, 900)

        self._build_ui()
        self.current_step = 0
        self._update_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(20)
        layout.setContentsMargins(32, 24, 32, 24)

        # 标题
        title = QLabel("Excel 交互式表格匹配工具")
        title_font = QFont()
        title_font.setPointSize(22)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #0f172a; padding-bottom: 4px;")
        layout.addWidget(title)

        # 副标题
        subtitle = QLabel("多表左连接匹配 · 智能列映射 · 百万行级优化")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #64748b; font-size: 13px; padding-bottom: 8px;")
        layout.addWidget(subtitle)

        # 步骤指示条
        self.indicator = StepIndicator(["选择底表", "配置目标表", "执行匹配"])
        layout.addWidget(self.indicator)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background: #e2e8f0; border: none; max-height: 1px;")
        layout.addWidget(line)

        # 步骤内容区
        self.stack = QStackedWidget()
        self.step1 = Step1Base()
        self.step2 = Step2Target()
        self.step3 = Step3Match()
        self.stack.addWidget(self.step1)
        self.stack.addWidget(self.step2)
        self.stack.addWidget(self.step3)
        layout.addWidget(self.stack, 1)

        # 底部按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.prev_btn = QPushButton("← 上一步")
        self.prev_btn.setMinimumWidth(120)
        self.prev_btn.setStyleSheet("""
            QPushButton {
                background: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #e2e8f0;
                color: #0f172a;
            }
        """)
        self.prev_btn.clicked.connect(self._go_prev)
        btn_layout.addWidget(self.prev_btn)

        self.next_btn = QPushButton("下一步 →")
        self.next_btn.setMinimumWidth(120)
        self.next_btn.setDefault(True)
        self.next_btn.clicked.connect(self._go_next)
        btn_layout.addWidget(self.next_btn)

        layout.addLayout(btn_layout)

    def _update_ui(self):
        self.indicator.set_current(self.current_step)
        self.stack.setCurrentIndex(self.current_step)

        self.prev_btn.setVisible(self.current_step > 0)

        if self.current_step == 2:
            self.next_btn.setText("完成")
            self.next_btn.setVisible(False)
        else:
            self.next_btn.setText("下一步 →")
            self.next_btn.setVisible(True)

    def _go_prev(self):
        if self.current_step > 0:
            self.current_step -= 1
            self._update_ui()

    def _go_next(self):
        if self.current_step == 0:
            if not self.step1.is_valid():
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "提示", "请选择底表文件并至少选择一个条件列。")
                return
            # 传递条件列给 Step2
            _, _, condition_cols, _ = self.step1.get_data()
            self.step2.set_base_condition_cols(condition_cols)

        elif self.current_step == 1:
            if not self.step2.is_valid():
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "提示", "请至少添加一个目标表，并配置列映射和要提取的列。")
                return
            # 传递所有配置给 Step3
            df_base, _, condition_cols, keep_cols = self.step1.get_data()
            targets = self.step2.get_data()
            self.step3.set_config(df_base, condition_cols, targets, keep_cols)

        if self.current_step < 2:
            self.current_step += 1
            self._update_ui()

    def closeEvent(self, event):
        # 关闭窗口前取消后台任务，避免线程在程序退出后仍持有 C++ 对象导致崩溃
        self.step3._cancel()
        self.step3._force_cleanup()
        event.accept()
