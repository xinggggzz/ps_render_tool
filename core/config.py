"""批量渲染配置类"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class BatchConfig:
    """批量渲染配置"""
    psd_path: str
    bg_path: Optional[str]
    raw_text: str
    output_dir: str
    naming_pattern: str = "{data}"
    output_format: str = "PNG"
    is_tiling: bool = False
    keep_ratio: bool = True
    tiling_width: int = 2000
    tiling_height: int = 2000
    is_multi_data: bool = False # 新增：是否平铺时使用多行数据
