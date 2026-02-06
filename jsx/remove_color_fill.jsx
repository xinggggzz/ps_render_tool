
function main() {
    if (app.documents.length === 0) return;
    
    var doc = app.activeDocument;
    
    // 递归处理图层
    processLayers(doc.layers);
}

function processLayers(layers) {
    // 倒序遍历，防止删除时索引错乱
    for (var i = layers.length - 1; i >= 0; i--) {
        var layer = layers[i];
        
        // 如果是组，递归处理
        if (layer.typename === "LayerSet") {
            processLayers(layer.layers);
        } 
        // 如果是普通图层，检查是否需要删除
        else {
            var shouldDelete = false;
            
            // 1. 检查图层类型 (SOLIDFILL = 4)
            // 注意：在某些 PS 版本中 layer.kind 可能不可靠，或者需要用 stringID
            try {
                if (layer.kind == LayerKind.SOLIDFILL) {
                    shouldDelete = true;
                }
            } catch(e) {}
            
            // 2. 检查名称 (模糊匹配)
            var name = layer.name.toLowerCase();
            if (name.indexOf("颜色填充") !== -1 || 
                name.indexOf("color fill") !== -1 || 
                name.indexOf("solid color") !== -1) {
                shouldDelete = true;
            }
            
            if (shouldDelete) {
                try {
                    if (layer.allLocked) layer.allLocked = false;
                    layer.remove();
                } catch(e) {
                    // 忽略无法删除的错误
                }
            }
        }
    }
}

main();
