import os
import re
import time
import json
from datetime import datetime
from core.ps_controller import PSController
from core.config import BatchConfig

class SmartContentMapper:
    """
    智能内容匹配器
    负责将输入数据智能匹配到 PSD 图层
    """
    
    @staticmethod
    def parse_input(raw_text):
        """解析输入文本为列表"""
        if not raw_text:
            return []
        # 按空格或换行分割，并过滤空项
        return [item.strip() for item in re.split(r'[\s\n]+', raw_text) if item.strip()]

    @staticmethod
    def classify_text(text):
        """分析文本特征，返回类型、长度和原始文本"""
        if not text:
            return 'unknown', 0, text
            
        # 清洗：去除空白
        clean_text = "".join(text.split())
        # 去除常见标点
        clean_text = re.sub(r'[()（）\[\]【】.,。，\-_]', '', clean_text)
        length = len(clean_text)
        
        if not clean_text:
            return 'english', 0, text

        # 优先级：中文字符检测 > 纯数字 > 英数/混合
        if re.search(r'[\u4e00-\u9fa5]', clean_text):
            return 'chinese', length, text
        if clean_text.isdigit():
            return 'number', length, text
            
        return 'english', length, text

    @staticmethod
    def match_pool_from_input(input_items):
        """将输入列表解析为按特征分类的匹配池"""
        pool = {
            'ZH': {},     # 中文按长度存储: {len: text}
            'NUM': None,  # 第一组数字
            'EN': None    # 第一组英数混合
        }
        
        for item in input_items:
            itype, ilen, _ = SmartContentMapper.classify_text(item)
            if itype == 'chinese':
                if ilen not in pool['ZH']:
                    pool['ZH'][ilen] = item
            elif itype == 'number':
                if pool['NUM'] is None:
                    pool['NUM'] = item
            else: # english / mixed
                if pool['EN'] is None:
                    pool['EN'] = item
        return pool

    @staticmethod
    def get_all_text_layers(doc):
        """递归获取所有可见的文字图层和智能对象"""
        layers = []
        def traverse(obj):
            try:
                # 检查是否是文字图层(2)或智能对象(17)
                if hasattr(obj, 'Kind'):
                    if obj.Kind in (2, 17) and obj.Visible:
                        layers.append(obj)
                        return
            except Exception:
                pass
            
            try:
                # 递归处理图层组
                if hasattr(obj, 'Layers'):
                    if not obj.Visible: return
                    for layer in obj.Layers: 
                        traverse(layer)
            except Exception:
                pass
        
        for layer in doc.Layers: 
            traverse(layer)
        return layers

    def map_content(self, layers, input_items):
        """根据池子执行图层与内容的自动映射"""
        pool = self.match_pool_from_input(input_items)
        matches = []
        for layer in layers:
            try:
                # 文字图层读内容，智能对象读名称
                if layer.Kind == 2:
                    content = layer.TextItem.Contents
                elif layer.Kind == 17:
                    content = layer.Name
                else:
                    continue

                ltype, llen, _ = self.classify_text(content)
                target_text = None
                
                if ltype == 'chinese':
                    target_text = pool['ZH'].get(llen)
                elif ltype == 'number':
                    target_text = pool['NUM']
                else: 
                    target_text = pool['EN']

                if target_text:
                    matches.append((layer, target_text))
            except Exception as e:
                print(f"匹配图层出错: {e}")
        return matches

class BatchRenderer:
    def __init__(self):
        self.ps = PSController()
        self.mapper = SmartContentMapper()

    def process_batch_jobs(self, config, progress_callback=None, log_callback=None):
        """批量处理总入口"""
        def log(msg):
            if log_callback: log_callback(msg)
            print(msg)

        try:
            lines = [line.strip() for line in config.raw_text.split('\n') if line.strip()]
            if not lines:
                log("❌ 错误: 没有检测到有效的数据行")
                return
            
            # 特殊模式：多行联排平铺
            if config.is_tiling and config.is_multi_data:
                self._process_multi_data_tiling(config, lines, log, progress_callback)
            else:
                total_lines = len(lines)
                for idx, line in enumerate(lines, start=1):
                    log(f"\n[任务 {idx}/{total_lines}] 数据: {line}")
                    line_config = BatchConfig(
                        psd_path=config.psd_path, bg_path=config.bg_path,
                        raw_text=line, output_dir=config.output_dir,
                        naming_pattern=config.naming_pattern, output_format=config.output_format,
                        is_tiling=config.is_tiling, keep_ratio=config.keep_ratio,
                        tiling_width=config.tiling_width, tiling_height=config.tiling_height,
                        is_multi_data=False
                    )
                    self.process_job(line_config, task_index=idx, log_callback=log_callback)
                    if progress_callback: progress_callback(int((idx / total_lines) * 100))
            
            log(f"\n✅ 批量处理全部完成")
        except Exception as e:
            log(f"❌ 处理异常: {e}")
        finally:
            if progress_callback: progress_callback(100)

    def _process_multi_data_tiling(self, config, lines, log, progress_callback):
        """高级功能：多行数据复合平铺模式"""
        log("🚀 启动[多行联排]平铺模式...")
        
        self.ps.open_doc(config.psd_path)
        source_doc = self.ps.app.ActiveDocument
        orig_w, orig_h = source_doc.width.value, source_doc.height.value
        
        # 计算布局
        cols = max(1, int(config.tiling_width / orig_w))
        rows = max(1, int(config.tiling_height / orig_h))
        per_sheet = cols * rows
        
        current_sheet_doc = None
        item_in_sheet = 0
        sheet_count = 0
        
        for idx, line in enumerate(lines):
            # 修改源文档数据
            self.ps.app.ActiveDocument = source_doc
            all_items = self.mapper.parse_input(line)
            layers = self.mapper.get_all_text_layers(source_doc)
            matches = self.mapper.map_content(layers, all_items)
            
            for layer, new_text in matches:
                if layer.Kind == 2:
                    layer.TextItem.Contents = new_text
                elif layer.Kind == 17:
                    if self.ps.open_smart_object(layer):
                        inner_doc = self.ps.app.ActiveDocument
                        inner_layers = self.mapper.get_all_text_layers(inner_doc)
                        inner_matches = self.mapper.map_content(inner_layers, all_items)
                        for i_layer, i_new_text in inner_matches:
                            if i_layer.Kind == 2: i_layer.TextItem.Contents = i_new_text
                        self.ps.close_active_document(save=True)

            # 管理大画布
            if current_sheet_doc is None:
                sheet_count += 1
                name = f"Sheet_{sheet_count}"
                js = f'app.documents.add({config.tiling_width}, {config.tiling_height}, 72, "{name}", NewDocumentMode.RGB, DocumentFill.TRANSPARENT);'
                self.ps.app.DoJavaScript(js)
                current_sheet_doc = self.ps.app.ActiveDocument
                item_in_sheet = 0

            # 拷贝到大图
            self.ps.app.ActiveDocument = source_doc
            source_doc.selection.selectAll()
            source_doc.selection.copy(True)
            
            self.ps.app.ActiveDocument = current_sheet_doc
            pasted_layer = current_sheet_doc.paste()
            
            # 定位
            r, c = item_in_sheet // cols, item_in_sheet % cols
            b = pasted_layer.bounds
            pasted_layer.translate(-b[0].value, -b[1].value)
            pasted_layer.translate(c * orig_w, r * orig_h)
            
            item_in_sheet += 1
            log(f"  [数据] {idx+1}/{len(lines)} -> 大图 {sheet_count} ({c+1},{r+1})")
            
            # 保存并重置大画布
            if item_in_sheet == per_sheet or idx == len(lines) - 1:
                if config.bg_path: self._replace_background(current_sheet_doc, config.bg_path)
                
                filename = f"Batch_Export_{sheet_count}_" + datetime.now().strftime("%H%M%S")
                ext = ".jpg" if config.output_format == "JPG" else ".png"
                output_path = os.path.join(config.output_dir, filename + ext)
                
                if config.output_format == "PNG": self.ps.save_png(output_path)
                else: self.ps.save_web_jpg(output_path)
                
                log(f"✅ 保存大图: {os.path.basename(output_path)}")
                current_sheet_doc.close(2)
                current_sheet_doc = None

            if progress_callback:
                progress_callback(int(((idx + 1) / len(lines)) * 100))

        source_doc.close(2)

    def process_job(self, config, task_index=1, log_callback=None):
        """单行数据处理流程"""
        try:
            self.ps.open_doc(config.psd_path)
            doc = self.ps.app.ActiveDocument
            
            all_items = self.mapper.parse_input(config.raw_text)
            text_layers = self.mapper.get_all_text_layers(doc)
            matches = self.mapper.map_content(text_layers, all_items)
            
            for layer, new_text in matches:
                if layer.Kind == 2: layer.TextItem.Contents = new_text
                elif layer.Kind == 17:
                    if self.ps.open_smart_object(layer):
                        inner_doc = self.ps.app.ActiveDocument
                        inner_matches = self.mapper.map_content(self.mapper.get_all_text_layers(inner_doc), all_items)
                        for i_layer, i_text in inner_matches:
                            if i_layer.Kind == 2: i_layer.TextItem.Contents = i_text
                        self.ps.close_active_document(save=True)

            # 准备输出
            first = all_items[0] if all_items else "out"
            safe_name = re.sub(r'[\\/:*?"<>|]', '_', first)
            filename = config.naming_pattern.replace("{data}", safe_name).replace("{i}", f"{task_index:03d}")
            if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                filename += (".jpg" if config.output_format == "JPG" else ".png")
            
            output_path = os.path.join(config.output_dir, filename)
            
            if config.is_tiling: self._perform_tiling(doc, config)
            if config.bg_path: self._replace_background(self.ps.app.ActiveDocument, config.bg_path)
            
            if config.output_format == "PNG": self.ps.save_png(output_path)
            else: self.ps.save_web_jpg(output_path)

            self.ps.close_active_document(2)
        except Exception as e:
            if log_callback: log_callback(f"❌ 单项处理失败: {e}")

    def _replace_background(self, doc, bg_path):
        """替换背景图层的 JS 脚本"""
        if not os.path.exists(bg_path): return
        try:
            abs_path = os.path.abspath(bg_path)
            safe_path = json.dumps(abs_path)
            js = f"""
            (function() {{
                var doc = app.activeDocument;
                try {{
                    var last = doc.layers[doc.layers.length-1];
                    last.allLocked = false;
                    last.name = "BG_OLD";
                }} catch(e) {{}}
                var bgFile = new File({safe_path});
                var bgDoc = app.open(bgFile);
                bgDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
                bgDoc.close(SaveOptions.DONOTSAVECHANGES);
                var bgLayer = doc.activeLayer;
                var cw = doc.width.value; var ch = doc.height.value;
                var b = bgLayer.bounds; 
                var lw = b[2].value - b[0].value; var lh = b[3].value - b[1].value;
                var s = Math.max(cw/lw, ch/lh) * 100;
                bgLayer.resize(s, s, AnchorPosition.MIDDLECENTER);
                if (doc.layers.length > 1) bgLayer.move(doc.layers[doc.layers.length-1], ElementPlacement.PLACEAFTER);
            }})();
            """
            self.ps.app.DoJavaScript(js)
        except Exception as e:
            print(f"替换背景失败: {e}")

    def _perform_tiling(self, doc, config):
        """执行平铺复制的 JS 脚本"""
        try:
            js = f"""
            (function() {{
                var src = app.activeDocument;
                src.selection.selectAll();
                try {{ src.selection.copy(true); }} catch(e) {{ return; }}
                var target = app.documents.add({config.tiling_width}, {config.tiling_height}, 72, "Tiled", NewDocumentMode.RGB, DocumentFill.TRANSPARENT);
                var tile = target.paste();
                var b = tile.bounds;
                var tw = b[2].value - b[0].value; var th = b[3].value - b[1].value;
                tile.translate(-b[0].value, -b[1].value);
                var rows = Math.ceil({config.tiling_height} / th);
                var cols = Math.ceil({config.tiling_width} / tw);
                for (var r = 0; r < rows; r++) {{
                    for (var c = 0; c < cols; c++) {{
                        if (r === 0 && c === 0) continue;
                        tile.duplicate().translate(c * tw, r * th);
                    }}
                }}
                target.mergeVisibleLayers();
                src.close(SaveOptions.DONOTSAVECHANGES);
            }})();
            """
            self.ps.app.DoJavaScript(js)
        except Exception as e:
            print(f"平铺失败: {e}")
