# 🎨 PsPro Batch Tool

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/PySide6-6.5+-green.svg" alt="PySide6">
  <img src="https://img.shields.io/badge/Platform-Windows-lightgrey.svg" alt="Platform">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
</p>

<p align="center">
  <b>一款基于 Photoshop COM 接口的自动化批量出图工具</b>
</p>

---

## ✨ 功能特性

### 🖼️ 批量渲染
- 自动修改 PSD 模板中的文字图层（支持智能对象内部修改）
- 智能匹配：自动识别中文、英文、数字图层并匹配对应数据
- 平铺渲染：支持单行/多行联排平铺输出
- 自定义命名规则与输出格式（PNG/JPG）

### 🏷️ 批量贴膜
- 为头像批量添加水印
- AI 智能人脸避让（水印不遮挡面部）
- 支持全屏平铺、角落定位等多种位置
- 可调节透明度

### 📝 批量重命名
- 序列化命名：前缀 + 数字序号
- 模板命名：支持 `{original}`, `{date}`, `{counter}` 等变量
- 智能清理：移除空格、数字、特定字符
- 大小写转换、扩展名修改

### 🔤 字体助手
- 自动扫描 PSD 使用的字体
- 本地字体库匹配
- 一键安装缺失字体
- 字体打包功能

### 📧 邮箱发图
- 批量发送图片附件
- 支持多账号轮询发送
- 自动处理大文件（压缩/跳过）

---

## 📦 安装指南

### 系统要求
- **操作系统**: Windows 10/11
- **软件依赖**: Adobe Photoshop CC 2020+
- **Python**: 3.9 或更高版本

### 安装步骤

1. **克隆仓库**
```bash
git clone https://github.com/yourusername/ps_render_tool.git
cd ps_render_tool
```

2. **创建虚拟环境（推荐）**
```bash
python -m venv venv
venv\Scripts\activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **运行程序**
```bash
python main.py
```

---

## 🚀 使用说明

### 批量渲染工作流

1. **启动 Photoshop** - 确保 PS 处于运行状态
2. **载入模板** - 点击「载入当前文档」或「添加 PSD」
3. **输入数据** - 在数据框中粘贴内容（每行一组数据）
4. **配置选项** - 设置命名规则、输出格式、平铺参数等
5. **开始处理** - 点击「开始处理任务」

### 数据格式示例

```
张三 ZhangSan 001
李四 LiSi 002
王五 WangWu 003
```

程序会自动识别：
- `张三` → 中文图层
- `ZhangSan` → 英文图层
- `001` → 数字图层

---

## 📁 项目结构

```
ps_render_tool/
├── main.py                 # 程序入口
├── build_final.py          # Nuitka 打包脚本
├── requirements.txt        # 依赖列表
├── icon.ico                # 应用图标
│
├── core/                   # 核心模块
│   ├── ps_controller.py    # Photoshop COM 控制器
│   ├── config.py           # 配置数据类
│   └── auth_manager.py     # 授权管理
│
├── features/               # 功能模块
│   ├── watermark/          # 渲染 & 贴膜
│   ├── renamer/            # 重命名逻辑
│   ├── fonts/              # 字体管理
│   └── email/              # 邮件发送
│
├── ui/                     # 界面模块
│   ├── main_window.py      # 主窗口
│   ├── theme_manager.py    # 主题管理
│   ├── components.py       # 通用组件
│   └── pages/              # 各功能页面
│
└── jsx/                    # Photoshop 脚本
    └── *.jsx               # ExtendScript 脚本
```

---

## 🔧 打包发布

使用 Nuitka 将项目打包为独立可执行文件：

```bash
python build_final.py
```

打包完成后，生成的 EXE 文件位于 `dist/` 目录。

---

## 🛠️ 技术栈

| 组件 | 技术 |
|------|------|
| GUI 框架 | PySide6 (Qt6) |
| PS 通信 | pywin32 (COM) |
| 图像处理 | Pillow, OpenCV |
| 打包工具 | Nuitka |

---

## ⚠️ 注意事项

1. **Photoshop 版本**: 建议使用 CC 2020 及以上版本
2. **COM 连接**: 运行时请保持 Photoshop 处于开启状态
3. **图层命名**: PSD 图层名称应有明确辨识度以提升匹配准确率
4. **管理员权限**: 字体安装功能需要管理员权限

---

## 📄 开源协议

本项目采用 [MIT License](LICENSE) 开源协议。

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

---

<p align="center">
  <b>Made with ❤️ by PsPro Team</b>
</p>
