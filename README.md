# AI 背景词管理器 (AI Context Manager)

一个极简、免安装（Portable .exe）、即开即用的单机离线桌面小工具，支持一键复制常用 AI 背景词到系统剪贴板。

## ✨ 功能特性

- 📁 **分类管理**：支持创建、编辑、删除背景词分类
- 📝 **背景词 CRUD**：支持新增、编辑、删除背景词条目
- 📋 **一键复制**：点击即可将背景词内容复制到系统剪贴板
- 🔍 **实时搜索**：按标题/内容关键词快速过滤
- 💾 **本地存储**：所有数据保存在本地 `data.json`，完全离线运行
- 🎨 **现代化 UI**：基于 CustomTkinter，界面美观且跨分辨率适配

## 🚀 快速开始

### 开发环境运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行应用
python main.py
```

### 打包为可执行文件

```bash
pyinstaller --onefile --noconsole --name "AI背景词管理器" main.py
```

打包后的 `.exe` 文件将位于 `dist/` 目录下。

## 📁 项目结构

```
ai背景词快取器/
├── .clinerules          # 项目规则文件
├── .gitignore           # Git 忽略规则
├── requirements.txt     # Python 依赖
├── DEVELOPMENT_PLAN.md  # 开发计划
├── README.md            # 项目说明
├── main.py              # 应用入口 + UI 层
├── storage.py           # 数据存储层
└── clipboard.py         # 剪贴板交互 + Toast 通知
```

## 🛡️ 技术栈

- **UI 框架**：Python + CustomTkinter
- **数据存储**：本地 JSON 文件
- **剪贴板**：pyperclip
- **打包工具**：PyInstaller

## 📌 注意事项

- 本应用 **100% 离线运行**，不包含任何网络请求或数据遥测
- `data.json` 文件始终与 `.exe` 处于同级目录，实现真正的免安装便携
- 如遇 `data.json` 损坏，应用会自动备份并创建新文件

## 📄 许可证

MIT License