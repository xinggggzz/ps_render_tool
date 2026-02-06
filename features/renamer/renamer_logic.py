"""批量重命名逻辑模块"""
import os
import re
from datetime import datetime
from typing import Dict, List, Optional


class BatchRenamer:
    """批量文件重命名工具"""

    @staticmethod
    def rename_sequential(
        files: List[str],
        prefix: str = "",
        suffix: str = "",
        start: int = 1,
        step: int = 1,
        digits: int = 3,
        keep_original: bool = False
    ) -> Dict[str, str]:
        """序号重命名：前缀 + 数字 + 后缀"""
        renamed_map = {}
        count = start
        
        for file_path in files:
            dirname, filename = os.path.split(file_path)
            name, ext = os.path.splitext(filename)
            
            num_str = f"{count:0{digits}d}"
            new_name = f"{prefix}{name}{num_str}{suffix}{ext}" if keep_original else f"{prefix}{num_str}{suffix}{ext}"
            
            renamed_map[file_path] = os.path.join(dirname, new_name)
            count += step
            
        return renamed_map

    @staticmethod
    def rename_case(files: List[str], case_type: str = "lower") -> Dict[str, str]:
        """大小写转换：lower, upper, title"""
        renamed_map = {}
        
        for file_path in files:
            dirname, filename = os.path.split(file_path)
            name, ext = os.path.splitext(filename)
            
            if case_type == "lower":
                new_name_base = name.lower()
            elif case_type == "upper":
                new_name_base = name.upper()
            elif case_type == "title":
                new_name_base = name.title()
            else:
                new_name_base = name
            
            renamed_map[file_path] = os.path.join(dirname, f"{new_name_base}{ext}")
            
        return renamed_map

    @staticmethod
    def rename_extension(files: List[str], new_ext: str) -> Dict[str, str]:
        """修改文件扩展名"""
        if not new_ext.startswith("."):
            new_ext = "." + new_ext
        
        renamed_map = {}
        for file_path in files:
            dirname, filename = os.path.split(file_path)
            name, _ = os.path.splitext(filename)
            renamed_map[file_path] = os.path.join(dirname, f"{name}{new_ext}")
            
        return renamed_map

    @staticmethod
    def rename_cleanup(
        files: List[str],
        remove_spaces: bool = False,
        remove_digits: bool = False,
        remove_chars: str = "",
        index_start: Optional[int] = None,
        index_end: Optional[int] = None
    ) -> Dict[str, str]:
        """智能清理：移除空格、数字、特定字符或索引范围"""
        renamed_map = {}
        
        for file_path in files:
            dirname, filename = os.path.split(file_path)
            name, ext = os.path.splitext(filename)
            new_name_base = name
            
            # 按索引范围移除
            if index_start is not None and index_end is not None:
                try:
                    s, e = int(index_start), int(index_end)
                    if 0 <= s < len(new_name_base) and s < e:
                        new_name_base = new_name_base[:s] + new_name_base[e:]
                except ValueError:
                    pass
            
            if remove_spaces:
                new_name_base = new_name_base.replace(" ", "")
            
            if remove_digits:
                new_name_base = re.sub(r'\d+', '', new_name_base)
            
            if remove_chars:
                for char in remove_chars:
                    new_name_base = new_name_base.replace(char, "")
            
            renamed_map[file_path] = os.path.join(dirname, f"{new_name_base}{ext}")
            
        return renamed_map

    @staticmethod
    def rename_template(files: List[str], template: str = "{original}") -> Dict[str, str]:
        """模板重命名：支持 {original}, {date}, {time}, {counter}, {parent}"""
        renamed_map = {}
        counter = 1
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        time_str = now.strftime("%H%M%S")
        
        for file_path in files:
            dirname, filename = os.path.split(file_path)
            name, ext = os.path.splitext(filename)
            parent_folder = os.path.basename(dirname)
            
            # 替换标签
            new_name_base = template
            new_name_base = new_name_base.replace("{original}", name)
            new_name_base = new_name_base.replace("{date}", date_str)
            new_name_base = new_name_base.replace("{time}", time_str)
            new_name_base = new_name_base.replace("{parent}", parent_folder)
            
            # 处理计数器，支持填充 {counter:3} -> 001
            def counter_repl(match):
                fmt = match.group(2)
                if fmt:
                    digits = int(fmt)
                    return f"{counter:0{digits}d}"
                return str(counter)
            
            new_name_base = re.sub(r'{counter(:(\d+))?}', counter_repl, new_name_base)
            
            renamed_map[file_path] = os.path.join(dirname, f"{new_name_base}{ext}")
            counter += 1
        
        return renamed_map

    @staticmethod
    def execute_rename(rename_map: Dict[str, str]) -> tuple[int, List[str]]:
        """执行实际的文件重命名"""
        success_count = 0
        errors = []
        
        for old_path, new_path in rename_map.items():
            if old_path == new_path:
                continue
            
            try:
                if os.path.exists(new_path):
                    # 检查是否为同一文件（如 Windows 上的大小写变更）
                    try:
                        if not os.path.samefile(old_path, new_path):
                            errors.append(f"跳过 {os.path.basename(old_path)}: 目标已存在")
                            continue
                    except OSError:
                        errors.append(f"跳过 {os.path.basename(old_path)}: 目标已存在")
                        continue
                
                os.rename(old_path, new_path)
                success_count += 1
            except Exception as e:
                errors.append(f"重命名失败 {os.path.basename(old_path)}: {str(e)}")
        
        return success_count, errors
