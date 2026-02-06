import sys
import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QListWidget, QComboBox, QSpinBox, 
                               QCheckBox, QGroupBox, QFormLayout, QFileDialog, 
                               QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
                               QGridLayout, QFrame, QAbstractItemView, QSizePolicy)
from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QPainter, QPen, QColor, QFont

from features.renamer.renamer_logic import BatchRenamer
from ui.components import CardWidget, SectionTitle, DropTableWidget


class RenamerPage(QWidget):
    def __init__(self, theme_manager):
        super().__init__()
        self.theme_manager = theme_manager
        self.c = theme_manager.get_colors()
        self.files = []
        self.preview_map = {}
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Header
        header = QHBoxLayout()
        title = QLabel("批量重命名")
        title.setStyleSheet("font-size: 22px; font-weight: 800;")
        header.addWidget(title)
        header.addStretch()
        
        btn_add = QPushButton("+ 添加文件"); btn_add.clicked.connect(self.add_files_dialog)
        btn_folder = QPushButton("📁 文件夹"); btn_folder.clicked.connect(self.add_folder_dialog)
        btn_clear = QPushButton("清空"); btn_clear.clicked.connect(self.clear_list)
        header.addWidget(btn_add); header.addWidget(btn_folder); header.addWidget(btn_clear)
        layout.addLayout(header)

        content = QHBoxLayout()
        
        # Table Card
        table_card = CardWidget(self.c)
        table_card.layout.addWidget(SectionTitle("文件列表", self.c))
        self.table = DropTableWidget(0, 2) # Use centralized component
        self.table.setHorizontalHeaderLabels(["原文件名", "新文件名预览"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.files_dropped.connect(self.handle_dropped_files)
        table_card.layout.addWidget(self.table)
        content.addWidget(table_card, stretch=2)

        # Settings Card
        settings_card = CardWidget(self.c)
        self.s_lay = settings_card.layout
        self.s_lay.addWidget(SectionTitle("重命名规则", self.c))
        
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["序列化", "模板", "智能清理", "大小写", "扩展名"])
        self.combo_mode.currentIndexChanged.connect(self.update_settings_ui)
        self.s_lay.addWidget(self.combo_mode)

        self.dynamic_area = QWidget()
        self.dynamic_layout = QFormLayout(self.dynamic_area)
        self.s_lay.addWidget(self.dynamic_area)
        
        self.s_lay.addStretch()
        
        self.btn_preview = QPushButton("生成预览"); self.btn_preview.clicked.connect(self.generate_preview)
        self.btn_execute = QPushButton("执行重命名"); self.btn_execute.setObjectName("PrimaryButton"); self.btn_execute.setFixedHeight(45)
        self.btn_execute.clicked.connect(self.execute_rename)
        self.s_lay.addWidget(self.btn_preview)
        self.s_lay.addWidget(self.btn_execute)
        
        content.addWidget(settings_card, stretch=1)
        layout.addLayout(content)
        self.update_settings_ui()

    def update_settings_ui(self):
        while self.dynamic_layout.count():
            item = self.dynamic_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        
        mode = self.combo_mode.currentText()
        if mode == "序列化":
            self.input_prefix = QLineEdit(); self.spin_start = QSpinBox(); self.spin_start.setRange(1, 999999)
            self.dynamic_layout.addRow("前缀:", self.input_prefix)
            self.dynamic_layout.addRow("起始:", self.spin_start)
        elif mode == "模板":
            self.input_template = QLineEdit(); self.input_template.setText("{original}_{counter:3}")
            self.dynamic_layout.addRow("格式:", self.input_template)
        elif mode == "智能清理":
            self.chk_spaces = QCheckBox("移除空格"); self.chk_digits = QCheckBox("移除数字")
            self.dynamic_layout.addRow(self.chk_spaces)
            self.dynamic_layout.addRow(self.chk_digits)
        elif mode == "大小写":
            self.combo_case = QComboBox(); self.combo_case.addItems(["小写", "大写", "首字母大写"])
            self.dynamic_layout.addRow("转换:", self.combo_case)
        elif mode == "扩展名":
            self.input_ext = QLineEdit(); self.input_ext.setPlaceholderText(".jpg")
            self.dynamic_layout.addRow("新后缀:", self.input_ext)

    def add_files_dialog(self):
        ps, _ = QFileDialog.getOpenFileNames(self, "选择文件")
        if ps: self.add_files(ps)

    def add_folder_dialog(self):
        f = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if f:
            ps = [os.path.join(r, fn) for r, _, fns in os.walk(f) for fn in fns]
            self.add_files(ps)

    def handle_dropped_files(self, ps):
        final = []
        for p in ps:
            if os.path.isfile(p): final.append(p)
            else: final.extend([os.path.join(r, fn) for r, _, fns in os.walk(p) for fn in fns])
        self.add_files(final)

    def add_files(self, ps):
        self.files = list(set(self.files + ps))
        self.refresh_table()

    def clear_list(self): self.files = []; self.table.setRowCount(0); self.preview_map = {}

    def refresh_table(self):
        self.table.setRowCount(len(self.files))
        for i, p in enumerate(self.files):
            self.table.setItem(i, 0, QTableWidgetItem(os.path.basename(p)))
            self.table.setItem(i, 1, QTableWidgetItem(""))

    def generate_preview(self):
        if not self.files: return
        mode = self.combo_mode.currentText()
        if mode == "序列化":
            self.preview_map = BatchRenamer.rename_sequential(self.files, prefix=self.input_prefix.text(), start=self.spin_start.value())
        elif mode == "模板":
            self.preview_map = BatchRenamer.rename_template(self.files, template=self.input_template.text())
        elif mode == "智能清理":
            self.preview_map = BatchRenamer.rename_cleanup(self.files, remove_spaces=self.chk_spaces.isChecked(), remove_digits=self.chk_digits.isChecked())
        elif mode == "大小写":
            ct = "lower"; t = self.combo_case.currentText()
            if t == "大写": ct = "upper"
            elif t == "首字母大写": ct = "title"
            self.preview_map = BatchRenamer.rename_case(self.files, ct)
        elif mode == "扩展名":
            self.preview_map = BatchRenamer.rename_extension(self.files, new_ext=self.input_ext.text())
        
        for i, p in enumerate(self.files):
            new = self.preview_map.get(p)
            if new:
                item = QTableWidgetItem(os.path.basename(new))
                if os.path.basename(p) != os.path.basename(new): item.setForeground(QColor(self.c['accent']))
                self.table.setItem(i, 1, item)

    def execute_rename(self):
        if not self.preview_map: return
        if QMessageBox.question(self, "确认", f"确定重命名 {len(self.preview_map)} 个文件？") == QMessageBox.Yes:
            BatchRenamer.execute_rename(self.preview_map)
            self.clear_list(); QMessageBox.information(self, "成功", "重命名已完成")
