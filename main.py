"""
AI 背景词管理器 — UI 层 + 应用入口
基于 CustomTkinter 构建现代化桌面界面，联动存储层和剪贴板交互层。
"""

import customtkinter as ctk
from tkinter import messagebox
import storage
import clipboard


# ==================== 主题配置 ====================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

APP_TITLE = "AI 背景词管理器"
APP_SIZE = "960x640"
APP_MIN_SIZE = (800, 500)

# 全局字体配置（微软雅黑，笔画更粗更清晰）
FONT_FAMILY = "Microsoft YaHei"


# ==================== 编辑弹窗 ====================

class EditDialog(ctk.CTkToplevel):
    """背景词编辑弹窗（新增/编辑通用）"""

    def __init__(self, parent, title: str = "新增背景词",
                 item_title: str = "", item_content: str = "", callback=None):
        super().__init__(parent)

        self.callback = callback
        self.result = None

        # 窗口配置
        self.title(title)
        self.geometry("520x400")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # 居中显示
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - 520) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - 400) // 2
        self.geometry(f"+{x}+{y}")

        # 主框架
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # 标题输入
        ctk.CTkLabel(self.main_frame, text="标题：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.title_entry = ctk.CTkEntry(
            self.main_frame, placeholder_text="请输入背景词标题",
            height=36, font=ctk.CTkFont(family=FONT_FAMILY, size=13)
        )
        self.title_entry.pack(fill="x", pady=(0, 12))
        if item_title:
            self.title_entry.insert(0, item_title)

        # 内容输入
        ctk.CTkLabel(self.main_frame, text="内容：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.content_textbox = ctk.CTkTextbox(
            self.main_frame, height=200, font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            wrap="word"
        )
        self.content_textbox.pack(fill="both", expand=True, pady=(0, 16))
        if item_content:
            self.content_textbox.insert("1.0", item_content)

        # 按钮区域
        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(fill="x")

        ctk.CTkButton(
            btn_frame, text="取消", width=100, height=36,
            fg_color="gray", hover_color="#555555",
            command=self.destroy
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_frame, text="保存", width=100, height=36,
            command=self._on_save
        ).pack(side="right")

        # 聚焦标题输入框
        self.title_entry.focus_set()

    def _on_save(self):
        title = self.title_entry.get().strip()
        content = self.content_textbox.get("1.0", "end-1c")

        if not title:
            messagebox.showwarning("提示", "标题不能为空", parent=self)
            return

        self.result = {"title": title, "content": content}
        if self.callback:
            self.callback(self.result)
        self.destroy()


class CategoryDialog(ctk.CTkToplevel):
    """分类名称输入弹窗（新增/重命名通用）"""

    def __init__(self, parent, title: str = "新增分类",
                 default_name: str = "", callback=None):
        super().__init__(parent)

        self.callback = callback
        self.result = None

        # 窗口配置
        self.title(title)
        self.geometry("380x160")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # 居中显示
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - 380) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - 160) // 2
        self.geometry(f"+{x}+{y}")

        # 主框架
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(main_frame, text="分类名称：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 8))

        self.name_entry = ctk.CTkEntry(
            main_frame, placeholder_text="请输入分类名称",
            height=36, font=ctk.CTkFont(family=FONT_FAMILY, size=13)
        )
        self.name_entry.pack(fill="x", pady=(0, 16))
        if default_name:
            self.name_entry.insert(0, default_name)

        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x")

        ctk.CTkButton(
            btn_frame, text="取消", width=80, height=32,
            fg_color="gray", hover_color="#555555",
            command=self.destroy
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_frame, text="确定", width=80, height=32,
            command=self._on_confirm
        ).pack(side="right")

        self.name_entry.focus_set()

    def _on_confirm(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("提示", "分类名称不能为空", parent=self)
            return
        self.result = name
        if self.callback:
            self.callback(name)
        self.destroy()


# ==================== 背景词卡片 ====================

class ItemCard(ctk.CTkFrame):
    """单个背景词条目的卡片组件"""

    def __init__(self, parent, item_data: dict, cat_id: str,
                 on_copy=None, on_edit=None, on_delete=None):
        super().__init__(parent, corner_radius=8, border_width=1)

        self.item_data = item_data
        self.cat_id = cat_id

        # 标题行
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=12, pady=(10, 4))

        self.title_label = ctk.CTkLabel(
            title_frame,
            text=item_data.get("title", "无标题"),
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            anchor="w"
        )
        self.title_label.pack(side="left", fill="x", expand=True)

        # 操作按钮
        btn_frame = ctk.CTkFrame(title_frame, fg_color="transparent")
        btn_frame.pack(side="right")

        # 一键复制按钮
        ctk.CTkButton(
            btn_frame, text="📋 复制", width=70, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            fg_color="#2d6a4f", hover_color="#40916c",
            command=lambda: on_copy(item_data) if on_copy else None
        ).pack(side="left", padx=(0, 4))

        # 编辑按钮
        ctk.CTkButton(
            btn_frame, text="✏", width=32, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            fg_color="#2d4a6a", hover_color="#406091",
            command=lambda: on_edit(cat_id, item_data) if on_edit else None
        ).pack(side="left", padx=(0, 4))

        # 删除按钮
        ctk.CTkButton(
            btn_frame, text="🗑", width=32, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            fg_color="#6a2d2d", hover_color="#914040",
            command=lambda: on_delete(cat_id, item_data) if on_delete else None
        ).pack(side="left")

        # 内容预览
        content = item_data.get("content", "")
        preview = content[:120] + ("..." if len(content) > 120 else "")
        if preview:
            self.content_label = ctk.CTkLabel(
                self,
                text=preview,
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                text_color="gray",
                anchor="w",
                wraplength=700,
                justify="left"
            )
            self.content_label.pack(fill="x", padx=12, pady=(0, 10))


# ==================== 主应用窗口 ====================

class App(ctk.CTk):
    """AI 背景词管理器主窗口"""

    def __init__(self):
        super().__init__()

        # 窗口基础配置
        self.title(APP_TITLE)
        self.geometry(APP_SIZE)
        self.minsize(*APP_MIN_SIZE)

        # 当前选中的分类 ID
        self.current_cat_id = None

        # 构建 UI
        self._build_ui()

        # 加载数据
        self._load_categories()

    def _build_ui(self):
        """构建主界面布局"""

        # ===== 顶部搜索栏 =====
        self.search_frame = ctk.CTkFrame(self, height=50, corner_radius=0)
        self.search_frame.pack(fill="x", padx=0, pady=0)
        self.search_frame.pack_propagate(False)

        # Logo / 标题
        self.logo_label = ctk.CTkLabel(
            self.search_frame,
            text="🤖 AI 背景词管理器",
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold")
        )
        self.logo_label.pack(side="left", padx=(16, 12))

        # 搜索输入框
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self._on_search_change)

        self.search_entry = ctk.CTkEntry(
            self.search_frame,
            placeholder_text="🔍 搜索背景词（标题/内容）...",
            textvariable=self.search_var,
            width=350, height=36,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13)
        )
        self.search_entry.pack(side="right", padx=(0, 16))

        # 搜索状态标签
        self.search_status = ctk.CTkLabel(
            self.search_frame, text="",
            font=ctk.CTkFont(family=FONT_FAMILY, size=11), text_color="gray"
        )
        self.search_status.pack(side="right", padx=(0, 8))

        # 清除搜索按钮
        self.clear_search_btn = ctk.CTkButton(
            self.search_frame, text="✕", width=32, height=32,
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            fg_color="transparent", hover_color="#444444",
            text_color="gray",
            command=self._clear_search
        )
        self.clear_search_btn.pack(side="right", padx=(0, 4))

        # ===== 主内容区域（左右分栏） =====
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=8, pady=(8, 8))

        # 配置网格权重：左侧固定宽度，右侧自适应
        self.content_frame.columnconfigure(0, weight=0, minsize=220)
        self.content_frame.columnconfigure(1, weight=1)
        self.content_frame.rowconfigure(0, weight=1)

        # ----- 左侧：分类面板 -----
        self._build_category_panel()

        # ----- 右侧：背景词列表面板 -----
        self._build_items_panel()

    def _build_category_panel(self):
        """构建左侧分类面板"""
        self.cat_panel = ctk.CTkFrame(self.content_frame, width=220, corner_radius=8)
        self.cat_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.cat_panel.grid_propagate(False)

        # 分类标题栏
        cat_header = ctk.CTkFrame(self.cat_panel, fg_color="transparent")
        cat_header.pack(fill="x", padx=10, pady=(10, 4))

        ctk.CTkLabel(
            cat_header, text="📁 分类",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(
            cat_header, text="+", width=30, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            command=self._on_add_category
        ).pack(side="right")

        # 分类列表（可滚动区域）
        self.cat_scroll = ctk.CTkScrollableFrame(
            self.cat_panel, fg_color="transparent"
        )
        self.cat_scroll.pack(fill="both", expand=True, padx=4, pady=(4, 4))

        # 分类操作按钮栏
        cat_footer = ctk.CTkFrame(self.cat_panel, fg_color="transparent", height=36)
        cat_footer.pack(fill="x", padx=10, pady=(0, 10))

        self.rename_cat_btn = ctk.CTkButton(
            cat_footer, text="重命名", width=70, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            fg_color="#2d4a6a", hover_color="#406091",
            command=self._on_rename_category
        )
        self.rename_cat_btn.pack(side="left", padx=(0, 4))

        self.delete_cat_btn = ctk.CTkButton(
            cat_footer, text="删除", width=60, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            fg_color="#6a2d2d", hover_color="#914040",
            command=self._on_delete_category
        )
        self.delete_cat_btn.pack(side="left")

    def _build_items_panel(self):
        """构建右侧背景词列表面板"""
        self.items_panel = ctk.CTkFrame(self.content_frame, corner_radius=8)
        self.items_panel.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        # 背景词标题栏
        items_header = ctk.CTkFrame(self.items_panel, fg_color="transparent")
        items_header.pack(fill="x", padx=12, pady=(10, 4))

        self.items_title_label = ctk.CTkLabel(
            items_header, text="📝 背景词列表",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold")
        )
        self.items_title_label.pack(side="left")

        self.add_item_btn = ctk.CTkButton(
            items_header, text="+ 新增背景词", width=110, height=30,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            command=self._on_add_item
        )
        self.add_item_btn.pack(side="right")

        # 背景词列表（可滚动区域）
        self.items_scroll = ctk.CTkScrollableFrame(
            self.items_panel, fg_color="transparent"
        )
        self.items_scroll.pack(fill="both", expand=True, padx=4, pady=(4, 8))

        # 空状态提示
        self.empty_label = ctk.CTkLabel(
            self.items_scroll,
            text="请从左侧选择一个分类\n或创建新分类开始使用",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            text_color="gray"
        )
        self.empty_label.pack(expand=True, pady=80)

    # ==================== 分类操作 ====================

    def _load_categories(self):
        """加载并渲染分类列表"""
        # 清除现有分类按钮
        for widget in self.cat_scroll.winfo_children():
            widget.destroy()

        categories = storage.get_categories()

        if not categories:
            empty = ctk.CTkLabel(
                self.cat_scroll,
                text="暂无分类\n点击 + 创建",
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                text_color="gray"
            )
            empty.pack(pady=30)
            return

        for cat in categories:
            cat_btn = ctk.CTkButton(
                self.cat_scroll,
                text=f"  {cat['name']}",
                anchor="w",
                height=36,
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                fg_color="transparent",
                hover_color=("gray75", "gray25"),
                command=lambda c=cat: self._select_category(c["id"])
            )
            cat_btn.pack(fill="x", padx=4, pady=2)

            # 高亮当前选中分类
            if cat["id"] == self.current_cat_id:
                cat_btn.configure(fg_color=("gray80", "gray20"))

        # 如果没有选中分类但有分类，自动选中第一个
        if self.current_cat_id is None and categories:
            self._select_category(categories[0]["id"])

    def _select_category(self, cat_id: str):
        """选中一个分类"""
        self.current_cat_id = cat_id
        self._load_categories()  # 刷新高亮
        self._load_items()  # 加载该分类的背景词

    def _on_add_category(self):
        """新增分类"""
        CategoryDialog(
            self, title="新增分类",
            callback=self._do_add_category
        )

    def _do_add_category(self, name: str):
        result = storage.add_category(name)
        if result["success"]:
            self.current_cat_id = result["data"]["id"]
            self._load_categories()
            self._load_items()
            clipboard.show_toast(self, result["message"], toast_type="success")
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_rename_category(self):
        """重命名当前选中的分类"""
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return

        # 获取当前分类名称
        categories = storage.get_categories()
        current_name = ""
        for cat in categories:
            if cat["id"] == self.current_cat_id:
                current_name = cat["name"]
                break

        CategoryDialog(
            self, title="重命名分类",
            default_name=current_name,
            callback=self._do_rename_category
        )

    def _do_rename_category(self, new_name: str):
        result = storage.rename_category(self.current_cat_id, new_name)
        if result["success"]:
            self._load_categories()
            clipboard.show_toast(self, result["message"], toast_type="success")
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_delete_category(self):
        """删除当前选中的分类"""
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return

        # 获取分类名称
        categories = storage.get_categories()
        cat_name = ""
        for cat in categories:
            if cat["id"] == self.current_cat_id:
                cat_name = cat["name"]
                break

        confirm = messagebox.askyesno(
            "确认删除",
            f"确定要删除分类「{cat_name}」吗？\n该分类下的所有背景词也将被删除。",
            parent=self
        )
        if not confirm:
            return

        result = storage.delete_category(self.current_cat_id)
        if result["success"]:
            self.current_cat_id = None
            self._load_categories()
            self._clear_items_panel()
            clipboard.show_toast(self, result["message"], toast_type="success")
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    # ==================== 背景词条目操作 ====================

    def _load_items(self):
        """加载并渲染当前分类下的背景词条目"""
        # 清除现有卡片
        for widget in self.items_scroll.winfo_children():
            widget.destroy()

        if not self.current_cat_id:
            self.empty_label = ctk.CTkLabel(
                self.items_scroll,
                text="请从左侧选择一个分类",
                font=ctk.CTkFont(family=FONT_FAMILY, size=14),
                text_color="gray"
            )
            self.empty_label.pack(expand=True, pady=80)
            return

        # 获取分类名称
        categories = storage.get_categories()
        cat_name = ""
        for cat in categories:
            if cat["id"] == self.current_cat_id:
                cat_name = cat["name"]
                break

        self.items_title_label.configure(text=f"📝 {cat_name}")

        items = storage.get_items(self.current_cat_id)

        if not items:
            self.empty_label = ctk.CTkLabel(
                self.items_scroll,
                text="该分类下暂无背景词\n点击「+ 新增背景词」添加",
                font=ctk.CTkFont(family=FONT_FAMILY, size=14),
                text_color="gray"
            )
            self.empty_label.pack(expand=True, pady=80)
            return

        for item in items:
            card = ItemCard(
                self.items_scroll,
                item_data=item,
                cat_id=self.current_cat_id,
                on_copy=self._on_copy_item,
                on_edit=self._on_edit_item,
                on_delete=self._on_delete_item
            )
            card.pack(fill="x", padx=4, pady=4)

    def _clear_items_panel(self):
        """清空右侧背景词面板"""
        for widget in self.items_scroll.winfo_children():
            widget.destroy()
        self.items_title_label.configure(text="📝 背景词列表")
        self.empty_label = ctk.CTkLabel(
            self.items_scroll,
            text="请从左侧选择一个分类\n或创建新分类开始使用",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            text_color="gray"
        )
        self.empty_label.pack(expand=True, pady=80)

    def _on_add_item(self):
        """新增背景词"""
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return

        EditDialog(
            self, title="新增背景词",
            callback=self._do_add_item
        )

    def _do_add_item(self, data: dict):
        result = storage.add_item(self.current_cat_id, data["title"], data["content"])
        if result["success"]:
            self._load_items()
            clipboard.show_toast(self, result["message"], toast_type="success")
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_edit_item(self, cat_id: str, item_data: dict):
        """编辑背景词"""

        def on_save(data):
            result = storage.update_item(cat_id, item_data["id"], data["title"], data["content"])
            if result["success"]:
                self._load_items()
                clipboard.show_toast(self, result["message"], toast_type="success")
            else:
                messagebox.showwarning("提示", result["message"], parent=self)

        EditDialog(
            self, title="编辑背景词",
            item_title=item_data.get("title", ""),
            item_content=item_data.get("content", ""),
            callback=on_save
        )

    def _on_delete_item(self, cat_id: str, item_data: dict):
        """删除背景词"""
        confirm = messagebox.askyesno(
            "确认删除",
            f"确定要删除背景词「{item_data.get('title', '')}」吗？",
            parent=self
        )
        if not confirm:
            return

        result = storage.delete_item(cat_id, item_data["id"])
        if result["success"]:
            self._load_items()
            clipboard.show_toast(self, result["message"], toast_type="success")
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_copy_item(self, item_data: dict):
        """一键复制背景词内容到剪贴板"""
        content = item_data.get("content", "")
        title = item_data.get("title", "")

        if not content:
            clipboard.show_toast(self, "该背景词内容为空", toast_type="info", duration=1500)
            return

        if clipboard.copy_to_clipboard(content):
            clipboard.show_toast(self, f"已复制「{title}」到剪贴板", toast_type="success")
        else:
            clipboard.show_toast(self, "复制失败，请重试", toast_type="error")

    # ==================== 搜索功能 ====================

    def _on_search_change(self, *args):
        """搜索输入框内容变化时触发"""
        keyword = self.search_var.get().strip()
        if not keyword:
            self.search_status.configure(text="")
            if self.current_cat_id:
                self._load_items()
            else:
                self._clear_items_panel()
            return

        self._do_search(keyword)

    def _do_search(self, keyword: str):
        """执行搜索并显示结果"""
        # 清除现有卡片
        for widget in self.items_scroll.winfo_children():
            widget.destroy()

        results = storage.search_items(keyword)
        self.items_title_label.configure(text="🔍 搜索结果")
        self.search_status.configure(text=f"找到 {len(results)} 条结果")

        if not results:
            empty = ctk.CTkLabel(
                self.items_scroll,
                text=f"未找到包含「{keyword}」的背景词",
                font=ctk.CTkFont(family=FONT_FAMILY, size=14),
                text_color="gray"
            )
            empty.pack(expand=True, pady=80)
            return

        for result in results:
            item = result["item"]
            cat_id = result["category_id"]
            cat_name = result["category_name"]

            # 分类标签
            cat_label = ctk.CTkLabel(
                self.items_scroll,
                text=f"📁 {cat_name}",
                font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                text_color="gray",
                anchor="w"
            )
            cat_label.pack(fill="x", padx=8, pady=(8, 0))

            card = ItemCard(
                self.items_scroll,
                item_data=item,
                cat_id=cat_id,
                on_copy=self._on_copy_item,
                on_edit=self._on_edit_item,
                on_delete=self._on_delete_item
            )
            card.pack(fill="x", padx=4, pady=2)

    def _clear_search(self):
        """清除搜索"""
        self.search_var.set("")
        self.search_entry.focus_set()


# ==================== 应用入口 ====================

if __name__ == "__main__":
    app = App()
    app.mainloop()