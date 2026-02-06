import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QTableWidget, QHeaderView, QCheckBox, 
                               QFileDialog, QAbstractItemView, QFrame, QMessageBox, QTableWidgetItem)
from PySide6.QtCore import Qt, QSize, QThread, Signal
from PySide6.QtGui import QIcon, QColor
from ui.components import IconButton
from features.fonts.font_manager import FontManager

class FontWorker(QThread):
    """异步处理线程，复杂逻辑不阻塞 UI"""
    progress = Signal(int, str, str) # 行索引, 状态, 哈希/路径
    finished = Signal(int) # 成功安装数量

    def __init__(self, manager, task_type, fonts, data=None):
        super().__init__()
        self.manager = manager
        self.task_type = task_type
        self.fonts = fonts
        self.data = data # 包含下载目录等

    def run(self):
        count = 0
        if self.task_type == "fix":
            for i, f in enumerate(self.fonts):
                self.progress.emit(i, "正在搜索...", "")
                # 1. 查找
                match_path = self.manager.find_match_in_library(f['name'], self.data['dl_dir'])
                if match_path:
                    sha = self.manager.get_font_sha256(match_path)
                    f['local_path'] = match_path
                    self.progress.emit(i, "正在安装...", sha[:16] if sha else "-")
                    
                    # 2. 安装
                    success, msg = self.manager.install_font_permanently(match_path)
                    status = "已安装" if success else f"失败: {msg}"
                    self.progress.emit(i, status, sha[:16] if sha else "-")
                    if success: count += 1
                else:
                    self.progress.emit(i, "未找到", "-")
            self.finished.emit(count)

class FontPage(QWidget):
    def __init__(self, theme_manager):
        super().__init__()
        self.theme_manager = theme_manager
        self.c = theme_manager.get_colors()
        self.manager = FontManager()
        self.scanned_fonts = [] 
        self.setAcceptDrops(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(15)

        # --- Header ---
        header = QHBoxLayout()
        title_v = QVBoxLayout()
        title_v.addWidget(QLabel("字体助手", styleSheet="font-size: 26px; font-weight: bold;"))
        title_v.addWidget(QLabel("自动对PSD文件进行字体识别、补齐或打包", styleSheet=f"color: {self.c['text_muted']};"))
        header.addLayout(title_v)
        
        # 模仿截图的“开始执行”状态横幅
        self.banner = QFrame()
        self.banner.setFixedHeight(45)
        self.banner.setFixedWidth(400)
        self.banner.setObjectName("Banner")
        self.banner.setVisible(False) # 初始隐藏
        self.banner.setStyleSheet("""
            #Banner {
                background-color: #dcfce7;
                border: 1px solid #86efac;
                border-radius: 8px;
            }
        """)
        banner_lay = QHBoxLayout(self.banner)
        self.banner_icon = QLabel("✔")
        self.banner_icon.setStyleSheet("color: #16a34a; font-weight: bold;")
        self.banner_text = QLabel("正在为您补齐字体，请稍等...")
        self.banner_text.setStyleSheet("color: #166534; font-size: 13px;")
        banner_lay.addWidget(self.banner_icon)
        banner_lay.addWidget(self.banner_text)
        banner_lay.addStretch()
        
        header.addStretch()
        header.addWidget(self.banner)
        layout.addLayout(header)

        # --- Config Area ---
        cfg_box = QFrame(styleSheet=f"background: {self.c['bg_main']}; border-radius: 8px; padding: 10px;")
        cfg_lay = QVBoxLayout(cfg_box)
        self.input_dl = self._create_dir_row(cfg_lay, "下载目录:", "D:/字体")
        self.input_ins = self._create_dir_row(cfg_lay, "安装目录:", "D:/字体")
        layout.addWidget(cfg_box)

        # --- Action Bar ---
        act_lay = QHBoxLayout()
        self.btn_fix = QPushButton("一键补齐", clicked=self.on_fix_clicked)
        self.btn_reload = QPushButton("重新扫描系统字体")
        self.btn_sync = QPushButton("字体同步至云端")
        self.btn_pack = QPushButton("字体打包", clicked=self.on_pack_clicked)
        
        btn_style = f"background: {self.c['accent']}; color: white; font-weight: bold; padding: 10px 25px; border-radius: 4px;"
        for b in [self.btn_fix, self.btn_reload, self.btn_sync, self.btn_pack]:
            b.setStyleSheet(btn_style)
            act_lay.addWidget(b)
        
        act_lay.addWidget(QCheckBox("是否打包原PSD文件"))
        act_lay.addStretch()
        layout.addLayout(act_lay)

        # --- Table ---
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["文件包含字体", "云端匹配字体", "SHA256", "字体状态"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        
        # UI 优化：真正平平无奇，无选中线，无虚线
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setStyleSheet(f"""
            QTableWidget {{ 
                border: none; 
                background: transparent; 
                outline: none;
            }}
            QHeaderView::section {{ 
                background: {self.c['bg_main']}; 
                padding: 12px; 
                border: none; 
                text-align: left; 
                color: #64748b; 
                font-weight: bold; 
                font-size: 13px; 
            }}
            QTableWidget::item {{ 
                padding: 12px; 
                border-bottom: 1px solid #f1f5f9; 
                outline: none;
            }}
            QTableWidget::item:selected {{ 
                background-color: #f8fafc; 
                color: inherit;
                border: none;
            }}
        """)
        layout.addWidget(self.table)

    def show_banner(self, text, is_success=True):
        self.banner_text.setText(text)
        self.banner_icon.setText("✔" if is_success else "⚠")
        self.banner.setVisible(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls() if u.toLocalFile().lower().endswith(('.psd', '.psb'))]
        if files:
            self.show_banner(f"开始执行：正在为您分析 {len(files)} 个文件，请稍安勿躁")
            # 延迟一下，避免拖拽释放和 PS 通讯冲突
            self.batch_analyze_files(files)

    def batch_analyze_files(self, file_paths):
        """批量分析。注意：一定要确保 PS 已经扫描并返回。"""
        self.table.setRowCount(0)
        self.scanned_fonts = []
        all_found_fonts = set()
        
        for path in file_paths:
            try:
                # 显式打开文档
                self.manager.ps.open_doc(path)
                # 给 PS 一点准备时间
                QThread.msleep(100)
                fonts = self.manager.scan_active_psd_fonts()
                if fonts:
                    for f in fonts:
                        name = f['name']
                        if name not in all_found_fonts:
                            all_found_fonts.add(name)
                            self.add_font_to_table_with_auto_match(name)
            except Exception as e:
                print(f"分析文件 {path} 失败: {e}")
                
        self.show_banner(f"分析完成：共识别出 {self.table.rowCount()} 种字体")

    def _is_font_installed(self, font_name):
        """检查系统是否已存在该字体 (PostScript 名)"""
        # 简单实现：检查 C:/Windows/Fonts 里是否有包含该名字的文件
        # 或者查询注册表。这里暂时返回 False 模拟补齐需求。
        return False

    def add_font_to_table_with_auto_match(self, font_name):
        """自动匹配逻辑：本地(D:/字体) -> 云端索引 -> 标记"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(font_name))
        
        dl_dir = self.input_dl.text()
        
        # 1. 本地精准匹配 (D:/字体)
        match_path = self.manager.find_match_in_library(font_name, dl_dir)
        
        if match_path:
            sha = self.manager.get_font_sha256(match_path)
            self.table.setItem(row, 1, QTableWidgetItem(os.path.basename(match_path)))
            self.table.setItem(row, 2, QTableWidgetItem(sha[:20] if sha else "-"))
            status_text = "已安装" if self._is_font_installed(font_name) else "本地有库，待安装"
            status = QTableWidgetItem(status_text)
            status.setForeground(QColor("#22c55e" if "已安装" in status_text else "#3b82f6"))
            self.table.setItem(row, 3, status)
            self.scanned_fonts.append({'name': font_name, 'local_path': match_path, 'row': row, 'needs_download': False})
        else:
            # 2. 本地没找到，查云端库 (Case-Insensitive)
            cloud_info = self.manager.check_cloud_library(font_name)
            if cloud_info:
                self.table.setItem(row, 1, QTableWidgetItem(cloud_info['file']))
                self.table.setItem(row, 2, QTableWidgetItem(cloud_info['sha256'][:20]))
                status = QTableWidgetItem("云端有库，待下载")
                status.setForeground(QColor("#f59e0b")) 
                self.table.setItem(row, 3, status)
                self.scanned_fonts.append({'name': font_name, 'local_path': None, 'row': row, 'needs_download': True})
            else:
                # 3. 彻底没有
                self.table.setItem(row, 1, QTableWidgetItem("-"))
                self.table.setItem(row, 2, QTableWidgetItem("-"))
                status = QTableWidgetItem("字体缺失")
                status.setForeground(QColor("#ef4444"))
                self.table.setItem(row, 3, status)
                self.scanned_fonts.append({'name': font_name, 'local_path': None, 'row': row, 'needs_download': False})

    def on_fix_clicked(self):
        """一键补齐：支持自动下载"""
        self.show_banner("正在开始为您补齐字体，包含云端下载与系统安装...")
        count = 0
        dl_dir = self.input_dl.text()

        for item in self.scanned_fonts:
            # A. 如果需要下载
            if item['needs_download']:
                self.table.setItem(item['row'], 3, QTableWidgetItem("正在云端下载..."))
                path = self.manager.download_font_mock(item['name'], dl_dir)
                if path:
                    item['local_path'] = path
                    item['needs_download'] = False
                    self.table.setItem(item['row'], 3, QTableWidgetItem("下载成功，准备安装"))
            
            # B. 执行安装
            if item['local_path']:
                success, _ = self.manager.install_font_permanently(item['local_path'])
                if success:
                    count += 1
                    self.table.setItem(item['row'], 3, QTableWidgetItem("补齐成功"))
                    self.table.item(item['row'], 3).setForeground(QColor("#22c55e"))
        
        self.show_banner(f"任务完成：已成功同步并补齐 {count} 个字体")

    # 辅助函数保持不变...
    def _create_dir_row(self, layout, label, default):
        row = QHBoxLayout(); row.addWidget(QLabel(label, minimumWidth=70))
        edit = QLineEdit(default); btn_sel = QPushButton("选择", clicked=lambda: self._select_path(edit))
        btn_open = QPushButton("打开", clicked=lambda: os.startfile(edit.text()) if os.path.exists(edit.text()) else None)
        row.addWidget(edit); row.addWidget(btn_sel); row.addWidget(btn_open); layout.addLayout(row)
        return edit

    def _select_path(self, edit):
        path = QFileDialog.getExistingDirectory(self, "选择目录", edit.text())
        if path: edit.setText(path)

    def on_pack_clicked(self):
        out_dir = QFileDialog.getExistingDirectory(self, "选择保存目录")
        if out_dir:
            logs = self.manager.pack_project_assets(self.scanned_fonts, out_dir, False)
            QMessageBox.information(self, "打包结果", "\n".join(logs))
