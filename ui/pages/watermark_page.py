from datetime import datetime
import json
import sys
import os
import re
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QTextEdit, QFileDialog, QProgressBar, 
                               QGridLayout, QFrame, QApplication, QSplitter, QCheckBox,
                               QListWidget, QListWidgetItem, QComboBox, QTableWidget,
                               QTableWidgetItem, QHeaderView, QAbstractItemView)
from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QCursor

from features.watermark.renderer import BatchRenderer
from core.config import BatchConfig
from core.ps_controller import PSController
from ui.components import CardWidget, SectionTitle, CodeEditor, DropLineEdit, DropTableWidget

# 获取项目根目录
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class WorkerThread(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)
    finished_signal = Signal()
    error_signal = Signal(str)

    def __init__(self, tasks, raw_text, output_dir, naming_pattern, bg_path=None, is_multi_data=False, output_format="PNG"):
        super().__init__()
        self.tasks = tasks
        self.raw_text = raw_text
        self.output_dir = output_dir
        self.naming_pattern = naming_pattern
        self.bg_path = bg_path
        self.is_multi_data = is_multi_data
        self.output_format = output_format
        self.renderer = None

    def run(self):
        try:
            self.renderer = BatchRenderer()
            lines = [line.strip() for line in self.raw_text.split('\n') if line.strip()]
            if not lines:
                self.log_signal.emit("❌ 错误: 没有检测到有效的数据行")
                self.finished_signal.emit()
                return

            total_tasks = len(self.tasks)
            self.log_signal.emit(f"🚀 启动批量任务...")
            
            for p_idx, task in enumerate(self.tasks, start=1):
                psd_path = task['path']
                psd_name = os.path.basename(psd_path)
                self.log_signal.emit(f"\n💠 [{p_idx}/{len(self.tasks)}] {psd_name}")
                
                config = BatchConfig(
                    psd_path=psd_path, 
                    bg_path=self.bg_path, 
                    raw_text=self.raw_text, # 传递全部文本
                    output_dir=self.output_dir, 
                    naming_pattern=self.naming_pattern,
                    output_format=self.output_format, 
                    is_tiling=task['is_tiling'],
                    keep_ratio=task['keep_ratio'], 
                    tiling_width=task['tw'], 
                    tiling_height=task['th'],
                    is_multi_data=self.is_multi_data
                )
                
                # 调用批量处理（由 renderer 内部处理单行或多行联排逻辑）
                self.renderer.process_batch_jobs(config, progress_callback=self.progress_signal.emit, log_callback=self.log_signal.emit)

            self.log_signal.emit(f"\n✅ 全部任务已完成！")
            self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(str(e))


class WatermarkPage(QWidget):
    def __init__(self, theme_manager):
        super().__init__()
        self.theme_manager = theme_manager
        self.c = theme_manager.get_colors()
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(12)

        # --- Header ---
        header_v = QVBoxLayout()
        title = QLabel("批量出图")
        title.setStyleSheet("font-size: 26px; font-weight: bold; color: #1e293b;")
        subtitle = QLabel("使用Photoshop实现批量出图")
        subtitle.setStyleSheet(f"font-size: 13px; color: {self.c['text_muted']}; margin-bottom: 10px;")
        header_v.addWidget(title)
        header_v.addWidget(subtitle)
        
        header_h = QHBoxLayout()
        header_h.addLayout(header_v)
        header_h.addStretch()
        # 顶部状态显示
        self.status_dot = QLabel("● 就绪")
        self.status_dot.setStyleSheet(f"color: {self.c['status_ready']}; font-weight: bold; font-size: 12px;")
        header_h.addWidget(self.status_dot, alignment=Qt.AlignTop)
        main_layout.addLayout(header_h)

        # --- Config Rows ---
        def create_row(label_text):
            row = QHBoxLayout()
            lbl = QLabel(label_text)
            lbl.setFixedWidth(80)
            lbl.setStyleSheet("font-size: 14px; color: #334155;")
            row.addWidget(lbl)
            return row

        # Row 1: 剪贴板监控
        row1 = create_row("快捷操作:")
        self.clipboard_check = QCheckBox("监控剪切板")
        row1.addWidget(self.clipboard_check)
        row1.addStretch()
        main_layout.addLayout(row1)

        # Row 2: 命名规则
        row2 = create_row("命名规则:")
        self.naming_prefix = QLineEdit(); self.naming_prefix.setPlaceholderText("前缀")
        self.naming_prefix.setFixedWidth(120)
        row2.addWidget(self.naming_prefix)
        
        self.naming_var1 = QComboBox(); self.naming_var1.addItems(["无", "{data}", "{en}", "{num}"])
        self.naming_var1.setFixedWidth(100)
        row2.addWidget(self.naming_var1)
        
        self.naming_mid = QLineEdit(); self.naming_mid.setPlaceholderText("后缀文字")
        self.naming_mid.setFixedWidth(120)
        row2.addWidget(self.naming_mid)
        
        self.format_combo = QComboBox(); self.format_combo.addItems(["PNG", "JPG"])
        self.format_combo.setFixedWidth(80)
        row2.addWidget(self.format_combo)
        
        self.naming_preview = QLabel("预览: ...")
        self.naming_preview.setStyleSheet(f"color: {self.c['text_muted']}; font-style: italic; font-size: 11px;")
        row2.addWidget(self.naming_preview)
        row2.addStretch()
        main_layout.addLayout(row2)

        # Row 3: 输出保存位置 (新增)
        row3 = create_row("输出路径:")
        self.out_input = QLineEdit()
        self.out_input.setPlaceholderText("输出保存目录...")
        row3.addWidget(self.out_input)
        btn_out = QPushButton("选择")
        btn_out.setFixedSize(70, 36)
        btn_out.clicked.connect(self.browse_folder)
        row3.addWidget(btn_out)
        main_layout.addLayout(row3)

        # Row 4: 数据输入
        row4 = create_row("数据输入:")
        self.data_input = CodeEditor(self.c)
        self.data_input.setPlaceholderText("每行一组数据...")
        self.data_input.setMaximumHeight(60) # 进一步压缩
        row4.addWidget(self.data_input)
        main_layout.addLayout(row4)

        # Row 5: 底图/背景
        row_bg = create_row("底图路径:")
        self.bg_input = QLineEdit()
        self.bg_input.setPlaceholderText("选择底图 (可选，将作为最终背景)...")
        row_bg.addWidget(self.bg_input)
        btn_bg = QPushButton("选择")
        btn_bg.setFixedSize(70, 36)
        btn_bg.clicked.connect(lambda: self.browse_file(self.bg_input, "Images (*.jpg *.png *.jpeg)"))
        row_bg.addWidget(btn_bg)
        main_layout.addLayout(row_bg)

        # Row 6: 平铺参数
        row6 = create_row("平铺参数:")
        self.tw_input = QLineEdit("2000"); self.tw_input.setFixedWidth(80); self.tw_input.setAlignment(Qt.AlignCenter)
        self.th_input = QLineEdit("2000"); self.th_input.setFixedWidth(80); self.th_input.setAlignment(Qt.AlignCenter)
        row6.addWidget(self.tw_input); row6.addWidget(self.th_input)
        
        self.check_ratio_global = QCheckBox("保持比例")
        self.check_tiling_global = QCheckBox("开启平铺")
        self.check_multi_data = QCheckBox("多行联排")
        self.check_multi_data.setToolTip("开启后，平铺时每块将使用不同的数据行，而不是重复同一行")
        
        row6.addWidget(self.check_ratio_global); row6.addWidget(self.check_tiling_global); row6.addWidget(self.check_multi_data)
        row6.addStretch()
        main_layout.addLayout(row6)

        # Row 6: 载入与执行 (主操作区)
        row6 = QHBoxLayout()
        row6.setContentsMargins(0, 5, 0, 5)
        btn_load = QPushButton("载入当前文档")
        btn_load.setObjectName("PrimaryButton")
        btn_load.setFixedSize(120, 36)
        btn_load.clicked.connect(self.load_active_psd)
        
        btn_add = QPushButton("添加PSD/文件夹") # 新增功能
        btn_add.setObjectName("PrimaryDarkButton") # 使用新的深青色按钮样式
        btn_add.setFixedSize(140, 36) # 稍微加宽以确保文字不换行
        btn_add.clicked.connect(self.add_psd_multi)
        
        self.btn_start = QPushButton("开始处理任务")
        self.btn_start.setObjectName("PrimaryButton")
        self.btn_start.setFixedSize(120, 36)
        self.btn_start.clicked.connect(self.start_process)
        
        row6.addWidget(btn_load)
        row6.addWidget(btn_add)
        row6.addWidget(self.btn_start)
        row6.addStretch()
        main_layout.addLayout(row6)

        # --- Table Area ---
        self.psd_table = DropTableWidget(0, 6)
        self.psd_table.setShowGrid(False)
        self.psd_table.files_dropped.connect(self.on_psd_files_dropped)
        self.psd_table.setHorizontalHeaderLabels(["启用", "文件路径", "是否平铺", "是否横纵比", "平铺宽度", "平铺高度"])
        self.psd_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.psd_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.psd_table.setFocusPolicy(Qt.NoFocus)
        
        # 定制列宽 - 适当调整以确保复选框不被截断
        self.psd_table.setColumnWidth(0, 60)
        self.psd_table.setColumnWidth(2, 90)
        self.psd_table.setColumnWidth(3, 90)
        self.psd_table.setColumnWidth(4, 90)
        self.psd_table.setColumnWidth(5, 90)
        
        main_layout.addWidget(self.psd_table)

        # Progress & Log
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar { border: none; background-color: #f1f5f9; border-radius: 4px; }
            QProgressBar::chunk { background-color: #10b981; border-radius: 4px; }
        """)
        main_layout.addWidget(self.progress_bar)
        
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setFixedHeight(120)
        self.log_output.setStyleSheet("""
            QTextEdit {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                color: #475569;
                font-family: 'Consolas', monospace;
                font-size: 11px;
            }
        """)
        main_layout.addWidget(self.log_output)

        # Connections & Init
        self.setup_shortcuts()
        self.load_config()
        self.naming_prefix.textChanged.connect(self.update_naming_preview)
        self.naming_mid.textChanged.connect(self.update_naming_preview)
        self.update_naming_preview()

    def setup_shortcuts(self):
        from PySide6.QtGui import QShortcut, QKeySequence
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self.start_process)

    def add_psd_template(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "选择 PSD", "", "Photoshop Files (*.psd *.psb)")
        if paths: self.on_psd_files_dropped(paths)

    def add_psd_to_table(self, path, is_tiling=False, keep_ratio=True, tw=2000, th=2000, checked=True):
        row = self.psd_table.rowCount(); self.psd_table.insertRow(row)
        self.psd_table.setRowHeight(row, 50) # 设置行高
        
        # 1. 启用 (复选框，确保居中)
        cb = QCheckBox(); cb.setChecked(checked)
        # 移除外边距以防止截断
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.addWidget(cb)
        lay.setAlignment(Qt.AlignCenter)
        lay.setContentsMargins(0,0,0,0) 
        self.psd_table.setCellWidget(row, 0, container)
        
        # 2. 文件路径
        item = QTableWidgetItem(os.path.basename(path))
        item.setData(Qt.UserRole, path)
        item.setToolTip(path)
        self.psd_table.setItem(row, 1, item)
        
        # 3. 是否平铺
        t_cb = QCheckBox("是" if is_tiling else "否")
        t_cb.setChecked(is_tiling)
        t_cb.stateChanged.connect(lambda s, b=t_cb: b.setText("是" if s == 2 else "否"))
        self.psd_table.setCellWidget(row, 2, self._wrap_center(t_cb))
        
        # 4. 是否横纵比
        r_cb = QCheckBox("是" if keep_ratio else "否")
        r_cb.setChecked(keep_ratio)
        r_cb.stateChanged.connect(lambda s, b=r_cb: b.setText("是" if s == 2 else "否"))
        self.psd_table.setCellWidget(row, 3, self._wrap_center(r_cb))
        
        # 5. 平铺宽度
        self.psd_table.setCellWidget(row, 4, self._styled_input(str(tw), with_padding=True))
        
        # 6. 平铺高度
        self.psd_table.setCellWidget(row, 5, self._styled_input(str(th), with_padding=True))

    def _wrap_center(self, w):
        c = QWidget(); l = QHBoxLayout(c); l.addWidget(w); l.setAlignment(Qt.AlignCenter); l.setContentsMargins(5,2,5,2); return c
    def _styled_input(self, text, with_padding=False):
        e = QLineEdit(text); e.setAlignment(Qt.AlignCenter); e.setFixedWidth(80)
        if with_padding: return self._wrap_center(e)
        return e

    def on_psd_files_dropped(self, paths):
        for p in paths: self.add_psd_to_table(p)
        # 已添加提示通过状态点显示
        self.status_dot.setText(f"● 已添加 {len(paths)} 个模板")
        self.status_dot.setStyleSheet(f"color: {self.c['accent']}; font-weight: bold;")

    def browse_folder(self):
        p = QFileDialog.getExistingDirectory(self, "选择输出保存位置")
        if p: self.out_input.setText(p)

    def add_psd_multi(self):
        # 兼容参考图：既可以选文件也可以选文件夹
        # 我们分两步：选择文件，或者如果是专门的按钮，我们可以弹出一个选择框？
        # 简化处理：弹出一个让用户选择“添加文件”还是“添加文件夹”的对话框，或者直接调用 getOpenFileNames
        paths, _ = QFileDialog.getOpenFileNames(self, "添加 PSD 文件", "", "Photoshop Files (*.psd *.psb)")
        if paths: self.on_psd_files_dropped(paths)
        
        # 如果用户想加文件夹，提示他们还可以直接拖入
        self.status_dot.setText("● 提示: 也可以直接拖入文件夹")

    def browse_file(self, edit, flt):
        p, _ = QFileDialog.getOpenFileName(self, "选择", "", flt)
        if p: edit.setText(p)

    def load_active_psd(self):
        try:
            p = PSController().get_active_document_path()
            if p: self.add_psd_to_table(p)
        except: pass

    def remove_selected_psd(self):
        for r in sorted(set(i.row() for i in self.psd_table.selectedIndexes()), reverse=True): self.psd_table.removeRow(r)

    def start_process(self):
        tasks = []
        for r in range(self.psd_table.rowCount()):
            if self.psd_table.cellWidget(r, 0).findChild(QCheckBox).isChecked():
                tasks.append({
                    "path": self.psd_table.item(r, 1).data(Qt.UserRole),
                    "is_tiling": self.psd_table.cellWidget(r, 2).findChild(QCheckBox).isChecked(),
                    "keep_ratio": self.psd_table.cellWidget(r, 3).findChild(QCheckBox).isChecked(),
                    "tw": int(self.psd_table.cellWidget(r, 4).findChild(QLineEdit).text() or 2000),
                    "th": int(self.psd_table.cellWidget(r, 5).findChild(QLineEdit).text() or 2000)
                })
        if not tasks: return
        
        # 获取输出路径，如果为空则使用默认
        output_dir = self.out_input.text() or os.path.join(project_root, "output")
        if not os.path.exists(output_dir):
            try: os.makedirs(output_dir)
            except: pass
            
        self.btn_start.setEnabled(False); self.progress_bar.setValue(0)
        self.status_dot.setText("● 渲染中...")
        self.status_dot.setStyleSheet(f"color: {self.c['accent']}; font-weight: bold;")
        
        bg_path = self.bg_input.text() if self.bg_input.text() else None
        is_multi = self.check_multi_data.isChecked()
        
        self.worker = WorkerThread(
            tasks, 
            self.data_input.toPlainText(), 
            output_dir, 
            self.get_naming_pattern(),
            bg_path=bg_path,
            is_multi_data=is_multi,
            output_format=self.format_combo.currentText()
        )
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.log_signal.connect(self.append_log) 
        self.worker.finished_signal.connect(self.on_finished); self.worker.start()

    def append_log(self, text):
        self.log_output.append(text)
        # 自动滚动到底部
        self.log_output.verticalScrollBar().setValue(self.log_output.verticalScrollBar().maximum())

    def on_finished(self): 
        self.btn_start.setEnabled(True)
        self.status_dot.setText("● 完成")
        self.status_dot.setStyleSheet(f"color: {self.c['status_ready']}; font-weight: bold;")

    def get_naming_pattern(self):
        return (self.naming_prefix.text() + "_" + self.naming_mid.text() + "_{i}." + self.format_combo.currentText().lower()).replace("__", "_")
    def update_naming_preview(self): self.naming_preview.setText(f"预览: {self.get_naming_pattern().replace('{i}', '001')}")
    def setup_clipboard_monitor(self):
        self.cb = QApplication.clipboard(); self.cb.dataChanged.connect(self.on_cb_changed)
    def on_cb_changed(self):
        if self.clipboard_check.isChecked():
            t = self.cb.text().strip()
            if t: self.data_input.setText(t); self.start_process()

    def load_config(self):
        p = os.path.join(project_root, "config.json")
        if not os.path.exists(p): return
        try:
            with open(p, 'r', encoding='utf-8') as f:
                d = json.load(f)
            self.out_input.setText(d.get('output_dir', ''))
            self.naming_prefix.setText(d.get('naming_prefix', ''))
            self.naming_mid.setText(d.get('naming_mid', ''))
            self.psd_table.setRowCount(0)
            for row in d.get("psd_table_data", []):
                self.add_psd_to_table(row["path"], is_tiling=row.get("is_tiling"), checked=row.get("checked", True))
        except: pass

    def save_config(self):
        p = os.path.join(project_root, "config.json")
        try:
            # Need to get table data
            table_data = []
            for r in range(self.psd_table.rowCount()):
                table_data.append({
                    "path": self.psd_table.item(r, 1).data(Qt.UserRole),
                    "checked": self.psd_table.cellWidget(r, 0).findChild(QCheckBox).isChecked(),
                    "is_tiling": self.psd_table.cellWidget(r, 2).findChild(QCheckBox).isChecked()
                })
            d = {
                'output_dir': self.out_input.text(),
                'naming_prefix': self.naming_prefix.text(),
                'naming_mid': self.naming_mid.text(),
                'psd_table_data': table_data
            }
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(d, f, indent=4, ensure_ascii=False)
        except: pass

    def closeEvent(self, event):
        self.save_config()
        event.accept()
