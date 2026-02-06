import os
import time
import tempfile
import json
import win32com.client

class PSController:
    def __init__(self):
        try:
            self.app = win32com.client.Dispatch("Photoshop.Application")
        except Exception as e:
            raise ConnectionError(f"无法连接 Photoshop: {e}")

    def open_doc(self, path):
        """打开文档 (兼容旧名 open_psd)"""
        try:
            self.app.Open(path)
            return self.app.ActiveDocument
        except Exception as e:
            # 增加一次重试逻辑 (应对 PS 繁忙)
            try:
                time.sleep(1)
                self.app.Open(path)
                return self.app.ActiveDocument
            except:
                raise RuntimeError(f"打开文档失败: {e}")

    def get_active_document_path(self):
        """获取当前激活文档的完整路径"""
        try:
            if self.app.Documents.Count > 0:
                return self.app.ActiveDocument.FullName
            return None
        except:
            return None

    def close_active_document(self, save=False):
        """关闭当前激活的文档"""
        try:
            if save:
                self.app.ActiveDocument.Close(1) # 1 = SaveChanges.YES
            else:
                self.app.ActiveDocument.Close(2) # 2 = SaveChanges.NO
        except Exception as e:
            print(f"关闭文档警告: {e}")

    def run_jsx(self, jsx_path, variables=None):
        """执行 JSX 脚本"""
        if not os.path.exists(jsx_path):
            raise FileNotFoundError(f"脚本未找到: {jsx_path}")

        with open(jsx_path, 'r', encoding='utf-8') as f:
            script_content = f.read()

        if variables:
            for key, value in variables.items():
                placeholder = f"__{key}__"
                json_val = json.dumps(value)
                script_content = script_content.replace(placeholder, json_val)

        fd, temp_path = tempfile.mkstemp(suffix='.jsx', text=True)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write(script_content)
            self.app.DoJavaScriptFile(temp_path)
        except Exception as e:
            raise RuntimeError(f"JSX 执行失败: {e}")
        finally:
            time.sleep(0.5)
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except:
                pass

    def update_text_layer(self, layer, text):
        """直接修改普通文字图层"""
        try:
            layer.TextItem.Contents = text
        except Exception as e:
            print(f"修改文字图层失败: {e}")

    def open_smart_object(self, layer):
        """打开智能对象"""
        try:
            initial_count = self.app.Documents.Count
            self.app.ActiveDocument.ActiveLayer = layer
            js_code = "executeAction(stringIDToTypeID('placedLayerEditContents'), undefined, DialogModes.NO);"
            self.app.DoJavaScript(js_code)
            time.sleep(1.2)
            if self.app.Documents.Count > initial_count:
                return True
            return False
        except Exception as e:
            print(f"打开智能对象失败: {e}")
            return False

    def save_web_jpg(self, output_path, quality=12, flatten=True):
        """导出 JPG (增加重试逻辑应对RPC错误)"""
        output_path = os.path.abspath(output_path)
        if quality > 12: quality = 12
        safe_path = json.dumps(output_path)
        flatten_code = "app.activeDocument.flatten();" if flatten else ""
        
        js_code = f"""
        (function() {{
            {flatten_code}
            var jpgFile = new File({safe_path});
            var jpgSaveOptions = new JPEGSaveOptions();
            jpgSaveOptions.embedColorProfile = true;
            jpgSaveOptions.formatOptions = FormatOptions.STANDARDBASELINE;
            jpgSaveOptions.matte = MatteType.NONE;
            jpgSaveOptions.quality = {quality};
            app.activeDocument.saveAs(jpgFile, jpgSaveOptions, true, Extension.LOWERCASE);
        }})();
        """
        
        for attempt in range(3):
            try:
                self.app.DoJavaScript(js_code)
                return True
            except Exception as e:
                print(f"导出JPG尝试 {attempt+1} 失败: {e}")
                time.sleep(1.5)
        raise RuntimeError(f"导出图片最终失败，请检查PS状态或文件占用")

    def save_png(self, output_path):
        """导出 PNG (增加重试逻辑应对RPC错误)"""
        output_path = os.path.abspath(output_path)
        safe_path = json.dumps(output_path)
        
        js_code = f"""
        (function() {{
            var doc = app.activeDocument;
            try {{
                if (doc.layers.length > 0 && doc.layers[doc.layers.length-1].isBackgroundLayer) {{
                    doc.layers[doc.layers.length-1].name = "Layer 0";
                    doc.layers[doc.layers.length-1].isBackgroundLayer = false;
                }}
            }} catch(e) {{}}
            var pngFile = new File({safe_path});
            var pngSaveOptions = new PNGSaveOptions();
            pngSaveOptions.compression = 9;
            pngSaveOptions.interlaced = false;
            doc.saveAs(pngFile, pngSaveOptions, true, Extension.LOWERCASE);
        }})();
        """
        
        for attempt in range(3):
            try:
                self.app.DoJavaScript(js_code)
                return True
            except Exception as e:
                print(f"导出PNG尝试 {attempt+1} 失败: {e}")
                time.sleep(1.5)
        raise RuntimeError(f"导出PNG最终失败，请检查PS状态或文件占用")

    def get_document_fonts(self):
        """获取全量字体"""
        try:
            js_code = r"""
            (function() {
                var fonts = [];
                var keyStr = "";
                function add(f) {
                    if (f && keyStr.indexOf("|" + f + "|") === -1) {
                        fonts.push(f);
                        keyStr += "|" + f + "|";
                    }
                }
                try {
                    var xmp = app.activeDocument.xmpMetadata.customMetadata;
                    var fontMatches = xmp.match(/<stFnt:fontName>(.*?)<\/stFnt:fontName>/g);
                    if (fontMatches) {
                        for (var i = 0; i < fontMatches.length; i++) {
                            var name = fontMatches[i].replace(/<\/?stFnt:fontName>/g, "");
                            add(name);
                        }
                    }
                } catch(e) {}
                function traverse(obj) {
                    if (obj.artLayers) {
                        for (var i = 0; i < obj.artLayers.length; i++) {
                            if (obj.artLayers[i].kind == LayerKind.TEXT) {
                                try { add(obj.artLayers[i].textItem.font); } catch(e) {}
                            }
                        }
                    }
                    if (obj.layerSets) {
                        for (var j = 0; j < obj.layerSets.length; j++) {
                            traverse(obj.layerSets[j]);
                        }
                    }
                }
                if (app.documents.length > 0) traverse(app.activeDocument);
                return fonts.join(",");
            })();
            """
            result_str = self.app.DoJavaScript(js_code)
            if not result_str: return []
            return [{'name': n.strip()} for n in result_str.split(',') if n]
        except: return []
