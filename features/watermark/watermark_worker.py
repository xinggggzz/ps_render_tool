"""
批量贴膜线程工作类 (Watermark Worker)
"""
import os
from PySide6.QtCore import QThread, Signal
from features.watermark.watermark_processor import WatermarkProcessor

class WatermarkWorker(QThread):
    progress = Signal(int)       # 进度 (0-100)
    status = Signal(str)         # 状态显示文本
    item_finished = Signal(int, bool) # 处理完一个，带上索引和结果
    finished_all = Signal(int, int)   # 总数, 成功数

    def __init__(self, avatar_files, watermark_path, output_dir, params):
        super().__init__()
        self.avatar_files = avatar_files
        self.watermark_path = watermark_path
        self.output_dir = output_dir
        self.params = params
        self.is_running = True

    def run(self):
        processor = WatermarkProcessor()
        success_count = 0
        total = len(self.avatar_files)

        for idx, avatar_file in enumerate(self.avatar_files):
            if not self.is_running:
                break
                
            try:
                output_file = os.path.join(
                    self.output_dir, 
                    f"watermarked_{os.path.basename(avatar_file)}"
                )
                
                res = processor.add_watermark(
                    avatar_file, 
                    self.watermark_path, 
                    output_file,
                    position=self.params.get('position', '全屏平铺'),
                    opacity=self.params.get('opacity', 0.8),
                    mask_face=self.params.get('mask_face', False)
                )

                if res:
                    success_count += 1
                
                # 更新进度
                self.progress.emit(int(((idx+1)/total)*100))
                self.status.emit(f"正在处理 {idx+1}/{total}: {os.path.basename(avatar_file)}")
                self.item_finished.emit(idx, res)

            except Exception as e:
                import traceback
                traceback.print_exc()
                self.status.emit(f"处理失败: {os.path.basename(avatar_file)}")
                self.item_finished.emit(idx, False)

        self.finished_all.emit(total, success_count)

    def stop(self):
        self.is_running = False
