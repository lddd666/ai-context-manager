# AI 背景词管理器 — 开发计划

## 📐 架构设计

### 模块拆解

| 层级 | 职责 | 对应文件 |
|------|------|----------|
| **存储层 (Storage)** | JSON 文件的读写、数据结构定义、防御性文件操作 | `storage.py` |
| **剪贴板交互层 (Clipboard)** | 一键复制到系统剪贴板、Toast 通知 | `clipboard.py` |
| **UI 层 (Interface)** | 主窗口布局、背景词列表展示、增删改查交互、搜索过滤 | `main.py`（入口） |

### 数据结构设计 (`data.json`)

```json
{
  "categories": [
    {
      "id": "uuid",
      "name": "分类名称",
      "items": [
        {
          "id": "uuid",
          "title": "背景词标题",
          "content": "背景词正文内容",
          "created_at": "2026-06-03T23:30:00",
          "updated_at": "2026-06-03T23:30:00"
        }
      ]
    }
  ]
}
```

---

## 📋 开发阶段

### 阶段 0：项目初始化
- [ ] 创建项目目录结构
- [ ] 安装依赖：`customtkinter`、`pyperclip`、`pyinstaller`
- [ ] 创建 `requirements.txt`
- [ ] 初始化 Git 仓库，建立 `main` 分支
- [ ] 创建 `.gitignore`

### 阶段 1：搭建基础 UI 骨架
- [ ] 使用 CustomTkinter 创建主窗口（标题、尺寸、主题）
- [ ] 左侧：分类列表面板（带"新增分类"按钮）
- [ ] 右侧：背景词卡片列表区域（带"新增背景词"按钮）
- [ ] 顶部：搜索栏
- [ ] 详情预览/编辑区
- [ ] 确保 UI 在不同分辨率下自适应

### 阶段 2：实现本地 CRUD 操作
- [ ] 存储层 `storage.py`：
  - `get_data_path()` — 获取 `data.json` 路径（兼容开发模式与打包后模式）
  - `load_data()` — 读取 JSON，含文件不存在/JSON 损坏的异常处理
  - `save_data(data)` — 写入 JSON，含权限检查与写入失败回退
  - `add_category()` / `delete_category()` / `rename_category()`
  - `add_item()` / `update_item()` / `delete_item()`
- [ ] UI 层联动：
  - 分类的增删改查绑定到左侧面板
  - 背景词的增删改查绑定到右侧面板
  - 编辑使用弹窗 (CTkToplevel)

### 阶段 3：一键复制与 Toast 通知
- [ ] 剪贴板交互层 `clipboard.py`：
  - `copy_to_clipboard(text)` — 复制文本到系统剪贴板
  - `show_toast(message, duration)` — 自定义 Toast 组件
- [ ] 每个背景词卡片添加"一键复制"按钮
- [ ] 复制成功后触发 Toast 提示

### 阶段 4：搜索与过滤功能
- [ ] 顶部搜索栏实时过滤（按标题/内容关键词匹配）
- [ ] 支持按分类筛选

### 阶段 5：PyInstaller 打包
- [ ] 编写打包脚本/命令
- [ ] 打包为单文件 `.exe`，隐藏控制台
- [ ] 验证打包后 `data.json` 路径正确
- [ ] 测试断网环境下完整功能

---

## 📁 最终项目文件结构

```
ai背景词快取器/
├── .clinerules
├── .gitignore
├── requirements.txt
├── DEVELOPMENT_PLAN.md
├── main.py              # 应用入口 + UI 层
├── storage.py           # 数据存储层
├── clipboard.py         # 剪贴板交互 + Toast 通知
└── README.md
```

---

## 🛡️ 防御性编程要点

- `load_data()` 中：文件不存在 → 自动创建默认空结构；JSON 解析失败 → 备份损坏文件 + 创建新文件 + UI 弹窗提示
- `save_data()` 中：写入前检查目录权限；写入失败 → 回滚到内存中的上一份数据 + UI 弹窗提示
- 所有文件 I/O 操作包裹 `try-except`，绝不让应用 Crash