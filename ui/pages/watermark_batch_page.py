import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QProgressBar, QComboBox, QFileDialog, QCheckBox)
from PySide6.QtCore import Qt
from ui.components import CardWidget, SectionTitle, DropLineEdit

class WatermarkBatchPage(QWidget):
    def __init__(self, theme_manager):
        super().__init__()
        self.theme_manager = theme_manager
        self.c = theme_manager.get_colors()
        
        # 获取项目根目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.project_root = os.path.dirname(os.path.dirname(current_dir))
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(15)

        # --- Header ---
        header_v = QVBoxLayout()
        title = QLabel("批量贴膜")
        title.setStyleSheet("font-size: 26px; font-weight: bold; color: #1e293b;")
        subtitle = QLabel("为头像批量添加水印，支持AI智能去除原水印")
        subtitle.setStyleSheet(f"font-size: 13px; color: {self.c['text_muted']}; margin-bottom: 10px;")
        header_v.addWidget(title)
        header_v.addWidget(subtitle)
        
        header_h = QHBoxLayout()
        header_h.addLayout(header_v)
        header_h.addStretch()
        
        # 状态指示器
        self.status_dot = QLabel("● 就绪")
        self.status_dot.setStyleSheet(f"color: {self.c['status_ready']}; font-weight: bold; font-size: 12px;")
        header_h.addWidget(self.status_dot, alignment=Qt.AlignTop)
        main_layout.addLayout(header_h)

        # --- 配置区域 ---
        def create_row(label_text):
            row = QHBoxLayout()
            lbl = QLabel(label_text)
            lbl.setFixedWidth(100)
            lbl.setStyleSheet("font-size: 14px; color: #334155;")
            row.addWidget(lbl)
            return row

        # Row 1: 头像文件夹
        row1 = create_row("头像目录:")
        self.avatar_input = DropLineEdit(extensions=['.jpg', '.jpeg', '.png'])
        self.avatar_input.setPlaceholderText("拖入头像文件夹或单张图片...")
        row1.addWidget(self.avatar_input)
        btn_avatar = QPushButton("浏览")
        btn_avatar.setFixedSize(70, 36)
        btn_avatar.clicked.connect(self.browse_avatar_folder)
        row1.addWidget(btn_avatar)
        main_layout.addLayout(row1)
        
        # Row 2: 水印图片
        row2 = create_row("水印图片:")
        self.watermark_input = DropLineEdit(extensions=['.png'])
        self.watermark_input.setPlaceholderText("拖入水印图片 (建议PNG透明背景)...")
        row2.addWidget(self.watermark_input)
        btn_wm = QPushButton("浏览")
        btn_wm.setFixedSize(70, 36)
        btn_wm.clicked.connect(lambda: self.browse_file(self.watermark_input, "PNG Images (*.png)"))
        row2.addWidget(btn_wm)
        main_layout.addLayout(row2)
        
        # Row 3: 输出路径
        row3 = create_row("输出路径:")
        self.out_input = QLineEdit()
        self.out_input.setPlaceholderText("输出保存目录...")
        row3.addWidget(self.out_input)
        btn_out = QPushButton("选择")
        btn_out.setFixedSize(70, 36)
        btn_out.clicked.connect(self.browse_folder)
        row3.addWidget(btn_out)
        main_layout.addLayout(row3)
        
        # Row 4: 水印设置
        row4 = create_row("水印设置:")
        row4.addWidget(QLabel("位置:"))
        self.wm_position = QComboBox()
        self.wm_position.addItems(["全屏平铺", "右下角", "左下角", "右上角", "左上角", "居中"])
        self.wm_position.setCurrentText("全屏平铺")
        self.wm_position.setFixedWidth(120)
        row4.addWidget(self.wm_position)
        
        row4.addSpacing(15)
        row4.addWidget(QLabel("透明度:"))
        self.wm_opacity = QLineEdit("80")
        self.wm_opacity.setFixedWidth(50)
        self.wm_opacity.setAlignment(Qt.AlignCenter)
        row4.addWidget(self.wm_opacity)
        row4.addWidget(QLabel("%"))
        
        row4.addSpacing(15)
        row4.addSpacing(15)
        self.check_ai_face = QCheckBox("AI 智能避让 (不遮挡人脸)")
        self.check_ai_face.setToolTip("自动检测人脸区域，使水印不遮挡面部")
        row4.addWidget(self.check_ai_face)
        
        row4.addStretch()
        main_layout.addLayout(row4)
        
        # Row 5: 批量贴膜执行按钮
        row5 = QHBoxLayout()
        row5.setContentsMargins(0, 10, 0, 5)
        self.btn_watermark = QPushButton("🎨 开始批量贴膜")
        self.btn_watermark.setObjectName("PrimaryButton")
        self.btn_watermark.setFixedSize(140, 40)
        self.btn_watermark.clicked.connect(self.start_batch_watermark)
        row5.addWidget(self.btn_watermark)
        row5.addStretch()
        main_layout.addLayout(row5)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(3)
        self.progress_bar.setTextVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # 说明文字
        info_label = QLabel("""
        <b>使用说明：</b><br>
        1. 选择头像文件夹（或单张图片）<br>
        2. 选择水印图片（建议使用PNG透明背景）<br>
        3. 配置水印位置和透明度<br>
        4. 点击"开始批量贴膜"进行处理
        """)
        info_label.setStyleSheet(f"color: {self.c['text_muted']}; font-size: 12px; padding: 20px; background: {self.c['bg_secondary']}; border-radius: 8px;")
        info_label.setWordWrap(True)
        main_layout.addWidget(info_label)
        
        main_layout.addStretch()

    def browse_file(self, edit, flt):
        p, _ = QFileDialog.getOpenFileName(self, "选择", "", flt)
        if p: edit.setText(p)

    def browse_avatar_folder(self):
        p = QFileDialog.getExistingDirectory(self, "选择头像目录")
        if p: self.avatar_input.setText(p)
    
    def browse_folder(self):
        p = QFileDialog.getExistingDirectory(self, "选择输出保存位置")
        if p: self.out_input.setText(p)

    def start_batch_watermark(self):
        """批量贴膜逻辑：使用线程处理"""
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.stop()
            self.btn_watermark.setText("🎨 开始批量贴膜")
            return

        avatar_path = self.avatar_input.text()
        watermark_path = self.watermark_input.text()
        
        if not avatar_path or not watermark_path:
            self.status_dot.setText("● 错误: 请选择头像和水印")
            return
            
        if not os.path.exists(watermark_path):
            self.status_dot.setText("● 错误: 水印文件不存在")
            return
        
        output_dir = self.out_input.text() or os.path.join(self.project_root, "output")
        os.makedirs(output_dir, exist_ok=True)
        
        # 收集图片文件
        avatar_files = []
        if os.path.isfile(avatar_path):
            avatar_files = [avatar_path]
        elif os.path.isdir(avatar_path):
            for f in os.listdir(avatar_path):
                if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                    avatar_files.append(os.path.join(avatar_path, f))
        
        if not avatar_files:
            self.status_dot.setText("● 错误: 未找到有效图片")
            return
        
        # 准备参数
        try:
            opacity_val = int(self.wm_opacity.text() or 80) / 100.0
        except ValueError:
            opacity_val = 0.8

        params = {
            'position': self.wm_position.currentText(),
            'opacity': opacity_val,
            'mask_face': self.check_ai_face.isChecked()
        }
        
        # 创建工作线程
        from features.watermark.watermark_worker import WatermarkWorker
        self.worker = WatermarkWorker(avatar_files, watermark_path, output_dir, params)
        
        # 连接信号
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(lambda msg: self.status_dot.setText(f"● {msg}"))
        self.worker.finished_all.connect(self.on_process_finished)
        
        # 启动
        self.btn_watermark.setText("🛑 停止处理")
        self.btn_watermark.setEnabled(True) # 按钮变成停止键
        self.status_dot.setText("● 正在初始化...")
        self.progress_bar.setValue(0)
        self.worker.start()

    def on_process_finished(self, total, success):
        """处理任务结束"""
        self.btn_watermark.setText("🎨 开始批量贴膜")
        self.status_dot.setText(f"● 完成！成功 {success}/{total}")
        self.progress_bar.setValue(100)
