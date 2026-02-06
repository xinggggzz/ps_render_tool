"""
批量贴膜处理器 (Watermark Processor) - 智能避让版
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

class WatermarkProcessor:
    def __init__(self):
        self.face_cascade = None
        try:
            import cv2
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            self._cv2 = cv2
        except ImportError:
            self._cv2 = None
            print("警告: 未检测到 opencv-python")

    def _cv2_imread(self, path):
        if self._cv2 is None: return None
        try:
            raw_data = np.fromfile(path, dtype=np.uint8)
            return self._cv2.imdecode(raw_data, self._cv2.IMREAD_COLOR)
        except Exception: return None

    def add_watermark(self, avatar_path, watermark_path, output_path, position="全屏平铺", opacity=0.8, mask_face=False):
        """
        添加水印，支持智能避让
        :param mask_face: 是否启用人脸避让 (Masking)
        """
        try:
            avatar = Image.open(avatar_path).convert("RGBA")
            watermark = Image.open(watermark_path).convert("RGBA")
            
            # --- 1. 准备水印层 ---
            if position == "全屏平铺":
                wm_width, wm_height = avatar.width, avatar.height
            else:
                wm_width = int(avatar.width * 0.2)
                aspect_ratio = watermark.height / watermark.width
                wm_height = int(wm_width * aspect_ratio)
            
            watermark = watermark.resize((wm_width, wm_height), Image.Resampling.LANCZOS)
            watermark_alpha = watermark.split()[3].point(lambda p: int(p * opacity))
            watermark.putalpha(watermark_alpha)
            
            # 创建全尺寸水印图层
            wm_layer = Image.new('RGBA', avatar.size, (0,0,0,0))
            
            # 计算位置
            padding = 10
            positions = {
                "全屏平铺": (0, 0),
                "右下角": (avatar.width - wm_width - padding, avatar.height - wm_height - padding),
                "左下角": (padding, avatar.height - wm_height - padding),
                "右上角": (avatar.width - wm_width - padding, padding),
                "左上角": (padding, padding),
                "居中": ((avatar.width - wm_width) // 2, (avatar.height - wm_height) // 2)
            }
            pos = positions.get(position, (0, 0))
            wm_layer.paste(watermark, pos, watermark)
            
            # --- 2. 智能避让 (Mask Face) ---
            if mask_face and self._cv2 is not None and self.face_cascade is not None:
                # 转为 CV2 格式检测人脸
                cv_img = self._cv2_imread(avatar_path)
                if cv_img is None:
                    # 尝试从PIL转换
                    cv_img = self._cv2.cvtColor(np.array(avatar.convert('RGB')), self._cv2.COLOR_RGB2BGR)

                if cv_img is not None:
                    gray = self._cv2.cvtColor(cv_img, self._cv2.COLOR_BGR2GRAY)
                    faces = self.face_cascade.detectMultiScale(
                        gray, 
                        scaleFactor=1.1, 
                        minNeighbors=4, 
                        minSize=(40, 40)
                    )
                    
                    if len(faces) > 0:
                        # 创建遮罩 (White = Keep, Black = Remove)
                        mask = Image.new('L', avatar.size, 255)
                        draw = ImageDraw.Draw(mask)
                        
                        for (x, y, w, h) in faces:
                            # 避让区域稍微大一点且羽化
                            expand = 0.1
                            ex = max(0, x - w*expand)
                            ey = max(0, y - h*expand)
                            ew = min(avatar.width, x + w*(1+expand) - ex)
                            eh = min(avatar.height, y + h*(1+expand) - ey)
                            
                            # 绘制黑色椭圆 (将被擦除)
                            draw.ellipse([ex, ey, ex+ew, ey+eh], fill=0)
                        
                        # 羽化边缘，让避让也变得柔和自然
                        mask = mask.filter(ImageFilter.GaussianBlur(radius=15))
                        
                        # 应用遮罩到水印层 Alpha 通道
                        # 公式: NewAlpha = OldAlpha * Mask / 255
                        wm_a = wm_layer.split()[3]
                        # 复合
                        wm_a = Image.composite(wm_a, Image.new('L', wm_a.size, 0), mask)
                        wm_layer.putalpha(wm_a)
                        print(f"已避让 {len(faces)} 个人脸")

            # --- 3. 合成 ---
            avatar = Image.alpha_composite(avatar, wm_layer)

            # --- 4. 保存 ---
            if output_path.lower().endswith('.png'):
                avatar.save(output_path, "PNG")
            else:
                avatar.convert("RGB").save(output_path, "JPEG", quality=95)
            return True
            
        except Exception as e:
            print(f"添加水印失败: {e}")
            return False

    def remove_face_watermark(self, input_path, output_path):
        """保留方法 (Inpainting) - 暂时不作为主逻辑，但保留API兼容性"""
        return False # 禁用旧逻辑以免误用
