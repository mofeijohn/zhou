"""Step 2: 目标表配置"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QGroupBox, QComboBox, QFormLayout,
    QScrollArea, QFrame, QLineEdit
)
from PyQt6.QtCore import Qt

import sys
import os

from core.matcher import read_file
from dialogs.sheet_selector import SheetSelectorDialog


class TargetTableCard(QGroupBox):
    """单个目标表配置卡片"""

    def __init__(self, index, base_condition_cols, parent=None):
        super().__init__(f"目标表 {index}", parent)
        self.index = index
        self.df_target = None
        self.file_path = ""
        self.target_columns = []
        self.base_condition_cols = base_condition_cols

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 顶部彩色装饰条
        self._accent_bar = QFrame()
        self._accent_bar.setFixedHeight(4)
        self._accent_bar.setStyleSheet("background: #3b82f6; border-radius: 2px;")
        layout.addWidget(self._accent_bar)

        # 文件路径 + 操作按钮
        top_layout = QHBoxLayout()
        file_icon = QLabel("📄")
        file_icon.setStyleSheet("font-size: 18px;")
        top_layout.addWidget(file_icon)
        self.path_label = QLabel("未选择文件，请点击右侧「更换」选择")
        self.path_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        self.path_label.setWordWrap(True)
        top_layout.addWidget(self.path_label, 1)

        self.change_btn = QPushButton("更换")
        self.change_btn.setObjectName("pill_btn")
        self.change_btn.setFixedWidth(60)
        self.change_btn.clicked.connect(self._select_file)
        top_layout.addWidget(self.change_btn)

        self.delete_btn = QPushButton("删除")
        self.delete_btn.setObjectName("delete_btn")
        self.delete_btn.setFixedWidth(60)
        top_layout.addWidget(self.delete_btn)
        layout.addLayout(top_layout)

        # 中间区域：水平分割 — 左侧映射+去重，右侧提取列
        mid_layout = QHBoxLayout()
        mid_layout.setSpacing(12)

        # === 左侧：列名映射 + 去重策略 ===
        left_widget = QWidget()
        left_widget.setStyleSheet("background: transparent;")
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        mapping_group = QGroupBox("🔗 列名映射")
        mapping_group.setToolTip("将底表条件列映射到目标表的对应列")
        self.mapping_layout = QFormLayout(mapping_group)
        self.mapping_layout.setSpacing(8)
        self.mapping_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.mapping_combos = {}
        left_layout.addWidget(mapping_group, 1)

        dedup_layout = QHBoxLayout()
        dedup_label = QLabel("🛡 去重策略:")
        dedup_label.setStyleSheet("font-weight: 600; font-size: 12px;")
        dedup_layout.addWidget(dedup_label)
        self.keep_combo = QComboBox()
        self.keep_combo.addItem("保留第一条（默认）", 'first')
        self.keep_combo.addItem("保留最后一条", 'last')
        self.keep_combo.addItem("不去重 - 保留所有匹配行（默认）", False)
        self.keep_combo.setCurrentIndex(2)
        dedup_layout.addWidget(self.keep_combo, 1)
        left_layout.addLayout(dedup_layout)

        mid_layout.addWidget(left_widget, 2)

        # === 右侧：提取列 ===
        extract_group = QGroupBox("📋 选择要提取的列")
        extract_layout = QVBoxLayout(extract_group)
        extract_layout.setSpacing(6)

        search_layout = QHBoxLayout()
        search_icon = QLabel("🔍")
        search_layout.addWidget(search_icon)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("过滤列名...")
        self.search_edit.textChanged.connect(self._filter_extract_cols)
        search_layout.addWidget(self.search_edit, 1)
        extract_layout.addLayout(search_layout)

        btn_layout = QHBoxLayout()
        self.sel_all_btn = QPushButton("全选")
        self.sel_all_btn.setObjectName("pill_btn")
        self.sel_all_btn.clicked.connect(self._select_all_extract)
        self.sel_none_btn = QPushButton("全不选")
        self.sel_none_btn.setObjectName("pill_btn")
        self.sel_none_btn.clicked.connect(self._select_none_extract)
        btn_layout.addWidget(self.sel_all_btn)
        btn_layout.addWidget(self.sel_none_btn)
        btn_layout.addStretch()
        extract_layout.addLayout(btn_layout)

        self.extract_list = QListWidget()
        self.extract_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.extract_list.setMinimumHeight(80)
        extract_layout.addWidget(self.extract_list, 1)

        self.extract_count = QLabel("已选择: 0 列")
        self.extract_count.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 600;")
        self.extract_list.itemSelectionChanged.connect(self._update_count)
        extract_layout.addWidget(self.extract_count)

        mid_layout.addWidget(extract_group, 3)

        layout.addLayout(mid_layout, 1)

    def _select_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, f"选择目标表 {self.index}", "",
            "Excel/CSV 文件 (*.xlsx *.xls *.xlsm *.csv)"
        )
        if not path:
            return

        try:
            df, sheets = read_file(path)

            if sheets and len(sheets) > 1 and df is None:
                dlg = SheetSelectorDialog(sheets, self)
                if dlg.exec() != SheetSelectorDialog.DialogCode.Accepted:
                    return
                df, _ = read_file(path, sheet_name=dlg.get_selected_sheet())

            self.df_target = df
            self.file_path = path
            self.target_columns = list(df.columns.astype(str))
            self.path_label.setText(path)
            self.path_label.setStyleSheet("color: #0f172a; font-weight: 600; font-size: 12px;")

            self._build_mapping()
            self._populate_extract_cols()

        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "读取失败", f"无法读取文件:\n{str(e)}")

    def _build_mapping(self):
        """根据底表条件列构建映射下拉框"""
        # 清除旧映射
        while self.mapping_layout.rowCount() > 0:
            self.mapping_layout.removeRow(0)
        self.mapping_combos.clear()

        for base_col in self.base_condition_cols:
            combo = QComboBox()
            combo.addItems(self.target_columns)
            # 自动匹配：优先完全匹配，其次包含匹配
            best_idx = -1
            for i, tc in enumerate(self.target_columns):
                if tc == base_col:
                    best_idx = i
                    break
                elif best_idx == -1 and base_col in tc:
                    best_idx = i
                elif best_idx == -1 and tc in base_col:
                    best_idx = i
            if best_idx >= 0:
                combo.setCurrentIndex(best_idx)

            self.mapping_combos[base_col] = combo
            lbl = QLabel(f"{base_col}")
            lbl.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px;")
            self.mapping_layout.addRow(lbl, combo)

    def _populate_extract_cols(self):
        self.extract_list.clear()
        for col in self.target_columns:
            item = QListWidgetItem(col)
            self.extract_list.addItem(item)

    def _filter_extract_cols(self, text):
        text = text.lower()
        for i in range(self.extract_list.count()):
            item = self.extract_list.item(i)
            item.setHidden(text not in item.text().lower())

    def _select_all_extract(self):
        self.extract_list.selectAll()

    def _select_none_extract(self):
        self.extract_list.clearSelection()

    def _update_count(self):
        count = len(self.extract_list.selectedItems())
        self.extract_count.setText(f"已选择: {count} 列")

    def is_valid(self) -> bool:
        return self.df_target is not None and len(self.get_extract_cols()) > 0

    def get_mapping(self) -> dict:
        """返回 {底表条件列: 目标表对应列}"""
        return {k: v.currentText() for k, v in self.mapping_combos.items()}

    def get_extract_cols(self) -> list:
        return [item.text() for item in self.extract_list.selectedItems()]

    def get_data(self):
        """返回目标表配置字典"""
        return {
            'df': self.df_target,
            'file_path': self.file_path,
            'mapping': self.get_mapping(),
            'extract_cols': self.get_extract_cols(),
            'keep': self.keep_combo.currentData(),
        }


class Step2Target(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.base_condition_cols = []
        self.cards = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # 添加按钮
        self.add_btn = QPushButton("+ 添加目标表")
        self.add_btn.setMinimumHeight(44)
        self.add_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 24px;
                font-size: 15px;
                font-weight: 700;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3b82f6, stop:1 #2563eb);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2563eb, stop:1 #1d4ed8);
            }
        """)
        self.add_btn.clicked.connect(self._add_target)
        layout.addWidget(self.add_btn)

        # 滚动区域
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("background: transparent;")

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background: transparent;")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setSpacing(16)
        self.cards_layout.addStretch()
        self.scroll.setWidget(self.cards_container)
        layout.addWidget(self.scroll, 1)

        # 提示
        self.hint_label = QLabel("请先添加至少一个目标表，并配置列映射和要提取的列。")
        self.hint_label.setStyleSheet("color: #94a3b8; padding: 24px; font-size: 13px;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint_label)

    def set_base_condition_cols(self, cols: list):
        """从 Step1 设置底表条件列"""
        self.base_condition_cols = cols
        # 更新已有卡片的映射
        for card in self.cards:
            card.base_condition_cols = cols
            if card.df_target is not None:
                card._build_mapping()

    def _add_target(self):
        if not self.base_condition_cols:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "提示", "请先完成 Step 1 并选择条件列。")
            return

        idx = len(self.cards) + 1
        card = TargetTableCard(idx, self.base_condition_cols)
        card.delete_btn.clicked.connect(lambda: self._remove_card(card))

        # 插入到 stretch 之前
        self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
        self.cards.append(card)

        self.hint_label.setVisible(False)

        # 自动触发文件选择
        card._select_file()

    def _remove_card(self, card):
        self.cards_layout.removeWidget(card)
        card.deleteLater()
        self.cards.remove(card)
        # 重新编号
        for i, c in enumerate(self.cards):
            c.setTitle(f"目标表 {i + 1}")
            c.index = i + 1

        if not self.cards:
            self.hint_label.setVisible(True)

    def is_valid(self) -> bool:
        return len(self.cards) > 0 and all(c.is_valid() for c in self.cards)

    def get_data(self) -> list:
        """返回所有目标表配置列表"""
        return [card.get_data() for card in self.cards]
