"""Step 3: 执行匹配与导出 — 后台线程处理，所有目标表合并到单个宽表"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QFileDialog, QProgressBar
)
from PyQt6.QtCore import Qt, QObject, QThread, pyqtSignal

import sys
import os
import gc

from core.matcher import match_table


class MatchWorker(QObject):
    """后台线程：链式匹配多个目标表到同一张底表，合并为单个宽表"""
    finished = pyqtSignal(object, list)     # (combined DataFrame, stats list)
    error = pyqtSignal(str)
    warning = pyqtSignal(str)              # 行数膨胀等非致命警告

    def __init__(self, df_base, condition_cols, targets, keep_cols=None):
        super().__init__()
        self.df_base = df_base
        self.condition_cols = condition_cols
        self.targets = targets
        self.keep_cols = keep_cols or []
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            combined = self.df_base

            # 若用户指定了保留列，只保留条件列 + 指定保留列
            if self.keep_cols:
                keep_set = set(self.condition_cols) | set(self.keep_cols)
                drop_cols = [c for c in combined.columns if c not in keep_set]
                if drop_cols:
                    combined = combined.drop(columns=drop_cols)

            total = len(self.targets)
            stats = []
            added_columns = []

            for i, target in enumerate(self.targets):
                if self._cancelled:
                    return

                rows_before = len(combined)
                cols_before = set(combined.columns)
                combined = match_table(
                    combined,
                    self.condition_cols,
                    target['df'],
                    target['mapping'],
                    target['extract_cols'],
                    keep=target.get('keep', False),
                )
                cols_after = set(combined.columns)
                new_cols = list(cols_after - cols_before)

                fname = os.path.basename(target['file_path'])
                if new_cols:
                    non_null = combined[new_cols].notna().any(axis=1).sum()
                    stats.append(f"目标表 {i+1} ({fname}): 匹配 {non_null}/{len(combined)} 行")
                else:
                    stats.append(f"目标表 {i+1} ({fname}): 无新增列（提取列可能与底表或前表重名）")

                # 行数膨胀检测
                rows_after = len(combined)
                if rows_before > 0 and rows_after > rows_before * 2:
                    self.warning.emit(
                        f"目标表 {i+1} ({fname}): 结果行数从 {rows_before} 膨胀至 {rows_after} "
                        f"（{rows_after / rows_before:.1f} 倍），可能是目标表连接键存在大量重复值。"
                        f"建议返回上一步将去重策略改为「保留第一条」或「保留最后一条」。"
                    )

                added_columns.extend(new_cols)

            self.finished.emit(combined, stats)

        except Exception as e:
            self.error.emit(str(e))


class SaveWorker(QObject):
    """后台线程：写入结果文件（CSV 分块写入+真进度，Excel 不确定进度）"""
    progress = pyqtSignal(int, int)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, df, path):
        super().__init__()
        self.df = df
        self.path = path
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            ext = os.path.splitext(self.path)[1].lower()
            if ext == '.csv':
                self._save_csv()
            else:
                self._save_excel()
        except Exception as e:
            self.error.emit(str(e))

    def _save_csv(self):
        total_rows = len(self.df)
        chunk_size = 100000

        header = True
        mode = 'w'
        written = 0
        while written < total_rows:
            if self._cancelled:
                return
            end = min(written + chunk_size, total_rows)
            self.df.iloc[written:end].to_csv(
                self.path, index=False, encoding='utf-8-sig',
                mode=mode, header=header
            )
            written = end
            mode = 'a'
            header = False
            self.progress.emit(written, total_rows)

        self.finished.emit(self.path)

    def _save_excel(self):
        self.progress.emit(0, 0)
        if self._cancelled:
            return
        self.df.to_excel(self.path, index=False, engine='openpyxl')
        if not self._cancelled:
            self.finished.emit(self.path)


class Step3Match(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.df_base = None
        self.condition_cols = []
        self.targets = []
        self.result_df = None
        self._worker = None
        self._thread = None
        self._save_worker = None
        self._save_thread = None
        self._gen = 0  # 执行代数，用于丢弃过期回调
        self._running = False  # 匹配进行中锁
        self._saving = False   # 保存进行中锁

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)

        # 配置汇总
        summary_layout = QVBoxLayout()
        summary_title = QLabel("📋 配置汇总")
        summary_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #0f172a; padding-bottom: 4px;")
        summary_layout.addWidget(summary_title)
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setMaximumHeight(280)
        self.summary_text.setStyleSheet("""
            QTextEdit {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-left: 4px solid #3b82f6;
                border-radius: 10px;
                padding: 12px 16px;
                font-family: "Cascadia Code", "Fira Code", Consolas, "JetBrains Mono", monospace;
                font-size: 12px;
                color: #334155;
                line-height: 1.6;
            }
        """)
        summary_layout.addWidget(self.summary_text)
        layout.addLayout(summary_layout)

        # 执行 + 取消按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.match_btn = QPushButton("▶ 执行匹配")
        self.match_btn.setMinimumHeight(48)
        self.match_btn.setMinimumWidth(160)
        self.match_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 28px;
                font-size: 16px;
                font-weight: bold;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3b82f6, stop:1 #2563eb);
                border-radius: 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2563eb, stop:1 #1d4ed8);
            }
            QPushButton:pressed {
                background: #1e40af;
            }
            QPushButton:disabled {
                background: #cbd5e1;
                color: #94a3b8;
            }
        """)
        self.match_btn.clicked.connect(self._do_match)
        btn_row.addWidget(self.match_btn)

        self.cancel_btn = QPushButton("✕ 取消")
        self.cancel_btn.setMinimumHeight(48)
        self.cancel_btn.setMinimumWidth(120)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 12px 24px;
                font-size: 15px;
                font-weight: 600;
                background: #f1f5f9;
                color: #ef4444;
                border: 1px solid #fecaca;
                border-radius: 10px;
            }
            QPushButton:hover {
                background: #fee2e2;
            }
            QPushButton:pressed {
                background: #fecaca;
            }
        """)
        self.cancel_btn.clicked.connect(self._cancel)
        self.cancel_btn.setVisible(False)
        btn_row.addWidget(self.cancel_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        # 进度条
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setMinimumHeight(20)
        layout.addWidget(self.progress)

        # 警告展示
        self.warnings_text = QTextEdit()
        self.warnings_text.setReadOnly(True)
        self.warnings_text.setMaximumHeight(120)
        self.warnings_text.setStyleSheet("""
            QTextEdit {
                color: #c2410c;
                font-size: 12px;
                background: #fff7ed;
                border: 1px solid #fed7aa;
                border-radius: 10px;
                padding: 10px;
            }
        """)
        self.warnings_text.setVisible(False)
        layout.addWidget(self.warnings_text)

        # 结果统计
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("font-size: 14px; padding: 12px;")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setWordWrap(True)
        layout.addWidget(self.result_label)

        # 保存按钮
        self.save_btn = QPushButton("💾 保存结果")
        self.save_btn.setObjectName("success_btn")
        self.save_btn.setMinimumHeight(44)
        self.save_btn.setMinimumWidth(160)
        self.save_btn.setVisible(False)
        self.save_btn.clicked.connect(self._save_result)
        layout.addWidget(self.save_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addStretch()

    def set_config(self, df_base, condition_cols, targets, keep_cols=None):
        # 取消正在进行的匹配，防止旧 worker 持有新数据引用后崩溃
        if self._worker:
            self._worker.cancel()
            self._worker = None
        if self._thread and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(5000)
        self._thread = None

        # 释放上一次匹配产生的巨大结果 DataFrame
        if self.result_df is not None:
            self.result_df = None
            gc.collect()

        self.df_base = df_base
        self.condition_cols = condition_cols
        self.targets = targets
        self.keep_cols = keep_cols or []
        self.result_df = None

        lines = [f"底表: {len(df_base)} 行"]
        lines.append(f"条件列: {', '.join(condition_cols)}")
        lines.append(f"目标表数量: {len(targets)}")
        for i, t in enumerate(targets, 1):
            fname = os.path.basename(t['file_path'])
            lines.append(f"\n目标表 {i}: {fname}")
            lines.append(f"  列映射:")
            for k, v in t['mapping'].items():
                lines.append(f"    {k} → {v}")
            lines.append(f"  提取列: {', '.join(t['extract_cols'])}")
            keep_label = {'first': '保留第一条', 'last': '保留最后一条'}.get(t.get('keep'), '不去重')
            lines.append(f"  去重策略: {keep_label}")
        self.summary_text.setText('\n'.join(lines))

        self.result_label.setText("")
        self.warnings_text.clear()
        self.warnings_text.setVisible(False)
        self.save_btn.setVisible(False)
        self.progress.setVisible(False)
        self._running = False
        self._saving = False

    def _force_cleanup(self):
        """强制终止所有后台线程，用于窗口关闭时"""
        if self._worker:
            self._worker.cancel()
        if self._save_worker:
            self._save_worker.cancel()
        for th, timeout in ((self._thread, 3000), (self._save_thread, 3000)):
            if th and th.isRunning():
                th.quit()
                th.wait(timeout)
        self._thread = None
        self._worker = None
        self._save_thread = None
        self._save_worker = None
        self._running = False
        self._saving = False

    def _do_match(self):
        if self.df_base is None or not self.targets:
            return
        if self._running:
            return
        self._running = True

        # 递增代数，所有旧回调因 gen 不匹配会被忽略
        self._gen += 1
        gen = self._gen

        # 断开上一次 worker/thread 的所有信号连接
        if self._worker:
            try:
                self._worker.finished.disconnect()
            except Exception:
                pass
            try:
                self._worker.error.disconnect()
            except Exception:
                pass
            try:
                self._worker.warning.disconnect()
            except Exception:
                pass
            self._worker.cancel()
            self._worker.deleteLater()
            self._worker = None
        if self._thread:
            try:
                self._thread.started.disconnect()
            except Exception:
                pass
            try:
                self._thread.finished.disconnect()
            except Exception:
                pass
            if self._thread.isRunning():
                self._thread.quit()
                self._thread.wait(5000)
            self._thread.deleteLater()
            self._thread = None

        self.match_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.result_label.setText("正在匹配...")
        self.result_label.setStyleSheet("font-size: 14px; padding: 10px; color: #333;")

        self._thread = QThread()
        self._worker = MatchWorker(self.df_base, self.condition_cols, self.targets, self.keep_cols)
        self._worker.moveToThread(self._thread)

        # 用 lambda 捕获 gen，过期回调直接忽略
        self._worker.finished.connect(lambda df, s, g=gen: self._on_finished(df, s) if self._gen == g else None)
        self._worker.error.connect(lambda msg, g=gen: self._on_error(msg) if self._gen == g else None)
        self._worker.warning.connect(lambda msg, g=gen: self._on_warning(msg) if self._gen == g else None)
        self._thread.started.connect(self._worker.run)
        self._thread.finished.connect(lambda g=gen: self._on_thread_done(g))

        self._thread.start()

    def _cancel(self):
        if self._worker:
            self._worker.cancel()
        self._gen += 1  # 使旧 worker 的回调失效
        self._running = False
        self.match_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress.setVisible(False)
        self.result_label.setText("匹配已取消")
        self.result_label.setStyleSheet(
            "font-size: 14px; padding: 10px; color: #e65100;"
        )

    def _on_finished(self, combined_df, stats):
        self.result_df = combined_df
        self._running = False

        if stats:
            self.result_label.setText('\n'.join(stats))
        else:
            self.result_label.setText("匹配完成")
        self.result_label.setStyleSheet("font-size: 14px; padding: 10px; color: #2e7d32;")
        self.save_btn.setVisible(True)
        self.match_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)

    def _on_error(self, msg):
        self._running = False
        self.result_label.setText(f"匹配失败: {msg}")
        self.result_label.setStyleSheet("font-size: 14px; padding: 10px; color: #c62828;")
        self.match_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress.setVisible(False)

    def _on_warning(self, msg):
        self.warnings_text.setVisible(True)
        self.warnings_text.append(msg)

    def _on_thread_done(self, gen=0):
        # 只清理当前代的线程，忽略过期回调
        if gen != self._gen:
            return
        if self._thread:
            self._thread.deleteLater()
        self._thread = None
        self._worker = None

    def _save_result(self):
        if self.result_df is None:
            return
        if self._saving:
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "保存匹配结果", "匹配结果.csv",
            "CSV 文件 (*.csv);;Excel 文件 (*.xlsx)"
        )
        if not path:
            return

        self._saving = True
        self.progress.setVisible(True)
        self.save_btn.setEnabled(False)
        self.result_label.setText("正在保存...")

        self._save_thread = QThread()
        self._save_worker = SaveWorker(self.result_df, path)
        self._save_worker.moveToThread(self._save_thread)

        self._save_worker.progress.connect(self._on_save_progress)
        self._save_worker.finished.connect(self._on_save_finished)
        self._save_worker.error.connect(self._on_save_error)
        self._save_thread.started.connect(self._save_worker.run)
        self._save_thread.finished.connect(self._on_save_thread_done)

        self._save_thread.start()

    def _on_save_progress(self, current, total):
        if total == 0:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, total)
            self.progress.setValue(current)

    def _on_save_finished(self, path):
        self._saving = False
        self.progress.setVisible(False)
        self.save_btn.setEnabled(True)
        self.result_label.setText(f"已保存到: {path}")
        self.result_label.setStyleSheet("font-size: 14px; padding: 10px; color: #2e7d32;")

    def _on_save_error(self, msg):
        self._saving = False
        self.progress.setVisible(False)
        self.save_btn.setEnabled(True)
        self.result_label.setText(f"保存失败: {msg}")
        self.result_label.setStyleSheet("font-size: 14px; padding: 10px; color: #c62828;")

    def _on_save_thread_done(self):
        if self._save_thread:
            self._save_thread.deleteLater()
        self._save_thread = None
        self._save_worker = None
