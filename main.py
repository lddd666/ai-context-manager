"""
AI 背景词管理器 — UI 层 + 应用入口
基于 CustomTkinter 构建现代化桌面界面，联动存储层和剪贴板交互层。

v2: 支持深浅切换、展开折叠、导入导出、拖拽排序、窗口记忆、
    分类排序、标签系统、快捷键。
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
import storage
import clipboard


# ==================== 主题配置 ====================
FONT_FAMILY = "Microsoft YaHei"
APP_TITLE = "AI 背景词管理器"
APP_DEFAULT_SIZE = "1000x680"
APP_MIN_SIZE = (860, 520)

# 初始化主题
settings = storage.get_settings()
ctk.set_appearance_mode(settings.get("theme", "System"))
ctk.set_default_color_theme("blue")


# ==================== 编辑弹窗 ====================

class EditDialog(ctk.CTkToplevel):
    """背景词编辑弹窗（新增/编辑通用）"""

    def __init__(self, parent, title="新增背景词",
                 item_title="", item_content="", item_tags=None, callback=None):
        super().__init__(parent)

        self.callback = callback
        self.result = None

        self.title(title)
        self.geometry("540x480")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - 540) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - 480) // 2
        self.geometry(f"+{x}+{y}")

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=20)

        # 标题
        ctk.CTkLabel(main, text="标题：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.title_entry = ctk.CTkEntry(
            main, placeholder_text="请输入背景词标题",
            height=36, font=ctk.CTkFont(family=FONT_FAMILY, size=13))
        self.title_entry.pack(fill="x", pady=(0, 10))
        if item_title:
            self.title_entry.insert(0, item_title)

        # 内容
        ctk.CTkLabel(main, text="内容：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.content_box = ctk.CTkTextbox(
            main, height=200, font=ctk.CTkFont(family=FONT_FAMILY, size=13), wrap="word")
        self.content_box.pack(fill="both", expand=True, pady=(0, 10))
        if item_content:
            self.content_box.insert("1.0", item_content)

        # 标签
        ctk.CTkLabel(main, text="标签（逗号分隔）：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.tags_entry = ctk.CTkEntry(
            main, placeholder_text="例如: 常用, 重要, 英文",
            height=32, font=ctk.CTkFont(family=FONT_FAMILY, size=13))
        self.tags_entry.pack(fill="x", pady=(0, 12))
        if item_tags:
            self.tags_entry.insert(0, ", ".join(item_tags))

        # 按钮
        btn_frame = ctk.CTkFrame(main, fg_color="transparent")
        btn_frame.pack(fill="x")
        ctk.CTkButton(btn_frame, text="取消", width=90, height=34,
                      fg_color="gray", hover_color="#555555",
                      command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn_frame, text="保存", width=90, height=34,
                      command=self._on_save).pack(side="right")

        self.title_entry.focus_set()

    def _on_save(self):
        title = self.title_entry.get().strip()
        content = self.content_box.get("1.0", "end-1c")
        tags_str = self.tags_entry.get().strip()
        tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []

        if not title:
            messagebox.showwarning("提示", "标题不能为空", parent=self)
            return

        self.result = {"title": title, "content": content, "tags": tags}
        if self.callback:
            self.callback(self.result)
        self.destroy()


class CategoryDialog(ctk.CTkToplevel):
    """分类名称输入弹窗"""

    def __init__(self, parent, title="新增分类", default_name="", callback=None):
        super().__init__(parent)
        self.callback = callback
        self.result = None

        self.title(title)
        self.geometry("380x160")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - 380) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - 160) // 2
        self.geometry(f"+{x}+{y}")

        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(frame, text="分类名称：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold")).pack(anchor="w", pady=(0, 8))
        self.name_entry = ctk.CTkEntry(frame, placeholder_text="请输入分类名称",
                                       height=36, font=ctk.CTkFont(family=FONT_FAMILY, size=13))
        self.name_entry.pack(fill="x", pady=(0, 16))
        if default_name:
            self.name_entry.insert(0, default_name)

        btn = ctk.CTkFrame(frame, fg_color="transparent")
        btn.pack(fill="x")
        ctk.CTkButton(btn, text="取消", width=80, height=32,
                      fg_color="gray", hover_color="#555555",
                      command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn, text="确定", width=80, height=32,
                      command=self._on_confirm).pack(side="right")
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
    """单个背景词条目的卡片组件（支持展开/折叠、标签显示、排序按钮）"""

    def __init__(self, parent, item_data, cat_id,
                 on_copy=None, on_edit=None, on_delete=None,
                 on_move_up=None, on_move_down=None,
                 is_first=False, is_last=False):
        super().__init__(parent, corner_radius=8, border_width=1)

        self.item_data = item_data
        self.cat_id = cat_id
        self.expanded = False

        # 标题行
        title_row = ctk.CTkFrame(self, fg_color="transparent")
        title_row.pack(fill="x", padx=12, pady=(10, 4))

        self.title_label = ctk.CTkLabel(
            title_row, text=item_data.get("title", "无标题"),
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"), anchor="w")
        self.title_label.pack(side="left", fill="x", expand=True)

        # 操作按钮
        btn_bar = ctk.CTkFrame(title_row, fg_color="transparent")
        btn_bar.pack(side="right")

        ctk.CTkButton(btn_bar, text="📋", width=32, height=26,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                      fg_color="#2d6a4f", hover_color="#40916c",
                      command=lambda: on_copy(item_data) if on_copy else None).pack(side="left", padx=2)
        ctk.CTkButton(btn_bar, text="✏", width=30, height=26,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                      fg_color="#2d4a6a", hover_color="#406091",
                      command=lambda: on_edit(cat_id, item_data) if on_edit else None).pack(side="left", padx=2)
        ctk.CTkButton(btn_bar, text="🗑", width=30, height=26,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                      fg_color="#6a2d2d", hover_color="#914040",
                      command=lambda: on_delete(cat_id, item_data) if on_delete else None).pack(side="left", padx=2)

        # 排序按钮
        if on_move_up and not is_first:
            ctk.CTkButton(btn_bar, text="▲", width=26, height=26,
                          font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                          fg_color="#555555", hover_color="#777777",
                          command=lambda: on_move_up(cat_id, item_data["id"])).pack(side="left", padx=2)
        if on_move_down and not is_last:
            ctk.CTkButton(btn_bar, text="▼", width=26, height=26,
                          font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                          fg_color="#555555", hover_color="#777777",
                          command=lambda: on_move_down(cat_id, item_data["id"])).pack(side="left", padx=2)

        # 标签行
        tags = item_data.get("tags", [])
        if tags:
            tag_row = ctk.CTkFrame(self, fg_color="transparent")
            tag_row.pack(fill="x", padx=12, pady=(0, 4))
            for tag in tags:
                ctk.CTkLabel(tag_row, text=f"  {tag}  ",
                             font=ctk.CTkFont(family=FONT_FAMILY, size=10),
                             fg_color=("gray75", "gray25"),
                             corner_radius=4, text_color=("gray20", "gray80")).pack(side="left", padx=(0, 4))

        # 内容预览（可展开/折叠）
        content = item_data.get("content", "")
        preview = content[:100] + ("..." if len(content) > 100 else "")

        self.preview_label = ctk.CTkLabel(
            self, text=preview, font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color="gray", anchor="w", wraplength=750, justify="left")
        self.preview_label.pack(fill="x", padx=12, pady=(0, 4))

        self.full_label = None
        if len(content) > 100:
            self.toggle_btn = ctk.CTkButton(
                self, text="展开 ▼", width=60, height=22,
                font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                fg_color="transparent", text_color="#4a9eff", hover_color=("gray85", "gray20"),
                command=self._toggle_expand)
            self.toggle_btn.pack(anchor="w", padx=12, pady=(0, 8))

    def _toggle_expand(self):
        content = self.item_data.get("content", "")
        if self.expanded:
            if self.full_label:
                self.full_label.pack_forget()
            preview = content[:100] + "..."
            self.preview_label.configure(text=preview)
            self.toggle_btn.configure(text="展开 ▼")
            self.expanded = False
        else:
            self.preview_label.configure(text=content)
            self.toggle_btn.configure(text="收起 ▲")
            self.expanded = True


# ==================== 主应用窗口 ====================

class App(ctk.CTk):
    """AI 背景词管理器主窗口"""

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.current_cat_id = None
        self.current_tag_filter = None

        # 恢复窗口位置
        geo = settings.get("window_geometry")
        if geo:
            try:
                self.geometry(geo)
            except Exception:
                self.geometry(APP_DEFAULT_SIZE)
        else:
            self.geometry(APP_DEFAULT_SIZE)
        self.minsize(*APP_MIN_SIZE)

        self._build_ui()
        self._load_categories()
        self._bind_shortcuts()

        # 退出时保存窗口位置
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _bind_shortcuts(self):
        """绑定快捷键"""
        self.bind("<Control-n>", lambda e: self._on_add_category())
        self.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.bind("<Control-i>", lambda e: self._on_import())
        self.bind("<Control-e>", lambda e: self._on_export())

    def _on_close(self):
        """关闭时保存窗口位置"""
        try:
            storage.update_setting("window_geometry", self.geometry())
        except Exception:
            pass
        self.destroy()

    def _build_ui(self):
        """构建主界面"""

        # ===== 顶部栏 =====
        top_bar = ctk.CTkFrame(self, height=50, corner_radius=0)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        ctk.CTkLabel(top_bar, text="🤖 AI 背景词管理器",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold")).pack(side="left", padx=(16, 8))

        # 主题切换
        self.theme_btn = ctk.CTkButton(
            top_bar, text="🌙", width=36, height=32,
            font=ctk.CTkFont(size=16), fg_color="transparent",
            hover_color=("gray75", "gray25"),
            command=self._toggle_theme)
        self.theme_btn.pack(side="left", padx=4)
        self._update_theme_btn_icon()

        # 导入/导出按钮
        ctk.CTkButton(top_bar, text="📥 导入", width=70, height=30,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                      fg_color="#2d4a6a", hover_color="#406091",
                      command=self._on_import).pack(side="left", padx=4)
        ctk.CTkButton(top_bar, text="📤 导出", width=70, height=30,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                      fg_color="#2d6a4f", hover_color="#40916c",
                      command=self._on_export).pack(side="left", padx=4)

        # 搜索
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self._on_search_change)
        self.search_entry = ctk.CTkEntry(
            top_bar, placeholder_text="🔍 搜索（Ctrl+F）...",
            textvariable=self.search_var, width=280, height=34,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13))
        self.search_entry.pack(side="right", padx=(0, 16))

        self.search_status = ctk.CTkLabel(
            top_bar, text="", font=ctk.CTkFont(family=FONT_FAMILY, size=11), text_color="gray")
        self.search_status.pack(side="right", padx=(0, 8))

        ctk.CTkButton(top_bar, text="✕", width=28, height=28,
                      font=ctk.CTkFont(size=14), fg_color="transparent",
                      hover_color="#444444", text_color="gray",
                      command=self._clear_search).pack(side="right", padx=(0, 4))

        # ===== 标签筛选栏 =====
        self.tag_bar = ctk.CTkFrame(self, height=36, corner_radius=0)
        self.tag_bar.pack(fill="x")
        self.tag_bar.pack_propagate(False)

        ctk.CTkLabel(self.tag_bar, text="🏷 标签：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=11)).pack(side="left", padx=(12, 4))
        self.tag_scroll = ctk.CTkScrollableFrame(self.tag_bar, fg_color="transparent",
                                                  orientation="horizontal", height=30)
        self.tag_scroll.pack(side="left", fill="x", expand=True, padx=4, pady=2)
        self._load_tag_bar()

        # ===== 主内容区 =====
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        content.columnconfigure(0, weight=0, minsize=230)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        self._build_cat_panel(content)
        self._build_items_panel(content)

    def _build_cat_panel(self, parent):
        """左侧分类面板"""
        panel = ctk.CTkFrame(parent, width=230, corner_radius=8)
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        panel.grid_propagate(False)

        # 标题栏
        hdr = ctk.CTkFrame(panel, fg_color="transparent")
        hdr.pack(fill="x", padx=10, pady=(10, 4))
        ctk.CTkLabel(hdr, text="📁 分类",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="+", width=30, height=28,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
                      command=self._on_add_category).pack(side="right")

        # 排序选择
        sort_row = ctk.CTkFrame(panel, fg_color="transparent")
        sort_row.pack(fill="x", padx=10, pady=(0, 4))
        ctk.CTkLabel(sort_row, text="排序：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=11)).pack(side="left")
        self.cat_sort_var = ctk.StringVar(value=settings.get("sort_categories_by", "manual"))
        sort_menu = ctk.CTkOptionMenu(
            sort_row, variable=self.cat_sort_var,
            values=["manual", "name", "created_at", "updated_at"],
            width=130, height=26, font=ctk.CTkFont(family=FONT_FAMILY, size=11),
            command=self._on_cat_sort_change)
        sort_menu.pack(side="left", padx=4)

        # 分类列表
        self.cat_scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.cat_scroll.pack(fill="both", expand=True, padx=4, pady=(4, 4))

        # 操作栏
        footer = ctk.CTkFrame(panel, fg_color="transparent")
        footer.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(footer, text="重命名", width=65, height=26,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                      fg_color="#2d4a6a", hover_color="#406091",
                      command=self._on_rename_category).pack(side="left", padx=(0, 4))
        ctk.CTkButton(footer, text="删除", width=55, height=26,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                      fg_color="#6a2d2d", hover_color="#914040",
                      command=self._on_delete_category).pack(side="left")

    def _build_items_panel(self, parent):
        """右侧背景词面板"""
        panel = ctk.CTkFrame(parent, corner_radius=8)
        panel.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        hdr = ctk.CTkFrame(panel, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(10, 4))
        self.items_title = ctk.CTkLabel(
            hdr, text="📝 背景词列表",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"))
        self.items_title.pack(side="left")

        self.add_item_btn = ctk.CTkButton(
            hdr, text="+ 新增背景词", width=110, height=28,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            command=self._on_add_item)
        self.add_item_btn.pack(side="right")

        self.items_scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.items_scroll.pack(fill="both", expand=True, padx=4, pady=(4, 8))

        self._show_empty("请从左侧选择一个分类\n或创建新分类开始使用")

    def _show_empty(self, text):
        for w in self.items_scroll.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.items_scroll, text=text,
                     font=ctk.CTkFont(family=FONT_FAMILY, size=14),
                     text_color="gray").pack(expand=True, pady=80)

    # ==================== 主题 ====================

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        new_theme = "Light" if current == "Dark" else "Dark"
        ctk.set_appearance_mode(new_theme)
        storage.update_setting("theme", new_theme)
        self._update_theme_btn_icon()

    def _update_theme_btn_icon(self):
        self.theme_btn.configure(text="☀" if ctk.get_appearance_mode() == "Dark" else "🌙")

    # ==================== 标签栏 ====================

    def _load_tag_bar(self):
        for w in self.tag_scroll.winfo_children():
            w.destroy()

        # "全部" 按钮
        all_btn = ctk.CTkButton(
            self.tag_scroll, text="全部", width=50, height=24,
            font=ctk.CTkFont(family=FONT_FAMILY, size=11),
            fg_color=("gray75", "gray25") if self.current_tag_filter is None else "transparent",
            hover_color=("gray65", "gray35"),
            text_color=("gray10", "gray90"),
            command=lambda: self._filter_by_tag(None))
        all_btn.pack(side="left", padx=2)

        for tag in storage.get_all_tags():
            is_active = self.current_tag_filter == tag
            btn = ctk.CTkButton(
                self.tag_scroll, text=tag, width=max(50, len(tag) * 14), height=24,
                font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                fg_color=("gray75", "gray25") if is_active else "transparent",
                hover_color=("gray65", "gray35"),
                text_color=("gray10", "gray90"),
                command=lambda t=tag: self._filter_by_tag(t))
            btn.pack(side="left", padx=2)

    def _filter_by_tag(self, tag):
        self.current_tag_filter = tag
        self._load_tag_bar()
        if self.search_var.get().strip():
            self._do_search(self.search_var.get().strip())
        elif self.current_cat_id:
            self._load_items()

    # ==================== 分类 ====================

    def _load_categories(self):
        for w in self.cat_scroll.winfo_children():
            w.destroy()

        categories = storage.get_categories(self.cat_sort_var.get())

        if not categories:
            ctk.CTkLabel(self.cat_scroll, text="暂无分类\n点击 + 创建",
                         font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                         text_color="gray").pack(pady=30)
            return

        is_manual = self.cat_sort_var.get() == "manual"
        for i, cat in enumerate(categories):
            row = ctk.CTkFrame(self.cat_scroll, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)

            btn = ctk.CTkButton(
                row, text=f"  {cat['name']}", anchor="w", height=34,
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                fg_color=("gray80", "gray20") if cat["id"] == self.current_cat_id else "transparent",
                hover_color=("gray75", "gray25"),
                command=lambda c=cat: self._select_category(c["id"]))
            btn.pack(side="left", fill="x", expand=True)

            if is_manual:
                if i > 0:
                    ctk.CTkButton(row, text="▲", width=22, height=22,
                                  font=ctk.CTkFont(size=10), fg_color="#555555",
                                  hover_color="#777777",
                                  command=lambda cid=cat["id"]: self._move_cat(cid, "up")).pack(side="right", padx=1)
                if i < len(categories) - 1:
                    ctk.CTkButton(row, text="▼", width=22, height=22,
                                  font=ctk.CTkFont(size=10), fg_color="#555555",
                                  hover_color="#777777",
                                  command=lambda cid=cat["id"]: self._move_cat(cid, "down")).pack(side="right", padx=1)

        if self.current_cat_id is None and categories:
            self._select_category(categories[0]["id"])

    def _move_cat(self, cat_id, direction):
        storage.move_category(cat_id, direction)
        self._load_categories()

    def _select_category(self, cat_id):
        self.current_cat_id = cat_id
        self._load_categories()
        self._load_items()

    def _on_cat_sort_change(self, value):
        storage.update_setting("sort_categories_by", value)
        self._load_categories()

    def _on_add_category(self):
        CategoryDialog(self, title="新增分类", callback=self._do_add_category)

    def _do_add_category(self, name):
        result = storage.add_category(name)
        if result["success"]:
            self.current_cat_id = result["data"]["id"]
            self._load_categories()
            self._load_items()
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_rename_category(self):
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return
        name = ""
        for c in storage.get_categories():
            if c["id"] == self.current_cat_id:
                name = c["name"]
                break
        CategoryDialog(self, title="重命名分类", default_name=name, callback=self._do_rename)

    def _do_rename(self, name):
        result = storage.rename_category(self.current_cat_id, name)
        if result["success"]:
            self._load_categories()
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_delete_category(self):
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return
        name = ""
        for c in storage.get_categories():
            if c["id"] == self.current_cat_id:
                name = c["name"]
                break
        if not messagebox.askyesno("确认删除", f"确定要删除分类「{name}」及其所有背景词？", parent=self):
            return
        result = storage.delete_category(self.current_cat_id)
        if result["success"]:
            self.current_cat_id = None
            self._load_categories()
            self._show_empty("请从左侧选择一个分类")
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    # ==================== 背景词条目 ====================

    def _load_items(self):
        for w in self.items_scroll.winfo_children():
            w.destroy()

        if not self.current_cat_id:
            self._show_empty("请从左侧选择一个分类")
            return

        cat_name = ""
        for c in storage.get_categories():
            if c["id"] == self.current_cat_id:
                cat_name = c["name"]
                break
        self.items_title.configure(text=f"📝 {cat_name}")

        items = storage.get_items(self.current_cat_id)

        # 标签过滤
        if self.current_tag_filter:
            items = [i for i in items if self.current_tag_filter in i.get("tags", [])]

        if not items:
            msg = f"未找到标签为「{self.current_tag_filter}」的背景词" if self.current_tag_filter else "该分类下暂无背景词"
            self._show_empty(msg)
            return

        for i, item in enumerate(items):
            card = ItemCard(
                self.items_scroll, item_data=item, cat_id=self.current_cat_id,
                on_copy=self._on_copy, on_edit=self._on_edit, on_delete=self._on_delete,
                on_move_up=self._on_move_up, on_move_down=self._on_move_down,
                is_first=(i == 0), is_last=(i == len(items) - 1))
            card.pack(fill="x", padx=4, pady=4)

    def _on_move_up(self, cat_id, item_id):
        storage.move_item(cat_id, item_id, "up")
        self._load_items()

    def _on_move_down(self, cat_id, item_id):
        storage.move_item(cat_id, item_id, "down")
        self._load_items()

    def _on_add_item(self):
        if not self.current_cat_id:
            messagebox.showinfo("提示", "请先选择一个分类", parent=self)
            return
        EditDialog(self, title="新增背景词", callback=self._do_add)

    def _do_add(self, data):
        result = storage.add_item(self.current_cat_id, data["title"], data["content"], data["tags"])
        if result["success"]:
            self._load_items()
            self._load_tag_bar()
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_edit(self, cat_id, item_data):
        def on_save(data):
            result = storage.update_item(cat_id, item_data["id"], data["title"], data["content"], data["tags"])
            if result["success"]:
                self._load_items()
                self._load_tag_bar()
                clipboard.show_toast(self, result["message"])
            else:
                messagebox.showwarning("提示", result["message"], parent=self)

        EditDialog(self, title="编辑背景词",
                   item_title=item_data.get("title", ""),
                   item_content=item_data.get("content", ""),
                   item_tags=item_data.get("tags", []),
                   callback=on_save)

    def _on_delete(self, cat_id, item_data):
        if not messagebox.askyesno("确认删除", f"确定要删除「{item_data.get('title', '')}」？", parent=self):
            return
        result = storage.delete_item(cat_id, item_data["id"])
        if result["success"]:
            self._load_items()
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("提示", result["message"], parent=self)

    def _on_copy(self, item_data):
        content = item_data.get("content", "")
        title = item_data.get("title", "")
        if not content:
            clipboard.show_toast(self, "内容为空", toast_type="info", duration=1500)
            return
        if clipboard.copy_to_clipboard(content):
            storage.add_to_history(title, content)
            clipboard.show_toast(self, f"已复制「{title}」")
        else:
            clipboard.show_toast(self, "复制失败", toast_type="error")

    # ==================== 搜索 ====================

    def _on_search_change(self, *args):
        kw = self.search_var.get().strip()
        if not kw:
            self.search_status.configure(text="")
            if self.current_cat_id:
                self._load_items()
            else:
                self._show_empty("请从左侧选择一个分类")
            return
        self._do_search(kw)

    def _do_search(self, keyword):
        for w in self.items_scroll.winfo_children():
            w.destroy()

        results = storage.search_items(keyword, self.current_tag_filter)
        self.items_title.configure(text="🔍 搜索结果")
        self.search_status.configure(text=f"找到 {len(results)} 条结果")

        if not results:
            self._show_empty(f"未找到「{keyword}」相关背景词")
            return

        for r in results:
            item = r["item"]
            ctk.CTkLabel(self.items_scroll, text=f"📁 {r['category_name']}",
                         font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                         text_color="gray").pack(fill="x", padx=8, pady=(8, 0))

            card = ItemCard(self.items_scroll, item_data=item, cat_id=r["category_id"],
                            on_copy=self._on_copy, on_edit=self._on_edit, on_delete=self._on_delete)
            card.pack(fill="x", padx=4, pady=2)

    def _clear_search(self):
        self.search_var.set("")
        self.search_entry.focus_set()

    # ==================== 导入导出 ====================

    def _on_export(self):
        path = filedialog.asksaveasfilename(
            title="导出数据", defaultextension=".json",
            filetypes=[("JSON 文件", "*.json")],
            initialfile="ai背景词备份.json")
        if not path:
            return
        result = storage.export_data(path)
        if result["success"]:
            clipboard.show_toast(self, result["message"])
        else:
            messagebox.showwarning("导出失败", result["message"], parent=self)

    def _on_import(self):
        path = filedialog.askopenfilename(
            title="导入数据", filetypes=[("JSON 文件", "*.json")])
        if not path:
            return

        # 弹窗选择导入模式
        mode_win = ctk.CTkToplevel(self)
        mode_win.title("导入模式")
        mode_win.geometry("340x180")
        mode_win.resizable(False, False)
        mode_win.transient(self)
        mode_win.grab_set()
        mode_win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - 340) // 2
        y = self.winfo_rooty() + (self.winfo_height() - 180) // 2
        mode_win.geometry(f"+{x}+{y}")

        f = ctk.CTkFrame(mode_win, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(f, text="选择导入模式：",
                     font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold")).pack(anchor="w", pady=(0, 12))

        chosen = {"mode": "merge"}

        def do_import():
            mode_win.destroy()
            result = storage.import_data(path, chosen["mode"])
            if result["success"]:
                clipboard.show_toast(self, result["message"])
                self.current_cat_id = None
                self._load_categories()
                self._load_items()
                self._load_tag_bar()
            else:
                messagebox.showwarning("导入失败", result["message"], parent=self)

        def pick_merge():
            chosen["mode"] = "merge"
            do_import()

        def pick_replace():
            chosen["mode"] = "replace"
            do_import()

        ctk.CTkButton(f, text="合并导入（推荐）", height=36,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                      command=pick_merge).pack(fill="x", pady=(0, 8))
        ctk.CTkButton(f, text="完全替换", height=36,
                      font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                      fg_color="#6a2d2d", hover_color="#914040",
                      command=pick_replace).pack(fill="x")


# ==================== 入口 ====================

if __name__ == "__main__":
    app = App()
    app.mainloop()