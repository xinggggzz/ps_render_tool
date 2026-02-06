// add_background.jsx
// 核心逻辑：插入底图 -> 放到最底层 -> 居中 -> 铺满

function main() {
    // 1. 获取 Python 传入的路径 (通过模板替换)
    var bgPath = __bgPath__;

    if (!bgPath) {
        alert("错误: bgPath 未定义");
        return;
    }

    var doc = app.activeDocument;

    // 2. 处理原背景层 (如果存在且锁定，先解锁)
    try {
        var bottomLayer = doc.layers[doc.layers.length - 1];
        if (bottomLayer.isBackgroundLayer || bottomLayer.allLocked) {
            bottomLayer.isBackgroundLayer = false; // 解锁背景层
            bottomLayer.allLocked = false;
            bottomLayer.name = "Original Background";
            bottomLayer.visible = false; // 隐藏它，以免遮挡
        }
    } catch(e) {}

    // 3. 置入新底图
    var f = new File(bgPath);
    if (!f.exists) {
        alert("底图文件不存在: " + bgPath);
        return;
    }

    var idPlc = charIDToTypeID( "Plc " );
    var desc2 = new ActionDescriptor();
    var idnull = charIDToTypeID( "null" );
    desc2.putPath( idnull, f );
    var idFTcs = charIDToTypeID( "FTcs" );
    var idQCSt = charIDToTypeID( "QCSt" );
    var idQcsa = charIDToTypeID( "Qcsa" );
    desc2.putEnumerated( idFTcs, idQCSt, idQcsa );
    executeAction( idPlc, desc2, DialogModes.NO );

    // 4. 确保在最底层
    var layer = doc.activeLayer;
    layer.name = "Inserted Background";
    
    // 移动到最后
    while(doc.layers[doc.layers.length-1] != layer) {
        layer.move(doc.layers[doc.layers.length-1], ElementPlacement.PLACEAFTER);
    }

    // 5. 强制居中
    var docWidth = doc.width.as("px");
    var docHeight = doc.height.as("px");
    
    // 获取图层当前边界
    var bounds = layer.bounds; // [left, top, right, bottom]
    var layerLeft = bounds[0].as("px");
    var layerTop = bounds[1].as("px");
    var layerWidth = bounds[2].as("px") - layerLeft;
    var layerHeight = bounds[3].as("px") - layerTop;

    // 计算中心点偏移
    var docCenterX = docWidth / 2;
    var docCenterY = docHeight / 2;
    var layerCenterX = layerLeft + layerWidth / 2;
    var layerCenterY = layerTop + layerHeight / 2;

    var deltaX = docCenterX - layerCenterX;
    var deltaY = docCenterY - layerCenterY;

    layer.translate(deltaX, deltaY);

    // 6. Cover 铺满 (按比例缩放)
    var scaleX = docWidth / layerWidth;
    var scaleY = docHeight / layerHeight;
    
    // 取较大的比例，确保铺满
    var scale = Math.max(scaleX, scaleY) * 100; // resize 需要百分比
    
    layer.resize(scale, scale, AnchorPosition.MIDDLECENTER);
}

// 直接执行，不使用 suspendHistory 以避免作用域问题
main();
