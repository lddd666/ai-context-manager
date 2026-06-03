"""
AI 背景词管理器 — 数据存储层
负责 JSON 文件的读写、数据结构定义、防御性文件操作。
所有文件 I/O 操作均包裹 try-except，绝不让应用 Crash。
"""

import json
import os
import sys
import shutil
import uuid
from datetime import datetime


def _get_base_path() -> str:
    """
    获取数据文件所在的基础目录。
    - 打包后：与 .exe 同级目录
    - 开发模式：与脚本同级目录
    """
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的模式
        return os.path.abspath(os.path.dirname(sys.executable))
    else:
        # 开发模式
        return os.path.abspath(os.path.dirname(__file__))


def get_data_path() -> str:
    """获取 data.json 的完整路径"""
    return os.path.join(_get_base_path(), "data.json")


def _get_default_data() -> dict:
    """返回默认的空数据结构"""
    return {"categories": []}


def _generate_id() -> str:
    """生成唯一 ID"""
    return str(uuid.uuid4())


def _get_timestamp() -> str:
    """获取当前时间戳（ISO 格式）"""
    return datetime.now().isoformat(timespec='seconds')


def load_data() -> dict:
    """
    加载 data.json 数据。
    防御性逻辑：
    - 文件不存在 → 自动创建默认空结构
    - JSON 解析失败 → 备份损坏文件 + 创建新文件 + 返回默认数据
    - 其他异常 → 返回默认数据
    """
    data_path = get_data_path()
    default_data = _get_default_data()

    if not os.path.exists(data_path):
        # 文件不存在，创建默认数据文件
        save_data(default_data)
        return default_data

    try:
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # 验证基本结构
        if not isinstance(data, dict) or "categories" not in data:
            raise ValueError("数据结构不合法：缺少 'categories' 字段")
        return data
    except (json.JSONDecodeError, ValueError) as e:
        # JSON 损坏或结构不合法，备份并重建
        _backup_corrupted_file(data_path)
        save_data(default_data)
        return default_data
    except PermissionError:
        # 权限不足，返回默认数据（不写入）
        return default_data
    except Exception:
        # 其他未知异常，返回默认数据
        return default_data


def save_data(data: dict) -> bool:
    """
    保存数据到 data.json。
    防御性逻辑：
    - 写入前检查目录权限
    - 先写入临时文件，再原子性替换（防止写入中断导致文件损坏）
    - 写入失败返回 False
    """
    data_path = get_data_path()

    try:
        # 确保目录存在且可写
        dir_path = os.path.dirname(data_path)
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)

        # 写入临时文件
        temp_path = data_path + ".tmp"
        with open(temp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # 原子性替换
        if os.path.exists(data_path):
            os.replace(temp_path, data_path)
        else:
            os.rename(temp_path, data_path)

        return True
    except PermissionError:
        return False
    except Exception:
        # 清理临时文件
        temp_path = data_path + ".tmp"
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
        return False


def _backup_corrupted_file(data_path: str) -> None:
    """备份损坏的数据文件"""
    try:
        backup_path = data_path + f".bak.{datetime.now().strftime('%Y%m%d%H%M%S')}"
        shutil.copy2(data_path, backup_path)
    except Exception:
        # 备份失败也不影响主流程
        pass


# ==================== 分类操作 ====================

def add_category(name: str) -> dict:
    """
    新增分类。
    返回: {"success": bool, "data": dict, "message": str}
    """
    if not name or not name.strip():
        return {"success": False, "data": None, "message": "分类名称不能为空"}

    data = load_data()
    # 检查重名
    for cat in data["categories"]:
        if cat["name"] == name.strip():
            return {"success": False, "data": None, "message": f"分类 '{name.strip()}' 已存在"}

    new_cat = {
        "id": _generate_id(),
        "name": name.strip(),
        "items": [],
        "created_at": _get_timestamp(),
        "updated_at": _get_timestamp()
    }
    data["categories"].append(new_cat)

    if save_data(data):
        return {"success": True, "data": new_cat, "message": "分类创建成功"}
    else:
        return {"success": False, "data": None, "message": "保存数据失败，请检查文件权限"}


def delete_category(cat_id: str) -> dict:
    """
    删除分类。
    返回: {"success": bool, "message": str}
    """
    data = load_data()
    for i, cat in enumerate(data["categories"]):
        if cat["id"] == cat_id:
            data["categories"].pop(i)
            if save_data(data):
                return {"success": True, "message": "分类已删除"}
            else:
                return {"success": False, "message": "保存数据失败，请检查文件权限"}

    return {"success": False, "message": "未找到该分类"}


def rename_category(cat_id: str, new_name: str) -> dict:
    """
    重命名分类。
    返回: {"success": bool, "message": str}
    """
    if not new_name or not new_name.strip():
        return {"success": False, "message": "分类名称不能为空"}

    data = load_data()
    # 检查重名
    for cat in data["categories"]:
        if cat["id"] != cat_id and cat["name"] == new_name.strip():
            return {"success": False, "message": f"分类 '{new_name.strip()}' 已存在"}

    for cat in data["categories"]:
        if cat["id"] == cat_id:
            cat["name"] = new_name.strip()
            cat["updated_at"] = _get_timestamp()
            if save_data(data):
                return {"success": True, "message": "分类已重命名"}
            else:
                return {"success": False, "message": "保存数据失败，请检查文件权限"}

    return {"success": False, "message": "未找到该分类"}


def get_categories() -> list:
    """获取所有分类列表"""
    data = load_data()
    return data.get("categories", [])


# ==================== 背景词条目操作 ====================

def add_item(cat_id: str, title: str, content: str) -> dict:
    """
    新增背景词条目。
    返回: {"success": bool, "data": dict, "message": str}
    """
    if not title or not title.strip():
        return {"success": False, "data": None, "message": "标题不能为空"}

    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            new_item = {
                "id": _generate_id(),
                "title": title.strip(),
                "content": content or "",
                "created_at": _get_timestamp(),
                "updated_at": _get_timestamp()
            }
            cat["items"].append(new_item)
            cat["updated_at"] = _get_timestamp()

            if save_data(data):
                return {"success": True, "data": new_item, "message": "背景词已添加"}
            else:
                return {"success": False, "data": None, "message": "保存数据失败，请检查文件权限"}

    return {"success": False, "data": None, "message": "未找到该分类"}


def update_item(cat_id: str, item_id: str, title: str = None, content: str = None) -> dict:
    """
    更新背景词条目。
    返回: {"success": bool, "message": str}
    """
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            for item in cat["items"]:
                if item["id"] == item_id:
                    if title is not None:
                        if not title.strip():
                            return {"success": False, "message": "标题不能为空"}
                        item["title"] = title.strip()
                    if content is not None:
                        item["content"] = content
                    item["updated_at"] = _get_timestamp()
                    cat["updated_at"] = _get_timestamp()

                    if save_data(data):
                        return {"success": True, "message": "背景词已更新"}
                    else:
                        return {"success": False, "message": "保存数据失败，请检查文件权限"}

            return {"success": False, "message": "未找到该背景词条目"}

    return {"success": False, "message": "未找到该分类"}


def delete_item(cat_id: str, item_id: str) -> dict:
    """
    删除背景词条目。
    返回: {"success": bool, "message": str}
    """
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            for i, item in enumerate(cat["items"]):
                if item["id"] == item_id:
                    cat["items"].pop(i)
                    cat["updated_at"] = _get_timestamp()

                    if save_data(data):
                        return {"success": True, "message": "背景词已删除"}
                    else:
                        return {"success": False, "message": "保存数据失败，请检查文件权限"}

            return {"success": False, "message": "未找到该背景词条目"}

    return {"success": False, "message": "未找到该分类"}


def get_items(cat_id: str) -> list:
    """获取指定分类下的所有背景词条目"""
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            return cat.get("items", [])
    return []


def search_items(keyword: str) -> list:
    """
    搜索背景词条目（按标题和内容关键词匹配）。
    返回: [{"category_name": str, "category_id": str, "item": dict}, ...]
    """
    if not keyword or not keyword.strip():
        return []

    keyword_lower = keyword.strip().lower()
    results = []
    data = load_data()

    for cat in data["categories"]:
        for item in cat.get("items", []):
            if (keyword_lower in item.get("title", "").lower() or
                    keyword_lower in item.get("content", "").lower()):
                results.append({
                    "category_name": cat["name"],
                    "category_id": cat["id"],
                    "item": item
                })

    return results