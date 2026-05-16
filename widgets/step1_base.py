"""Step 1: 底表配置"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QGroupBox, QLineEdit
)
from PyQt6.QtCore import Qt

import sys
import os

from core.matcher import read_file
from dialogs.sheet_selector import SheetSelectorDialog


class Step1Base(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.df_base = None
        self.file_path = ""
        self.base_columns = []

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)

        # 文件选择区
        file_group = QGroupBox("📁 底表文件")
        file_layout = QHBoxLayout(file_group)
        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("color: #64748b; font-size: 13px;")
        self.file_btn = QPushButton("选择文件...")
        self.file_btn.setMinimumWidth(120)
        self.file_btn.clicked.connect(self._select_file)
        file_layout.addWidget(self.file_label, 1)
        file_layout.addWidget(self.file_btn)
        layout.addWidget(file_group)

        # 搜索过滤（同时过滤两个列表）
        search_layout = QHBoxLayout()
        search_icon = QLabel("🔍")
        search_icon.setStyleSheet("font-size: 14px;")
        search_layout.addWidget(search_icon)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入关键词过滤列名...")
        self.search_edit.textChanged.connect(self._filter_all_columns)
        search_layout.addWidget(self.search_edit, 1)
        layout.addLayout(search_layout)

        # 两个列选择区水平并排
        cols_h_layout = QHBoxLayout()
        cols_h_layout.setSpacing(16)

        # 条件列选择区
        cols_group = QGroupBox("🎯 选择匹配条件列（可多选）")
        cols_layout = QVBoxLayout(cols_group)

        btn_layout = QHBoxLayout()
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.setObjectName("pill_btn")
        self.select_all_btn.clicked.connect(self._select_all)
        self.select_none_btn = QPushButton("全不选")
        self.select_none_btn.setObjectName("pill_btn")
        self.select_none_btn.clicked.connect(self._select_none)
        btn_layout.addWidget(self.select_all_btn)
        btn_layout.addWidget(self.select_none_btn)
        btn_layout.addStretch()
        cols_layout.addLayout(btn_layout)

        self.cols_list = QListWidget()
        self.cols_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.cols_list.setMinimumHeight(100)
        cols_layout.addWidget(self.cols_list, 1)

        self.cols_count_label = QLabel("已选择: 0 列")
        self.cols_count_label.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 600;")
        self.cols_list.itemSelectionChanged.connect(self._update_count)
        cols_layout.addWidget(self.cols_count_label)

        cols_h_layout.addWidget(cols_group, 1)

        # 保留列选择区
        keep_group = QGroupBox("💾 选择保留的底表列（留空则保留全部）")
        keep_layout = QVBoxLayout(keep_group)

        keep_btn_layout = QHBoxLayout()
        self.keep_select_all_btn = QPushButton("全选")
        self.keep_select_all_btn.setObjectName("pill_btn")
        self.keep_select_all_btn.clicked.connect(self._select_all_keep)
        self.keep_select_none_btn = QPushButton("全不选")
        self.keep_select_none_btn.setObjectName("pill_btn")
        self.keep_select_none_btn.clicked.connect(self._select_none_keep)
        keep_btn_layout.addWidget(self.keep_select_all_btn)
        keep_btn_layout.addWidget(self.keep_select_none_btn)
        keep_btn_layout.addStretch()
        keep_layout.addLayout(keep_btn_layout)

        self.keep_cols_list = QListWidget()
        self.keep_cols_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.keep_cols_list.setMinimumHeight(100)
        keep_layout.addWidget(self.keep_cols_list, 1)

        self.keep_cols_count_label = QLabel("已选择: 0 列")
        self.keep_cols_count_label.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 600;")
        self.keep_cols_list.itemSelectionChanged.connect(self._update_keep_count)
        keep_layout.addWidget(self.keep_cols_count_label)

        cols_h_layout.addWidget(keep_group, 1)

        layout.addLayout(cols_h_layout, 1)

    def _select_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择底表文件", "",
            "Excel/CSV 文件 (*.xlsx *.xls *.xlsm *.csv)"
        )
        if not path:
            return

        try:
            df, sheets = read_file(path)

            # 多 sheet 选择
            if sheets and len(sheets) > 1 and df is None:
                dlg = SheetSelectorDialog(sheets, self)
                if dlg.exec() != SheetSelectorDialog.DialogCode.Accepted:
                    return
                df, _ = read_file(path, sheet_name=dlg.get_selected_sheet())

            self.df_base = df
            self.file_path = path
            self.file_label.setText(path)
            self.file_label.setStyleSheet("color: #0f172a; font-weight: 600; font-size: 13px;")

            # 填充列名列表
            self.base_columns = list(df.columns.astype(str))
            self._populate_columns()

        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "读取失败", f"无法读取文件:\n{str(e)}")

    def _populate_columns(self):
        self.cols_list.clear()
        self.keep_cols_list.clear()
        for col in self.base_columns:
            self.cols_list.addItem(QListWidgetItem(col))
            self.keep_cols_list.addItem(QListWidgetItem(col))

    def _filter_all_columns(self, text):
        text = text.lower()
        for lst in (self.cols_list, self.keep_cols_list):
            for i in range(lst.count()):
                item = lst.item(i)
                item.setHidden(text not in item.text().lower())

    def _select_all(self):
        self.cols_list.selectAll()

    def _select_none(self):
        self.cols_list.clearSelection()

    def _update_count(self):
        count = len(self.cols_list.selectedItems())
        self.cols_count_label.setText(f"已选择: {count} 列")

    def is_valid(self) -> bool:
        return self.df_base is not None and len(self.get_condition_cols()) > 0

    def get_condition_cols(self) -> list:
        return [item.text() for item in self.cols_list.selectedItems()]

    def get_keep_cols(self) -> list:
        return [item.text() for item in self.keep_cols_list.selectedItems()]

    def _select_all_keep(self):
        self.keep_cols_list.selectAll()

    def _select_none_keep(self):
        self.keep_cols_list.clearSelection()

    def _update_keep_count(self):
        count = len(self.keep_cols_list.selectedItems())
        self.keep_cols_count_label.setText(f"已选择: {count} 列")

    def get_data(self):
        """返回 (df_base, file_path, condition_cols, keep_cols)"""
        return self.df_base, self.file_path, self.get_condition_cols(), self.get_keep_cols()
