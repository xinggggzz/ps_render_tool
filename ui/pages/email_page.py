import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QTableWidget, QHeaderView, QCheckBox, 
                               QFileDialog, QAbstractItemView, QFrame, QMessageBox, 
                               QTableWidgetItem, QComboBox, QSpinBox)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QIcon
from features.email.email_sender import EmailManager, EmailSendWorker

class DropLineEdit(QLineEdit):
    def __init__(self, parent=None, extensions=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.extensions = [ext.lower() for ext in extensions] if extensions else []

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls(): event.acceptProposedAction()
    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                p = url.toLocalFile()
                if (os.path.isdir(p) and not self.extensions) or (os.path.isfile(p) and p.lower().endswith(tuple(self.extensions))):
                    self.setText(p); event.acceptProposedAction(); return

class EmailPage(QWidget):
    def __init__(self, theme_manager):
        super().__init__()
        self.theme_manager = theme_manager
        self.c = theme_manager.get_colors()
        self.manager = EmailManager()
        self.worker = None
        self.default_body = "这是您的图片附件，请查收。"
        
        # 启用拖拽支持
        self.setAcceptDrops(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # --- Header ---
        header = QHBoxLayout()
        title_v = QVBoxLayout()
        title_label = QLabel("邮箱发图")
        title_label.setStyleSheet(f"font-size: 26px; font-weight: bold; color: {self.c['text_primary']};")
        title_v.addWidget(title_label)
        
        subtitle = QLabel("批量发送至指定 QQ 邮箱（附件 ≤ 50MB，单次上限 50 封） | 💡 推荐优先使用 QQ 邮箱发信，配置最简且成功率最高。")
        subtitle.setStyleSheet(f"color: {self.c['text_muted']}; font-size: 13px;")
        title_v.addWidget(subtitle)
        header.addLayout(title_v)
        
        header.addStretch()
        layout.addLayout(header)

        # --- Config Area ---
        cfg_box = QFrame()
        cfg_box.setObjectName("ConfigCard")
        cfg_box.setStyleSheet(f"#ConfigCard {{ background: {self.c['bg_main']}; border: 1px solid {self.c['border']}; border-radius: 12px; }}")
        cfg_lay = QVBoxLayout(cfg_box)
        cfg_lay.setContentsMargins(20, 20, 20, 20); cfg_lay.setSpacing(12)

        # Row 1: 发送目录
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("发送目录:", minimumWidth=70))
        self.input_dir = DropLineEdit()
        self.input_dir.textChanged.connect(self.sync_folder_files) 
        row1.addWidget(self.input_dir)
        btn_sel = QPushButton("选择"); btn_sel.setFixedSize(70, 32); btn_sel.setObjectName("PrimaryButton")
        btn_sel.clicked.connect(self._select_dir)
        btn_open = QPushButton("打开"); btn_open.setFixedSize(70, 32); btn_open.setObjectName("PrimaryButton")
        btn_open.clicked.connect(lambda: os.startfile(self.input_dir.text()) if os.path.exists(self.input_dir.text()) else None)
        row1.addWidget(btn_sel); row1.addWidget(btn_open)
        cfg_lay.addLayout(row1)
        
        # Row 2: 文本文件
        self.input_text_file = QLineEdit()
        row2 = QHBoxLayout(); row2.addWidget(QLabel("文本文件:", minimumWidth=70))
        row2.addWidget(self.input_text_file)
        self.input_text_file.setPlaceholderText("邮箱----内容 映射文件")
        self.input_text_file.textChanged.connect(self.refresh_table_data)
        btn_sel_t = QPushButton("选择"); btn_sel_t.setFixedSize(70, 32); btn_sel_t.setObjectName("PrimaryButton")
        btn_sel_t.clicked.connect(lambda: self._select_file(self.input_text_file))
        row2.addWidget(btn_sel_t)
        cfg_lay.addLayout(row2)

        # Row 3: 邮箱账号 & 策略
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("邮箱账号:", minimumWidth=70))
        self.combo_accounts = QComboBox(); self.combo_accounts.setEditable(True); self.combo_accounts.setMinimumWidth(200)
        row3.addWidget(self.combo_accounts)
        
        tip_label = QLabel("(建议使用 QQ 邮箱)")
        tip_label.setStyleSheet("color: #f59e0b; font-weight: bold; font-size: 12px;")
        row3.addWidget(tip_label)
        
        row3.addSpacing(15); row3.addWidget(QLabel("账号策略:"))
        self.combo_strategy = QComboBox(); self.combo_strategy.addItems(["固定账号发送", "轮询账号发送"]); self.combo_strategy.setFixedWidth(120)
        row3.addWidget(self.combo_strategy)
        btn_add = QPushButton("添加账号"); btn_add.setObjectName("PrimaryDarkButton"); btn_add.setFixedSize(80, 32); btn_add.clicked.connect(self.on_add_account)
        btn_del = QPushButton("删除账号"); btn_del.setObjectName("PrimaryDarkButton"); btn_del.setFixedSize(80, 32); btn_del.clicked.connect(self.on_remove_account)
        row3.addWidget(btn_add); row3.addWidget(btn_del)
        cfg_lay.addLayout(row3)

        # Row 4: 邮件标题 & 目标邮箱
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("邮件标题:", minimumWidth=70))
        self.input_subject = QLineEdit("图片回传")
        row4.addWidget(self.input_subject)
        row4.addSpacing(15); row4.addWidget(QLabel("目标邮箱:", minimumWidth=60))
        self.input_target = QLineEdit(); self.input_target.setPlaceholderText("多个邮箱用分号分隔")
        self.input_target.textChanged.connect(self.refresh_table_data)
        row4.addWidget(self.input_target)
        cfg_lay.addLayout(row4)

        # Row 5: 按钮区域 (清空按钮放这里)
        row5 = QHBoxLayout()
        btn_body = QPushButton("设置文本内容"); btn_body.clicked.connect(self.on_set_body_clicked)
        btn_body.setCursor(Qt.PointingHandCursor); btn_body.setStyleSheet(f"color: {self.c['text_muted']}; text-decoration: underline; border: none;")
        row5.addWidget(btn_body); row5.addSpacing(20)
        
        btn_clear_sel = QPushButton("清空所选"); btn_clear_sel.setFixedSize(90, 32); btn_clear_sel.setObjectName("PrimaryDarkButton")
        btn_clear_sel.clicked.connect(self.clear_selected_files)
        btn_clear_all = QPushButton("清空全部"); btn_clear_all.setFixedSize(90, 32); btn_clear_all.setObjectName("PrimaryDarkButton")
        btn_clear_all.clicked.connect(self.clear_all_files)
        row5.addWidget(btn_clear_sel); row5.addWidget(btn_clear_all)
        
        row5.addStretch()
        row5.addWidget(QLabel("模式:")); self.combo_mode = QComboBox(); self.combo_mode.addItems(["图文", "仅附件"]); row5.addWidget(self.combo_mode)
        row5.addSpacing(15); row5.addWidget(QLabel("间隔:"))
        self.spin_interval = QSpinBox(); self.spin_interval.setSuffix("s"); self.spin_interval.setValue(5); row5.addWidget(self.spin_interval)
        cfg_lay.addLayout(row5)

        # Row 6: 端口 & 执行
        row6 = QHBoxLayout()
        row6.addWidget(QLabel("附件过大:")); self.combo_large = QComboBox(); self.combo_large.addItems(["不处理", "自动打包", "跳过"]); row6.addWidget(self.combo_large)
        row6.addSpacing(15); row6.addWidget(QLabel("端口:")); self.combo_port = QComboBox(); self.combo_port.addItems(["SSL", "TLS", "25"]); row6.addWidget(self.combo_port)
        row6.addStretch()
        self.check_auto_del = QCheckBox("自动删除"); row6.addWidget(self.check_auto_del)
        self.btn_send = QPushButton(" 开始发送任务 "); self.btn_send.setObjectName("PrimaryButton"); self.btn_send.setFixedSize(130, 38)
        self.btn_send.clicked.connect(self.on_start_send)
        row6.addWidget(self.btn_send)
        cfg_lay.addLayout(row6)

        layout.addWidget(cfg_box)

        # --- Table ---
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["选择", "序号", "文件名", "目标邮箱", "发件账号", "状态"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 50); self.table.setColumnWidth(1, 50)
        self.table.verticalHeader().setVisible(False); self.table.setShowGrid(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setStyleSheet(f"QTableWidget {{ border: none; background: transparent; outline: none; }}")
        layout.addWidget(self.table)

    def _select_dir(self):
        p = QFileDialog.getExistingDirectory(self, "选择目录", self.input_dir.text())
        if p: self.input_dir.setText(p)

    def _select_file(self, edit):
        p, _ = QFileDialog.getOpenFileName(self, "选择文件", "", "Text Files (*.txt)")
        if p: edit.setText(p)

    def _get_target_data(self):
        """获取当前配置下的所有目标邮箱"""
        mapping = {}
        if os.path.exists(self.input_text_file.text()):
            try:
                with open(self.input_text_file.text(), 'r', encoding='utf-8') as f:
                    for line in f:
                        if "----" in line:
                            k, v = line.strip().split("----", 1)
                            mapping[k.strip()] = v.strip()
            except: pass
        
        targets = list(mapping.keys())
        if not targets:
            manual = self.input_target.text().replace("；", ";").split(";")
            targets = [t.strip() for t in manual if t.strip() and "@" in t]
        return mapping, targets

    def sync_folder_files(self):
        """实时同步文件夹里的文件：清空并重新扫描"""
        directory = self.input_dir.text()
        if not os.path.exists(directory) or not os.path.isdir(directory):
            return
        files = self.manager.scan_files(directory)
        self._add_files_to_list(files, clear_first=True)

    def refresh_table_data(self):
        """根据配置刷新已有文件的目标邮箱等信息"""
        mapping, targets = self._get_target_data()
        for r in range(self.table.rowCount()):
            target = targets[r % len(targets)] if targets else "请填写目标邮箱"
            self.table.setItem(r, 3, QTableWidgetItem(target))

    def _add_files_to_list(self, file_paths, clear_first=False):
        """将文件列表加入队列"""
        if clear_first:
            self.table.setRowCount(0)
            
        existing_paths = set()
        for r in range(self.table.rowCount()):
            existing_paths.add(self.table.item(r, 2).data(Qt.UserRole))

        mapping, targets = self._get_target_data()

        for f in file_paths:
            if f in existing_paths: continue
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 1. 选择框
            cb = QCheckBox(); cb.setChecked(True)
            container = QWidget(); lay = QHBoxLayout(container); lay.addWidget(cb); lay.setAlignment(Qt.AlignCenter); lay.setContentsMargins(0,0,0,0)
            self.table.setCellWidget(row, 0, container)
            # 2. 序号
            self.table.setItem(row, 1, QTableWidgetItem(str(row + 1)))
            # 3. 文件名
            fname_item = QTableWidgetItem(os.path.basename(f)); fname_item.setData(Qt.UserRole, f)
            self.table.setItem(row, 2, fname_item)
            # 4. 目标邮箱
            target = targets[row % len(targets)] if targets else "请填写目标邮箱"
            self.table.setItem(row, 3, QTableWidgetItem(target))
            # 5. 发件账号
            self.table.setItem(row, 4, QTableWidgetItem("待分配"))
            # 6. 状态
            self.table.setItem(row, 5, QTableWidgetItem("就绪"))

    def clear_all_files(self):
        self.table.setRowCount(0)

    def clear_selected_files(self):
        for r in reversed(range(self.table.rowCount())):
            cb = self.table.cellWidget(r, 0).findChild(QCheckBox)
            if cb and cb.isChecked():
                self.table.removeRow(r)
        # 刷新序号
        for r in range(self.table.rowCount()):
            self.table.setItem(r, 1, QTableWidgetItem(str(r + 1)))

    def on_add_account(self):
        from PySide6.QtWidgets import QInputDialog
        email = self.combo_accounts.currentText()
        if "@" not in email:
            QMessageBox.warning(self, "错误", "请输入有效邮箱地址")
            return
        pwd, ok = QInputDialog.getText(self, "授权码", f"输入 {email} 的授权码:", QLineEdit.Password)
        if ok and pwd:
            self.manager.add_account(email, pwd)
            if self.combo_accounts.findText(email) == -1: self.combo_accounts.addItem(email)
            QMessageBox.information(self, "成功", f"账号 {email} 已成功添加至待选列表")

    def on_remove_account(self):
        e = self.combo_accounts.currentText()
        if e: 
            self.manager.remove_account(e)
            self.combo_accounts.removeItem(self.combo_accounts.currentIndex())
            QMessageBox.information(self, "成功", f"账号 {e} 已移除")

    def on_start_send(self):
        accounts = self.manager.get_active_accounts()
        if not accounts:
            QMessageBox.warning(self, "错误", "请先添加并选择发件账号")
            return
        
        tasks = []
        for r in range(self.table.rowCount()):
            cb = self.table.cellWidget(r, 0).findChild(QCheckBox)
            if cb and cb.isChecked():
                tasks.append({
                    "file": self.table.item(r, 2).data(Qt.UserRole),
                    "target": self.table.item(r, 3).text(),
                    "body": self.default_body,
                    "table_row": r
                })
        
        if not tasks:
            QMessageBox.warning(self, "提示", "请勾选文件进行发送"); return

        config = {
            'interval': self.spin_interval.value(),
            'auto_delete': self.check_auto_del.isChecked(),
            'large_policy': self.combo_large.currentText(),
            'strategy': self.combo_strategy.currentText(),
            'port': self.combo_port.currentText()
        }
        
        self.btn_send.setEnabled(False)
        self.worker = EmailSendWorker(tasks, accounts, self.input_subject.text(), config)
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _on_worker_progress(self, index, status):
        row = self.worker.tasks[index].get("table_row")
        item = QTableWidgetItem(status)
        if "成功" in status: item.setForeground(QColor("#22c55e"))
        elif "失败" in status: item.setForeground(QColor("#ef4444"))
        self.table.setItem(row, 5, item)

    def _on_finished(self, s, f):
        self.btn_send.setEnabled(True)
        QMessageBox.information(self, "任务结束", f"成功: {s}, 失败: {f}")

    def on_set_body_clicked(self):
        from PySide6.QtWidgets import QInputDialog
        t, ok = QInputDialog.getMultiLineText(self, "设置内容", "默认正文内容:", self.default_body)
        if ok: self.default_body = t

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e):
        dropped_files = []
        for url in e.mimeData().urls():
            p = url.toLocalFile()
            if os.path.isfile(p):
                if p.lower().endswith(('.jpg', '.jpeg', '.png', '.zip', '.pdf', '.docx', '.xlsx')):
                    dropped_files.append(p)
            elif os.path.isdir(p):
                files = self.manager.scan_files(p)
                dropped_files.extend(files)
        
        if dropped_files:
            self._add_files_to_list(dropped_files, clear_first=False)
