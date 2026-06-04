"""
AI 背景词管理器 — 数据存储层
负责 JSON 文件的读写、数据结构定义、防御性文件操作。
所有文件 I/O 操作均包裹 try-except，绝不让应用 Crash。

v2: 支持排序、标签、导入导出、配置持久化、复制历史。
"""

import json
import os
import sys
import shutil
import uuid
from datetime import datetime


# ==================== 基础工具 ====================

def _get_base_path() -> str:
    """
    获取数据文件所在的基础目录。
    - 打包后：与 .exe 同级目录
    - 开发模式：与脚本同级目录
    """
    if getattr(sys, 'frozen', False):
        return os.path.abspath(os.path.dirname(sys.executable))
    else:
        return os.path.abspath(os.path.dirname(__file__))


def get_data_path() -> str:
    """获取 data.json 的完整路径"""
    return os.path.join(_get_base_path(), "data.json")


def _get_default_settings() -> dict:
    """返回默认配置"""
    return {
        "theme": "System",
        "window_geometry": None,
        "sort_categories_by": "manual",
        "sort_items_by": "manual",
        "max_history": 50
    }


def _get_default_data() -> dict:
    """返回默认的空数据结构"""
    return {
        "categories": [],
        "settings": _get_default_settings(),
        "history": []
    }


def _generate_id() -> str:
    """生成唯一 ID"""
    return str(uuid.uuid4())


def _get_timestamp() -> str:
    """获取当前时间戳（ISO 格式）"""
    return datetime.now().isoformat(timespec='seconds')


# ==================== 数据迁移 ====================

def _migrate_data(data: dict) -> dict:
    """
    旧版数据结构自动迁移到新版。
    确保向后兼容，不丢失任何数据。
    """
    changed = False

    # 迁移 settings
    if "settings" not in data:
        data["settings"] = _get_default_settings()
        changed = True
    else:
        defaults = _get_default_settings()
        for key, val in defaults.items():
            if key not in data["settings"]:
                data["settings"][key] = val
                changed = True

    # 迁移 history
    if "history" not in data:
        data["history"] = []
        changed = True

    # 迁移分类和条目的 order / tags 字段
    for i, cat in enumerate(data.get("categories", [])):
        if "order" not in cat:
            cat["order"] = i
            changed = True
        for j, item in enumerate(cat.get("items", [])):
            if "order" not in item:
                item["order"] = j
                changed = True
            if "tags" not in item:
                item["tags"] = []
                changed = True

    if changed:
        save_data(data)

    return data


# ==================== 数据读写 ====================

def load_data() -> dict:
    """
    加载 data.json 数据。
    防御性逻辑：
    - 文件不存在 → 自动创建默认空结构
    - JSON 解析失败 → 备份损坏文件 + 创建新文件 + 返回默认数据
    - 数据结构过旧 → 自动迁移
    """
    data_path = get_data_path()
    default_data = _get_default_data()

    if not os.path.exists(data_path):
        save_data(default_data)
        return default_data

    try:
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict) or "categories" not in data:
            raise ValueError("数据结构不合法：缺少 'categories' 字段")
        # 自动迁移旧版数据
        data = _migrate_data(data)
        return data
    except (json.JSONDecodeError, ValueError):
        _backup_corrupted_file(data_path)
        save_data(default_data)
        return default_data
    except PermissionError:
        return default_data
    except Exception:
        return default_data


def save_data(data: dict) -> bool:
    """
    保存数据到 data.json。
    防御性逻辑：
    - 先写入临时文件，再原子性替换
    - 写入失败返回 False
    """
    data_path = get_data_path()

    try:
        dir_path = os.path.dirname(data_path)
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)

        temp_path = data_path + ".tmp"
        with open(temp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        if os.path.exists(data_path):
            os.replace(temp_path, data_path)
        else:
            os.rename(temp_path, data_path)

        return True
    except PermissionError:
        return False
    except Exception:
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
        pass


# ==================== 分类操作 ====================

def add_category(name: str) -> dict:
    """新增分类"""
    if not name or not name.strip():
        return {"success": False, "data": None, "message": "分类名称不能为空"}

    data = load_data()
    for cat in data["categories"]:
        if cat["name"] == name.strip():
            return {"success": False, "data": None, "message": f"分类 '{name.strip()}' 已存在"}

    new_cat = {
        "id": _generate_id(),
        "name": name.strip(),
        "items": [],
        "order": len(data["categories"]),
        "created_at": _get_timestamp(),
        "updated_at": _get_timestamp()
    }
    data["categories"].append(new_cat)

    if save_data(data):
        return {"success": True, "data": new_cat, "message": "分类创建成功"}
    else:
        return {"success": False, "data": None, "message": "保存数据失败，请检查文件权限"}


def delete_category(cat_id: str) -> dict:
    """删除分类"""
    data = load_data()
    for i, cat in enumerate(data["categories"]):
        if cat["id"] == cat_id:
            data["categories"].pop(i)
            # 重新排列 order
            for idx, c in enumerate(data["categories"]):
                c["order"] = idx
            if save_data(data):
                return {"success": True, "message": "分类已删除"}
            else:
                return {"success": False, "message": "保存数据失败，请检查文件权限"}

    return {"success": False, "message": "未找到该分类"}


def rename_category(cat_id: str, new_name: str) -> dict:
    """重命名分类"""
    if not new_name or not new_name.strip():
        return {"success": False, "message": "分类名称不能为空"}

    data = load_data()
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


def get_categories(sort_by: str = None) -> list:
    """
    获取所有分类列表。
    sort_by: "manual" / "name" / "created_at" / "updated_at"
    """
    data = load_data()
    categories = data.get("categories", [])

    settings = data.get("settings", {})
    sort_key = sort_by or settings.get("sort_categories_by", "manual")

    if sort_key == "name":
        categories = sorted(categories, key=lambda c: c.get("name", ""))
    elif sort_key == "created_at":
        categories = sorted(categories, key=lambda c: c.get("created_at", ""))
    elif sort_key == "updated_at":
        categories = sorted(categories, key=lambda c: c.get("updated_at", ""), reverse=True)
    else:
        categories = sorted(categories, key=lambda c: c.get("order", 0))

    return categories


def reorder_categories(cat_id_list: list) -> dict:
    """重新排列分类顺序"""
    data = load_data()
    id_to_cat = {cat["id"]: cat for cat in data["categories"]}

    new_order = []
    for i, cat_id in enumerate(cat_id_list):
        if cat_id in id_to_cat:
            id_to_cat[cat_id]["order"] = i
            new_order.append(id_to_cat[cat_id])

    # 处理未在列表中的分类（防御性）
    existing_ids = set(cat_id_list)
    for cat in data["categories"]:
        if cat["id"] not in existing_ids:
            cat["order"] = len(new_order)
            new_order.append(cat)

    data["categories"] = new_order

    if save_data(data):
        return {"success": True, "message": "排序已更新"}
    else:
        return {"success": False, "message": "保存数据失败"}


def move_category(cat_id: str, direction: str) -> dict:
    """
    移动分类位置。
    direction: "up" / "down"
    """
    data = load_data()
    categories = sorted(data["categories"], key=lambda c: c.get("order", 0))

    for i, cat in enumerate(categories):
        if cat["id"] == cat_id:
            if direction == "up" and i > 0:
                categories[i], categories[i - 1] = categories[i - 1], categories[i]
            elif direction == "down" and i < len(categories) - 1:
                categories[i], categories[i + 1] = categories[i + 1], categories[i]
            else:
                return {"success": False, "message": "无法继续移动"}

            for idx, c in enumerate(categories):
                c["order"] = idx
            data["categories"] = categories

            if save_data(data):
                return {"success": True, "message": "已移动"}
            else:
                return {"success": False, "message": "保存数据失败"}

    return {"success": False, "message": "未找到该分类"}


# ==================== 背景词条目操作 ====================

def add_item(cat_id: str, title: str, content: str, tags: list = None) -> dict:
    """新增背景词条目"""
    if not title or not title.strip():
        return {"success": False, "data": None, "message": "标题不能为空"}

    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            new_item = {
                "id": _generate_id(),
                "title": title.strip(),
                "content": content or "",
                "tags": tags or [],
                "order": len(cat["items"]),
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


def update_item(cat_id: str, item_id: str, title: str = None,
                content: str = None, tags: list = None) -> dict:
    """更新背景词条目"""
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
                    if tags is not None:
                        item["tags"] = tags
                    item["updated_at"] = _get_timestamp()
                    cat["updated_at"] = _get_timestamp()

                    if save_data(data):
                        return {"success": True, "message": "背景词已更新"}
                    else:
                        return {"success": False, "message": "保存数据失败，请检查文件权限"}

            return {"success": False, "message": "未找到该背景词条目"}

    return {"success": False, "message": "未找到该分类"}


def delete_item(cat_id: str, item_id: str) -> dict:
    """删除背景词条目"""
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            for i, item in enumerate(cat["items"]):
                if item["id"] == item_id:
                    cat["items"].pop(i)
                    for idx, it in enumerate(cat["items"]):
                        it["order"] = idx
                    cat["updated_at"] = _get_timestamp()

                    if save_data(data):
                        return {"success": True, "message": "背景词已删除"}
                    else:
                        return {"success": False, "message": "保存数据失败，请检查文件权限"}

            return {"success": False, "message": "未找到该背景词条目"}

    return {"success": False, "message": "未找到该分类"}


def get_items(cat_id: str, sort_by: str = None) -> list:
    """获取指定分类下的所有背景词条目"""
    data = load_data()
    settings = data.get("settings", {})
    sort_key = sort_by or settings.get("sort_items_by", "manual")

    for cat in data["categories"]:
        if cat["id"] == cat_id:
            items = cat.get("items", [])
            if sort_key == "title":
                items = sorted(items, key=lambda i: i.get("title", ""))
            elif sort_key == "created_at":
                items = sorted(items, key=lambda i: i.get("created_at", ""))
            elif sort_key == "updated_at":
                items = sorted(items, key=lambda i: i.get("updated_at", ""), reverse=True)
            else:
                items = sorted(items, key=lambda i: i.get("order", 0))
            return items
    return []


def move_item(cat_id: str, item_id: str, direction: str) -> dict:
    """移动背景词条目位置"""
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            items = sorted(cat["items"], key=lambda i: i.get("order", 0))
            for i, item in enumerate(items):
                if item["id"] == item_id:
                    if direction == "up" and i > 0:
                        items[i], items[i - 1] = items[i - 1], items[i]
                    elif direction == "down" and i < len(items) - 1:
                        items[i], items[i + 1] = items[i + 1], items[i]
                    else:
                        return {"success": False, "message": "无法继续移动"}

                    for idx, it in enumerate(items):
                        it["order"] = idx
                    cat["items"] = items

                    if save_data(data):
                        return {"success": True, "message": "已移动"}
                    else:
                        return {"success": False, "message": "保存数据失败"}

            return {"success": False, "message": "未找到该背景词条目"}

    return {"success": False, "message": "未找到该分类"}


def search_items(keyword: str, tag_filter: str = None) -> list:
    """
    搜索背景词条目（按标题/内容关键词 + 可选标签过滤）。
    返回: [{"category_name": str, "category_id": str, "item": dict}, ...]
    """
    keyword_lower = (keyword or "").strip().lower()
    results = []
    data = load_data()

    for cat in data["categories"]:
        for item in cat.get("items", []):
            # 标签过滤
            if tag_filter and tag_filter not in item.get("tags", []):
                continue
            # 关键词过滤
            if keyword_lower:
                if (keyword_lower not in item.get("title", "").lower() and
                        keyword_lower not in item.get("content", "").lower()):
                    continue
            results.append({
                "category_name": cat["name"],
                "category_id": cat["id"],
                "item": item
            })

    return results


# ==================== 标签操作 ====================

def add_tag(cat_id: str, item_id: str, tag: str) -> dict:
    """给背景词添加标签"""
    if not tag or not tag.strip():
        return {"success": False, "message": "标签不能为空"}

    tag = tag.strip()
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            for item in cat["items"]:
                if item["id"] == item_id:
                    if tag not in item.get("tags", []):
                        item.setdefault("tags", []).append(tag)
                        item["updated_at"] = _get_timestamp()
                        if save_data(data):
                            return {"success": True, "message": f"已添加标签 '{tag}'"}
                        else:
                            return {"success": False, "message": "保存数据失败"}
                    return {"success": True, "message": f"标签 '{tag}' 已存在"}
            return {"success": False, "message": "未找到该背景词条目"}
    return {"success": False, "message": "未找到该分类"}


def remove_tag(cat_id: str, item_id: str, tag: str) -> dict:
    """移除背景词的标签"""
    data = load_data()
    for cat in data["categories"]:
        if cat["id"] == cat_id:
            for item in cat["items"]:
                if item["id"] == item_id:
                    tags = item.get("tags", [])
                    if tag in tags:
                        tags.remove(tag)
                        item["updated_at"] = _get_timestamp()
                        if save_data(data):
                            return {"success": True, "message": f"已移除标签 '{tag}'"}
                        else:
                            return {"success": False, "message": "保存数据失败"}
                    return {"success": False, "message": f"标签 '{tag}' 不存在"}
            return {"success": False, "message": "未找到该背景词条目"}
    return {"success": False, "message": "未找到该分类"}


def get_all_tags() -> list:
    """获取所有使用过的标签（去重）"""
    data = load_data()
    tags = set()
    for cat in data["categories"]:
        for item in cat.get("items", []):
            for tag in item.get("tags", []):
                tags.add(tag)
    return sorted(tags)


# ==================== 复制历史 ====================

def add_to_history(title: str, content: str) -> None:
    """记录一次复制操作到历史"""
    try:
        data = load_data()
        max_history = data.get("settings", {}).get("max_history", 50)
        history = data.get("history", [])

        entry = {
            "title": title,
            "content": content[:200],
            "timestamp": _get_timestamp()
        }
        history.insert(0, entry)

        # 限制历史记录数量
        if len(history) > max_history:
            history = history[:max_history]

        data["history"] = history
        save_data(data)
    except Exception:
        pass


def get_history() -> list:
    """获取复制历史"""
    data = load_data()
    return data.get("history", [])


def clear_history() -> dict:
    """清空复制历史"""
    data = load_data()
    data["history"] = []
    if save_data(data):
        return {"success": True, "message": "历史记录已清空"}
    return {"success": False, "message": "保存数据失败"}


# ==================== 配置操作 ====================

def get_settings() -> dict:
    """获取配置"""
    data = load_data()
    return data.get("settings", _get_default_settings())


def save_settings(settings: dict) -> bool:
    """保存配置"""
    data = load_data()
    data["settings"] = settings
    return save_data(data)


def update_setting(key: str, value) -> bool:
    """更新单个配置项"""
    data = load_data()
    data["settings"][key] = value
    return save_data(data)


# ==================== 导入导出 ====================

def export_data(export_path: str) -> dict:
    """导出全部数据到指定路径"""
    try:
        data = load_data()
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return {"success": True, "message": f"数据已导出到 {export_path}"}
    except PermissionError:
        return {"success": False, "message": "没有写入权限，请选择其他位置"}
    except Exception as e:
        return {"success": False, "message": f"导出失败: {str(e)}"}


def import_data(import_path: str, mode: str = "merge") -> dict:
    """
    从指定路径导入数据。
    mode: "merge" = 合并到现有数据 / "replace" = 完全替换
    """
    if not os.path.exists(import_path):
        return {"success": False, "message": "文件不存在"}

    try:
        with open(import_path, 'r', encoding='utf-8') as f:
            imported = json.load(f)

        if not isinstance(imported, dict) or "categories" not in imported:
            return {"success": False, "message": "文件格式不正确：缺少 'categories' 字段"}

        if mode == "replace":
            # 完全替换，但保留 settings
            current_data = load_data()
            imported["settings"] = current_data.get("settings", _get_default_settings())
            imported["history"] = current_data.get("history", [])
            imported = _migrate_data(imported)
            if save_data(imported):
                return {"success": True, "message": f"已导入 {len(imported['categories'])} 个分类（替换模式）"}
            else:
                return {"success": False, "message": "保存数据失败"}
        else:
            # 合并模式
            current_data = load_data()
            existing_names = {cat["name"] for cat in current_data["categories"]}
            added_count = 0

            for cat in imported["categories"]:
                if cat["name"] not in existing_names:
                    # 新分类，直接添加
                    cat["id"] = _generate_id()
                    cat["order"] = len(current_data["categories"])
                    for item in cat.get("items", []):
                        item["id"] = _generate_id()
                    current_data["categories"].append(cat)
                    added_count += 1
                else:
                    # 同名分类，合并条目
                    for existing_cat in current_data["categories"]:
                        if existing_cat["name"] == cat["name"]:
                            existing_titles = {it["title"] for it in existing_cat["items"]}
                            for item in cat.get("items", []):
                                if item["title"] not in existing_titles:
                                    item["id"] = _generate_id()
                                    item["order"] = len(existing_cat["items"])
                                    existing_cat["items"].append(item)
                                    added_count += 1
                            break

            current_data = _migrate_data(current_data)
            if save_data(current_data):
                return {"success": True, "message": f"已合并导入 {added_count} 条新数据"}
            else:
                return {"success": False, "message": "保存数据失败"}

    except json.JSONDecodeError:
        return {"success": False, "message": "文件格式错误：不是有效的 JSON 文件"}
    except PermissionError:
        return {"success": False, "message": "没有读取权限"}
    except Exception as e:
        return {"success": False, "message": f"导入失败: {str(e)}"}