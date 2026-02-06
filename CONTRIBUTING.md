# Contributing to PsPro Batch Tool

感谢您对本项目的关注！我们欢迎各种形式的贡献。

## 如何贡献

### 报告 Bug

1. 先搜索现有 Issue，确认问题未被报告
2. 创建新 Issue，包含以下信息：
   - 问题描述
   - 复现步骤
   - 预期行为 vs 实际行为
   - 环境信息（Windows 版本、Python 版本、Photoshop 版本）

### 提交代码

1. Fork 仓库
2. 创建分支：`git checkout -b feature/your-feature`
3. 编写代码并测试
4. 提交：`git commit -m "feat: your feature description"`
5. 推送：`git push origin feature/your-feature`
6. 创建 Pull Request

### 代码规范

- 使用 4 空格缩进
- 类名使用 PascalCase
- 函数名使用 snake_case
- 添加必要的中文注释
- 保持代码简洁清晰

### Commit 规范

```
feat: 新功能
fix: 修复 bug
docs: 文档更新
style: 代码格式调整
refactor: 重构
test: 测试相关
chore: 构建/工具变动
```

## 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/yourusername/ps_render_tool.git
cd ps_render_tool

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行
python main.py
```

## 联系方式

如有问题，请通过 Issue 联系我们。
