// edit_smart_text.jsx
// 核心逻辑：遍历当前文档(智能对象内部) -> 找到所有文字层 -> 修改内容

function main() {
    // 1. 获取 Python 传入的文本
    var newText = __newText__;

    if (!newText) return;

    var doc = app.activeDocument;
    var layers = doc.layers;
    var found = false;

    // 2. 遍历顶层图层
    for (var i = 0; i < layers.length; i++) {
        var layer = layers[i];
        
        // 只修改文字图层 (Kind == 2)
        if (layer.kind == LayerKind.TEXT) {
            layer.textItem.contents = newText;
            found = true;
        }
    }
    
    // 如果顶层没找到，可能在组里？(简单起见，暂不递归，通常智能对象里结构很简单)
}

app.activeDocument.suspendHistory("Update Smart Text", "main()");
