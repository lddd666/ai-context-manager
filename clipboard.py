"""
AI 背景词管理器 — 剪贴板交互层
负责一键复制到系统剪贴板、Toast 通知组件。
"""

import customtkinter as ctk
import pyperclip


def copy_to_clipboard(text: str) -> bool:
    """
    将文本复制到系统剪贴板。
    返回: True 表示成功，False 表示失败
    """
    if not text:
        return False
    try:
        pyperclip.copy(text)
        return True
    except Exception:
        # pyperclip 可能在某些环境下不可用，回退到 tkinter
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
            root.destroy()
            return True
        except Exception:
            return False


class ToastNotification(ctk.CTkToplevel):
    """
    自定义 Toast 通知组件。
    无边框窗口，自动淡出消失。
    """

    def __init__(self, parent, message: str, duration: int = 2000, toast_type: str = "success"):
        """
        初始化 Toast 通知。
        :param parent: 父窗口
        :param message: 显示的消息文本
        :param duration: 显示持续时间（毫秒），默认 2000ms
        :param toast_type: 通知类型 "success" / "error" / "info"
        """
        super().__init__(parent)

        self.duration = duration
        self.message = message
        self.toast_type = toast_type

        # 窗口配置：无边框、置顶
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        # 根据类型设置颜色
        color_map = {
            "success": {"bg": "#2d6a4f", "fg": "#ffffff", "border": "#40916c"},
            "error":   {"bg": "#6a2d2d", "fg": "#ffffff", "border": "#914040"},
            "info":    {"bg": "#2d4a6a", "fg": "#ffffff", "border": "#406091"},
        }
        colors = color_map.get(toast_type, color_map["info"])

        # 配置窗口背景
        self.configure(fg_color=colors["bg"])

        # 内容框架
        self.frame = ctk.CTkFrame(
            self,
            fg_color=colors["bg"],
            corner_radius=8,
            border_width=1,
            border_color=colors["border"]
        )
        self.frame.pack(fill="both", expand=True, padx=2, pady=2)

        # 图标前缀
        icon_map = {
            "success": "✓",
            "error": "✗",
            "info": "ℹ",
        }
        icon = icon_map.get(toast_type, "ℹ")

        # 消息标签
        self.label = ctk.CTkLabel(
            self.frame,
            text=f"  {icon}  {message}",
            font=ctk.CTkFont(family="Microsoft YaHei", size=13),
            text_color=colors["fg"],
            anchor="w"
        )
        self.label.pack(fill="both", expand=True, padx=12, pady=8)

        # 定位到父窗口中心偏上
        self.update_idletasks()
        self._position_toast(parent)

        # 自动消失
        self.after(duration, self._fade_out)

    def _position_toast(self, parent):
        """将 Toast 定位到父窗口的顶部居中位置"""
        try:
            self.update_idletasks()
            toast_width = self.winfo_reqwidth()
            toast_height = self.winfo_reqheight()

            # 获取父窗口位置和尺寸
            parent_x = parent.winfo_rootx()
            parent_y = parent.winfo_rooty()
            parent_width = parent.winfo_width()

            # 计算居中位置（偏顶部）
            x = parent_x + (parent_width - toast_width) // 2
            y = parent_y + 60

            self.geometry(f"+{x}+{y}")
        except Exception:
            # 定位失败时使用默认位置
            self.geometry("+400+100")

    def _fade_out(self):
        """淡出效果并关闭"""
        try:
            current_alpha = self.attributes("-alpha")
            if current_alpha > 0.1:
                self.attributes("-alpha", current_alpha - 0.1)
                self.after(30, self._fade_out)
            else:
                self.destroy()
        except Exception:
            # 如果 alpha 操作失败，直接关闭
            try:
                self.destroy()
            except Exception:
                pass


def show_toast(parent, message: str, duration: int = 2000, toast_type: str = "success") -> ToastNotification:
    """
    显示 Toast 通知的便捷函数。
    :param parent: 父窗口
    :param message: 显示的消息文本
    :param duration: 显示持续时间（毫秒）
    :param toast_type: 通知类型 "success" / "error" / "info"
    :return: ToastNotification 实例
    """
    try:
        toast = ToastNotification(parent, message, duration, toast_type)
        return toast
    except Exception:
        # Toast 创建失败不影响主程序
        return None