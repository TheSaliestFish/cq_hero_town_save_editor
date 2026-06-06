# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownLambdaType=false, reportUnnecessaryIsInstance=false
import base64
import hashlib
import hmac
import json
import os
import shutil
import sys
import tempfile
import copy
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from tkinter import BooleanVar, StringVar, filedialog, messagebox
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except Exception as import_error:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "缺少依赖",
        "此工具需要 Python 包 cryptography。\n\n"
        "建议使用当前工作区虚拟环境运行，或先安装依赖：\n"
        "python -m pip install cryptography\n\n"
        f"原始错误：{import_error}",
    )
    raise SystemExit(1)


APP_TITLE = "TSF 的《克鲁赛德战记 : 英雄之城》存档编辑器"
APP_SIGNATURE = "TSF"
APP_VERSION = "1.1.4"

NOTES_CONTENT = """\
【使用须知】

1. 操作前请先备份
   · 本工具会自动保留近期备份目录（manual_backup_*、backup_before_edit_*、restore_safety_*），
     但仍强烈建议在动手前手动整目录复制一份存档。
   · "备份/恢复"页提供一键备份与恢复，恢复前会再次自动安全备份。

2. 关闭游戏后再编辑
   · 请确保《克鲁赛德战记：英雄之城》Steam 客户端已退出，否则游戏会用内存中的存档覆盖你的修改。
   · Steam 云同步可能也会回滚改动，建议在编辑期间断网或临时关闭该存档的云同步。

3. 修改流程
   · 加载 → 在各分页修改字段 → 点击对应"应用到内存" → 最后点击顶部"保存写回"才会真正落盘。
   · 没点"保存写回"的修改不会写入磁盘；切换存档目录或关闭程序时，未保存内容会丢弃。

4. 字段含义不确定时
   · 优先使用"原始 JSON"页查看完整字段；不确定的字段不要乱改。
   · 数值类字段建议使用游戏内可达到的合理上限，过大数值可能触发反作弊或读档失败。

5. 加密与校验
   · 存档为 AES-CBC + PKCS7 加密，并附带 SHA256 校验。本工具会自动重新加密并写入校验，
     如果你手动改过 .dat 文件、导致校验不匹配，本工具会在概览页提示"校验不匹配"。

6. 风险与免责
   · 本工具仅供个人离线学习与单机娱乐使用，请勿用于联机/排行榜/竞技作弊。
   · 任何因修改存档造成的账号封禁、存档损坏、进度丢失，作者不承担责任，使用即视为知悉并同意此条款。

7. 反馈与版本
   · 当前版本：v{version}    作者：{author}
   · 如发现新的物品/装备/词条 ID 未翻译，欢迎在仓库提 issue 补充翻译表。
""".format(version=APP_VERSION, author=APP_SIGNATURE)
APP_ID = "4126220"
CHECKSUM_SEPARATOR = b"##CHECKSUM:"
KEY = b"CQ_T0WN_S3CR3T_K3Y_2026!@#$%^&*("
IV = b"CQ_T0WN_IV_16BY!"
BACKUP_PREFIXES = ("manual_backup_", "backup_before_edit_", "restore_safety_")

SAVE_FILES = OrderedDict(
    [
        ("header", "gamesave_header.dat"),
        ("core", "gamesave_core.dat"),
        ("buildings", "gamesave_buildings.dat"),
        ("units", "gamesave_units.dat"),
        ("settings", "gamesave_settings.dat"),
    ]
)

USER_FIELDS = [
    ("gold", "金币", int),
    ("gem", "宝石", int),
    ("honor", "荣誉", int),
    ("ticket", "票券", int),
    ("level", "普通关卡", int),
    ("hardLevel", "困难关卡", int),
    ("popoFriendship", "波波好感", int),
    ("popoShopLevel", "波波商店等级", int),
    ("fieldSizeLevel", "营地扩建等级", int),
    ("fieldSizeCurrentWidth", "营地宽度", int),
    ("pvpSoloRating", "单人竞技评分", int),
    ("pvpTeamRating", "组队竞技评分", int),
    ("weaponAutoSellEnabled", "武器自动出售", bool),
    ("weaponAutoSellMaxGrade", "自动出售最高品级", int),
    ("weaponAutoSellMaxForgeSlotCount", "自动出售最高孔数", int),
]

ITEM_FIELDS = [
    ("count", "数量", int),
    ("newCount", "新获得", int),
]

HERO_FIELDS = [
    ("unitDefId", "本体/ID", str),
    ("unitName", "自定义名称", str),
    ("level", "等级", int),
    ("fatigue", "疲劳", int),
    ("partyId", "队伍", int),
    ("isLeader", "队长", bool),
]

BUILDING_FIELDS = [
    ("level", "等级", int),
    ("x", "X", int),
    ("y", "Y", int),
]

ITEM_NAME_MAP = {
    "ITEM_SEED_1": "普通种子",
    "ITEM_SEED_2": "高级种子",
    "ITEM_SEED_3": "稀有种子",
    "ITEM_SEED_4": "史诗种子",
    "ITEM_SEED_5": "传说种子",
    "ITEM_BREAD_1": "早餐面包",
    "ITEM_BREAD_2": "白面包",
    "ITEM_BREAD_3": "可颂",
    "ITEM_BREAD_4": "奶油面包",
    "ITEM_BREAD_5": "草莓派",
    "ITEM_BREAD_6": "马卡龙",
    "ITEM_FRUIT_1_1": "普通果实",
    "ITEM_FRUIT_2_1": "结实的高级果实",
    "ITEM_FRUIT_2_2": "丰盈的高级果实",
    "ITEM_FRUIT_3_1": "结实的稀有果实",
    "ITEM_FRUIT_3_2": "丰盈的稀有果实",
    "ITEM_FRUIT_4_1": "结实的史诗果实",
    "ITEM_FRUIT_4_2": "丰盈的史诗果实",
    "ITEM_FRUIT_4_3": "丰盛的史诗果实",
    "ITEM_FRUIT_5_1": "结实的传说果实",
    "ITEM_FRUIT_5_2": "丰盈的传说果实",
    "ITEM_FRUIT_5_3": "丰盛的传说果实",
    "ITEM_GOLD_1": "金币堆",
    "ITEM_GOLD_2": "金币袋",
    "ITEM_GOLD_3": "金币箱",
}

FRUIT_GRADE_NAMES = {
    "1": "普通",
    "2": "高级",
    "3": "稀有",
    "4": "史诗",
    "5": "传说",
}

FRUIT_STYLE_NAMES = {
    "1": "结实的",
    "2": "丰盈的",
    "3": "丰盛的",
}

STAT_TYPE_NAMES = OrderedDict(
    [
        (0, "HP"),
        (1, "Attack"),
        (2, "Defense"),
        (3, "Resist"),
        (4, "CritProb"),
        (5, "CritPower"),
        (6, "AttackSpeed"),
        (7, "Speed"),
        (8, "Evade"),
        (9, "PenetrateDef"),
        (10, "PenetrateRst"),
        (11, "DamageReduce"),
        (12, "Vamp"),
        (13, "HealReceived"),
        (14, "KnockBackResistanceRate"),
        (15, "GoldRate"),
        (16, "StarveRate"),
        (17, "ExpRate"),
        (18, "TreeGrowthRate"),
        (19, "HighTierTreeChance"),
    ]
)

ORCHARD_SEEDS = OrderedDict(
    [
        ("ITEM_SEED_1", {"seedId": "SEED_1", "name": "普通种子", "weights": [70, 15, 10, 4, 1]}),
        ("ITEM_SEED_2", {"seedId": "SEED_2", "name": "高级种子", "weights": [50, 25, 17, 6, 2]}),
        ("ITEM_SEED_3", {"seedId": "SEED_3", "name": "稀有种子", "weights": [30, 35, 22, 10, 3]}),
        ("ITEM_SEED_4", {"seedId": "SEED_4", "name": "史诗种子", "weights": [15, 30, 30, 20, 5]}),
        ("ITEM_SEED_5", {"seedId": "SEED_5", "name": "传说种子", "weights": [10, 20, 35, 25, 10]}),
    ]
)

ORCHARD_TREES = OrderedDict(
    [
        (1, {"treeId": "TREE_1", "name": "普通树", "drop": "DROP_TREE_1", "time": 600.0}),
        (2, {"treeId": "TREE_2", "name": "高级树", "drop": "DROP_TREE_2", "time": 1200.0}),
        (3, {"treeId": "TREE_3", "name": "稀有树", "drop": "DROP_TREE_3", "time": 2400.0}),
        (4, {"treeId": "TREE_4", "name": "史诗树", "drop": "DROP_TREE_4", "time": 4500.0}),
        (5, {"treeId": "TREE_5", "name": "传说树", "drop": "DROP_TREE_5", "time": 6000.0}),
    ]
)

ORCHARD_SEED_CHOICES = [f"{data['name']} ({seed_id})" for seed_id, data in ORCHARD_SEEDS.items()]
STAT_PERCENT_CHOICES = ("普通属性", "AttackSpeed")

WEAPON_KIND_NAMES = {
    "SW": "剑",
    "HA": "锤",
    "BO": "弓",
    "ST": "杖",
    "OR": "法器",
    "GU": "枪",
}

FORGE_GROUP_NAMES = {
    "ATT": "攻击词条",
    "DEF": "防御词条",
    "UTL": "功能词条",
}


def data_file_candidates(relative_path):
    current = Path(__file__).resolve()
    bases = [current.parent, current.parent.parent, Path.cwd()]
    if getattr(sys, "frozen", False):
        bases.insert(0, Path(getattr(sys, "_MEIPASS", current.parent)))
    candidates = []
    for base in bases:
        path = base / relative_path
        if path not in candidates:
            candidates.append(path)
    return candidates


def load_reverse_name_data():
    for path in data_file_candidates(Path("data") / "reverse_names.json"):
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            return {
                "heroes": data.get("heroes", {}) if isinstance(data.get("heroes"), dict) else {},
                "weapons": data.get("weapons", {}) if isinstance(data.get("weapons"), dict) else {},
                "forges": data.get("forges", {}) if isinstance(data.get("forges"), dict) else {},
                "traits": data.get("traits", {}) if isinstance(data.get("traits"), dict) else {},
            }
    return {"heroes": {}, "weapons": {}, "forges": {}, "traits": {}}


REVERSE_NAME_DATA = load_reverse_name_data()
HERO_BODY_NAME_MAP = REVERSE_NAME_DATA["heroes"]
WEAPON_NAME_MAP = REVERSE_NAME_DATA["weapons"]
FORGE_NAME_MAP = REVERSE_NAME_DATA["forges"]
TRAIT_NAME_MAP = REVERSE_NAME_DATA["traits"]


def item_display_name(item_id):
    if not item_id:
        return ""
    if item_id in ITEM_NAME_MAP:
        return ITEM_NAME_MAP[item_id]
    parts = item_id.split("_")
    if len(parts) >= 4 and parts[0] == "ITEM" and parts[1] == "FRUIT":
        grade = FRUIT_GRADE_NAMES.get(parts[2], parts[2])
        style = FRUIT_STYLE_NAMES.get(parts[3], "")
        return f"{style}{grade}果实"
    if len(parts) >= 3 and parts[0] == "ITEM" and parts[1] == "BREAD":
        return f"面包 {parts[2]}"
    if len(parts) >= 3 and parts[0] == "ITEM" and parts[1] == "SEED":
        return f"种子 {parts[2]}"
    return item_id


ITEM_CATEGORY_ORDER = ("SEED", "BREAD", "FRUIT", "GOLD")


def item_sort_key(item_id):
    """按类别(SEED/BREAD/FRUIT/GOLD/其他)和数字编号排序。"""
    if not item_id:
        return (99, "", ())
    parts = str(item_id).split("_")
    category = parts[1] if len(parts) >= 2 and parts[0] == "ITEM" else ""
    try:
        cat_rank = ITEM_CATEGORY_ORDER.index(category)
    except ValueError:
        cat_rank = len(ITEM_CATEGORY_ORDER)
    nums = []
    for p in parts[2:]:
        try:
            nums.append(int(p))
        except ValueError:
            nums.append(p)
    return (cat_rank, category, tuple(nums), item_id)


def weapon_display_name(weapon_id):
    if not weapon_id:
        return ""
    if weapon_id in WEAPON_NAME_MAP:
        return WEAPON_NAME_MAP[weapon_id]
    parts = weapon_id.split("_")
    if len(parts) >= 4 and parts[0] == "WEP":
        kind = WEAPON_KIND_NAMES.get(parts[1], parts[1])
        grade = "超凡" if parts[2] == "6" else f"{parts[2]}星"
        return f"{grade}{kind}"
    return weapon_id


def forge_display_name(forge_id):
    if not forge_id:
        return ""
    if forge_id in FORGE_NAME_MAP:
        return FORGE_NAME_MAP[forge_id]
    if forge_id == "FORGE_0_0":
        return "空词条"
    parts = forge_id.split("_")
    if len(parts) >= 4 and parts[0] == "FORGE":
        group = FORGE_GROUP_NAMES.get(parts[1], parts[1])
        return f"{group} {parts[2]}-{parts[3]}"
    return forge_id


def trait_display_name(trait_id):
    if not trait_id:
        return ""
    if trait_id in TRAIT_NAME_MAP:
        return TRAIT_NAME_MAP[trait_id]
    parts = str(trait_id).split("_")
    if len(parts) >= 3 and parts[0] == "TRAIT":
        grade = parts[1].replace("GRADE", "")
        trait_type = parts[2].replace("TYPE", "")
        if grade.isdigit() and trait_type.isdigit():
            return f"{grade}级特性 {trait_type}"
    return trait_id


def display_with_id(display_name, raw_id):
    if not raw_id:
        return display_name
    if display_name and display_name != raw_id:
        return f"{display_name} ({raw_id})"
    return raw_id


def natural_id_sort_key(raw_id):
    key = []
    for part in str(raw_id).split("_"):
        if part.isdigit():
            key.append((0, int(part)))
        else:
            key.append((1, part))
    return tuple(key)


def parse_bound_id(text):
    value = str(text).strip()
    if value.endswith(")") and " (" in value:
        return value.rsplit(" (", 1)[1][:-1].strip()
    return value


def make_id_choices(name_map, extra_ids=()):
    ids = set(name_map)
    for raw_id in extra_ids:
        raw_id = parse_bound_id(raw_id)
        if raw_id:
            ids.add(raw_id)
    return [display_with_id(name_map.get(raw_id, raw_id), raw_id) for raw_id in sorted(ids, key=natural_id_sort_key)]


def make_hero_body_choices(extra_ids=()):
    ids = set(HERO_BODY_NAME_MAP)
    for raw_id in extra_ids:
        raw_id = parse_bound_id(raw_id)
        if raw_id:
            ids.add(raw_id)
    return [hero_body_choice(raw_id) for raw_id in sorted(ids, key=natural_id_sort_key)]


def hero_body_display_name(unit_id):
    if not unit_id:
        return ""
    direct_name = HERO_BODY_NAME_MAP.get(unit_id)
    if direct_name:
        return direct_name
    parts = str(unit_id).split("_")
    if len(parts) >= 4 and parts[0] == "CHA" and parts[2].isdigit():
        target_grade = int(parts[2])
        hero_prefix = f"{parts[0]}_{parts[1]}_"
        hero_suffix = f"_{parts[3]}"
        fallback_ids = []
        for raw_id in HERO_BODY_NAME_MAP:
            raw_parts = raw_id.split("_")
            if len(raw_parts) >= 4 and raw_id.startswith(hero_prefix) and raw_id.endswith(hero_suffix) and raw_parts[2].isdigit():
                candidate_grade = int(raw_parts[2])
                if target_grade >= 4 and candidate_grade < 4:
                    continue
                fallback_ids.append((candidate_grade, raw_id))
        if fallback_ids:
            fallback_ids.sort(key=lambda pair: (0 if pair[0] <= target_grade else 1, abs(target_grade - pair[0]), -pair[0]))
            return HERO_BODY_NAME_MAP[fallback_ids[0][1]]
    return unit_id


def hero_star_label(unit_id):
    parts = str(unit_id).split("_")
    if len(parts) >= 4 and parts[0] == "CHA" and parts[2].isdigit():
        return f"{int(parts[2])}星"
    return ""


def hero_body_choice(unit_id):
    display_name = hero_body_display_name(unit_id)
    star_label = hero_star_label(unit_id)
    if star_label and display_name and display_name != unit_id:
        display_name = f"{display_name} · {star_label}"
    return display_with_id(display_name, unit_id)


def weapon_choice(weapon_id):
    return display_with_id(weapon_display_name(weapon_id), weapon_id)


def forge_choice(forge_id):
    return display_with_id(forge_display_name(forge_id), forge_id)


def trait_choice(trait_id):
    return display_with_id(trait_display_name(trait_id), trait_id)


def format_number(value, digits=4):
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{numeric:.{digits}f}".rstrip("0").rstrip(".")
    return text if text else "0"


def clamp(value, low, high):
    return max(low, min(high, value))


def parse_formula_float(text, label, default=None):
    text = str(text).strip()
    if not text and default is not None:
        return float(default)
    if not text:
        raise ValueError(f"{label} 不能为空")
    return float(text)


def reduced_damage(defense, penetration, damage):
    effective = defense - penetration
    if effective > 0:
        return damage * 100 / (100 + effective)
    if effective == 0:
        return damage
    over = penetration - defense
    return damage * (1 + 0.5 * over / (100 + over))


def apply_percent_bonus(stat_type, base_stat, stat_value, percent_bonus):
    if stat_type != "AttackSpeed":
        return stat_value * (1 + percent_bonus / 100)
    value = stat_value + base_stat * percent_bonus / 100
    if value < 0:
        value *= 0.5
    return max(value, -2.5)


def orchard_probabilities(seed_id, grade5_bonus_percent):
    seed = ORCHARD_SEEDS[seed_id]
    weights = [max(0, float(value)) for value in seed["weights"]]
    total = sum(weights)
    base_probs = [value / total if total else 0 for value in weights]
    flat = max(0, grade5_bonus_percent) / 100
    grade5_prob = clamp(base_probs[4] + flat, 0, 1)
    remaining = 1 - grade5_prob
    lower_total = sum(base_probs[:4])
    final_probs = []
    for index in range(4):
        final_probs.append(remaining * base_probs[index] / lower_total if lower_total else 0)
    final_probs.append(grade5_prob)
    return weights, base_probs, final_probs


def orchard_growth_seconds(grade, tree_growth_bonus_percent):
    tree = ORCHARD_TREES[grade]
    rate_multiplier = max(0, 1 + tree_growth_bonus_percent / 100)
    grade_multiplier = 1 + max(0, grade) * 0.1
    growth_multiplier = max(1, rate_multiplier * grade_multiplier)
    growth_seconds = max(5, tree["time"] / growth_multiplier)
    return tree, rate_multiplier, grade_multiplier, growth_multiplier, growth_seconds


def attach_tree_scrollbars(parent, tree, row=0, column=0):
    tree.grid(row=row, column=column, sticky="nsew")
    vertical = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    vertical.grid(row=row, column=column + 1, sticky="ns")
    horizontal = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
    horizontal.grid(row=row + 1, column=column, sticky="ew")
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    return vertical, horizontal


def copy_save_files(source_dir, target_dir):
    source_dir = Path(source_dir)
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    for file_name in SAVE_FILES.values():
        source = source_dir / file_name
        if source.exists():
            shutil.copy2(source, target_dir / file_name)
            copied += 1
    if copied == 0:
        raise ValueError("没有找到可备份或恢复的 gamesave_*.dat 文件")
    return copied


def create_save_backup(folder, prefix="manual_backup_"):
    folder = Path(folder)
    if not folder.exists():
        raise ValueError("存档目录不存在")
    backup_dir = folder / (prefix + datetime.now().strftime("%Y%m%d_%H%M%S"))
    suffix = 1
    while backup_dir.exists():
        backup_dir = folder / (prefix + datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{suffix}")
        suffix += 1
    copied = copy_save_files(folder, backup_dir)
    return backup_dir, copied


def list_save_backups(folder):
    folder = Path(folder)
    if not folder.exists():
        return []
    backups = []
    for child in folder.iterdir():
        if not child.is_dir() or not child.name.startswith(BACKUP_PREFIXES):
            continue
        files = [name for name in SAVE_FILES.values() if (child / name).exists()]
        if files:
            backups.append((child.stat().st_mtime, child, files))
    backups.sort(key=lambda item: item[0], reverse=True)
    return backups


def show_startup_error(title, text):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(title, text)
    root.destroy()


def as_timestamp(value):
    try:
        stamp = float(value)
    except (TypeError, ValueError):
        return "-"
    if stamp <= 0:
        return "-"
    try:
        return datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M:%S")
    except (OverflowError, OSError, ValueError):
        return str(value)


def coerce_value(text, current_value, target_type):
    if target_type is bool:
        if isinstance(text, bool):
            return text
        return str(text).strip().lower() in {"1", "true", "yes", "y", "on", "是", "开"}
    if target_type is int:
        return int(str(text).strip())
    if target_type is float:
        return float(str(text).strip())
    if target_type is str:
        return str(text)
    if isinstance(current_value, bool):
        return coerce_value(text, current_value, bool)
    if isinstance(current_value, int) and not isinstance(current_value, bool):
        return coerce_value(text, current_value, int)
    if isinstance(current_value, float):
        return coerce_value(text, current_value, float)
    return text


def compact_json(data):
    # 与游戏原版存档格式保持一致: 4 空格缩进, key/value 之间带空格, 不转义非 ASCII
    return json.dumps(data, ensure_ascii=False, indent=4)


def pretty_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2)


def find_default_save_dirs():
    found = []
    seen = set()

    def add_candidate(folder, source_priority):
        resolved = folder.resolve()
        if resolved in seen:
            return
        seen.add(resolved)
        score = 0
        latest = 0.0
        for file_name in SAVE_FILES.values():
            file_path = folder / file_name
            if file_path.exists():
                score += 1
                latest = max(latest, file_path.stat().st_mtime)
        if score:
            found.append((score, source_priority, latest, folder))

    local_low = Path.home() / "AppData" / "LocalLow" / "Loadcomplete" / "CQ Hero Town"
    if local_low.exists():
        add_candidate(local_low, 1)
        for child in local_low.iterdir():
            if child.is_dir():
                add_candidate(child, 1)

    roots = []
    for env_name in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(env_name)
        if base:
            roots.append(Path(base) / "Steam" / "userdata")
    custom_steam_userdata = os.environ.get("CQ_HERO_TOWN_STEAM_USERDATA")
    if custom_steam_userdata:
        roots.append(Path(custom_steam_userdata))
    roots.append(Path("C:/Program Files (x86)/Steam/userdata"))
    roots.append(Path("C:/Program Files/Steam/userdata"))

    for root in roots:
        if not root.exists():
            continue
        for remote in root.glob(f"*/{APP_ID}/remote"):
            add_candidate(remote, 0)
    found.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [item[3] for item in found]


class SaveCodec:
    @staticmethod
    def decrypt_file(path):
        raw = Path(path).read_bytes()
        if CHECKSUM_SEPARATOR not in raw:
            raise ValueError("文件中没有 ##CHECKSUM: 分隔符")
        payload_text, checksum_text = raw.split(CHECKSUM_SEPARATOR, 1)
        payload_text = payload_text.strip()
        checksum_text = checksum_text.strip()
        expected = hashlib.sha256(payload_text).digest()
        actual = base64.b64decode(checksum_text)
        checksum_ok = hmac.compare_digest(expected, actual)

        encrypted = base64.b64decode(payload_text)
        decryptor = Cipher(algorithms.AES(KEY), modes.CBC(IV)).decryptor()
        padded = decryptor.update(encrypted) + decryptor.finalize()
        plain = SaveCodec._unpad(padded)
        return json.loads(plain.decode("utf-8")), checksum_ok

    @staticmethod
    def encrypt_object(data):
        plain = compact_json(data).encode("utf-8")
        padded = SaveCodec._pad(plain)
        encryptor = Cipher(algorithms.AES(KEY), modes.CBC(IV)).encryptor()
        encrypted = encryptor.update(padded) + encryptor.finalize()
        payload_text = base64.b64encode(encrypted)
        checksum_text = base64.b64encode(hashlib.sha256(payload_text).digest())
        # 与游戏原版一致: base64 payload 与 ##CHECKSUM: 之间用换行符分隔
        return payload_text + b"\n" + CHECKSUM_SEPARATOR + checksum_text

    @staticmethod
    def _pad(data):
        pad_len = 16 - (len(data) % 16)
        return data + bytes([pad_len]) * pad_len

    @staticmethod
    def _unpad(data):
        if not data:
            raise ValueError("解密结果为空")
        pad_len = data[-1]
        if pad_len < 1 or pad_len > 16:
            raise ValueError("PKCS7 padding 不合法")
        if data[-pad_len:] != bytes([pad_len]) * pad_len:
            raise ValueError("PKCS7 padding 校验失败")
        return data[:-pad_len]


class SaveBundle:
    def __init__(self):
        self.folder = None
        self.data = OrderedDict()
        self.checksums = {}
        self.errors = {}

    def load(self, folder):
        self.folder = Path(folder)
        self.data.clear()
        self.checksums.clear()
        self.errors.clear()
        for section, file_name in SAVE_FILES.items():
            path = self.folder / file_name
            if not path.exists():
                continue
            try:
                payload, checksum_ok = SaveCodec.decrypt_file(path)
                self.data[section] = payload
                self.checksums[section] = checksum_ok
            except Exception as error:
                self.errors[section] = str(error)
        if not self.data:
            raise ValueError("没有成功加载任何存档分段")

    def save(self, backup=True):
        if not self.folder or not self.data:
            raise ValueError("还没有加载存档")
        backup_dir = None
        if backup:
            backup_dir, _copied = create_save_backup(self.folder, "backup_before_edit_")

        for section, payload in self.data.items():
            file_name = SAVE_FILES[section]
            target = self.folder / file_name
            if not target.exists():
                continue
            encoded = SaveCodec.encrypt_object(payload)
            with tempfile.NamedTemporaryFile("wb", delete=False, dir=str(self.folder), prefix=file_name + ".", suffix=".tmp") as handle:
                handle.write(encoded)
                temp_name = handle.name
            os.replace(temp_name, target)
        return backup_dir


class SaveEditorApp:
    def __init__(self, root):
        self.root = root
        self.bundle = SaveBundle()
        self.folder_var = StringVar()
        self.status_var = StringVar(value="未加载存档")
        self.auto_backup_var = BooleanVar(value=True)
        self.resource_vars = {}
        self.item_vars = {}
        self.hero_vars = {}
        self.hero_body_values = make_hero_body_choices()
        self.hero_body_combo = None
        self.hero_new_id_combo = None
        self.hero_new_group_var = StringVar(value="units")
        self.hero_new_id_var = StringVar()
        self.hero_new_name_var = StringVar()
        self.weapon_vars = {}
        self.weapon_slot_vars = []
        self.hero_trait_vars = []
        self.trait_id_values = []
        self.building_vars = {}
        self.raw_section_var = StringVar()
        self.raw_dirty = False
        self.weapon_source_var = StringVar()
        self.weapon_id_values = make_id_choices(WEAPON_NAME_MAP)
        self.forge_id_values = ["FORGE_0_0"]
        self.weapon_id_combo = None
        self.formula_damage_var = StringVar(value="1000")
        self.formula_defense_var = StringVar(value="100")
        self.formula_penetration_var = StringVar(value="0")
        self.formula_damage_result_var = StringVar()
        self.formula_level_var = StringVar(value="1")
        self.formula_initial_stat_var = StringVar(value="100")
        self.formula_growth_stat_var = StringVar(value="10")
        self.formula_current_stat_var = StringVar()
        self.formula_percent_bonus_var = StringVar(value="0")
        self.formula_percent_type_var = StringVar(value=STAT_PERCENT_CHOICES[0])
        self.formula_stat_result_var = StringVar()
        self.formula_seed_var = StringVar(value=ORCHARD_SEED_CHOICES[0])
        self.formula_high_tier_bonus_var = StringVar(value="0")
        self.formula_growth_bonus_var = StringVar(value="0")
        self.formula_tree_grade_var = StringVar(value="5")

        self.root.title(f"{APP_TITLE}  v{APP_VERSION}")
        self.root.geometry("1280x820")
        self.root.minsize(1080, 700)
        self._build_ui()
        self._auto_fill_save_dir()

    def _build_ui(self):
        self._configure_style()
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self.root, padding=(10, 8, 10, 4))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        ttk.Label(toolbar, text="存档目录").grid(row=0, column=0, sticky="w")
        entry = ttk.Entry(toolbar, textvariable=self.folder_var)
        entry.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        ttk.Button(toolbar, text="自动定位", command=self.auto_detect).grid(row=0, column=2, padx=(0, 6))
        ttk.Button(toolbar, text="选择目录", command=self.browse_folder).grid(row=0, column=3, padx=(0, 6))
        ttk.Button(toolbar, text="加载", command=self.load_save).grid(row=0, column=4, padx=(0, 6))
        ttk.Button(toolbar, text="立即备份", command=self.create_manual_backup).grid(row=0, column=5, padx=(0, 6))
        ttk.Button(toolbar, text="一键恢复最近备份", command=self.restore_latest_backup).grid(row=0, column=6, padx=(0, 6))
        ttk.Checkbutton(toolbar, text="保存前自动备份", variable=self.auto_backup_var).grid(row=0, column=7, padx=(0, 6))
        ttk.Button(toolbar, text="保存写回", command=self.save_all, style="Accent.TButton").grid(row=0, column=8)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=10, pady=(4, 6))
        self._build_notes_tab()
        self._build_overview_tab()
        self._build_resources_tab()
        self._build_items_tab()
        self._build_heroes_tab()
        self._build_weapons_tab()
        self._build_buildings_tab()
        self._build_formulas_tab()
        self._build_backup_tab()
        self._build_raw_tab()

        status_bar = ttk.Frame(self.root)
        status_bar.grid(row=2, column=0, sticky="ew")
        status_bar.columnconfigure(0, weight=1)
        ttk.Label(status_bar, textvariable=self.status_var, anchor="w", padding=(10, 0, 10, 8)).grid(row=0, column=0, sticky="ew")
        ttk.Label(status_bar, text=f"\u00a9 {APP_SIGNATURE}  v{APP_VERSION}", anchor="e", padding=(10, 0, 10, 8)).grid(row=0, column=1, sticky="e")

    def _configure_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TButton", padding=(8, 4))
        style.configure("Accent.TButton", padding=(10, 5))
        style.configure("Treeview", rowheight=25)
        style.configure("Treeview.Heading", padding=(4, 5))

    def _build_notes_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        notes_text = ScrolledText(frame, wrap="word", height=12)
        notes_text.grid(row=0, column=0, sticky="nsew")
        notes_text.insert("1.0", NOTES_CONTENT)
        notes_text.configure(state="disabled")
        self.notebook.add(frame, text="使用须知")

    def _build_overview_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.overview_text = ScrolledText(frame, wrap="word", height=12)
        self.overview_text.grid(row=0, column=0, sticky="nsew")
        self.overview_text.configure(state="disabled")
        self.notebook.add(frame, text="概览")

    def _build_resources_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(1, weight=1)
        self.resource_vars.clear()
        for index, (field, label, target_type) in enumerate(USER_FIELDS):
            row = index // 2
            col = (index % 2) * 2
            ttk.Label(frame, text=label).grid(row=row, column=col, sticky="w", padx=(0, 8), pady=5)
            if target_type is bool:
                var = BooleanVar(value=False)
                widget = ttk.Checkbutton(frame, variable=var)
            else:
                var = StringVar()
                widget = ttk.Entry(frame, textvariable=var, width=24)
            widget.grid(row=row, column=col + 1, sticky="ew", padx=(0, 18), pady=5)
            self.resource_vars[field] = (var, target_type)
        ttk.Button(frame, text="应用到内存", command=lambda: self.apply_resource_fields(True)).grid(
            row=(len(USER_FIELDS) + 1) // 2, column=0, columnspan=4, sticky="w", pady=(14, 0)
        )
        note = ttk.Label(frame, text="保存写回前会自动应用本页字段；如需编辑其他字段，可使用原始 JSON 页。")
        note.grid(row=(len(USER_FIELDS) + 3) // 2, column=0, columnspan=4, sticky="w", pady=(10, 0))
        self.notebook.add(frame, text="资源/进度")

    def _build_items_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        self.items_tree = ttk.Treeview(frame, columns=("name", "itemId", "count", "newCount"), show="headings", selectmode="browse")
        for column, label, width in (("name", "名称", 240), ("itemId", "物品ID", 260), ("count", "数量", 120), ("newCount", "新获得", 120)):
            self.items_tree.heading(column, text=label)
            self.items_tree.column(column, width=width, anchor="w")
        self.items_tree.bind("<<TreeviewSelect>>", self.on_item_select)
        attach_tree_scrollbars(frame, self.items_tree)

        editor = ttk.LabelFrame(frame, text="选中物品", padding=10)
        editor.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.item_id_var = StringVar()
        ttk.Label(editor, text="物品ID").grid(row=0, column=0, sticky="w")
        ttk.Entry(editor, textvariable=self.item_id_var, state="readonly", width=42).grid(row=0, column=1, sticky="ew", padx=(8, 18))
        self.item_vars.clear()
        for offset, (field, label, target_type) in enumerate(ITEM_FIELDS, start=2):
            var = StringVar()
            ttk.Label(editor, text=label).grid(row=0, column=offset, sticky="w")
            ttk.Entry(editor, textvariable=var, width=14).grid(row=0, column=offset + 1, sticky="w", padx=(8, 18))
            self.item_vars[field] = (var, target_type)
        ttk.Button(editor, text="应用物品修改", command=self.apply_item_fields).grid(row=0, column=6, sticky="e")
        editor.columnconfigure(1, weight=1)
        self.notebook.add(frame, text="物品")

    def _build_heroes_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        columns = ("group", "unitName", "unitDefId", "level", "fatigue", "partyId", "isLeader")
        labels = {
            "group": "分组",
            "unitName": "自定义名称",
            "unitDefId": "本体/ID",
            "level": "等级",
            "fatigue": "疲劳",
            "partyId": "队伍",
            "isLeader": "队长",
        }
        self.heroes_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for column in columns:
            self.heroes_tree.heading(column, text=labels[column])
            self.heroes_tree.column(column, width=150 if column != "unitDefId" else 260, anchor="w")
        self.heroes_tree.bind("<<TreeviewSelect>>", self.on_hero_select)
        attach_tree_scrollbars(frame, self.heroes_tree)

        editor = ttk.LabelFrame(frame, text="选中英雄", padding=10)
        editor.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.hero_vars.clear()
        for index, (field, label, target_type) in enumerate(HERO_FIELDS):
            ttk.Label(editor, text=label).grid(row=index // 3, column=(index % 3) * 2, sticky="w", pady=4)
            if target_type is bool:
                var = BooleanVar(value=False)
                widget = ttk.Checkbutton(editor, variable=var)
            elif field == "unitDefId":
                var = StringVar()
                widget = ttk.Combobox(editor, textvariable=var, values=self.hero_body_values, width=32)
                self.hero_body_combo = widget
            else:
                var = StringVar()
                widget = ttk.Entry(editor, textvariable=var, width=22)
            widget.grid(row=index // 3, column=(index % 3) * 2 + 1, sticky="ew", padx=(8, 18), pady=4)
            self.hero_vars[field] = (var, target_type)
        ttk.Button(editor, text="应用英雄修改", command=self.apply_hero_fields).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Button(editor, text="删除选中英雄", command=self.delete_selected_hero).grid(row=2, column=1, sticky="w", pady=(10, 0))

        add_frame = ttk.LabelFrame(frame, text="新增英雄（选中英雄时会复制其完整结构）", padding=10)
        add_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        add_frame.columnconfigure(5, weight=1)
        ttk.Label(add_frame, text="分组").grid(row=0, column=0, sticky="w")
        ttk.Combobox(add_frame, textvariable=self.hero_new_group_var, values=("units", "reserveHeroes", "returnedHeroes"), width=16, state="readonly").grid(row=0, column=1, sticky="w", padx=(8, 18))
        ttk.Label(add_frame, text="本体/ID").grid(row=0, column=2, sticky="w")
        self.hero_new_id_combo = ttk.Combobox(add_frame, textvariable=self.hero_new_id_var, values=self.hero_body_values, width=32)
        self.hero_new_id_combo.grid(row=0, column=3, sticky="ew", padx=(8, 18))
        ttk.Label(add_frame, text="自定义名称").grid(row=0, column=4, sticky="w")
        ttk.Entry(add_frame, textvariable=self.hero_new_name_var, width=22).grid(row=0, column=5, sticky="ew", padx=(8, 18))
        ttk.Button(add_frame, text="新增/复制英雄", command=self.add_hero).grid(row=0, column=6, sticky="e")
        ttk.Label(add_frame, text="本体由 ID 决定；自定义名称可任意填写，不影响本体。").grid(row=1, column=0, columnspan=7, sticky="w", pady=(8, 0))

        trait_frame = ttk.LabelFrame(frame, text="英雄词条 traitIds（最多 3 个，留空表示删除该槽）", padding=10)
        trait_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        trait_frame.columnconfigure(1, weight=1)
        self.hero_trait_vars.clear()
        for slot_index in range(3):
            trait_var = StringVar()
            ttk.Label(trait_frame, text=f"词条{slot_index + 1}").grid(row=slot_index, column=0, sticky="w", pady=4)
            combo = ttk.Combobox(trait_frame, textvariable=trait_var, values=self.trait_id_values, width=40)
            combo.grid(row=slot_index, column=1, sticky="ew", padx=(8, 18), pady=4)
            self.hero_trait_vars.append((trait_var, combo))
        ttk.Button(trait_frame, text="应用英雄词条修改", command=self.apply_hero_trait_fields).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        self.notebook.add(frame, text="英雄")

    def _build_weapons_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        columns = ("source", "name", "weaponDefId", "forgedCount", "resetCount", "slot1", "slot2", "isSellLocked")
        labels = {
            "source": "来源",
            "name": "装备名",
            "weaponDefId": "装备ID",
            "forgedCount": "强化",
            "resetCount": "重置",
            "slot1": "词条1",
            "slot2": "词条2",
            "isSellLocked": "锁售",
        }
        self.weapons_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        widths = {"source": 190, "name": 130, "weaponDefId": 170, "forgedCount": 70, "resetCount": 70, "slot1": 210, "slot2": 210, "isSellLocked": 70}
        for column in columns:
            self.weapons_tree.heading(column, text=labels[column])
            self.weapons_tree.column(column, width=widths[column], anchor="w")
        self.weapons_tree.bind("<<TreeviewSelect>>", self.on_weapon_select)
        attach_tree_scrollbars(frame, self.weapons_tree)

        editor = ttk.LabelFrame(frame, text="选中装备", padding=10)
        editor.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        editor.columnconfigure(1, weight=1)
        editor.columnconfigure(5, weight=1)
        ttk.Label(editor, text="来源").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(editor, textvariable=self.weapon_source_var, state="readonly").grid(row=0, column=1, columnspan=5, sticky="ew", padx=(8, 0), pady=4)

        self.weapon_vars.clear()
        weapon_fields = [
            ("weaponDefId", "装备ID", str),
            ("forgedCount", "强化次数", int),
            ("resetCount", "重置次数", int),
            ("isNew", "新装备", bool),
            ("isSellLocked", "出售锁定", bool),
        ]
        for index, (field, label, target_type) in enumerate(weapon_fields):
            row = 1 + index // 3
            col = (index % 3) * 2
            ttk.Label(editor, text=label).grid(row=row, column=col, sticky="w", pady=4)
            if target_type is bool:
                var = BooleanVar(value=False)
                widget = ttk.Checkbutton(editor, variable=var)
            elif field == "weaponDefId":
                var = StringVar()
                widget = ttk.Combobox(editor, textvariable=var, values=self.weapon_id_values, width=36)
                self.weapon_id_combo = widget
            else:
                var = StringVar()
                widget = ttk.Entry(editor, textvariable=var, width=14)
            widget.grid(row=row, column=col + 1, sticky="ew", padx=(8, 18), pady=4)
            self.weapon_vars[field] = (var, target_type)

        self.weapon_slot_vars.clear()
        for slot_index in range(2):
            base_row = 3 + slot_index
            forge_var = StringVar()
            locked_var = BooleanVar(value=False)
            ttk.Label(editor, text=f"词条{slot_index + 1}").grid(row=base_row, column=0, sticky="w", pady=4)
            combo = ttk.Combobox(editor, textvariable=forge_var, values=self.forge_id_values, width=32)
            combo.grid(row=base_row, column=1, columnspan=3, sticky="ew", padx=(8, 18), pady=4)
            ttk.Checkbutton(editor, text="锁定", variable=locked_var).grid(row=base_row, column=4, sticky="w", pady=4)
            self.weapon_slot_vars.append((forge_var, locked_var, combo))

        ttk.Button(editor, text="补齐两个空词条槽", command=self.ensure_two_weapon_slots).grid(row=5, column=0, sticky="w", pady=(10, 0))
        ttk.Button(editor, text="应用装备修改", command=self.apply_weapon_fields).grid(row=5, column=1, sticky="w", pady=(10, 0))
        self.notebook.add(frame, text="装备/词条")

    def _build_backup_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        actions = ttk.Frame(frame)
        actions.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(actions, text="立即备份当前存档", command=self.create_manual_backup).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(actions, text="刷新备份列表", command=self.refresh_backups).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(actions, text="恢复选中备份", command=self.restore_selected_backup).grid(row=0, column=2)

        self.backups_tree = ttk.Treeview(frame, columns=("name", "time", "files", "path"), show="headings", selectmode="browse")
        for column, label, width in (("name", "备份", 260), ("time", "时间", 170), ("files", "文件数", 80), ("path", "路径", 620)):
            self.backups_tree.heading(column, text=label)
            self.backups_tree.column(column, width=width, anchor="w")
        attach_tree_scrollbars(frame, self.backups_tree, row=1, column=0)
        self.notebook.add(frame, text="备份/恢复")

    def _build_buildings_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        columns = ("index", "buildingDefId", "level", "x", "y")
        self.buildings_tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for column, label, width in (
            ("index", "序号", 70),
            ("buildingDefId", "建筑ID", 360),
            ("level", "等级", 120),
            ("x", "X", 80),
            ("y", "Y", 80),
        ):
            self.buildings_tree.heading(column, text=label)
            self.buildings_tree.column(column, width=width, anchor="w")
        self.buildings_tree.bind("<<TreeviewSelect>>", self.on_building_select)
        attach_tree_scrollbars(frame, self.buildings_tree)

        editor = ttk.LabelFrame(frame, text="选中建筑", padding=10)
        editor.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.building_id_var = StringVar()
        ttk.Label(editor, text="建筑ID").grid(row=0, column=0, sticky="w")
        ttk.Entry(editor, textvariable=self.building_id_var, state="readonly", width=42).grid(row=0, column=1, sticky="ew", padx=(8, 18))
        self.building_vars.clear()
        for offset, (field, label, target_type) in enumerate(BUILDING_FIELDS, start=2):
            var = StringVar()
            ttk.Label(editor, text=label).grid(row=0, column=offset, sticky="w")
            ttk.Entry(editor, textvariable=var, width=10).grid(row=0, column=offset + 1, sticky="w", padx=(8, 14))
            self.building_vars[field] = (var, target_type)
        ttk.Button(editor, text="应用建筑修改", command=self.apply_building_fields).grid(row=0, column=8, sticky="e")
        editor.columnconfigure(1, weight=1)
        self.notebook.add(frame, text="建筑")

    def _build_formulas_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)

        combat = ttk.LabelFrame(frame, text="战斗减伤公式", padding=10)
        combat.grid(row=0, column=0, sticky="ew")
        for column in (1, 3, 5, 7):
            combat.columnconfigure(column, weight=1)
        ttk.Label(combat, text="进入减伤前伤害").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(combat, textvariable=self.formula_damage_var, width=14).grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(combat, text="防御/抗性").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(combat, textvariable=self.formula_defense_var, width=14).grid(row=0, column=3, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(combat, text="穿透").grid(row=0, column=4, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(combat, textvariable=self.formula_penetration_var, width=14).grid(row=0, column=5, sticky="ew", padx=(0, 16), pady=4)
        ttk.Button(combat, text="计算最终伤害", command=self.calculate_damage_formula).grid(row=0, column=6, sticky="w", padx=(0, 12), pady=4)
        ttk.Entry(combat, textvariable=self.formula_damage_result_var, state="readonly").grid(row=0, column=7, sticky="ew", pady=4)
        ttk.Label(combat, text="公式：def > pen 时 d×100/(100+def-pen)；def = pen 时不变；def < pen 时过穿增伤。").grid(
            row=1, column=0, columnspan=8, sticky="w", pady=(6, 0)
        )

        stat = ttk.LabelFrame(frame, text="属性成长与百分比修正", padding=10)
        stat.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for column in (1, 3, 5, 7):
            stat.columnconfigure(column, weight=1)
        ttk.Label(stat, text="等级").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(stat, textvariable=self.formula_level_var, width=10).grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(stat, text="初始属性").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(stat, textvariable=self.formula_initial_stat_var, width=12).grid(row=0, column=3, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(stat, text="每级成长").grid(row=0, column=4, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(stat, textvariable=self.formula_growth_stat_var, width=12).grid(row=0, column=5, sticky="ew", padx=(0, 16), pady=4)
        ttk.Button(stat, text="计算成长属性", command=self.calculate_stat_formula).grid(row=0, column=6, sticky="w", padx=(0, 12), pady=4)
        ttk.Entry(stat, textvariable=self.formula_stat_result_var, state="readonly").grid(row=0, column=7, sticky="ew", pady=4)
        ttk.Label(stat, text="当前属性").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(stat, textvariable=self.formula_current_stat_var, width=12).grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(stat, text="百分比加成").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(stat, textvariable=self.formula_percent_bonus_var, width=12).grid(row=1, column=3, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(stat, text="修正类型").grid(row=1, column=4, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(stat, textvariable=self.formula_percent_type_var, values=STAT_PERCENT_CHOICES, state="readonly", width=14).grid(
            row=1, column=5, sticky="ew", padx=(0, 16), pady=4
        )
        ttk.Label(stat, text="当前属性留空时，默认使用成长属性结果。攻速负向过量按 0.5 效率折半，最低 -2.5。").grid(
            row=2, column=0, columnspan=8, sticky="w", pady=(6, 0)
        )

        orchard = ttk.LabelFrame(frame, text="果园概率与生长时间", padding=10)
        orchard.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        orchard.columnconfigure(1, weight=1)
        orchard.columnconfigure(3, weight=1)
        orchard.columnconfigure(5, weight=1)
        orchard.rowconfigure(1, weight=1)
        ttk.Label(orchard, text="种子").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(orchard, textvariable=self.formula_seed_var, values=ORCHARD_SEED_CHOICES, state="readonly", width=24).grid(
            row=0, column=1, sticky="ew", padx=(0, 16), pady=4
        )
        ttk.Label(orchard, text="5阶额外概率% ").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(orchard, textvariable=self.formula_high_tier_bonus_var, width=12).grid(row=0, column=3, sticky="ew", padx=(0, 16), pady=4)
        ttk.Label(orchard, text="生长加成% / 树等级").grid(row=0, column=4, sticky="w", padx=(0, 8), pady=4)
        growth_inputs = ttk.Frame(orchard)
        growth_inputs.grid(row=0, column=5, sticky="ew", padx=(0, 16), pady=4)
        growth_inputs.columnconfigure(0, weight=1)
        growth_inputs.columnconfigure(1, weight=1)
        ttk.Entry(growth_inputs, textvariable=self.formula_growth_bonus_var, width=10).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Entry(growth_inputs, textvariable=self.formula_tree_grade_var, width=8).grid(row=0, column=1, sticky="ew")
        ttk.Button(orchard, text="计算果园", command=self.calculate_orchard_formula).grid(row=0, column=6, sticky="e", pady=4)
        self.formula_orchard_text = ScrolledText(orchard, height=10, wrap="word")
        self.formula_orchard_text.grid(row=1, column=0, columnspan=7, sticky="nsew", pady=(8, 0))
        self.formula_orchard_text.configure(state="disabled")
        self.calculate_damage_formula(show_error=False)
        self.calculate_stat_formula(show_error=False)
        self.calculate_orchard_formula(show_error=False)
        self.notebook.add(frame, text="公式/果园")

    def _build_raw_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        top = ttk.Frame(frame)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(top, text="分段").grid(row=0, column=0, sticky="w")
        self.raw_combo = ttk.Combobox(top, textvariable=self.raw_section_var, state="readonly", width=24)
        self.raw_combo.grid(row=0, column=1, sticky="w", padx=(8, 8))
        self.raw_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_raw_text())
        ttk.Button(top, text="重新载入本段", command=self.refresh_raw_text).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(top, text="应用 JSON 修改", command=self.apply_raw_json).grid(row=0, column=3)
        self.raw_text = ScrolledText(frame, wrap="none", undo=True)
        self.raw_text.grid(row=1, column=0, sticky="nsew")
        self.notebook.add(frame, text="原始 JSON")

    def _auto_fill_save_dir(self):
        candidates = find_default_save_dirs()
        if candidates:
            self.folder_var.set(str(candidates[0]))
            self.status_var.set("已自动定位到可能的存档目录，点击“加载”读取。")
            self.refresh_backups()
        else:
            self.status_var.set("未自动找到存档目录，可点击“选择目录”。")

    def auto_detect(self):
        candidates = find_default_save_dirs()
        if not candidates:
            messagebox.showinfo("未找到", "没有在 LocalLow 或 Steam userdata 下找到 Hero Town 存档目录。")
            return
        self.folder_var.set(str(candidates[0]))
        self.refresh_backups()
        self.status_var.set(f"已定位：{candidates[0]}")

    def browse_folder(self):
        initial = self.folder_var.get() or str(Path.home())
        chosen = filedialog.askdirectory(title="选择包含 gamesave_*.dat 的存档目录", initialdir=initial)
        if chosen:
            self.folder_var.set(chosen)
            self.refresh_backups()

    def load_save(self):
        folder = self.folder_var.get().strip()
        if not folder:
            messagebox.showwarning("缺少目录", "请先选择存档目录。")
            return
        try:
            self.bundle.load(folder)
        except Exception as error:
            messagebox.showerror("加载失败", str(error))
            return
        self.refresh_all()
        loaded = ", ".join(self.bundle.data.keys())
        self.status_var.set(f"已加载：{loaded}")

    def save_all(self):
        if not self.bundle.data:
            messagebox.showwarning("未加载", "请先加载存档。")
            return
        try:
            self.apply_resource_fields(False)
        except Exception as error:
            messagebox.showerror("资源字段有误", str(error))
            return
        confirmed = messagebox.askyesno(
            "确认写回",
            "保存会重写已加载的 gamesave_*.dat 文件。\n\n"
            "建议先关闭游戏，并保留“保存前自动备份”。\n\n"
            "确认继续？",
        )
        if not confirmed:
            return
        try:
            backup_dir = self.bundle.save(self.auto_backup_var.get())
            self.bundle.load(self.bundle.folder)
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("保存失败", str(error))
            return
        if backup_dir:
            self.status_var.set(f"保存完成，备份目录：{backup_dir}")
            messagebox.showinfo("保存完成", f"存档已写回。\n\n备份目录：\n{backup_dir}")
        else:
            self.status_var.set("保存完成，未创建备份。")
            messagebox.showinfo("保存完成", "存档已写回。")

    def create_manual_backup(self):
        folder = self._current_folder()
        if not folder:
            return
        try:
            backup_dir, copied = create_save_backup(folder, "manual_backup_")
        except Exception as error:
            messagebox.showerror("备份失败", str(error))
            return
        self.refresh_backups()
        self.status_var.set(f"已备份 {copied} 个文件：{backup_dir}")
        messagebox.showinfo("备份完成", f"已备份 {copied} 个存档文件。\n\n{backup_dir}")

    def refresh_backups(self):
        if not hasattr(self, "backups_tree"):
            return
        self.backups_tree.delete(*self.backups_tree.get_children())
        folder_text = self.folder_var.get().strip()
        if not folder_text:
            return
        for _mtime, backup_dir, files in list_save_backups(folder_text):
            stamp = datetime.fromtimestamp(backup_dir.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            self.backups_tree.insert(
                "",
                "end",
                iid=str(backup_dir),
                values=(backup_dir.name, stamp, len(files), str(backup_dir)),
            )

    def restore_latest_backup(self):
        folder = self._current_folder()
        if not folder:
            return
        backups = list_save_backups(folder)
        if not backups:
            messagebox.showinfo("没有备份", "当前目录下还没有可恢复的备份。")
            return
        self._restore_backup_path(backups[0][1])

    def restore_selected_backup(self):
        selected = self.backups_tree.selection()
        if not selected:
            self.restore_latest_backup()
            return
        self._restore_backup_path(Path(selected[0]))

    def _restore_backup_path(self, backup_dir):
        folder = self._current_folder()
        if not folder:
            return
        backup_dir = Path(backup_dir)
        if not backup_dir.exists():
            messagebox.showerror("恢复失败", "备份目录不存在。")
            return
        confirmed = messagebox.askyesno(
            "确认恢复",
            f"将从此备份恢复存档：\n{backup_dir}\n\n"
            "恢复前会先创建 restore_safety_ 备份。\n"
            "建议先关闭游戏。\n\n确认继续？",
        )
        if not confirmed:
            return
        try:
            safety_dir, _safety_count = create_save_backup(folder, "restore_safety_")
            copied = copy_save_files(backup_dir, folder)
            self.bundle.load(folder)
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("恢复失败", str(error))
            return
        self.status_var.set(f"已恢复 {copied} 个文件；恢复前安全备份：{safety_dir}")
        messagebox.showinfo("恢复完成", f"已恢复 {copied} 个存档文件。\n\n恢复前安全备份：\n{safety_dir}")

    def refresh_all(self):
        self.refresh_overview()
        self.refresh_resource_fields()
        self.refresh_items()
        self.refresh_heroes()
        self.refresh_weapons()
        self.refresh_buildings()
        self.refresh_backups()
        sections = list(self.bundle.data.keys())
        self.raw_combo.configure(values=sections)
        if sections and self.raw_section_var.get() not in sections:
            self.raw_section_var.set(sections[0])
        self.refresh_raw_text()

    def refresh_overview(self):
        lines = []
        lines.append(f"存档目录：{self.bundle.folder or '-'}")
        lines.append("")
        lines.append("已加载分段：")
        for section in SAVE_FILES:
            if section in self.bundle.data:
                ok = "OK" if self.bundle.checksums.get(section) else "校验不匹配"
                lines.append(f"  {section:10s} {SAVE_FILES[section]:28s} checksum={ok}")
            elif section in self.bundle.errors:
                lines.append(f"  {section:10s} {SAVE_FILES[section]:28s} 错误：{self.bundle.errors[section]}")
        core = self.bundle.data.get("core", {})
        user_data = core.get("userData", {}) if isinstance(core, dict) else {}
        stats = core.get("stats", {}) if isinstance(core, dict) else {}
        units = self.bundle.data.get("units", {})
        buildings_data = self.bundle.data.get("buildings", {})
        inventory = core.get("inventoryItems", []) if isinstance(core, dict) else []
        weapons = core.get("inventoryWeapons", []) if isinstance(core, dict) else []
        building_list = buildings_data.get("buildings", []) if isinstance(buildings_data, dict) else []
        lines.append("")
        lines.append(f"存档时间：{as_timestamp(core.get('saveTimestamp'))} ({core.get('saveTimestamp', '-')})")
        lines.append(f"金币：{user_data.get('gold', '-')}    宝石：{user_data.get('gem', '-')}    荣誉：{user_data.get('honor', '-')}    票券：{user_data.get('ticket', '-')}")
        lines.append(f"普通关卡：{user_data.get('level', '-')}    困难关卡：{user_data.get('hardLevel', '-')}")
        lines.append(f"物品种类：{len(inventory)}    武器数量：{len(weapons)}    建筑数量：{len(building_list)}")
        if isinstance(units, dict):
            lines.append(
                f"当前英雄：{len(units.get('units', []))}    后备英雄：{len(units.get('reserveHeroes', []))}    已回归英雄：{len(units.get('returnedHeroes', []))}"
            )
        if stats:
            lines.append("")
            lines.append("统计：")
            for key in ("totalKills", "totalGoldEarned", "totalGoldSpent", "totalGemEarned", "totalGemSpent", "totalHeroesRecruited"):
                if key in stats:
                    lines.append(f"  {key}: {stats[key]}")
        self._set_text(self.overview_text, "\n".join(lines))

    def refresh_resource_fields(self):
        user_data = self._user_data()
        for field, _label, target_type in USER_FIELDS:
            var, _ = self.resource_vars[field]
            value = user_data.get(field, False if target_type is bool else "")
            if target_type is bool:
                var.set(bool(value))
            elif field == "weaponDefId":
                var.set(weapon_choice(value))
            else:
                var.set("" if value is None else str(value))

    def apply_resource_fields(self, show_message):
        user_data = self._user_data(required=True)
        for field, _label, target_type in USER_FIELDS:
            var, _ = self.resource_vars[field]
            current = user_data.get(field)
            text = var.get()
            user_data[field] = coerce_value(text, current, target_type)
        if show_message:
            self.refresh_overview()
            self.status_var.set("资源/进度字段已应用到内存，点击“保存写回”才会落盘。")

    def refresh_items(self):
        self.items_tree.delete(*self.items_tree.get_children())
        core = self.bundle.data.get("core", {})
        items = core.get("inventoryItems", []) if isinstance(core, dict) else []
        # 按类别+编号排序，但不改动底层列表顺序，仅影响显示；iid 仍指向原始索引
        ordered = sorted(
            enumerate(items),
            key=lambda pair: item_sort_key(pair[1].get("itemId", "") if isinstance(pair[1], dict) else ""),
        )
        for index, item in ordered:
            self.items_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(item_display_name(item.get("itemId", "")), item.get("itemId", ""), item.get("count", ""), item.get("newCount", "")),
            )

    def on_item_select(self, _event=None):
        item = self._selected_item()
        if not item:
            return
        self.item_id_var.set(item.get("itemId", ""))
        for field, _label, target_type in ITEM_FIELDS:
            var, _ = self.item_vars[field]
            var.set(str(item.get(field, 0 if target_type is int else "")))

    def apply_item_fields(self):
        item = self._selected_item(required=True)
        if not item:
            return
        try:
            for field, _label, target_type in ITEM_FIELDS:
                var, _ = self.item_vars[field]
                item[field] = coerce_value(var.get(), item.get(field), target_type)
        except Exception as error:
            messagebox.showerror("物品字段有误", str(error))
            return
        self.refresh_items()
        self.status_var.set("物品修改已应用到内存，点击“保存写回”才会落盘。")

    def _refresh_trait_id_values(self):
        traits = set(TRAIT_NAME_MAP)
        units = self.bundle.data.get("units", {})
        if isinstance(units, dict):
            for group_key in ("units", "reserveHeroes", "returnedHeroes"):
                for hero in units.get(group_key, []) or []:
                    if isinstance(hero, dict):
                        for tid in hero.get("traitIds", []) or []:
                            if tid:
                                traits.add(parse_bound_id(str(tid)))
        current_values = [parse_bound_id(trait_var.get()) for trait_var, _combo in getattr(self, "hero_trait_vars", [])]
        self.trait_id_values = make_id_choices(TRAIT_NAME_MAP, [*traits, *current_values])
        for _trait_var, combo in getattr(self, "hero_trait_vars", []):
            combo.configure(values=self.trait_id_values)

    def _refresh_hero_body_values(self):
        hero_ids = set(HERO_BODY_NAME_MAP)
        units = self.bundle.data.get("units", {})
        if isinstance(units, dict):
            for group_key in ("units", "reserveHeroes", "returnedHeroes"):
                for hero in units.get(group_key, []) or []:
                    if isinstance(hero, dict) and hero.get("unitDefId"):
                        hero_ids.add(str(hero["unitDefId"]))
        current_values = [self.hero_new_id_var.get()]
        for field, (var, _target_type) in self.hero_vars.items():
            if field == "unitDefId":
                current_values.append(var.get())
        self.hero_body_values = make_hero_body_choices([*hero_ids, *current_values])
        if self.hero_body_combo is not None:
            self.hero_body_combo.configure(values=self.hero_body_values)
        if self.hero_new_id_combo is not None:
            self.hero_new_id_combo.configure(values=self.hero_body_values)

    def refresh_heroes(self):
        self.heroes_tree.delete(*self.heroes_tree.get_children())
        self._refresh_trait_id_values()
        self._refresh_hero_body_values()
        units = self.bundle.data.get("units", {})
        if not isinstance(units, dict):
            return
        group_names = (("units", "当前"), ("reserveHeroes", "后备"), ("returnedHeroes", "已回归"))
        for key, label in group_names:
            entries = list(enumerate(units.get(key, [])))
            # 同组内：等级降序 → 名称
            entries.sort(key=lambda pair: (
                -(pair[1].get("level") if isinstance(pair[1], dict) and isinstance(pair[1].get("level"), (int, float)) else 0),
                str(pair[1].get("unitName", "")) if isinstance(pair[1], dict) else "",
                pair[0],
            ))
            for index, hero in entries:
                iid = f"{key}:{index}"
                self.heroes_tree.insert(
                    "",
                    "end",
                    iid=iid,
                    values=(
                        label,
                        hero.get("unitName", ""),
                        hero_body_choice(hero.get("unitDefId", "")),
                        hero.get("level", ""),
                        hero.get("fatigue", ""),
                        hero.get("partyId", ""),
                        "是" if hero.get("isLeader") else "否",
                    ),
                )

    def on_hero_select(self, _event=None):
        hero = self._selected_hero()
        if not hero:
            return
        for field, _label, target_type in HERO_FIELDS:
            var, _ = self.hero_vars[field]
            value = hero.get(field, False if target_type is bool else "")
            if target_type is bool:
                var.set(bool(value))
            elif field == "unitDefId":
                var.set(hero_body_choice(value))
            else:
                var.set("" if value is None else str(value))
        traits = hero.get("traitIds") if isinstance(hero, dict) else None
        if not isinstance(traits, list):
            traits = []
        for slot_index, (trait_var, combo) in enumerate(self.hero_trait_vars):
            combo.configure(values=self.trait_id_values)
            if slot_index < len(traits):
                trait_var.set(trait_choice(traits[slot_index]) if traits[slot_index] is not None else "")
            else:
                trait_var.set("")

    def apply_hero_fields(self):
        hero = self._selected_hero(required=True)
        if not hero:
            return
        try:
            for field, _label, target_type in HERO_FIELDS:
                var, _ = self.hero_vars[field]
                value = var.get()
                if field not in hero:
                    if target_type is bool or not str(value).strip():
                        continue
                if field == "unitDefId":
                    value = parse_bound_id(value)
                    if not value:
                        raise ValueError("本体/ID 不能为空")
                hero[field] = coerce_value(value, hero.get(field), target_type)
        except Exception as error:
            messagebox.showerror("英雄字段有误", str(error))
            return
        self.refresh_heroes()
        self.status_var.set("英雄修改已应用到内存，点击“保存写回”才会落盘。")

    def add_hero(self):
        units = self.bundle.data.get("units", {})
        if not isinstance(units, dict):
            messagebox.showwarning("未加载", "请先加载包含英雄数据的存档。")
            return
        group_key = self.hero_new_group_var.get().strip() or "units"
        if group_key not in ("units", "reserveHeroes", "returnedHeroes"):
            messagebox.showerror("分组有误", "英雄分组必须是 units、reserveHeroes 或 returnedHeroes。")
            return
        hero_list = units.setdefault(group_key, [])
        if not isinstance(hero_list, list):
            messagebox.showerror("分组有误", f"{group_key} 不是列表，无法新增英雄。")
            return
        unit_id = parse_bound_id(self.hero_new_id_var.get())
        if not unit_id:
            messagebox.showwarning("缺少本体/ID", "请先选择或填写要新增的英雄本体/ID。")
            return
        selected_hero = self._selected_hero(required=False)
        if isinstance(selected_hero, dict):
            new_hero = copy.deepcopy(selected_hero)
        else:
            new_hero = {
                "unitDefId": unit_id,
                "unitName": self.hero_new_name_var.get().strip() or unit_id,
                "level": 1,
                "fatigue": 0,
                "partyId": -1,
                "isLeader": False,
                "traitIds": [],
            }
        new_hero["unitDefId"] = unit_id
        name = self.hero_new_name_var.get().strip()
        if name:
            new_hero["unitName"] = name
        elif not isinstance(selected_hero, dict) or selected_hero.get("unitDefId") != unit_id or not new_hero.get("unitName"):
            new_hero["unitName"] = hero_body_display_name(unit_id)
        hero_list.append(new_hero)
        self.refresh_heroes()
        self.status_var.set(f"已新增英雄 {unit_id} 到 {group_key}，点击“保存写回”才会落盘。")

    def delete_selected_hero(self):
        ref = self._selected_hero_ref(required=True)
        if not ref:
            return
        group_key, index, hero = ref
        hero_name = hero.get("unitName") or hero.get("unitDefId") or f"#{index + 1}"
        if not messagebox.askyesno("确认删除", f"确定从 {group_key} 删除英雄：{hero_name}？"):
            return
        units = self.bundle.data.get("units", {})
        del units[group_key][index]
        self.refresh_heroes()
        self.status_var.set("英雄已删除，点击“保存写回”才会落盘。")

    def apply_hero_trait_fields(self):
        hero = self._selected_hero(required=True)
        if not hero:
            return
        new_traits = []
        for trait_var, _combo in self.hero_trait_vars:
            value = parse_bound_id(trait_var.get())
            if value:
                new_traits.append(value)
        hero["traitIds"] = new_traits
        self._refresh_trait_id_values()
        self.on_hero_select()
        self.status_var.set(f"英雄词条已更新（共 {len(new_traits)} 个），点击“保存写回”才会落盘。")

    def refresh_weapons(self):
        if not hasattr(self, "weapons_tree"):
            return
        self._refresh_weapon_and_forge_values()
        self.weapons_tree.delete(*self.weapons_tree.get_children())
        for iid, source, weapon in self._iter_weapons():
            slots = weapon.get("forgeSlots", []) if isinstance(weapon, dict) else []
            slot1 = slots[0].get("forgeDefId", "") if len(slots) > 0 and isinstance(slots[0], dict) else ""
            slot2 = slots[1].get("forgeDefId", "") if len(slots) > 1 and isinstance(slots[1], dict) else ""
            weapon_id = weapon.get("weaponDefId", "")
            self.weapons_tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    source,
                    weapon_display_name(weapon_id),
                    weapon_id,
                    weapon.get("forgedCount", ""),
                    weapon.get("resetCount", ""),
                    forge_choice(slot1),
                    forge_choice(slot2),
                    "是" if weapon.get("isSellLocked") else "否",
                ),
            )

    def on_weapon_select(self, _event=None):
        weapon, source = self._selected_weapon()
        if not weapon:
            return
        self.weapon_source_var.set(source)
        for field, _label, target_type in [
            ("weaponDefId", "装备ID", str),
            ("forgedCount", "强化次数", int),
            ("resetCount", "重置次数", int),
            ("isNew", "新装备", bool),
            ("isSellLocked", "出售锁定", bool),
        ]:
            var, _ = self.weapon_vars[field]
            value = weapon.get(field, False if target_type is bool else "")
            if target_type is bool:
                var.set(bool(value))
            else:
                var.set("" if value is None else str(value))

        slots = weapon.get("forgeSlots", [])
        for slot_index, (forge_var, locked_var, combo) in enumerate(self.weapon_slot_vars):
            combo.configure(values=self.forge_id_values)
            if slot_index < len(slots) and isinstance(slots[slot_index], dict):
                forge_var.set(forge_choice(slots[slot_index].get("forgeDefId", "FORGE_0_0")))
                locked_var.set(bool(slots[slot_index].get("isLocked", False)))
            else:
                forge_var.set("")
                locked_var.set(False)

    def ensure_two_weapon_slots(self):
        weapon, _source = self._selected_weapon(required=True)
        if not weapon:
            return
        slots = weapon.setdefault("forgeSlots", [])
        while len(slots) < 2:
            slots.append({"forgeDefId": "FORGE_0_0", "isLocked": False})
        self.on_weapon_select()
        self.refresh_weapons()
        self.status_var.set("已补齐两个空词条槽，点击“保存写回”才会落盘。")

    def apply_weapon_fields(self):
        weapon, _source = self._selected_weapon(required=True)
        if not weapon:
            return
        try:
            for field, _label, target_type in [
                ("weaponDefId", "装备ID", str),
                ("forgedCount", "强化次数", int),
                ("resetCount", "重置次数", int),
                ("isNew", "新装备", bool),
                ("isSellLocked", "出售锁定", bool),
            ]:
                var, _ = self.weapon_vars[field]
                value = var.get()
                if field == "weaponDefId":
                    value = parse_bound_id(value)
                if target_type is str and not str(value).strip():
                    raise ValueError(f"{_label} 不能为空")
                weapon[field] = coerce_value(value, weapon.get(field), target_type)

            slots = weapon.setdefault("forgeSlots", [])
            for slot_index, (forge_var, locked_var, _combo) in enumerate(self.weapon_slot_vars):
                forge_id = parse_bound_id(forge_var.get())
                if not forge_id and slot_index >= len(slots):
                    continue
                while len(slots) <= slot_index:
                    slots.append({"forgeDefId": "FORGE_0_0", "isLocked": False})
                slots[slot_index]["forgeDefId"] = forge_id or "FORGE_0_0"
                slots[slot_index]["isLocked"] = bool(locked_var.get())
        except Exception as error:
            messagebox.showerror("装备字段有误", str(error))
            return
        self.refresh_weapons()
        self.status_var.set("装备和词条修改已应用到内存，点击“保存写回”才会落盘。")

    def refresh_buildings(self):
        self.buildings_tree.delete(*self.buildings_tree.get_children())
        buildings_data = self.bundle.data.get("buildings", {})
        buildings = buildings_data.get("buildings", []) if isinstance(buildings_data, dict) else []
        # 按 buildingDefId 字典序 → level 降序显示；iid 仍为原始索引
        ordered = sorted(
            enumerate(buildings),
            key=lambda pair: (
                str(pair[1].get("buildingDefId", "")) if isinstance(pair[1], dict) else "",
                -(pair[1].get("level") if isinstance(pair[1], dict) and isinstance(pair[1].get("level"), (int, float)) else 0),
                pair[0],
            ),
        )
        for index, building in ordered:
            self.buildings_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    index,
                    building.get("buildingDefId", ""),
                    building.get("level", ""),
                    building.get("x", ""),
                    building.get("y", ""),
                ),
            )

    def on_building_select(self, _event=None):
        building = self._selected_building()
        if not building:
            return
        self.building_id_var.set(building.get("buildingDefId", ""))
        for field, _label, target_type in BUILDING_FIELDS:
            var, _ = self.building_vars[field]
            var.set(str(building.get(field, 0 if target_type is int else "")))

    def apply_building_fields(self):
        building = self._selected_building(required=True)
        if not building:
            return
        try:
            for field, _label, target_type in BUILDING_FIELDS:
                var, _ = self.building_vars[field]
                text = var.get().strip()
                if not text and field not in building:
                    continue
                building[field] = coerce_value(text, building.get(field), target_type)
        except Exception as error:
            messagebox.showerror("建筑字段有误", str(error))
            return
        self.refresh_buildings()
        self.status_var.set("建筑修改已应用到内存，点击“保存写回”才会落盘。")

    def calculate_damage_formula(self, show_error=True):
        try:
            damage = parse_formula_float(self.formula_damage_var.get(), "进入减伤前伤害")
            defense = parse_formula_float(self.formula_defense_var.get(), "防御/抗性")
            penetration = parse_formula_float(self.formula_penetration_var.get(), "穿透")
            final_damage = reduced_damage(defense, penetration, damage)
            effective = defense - penetration
            if effective > 0:
                branch = "减伤"
            elif effective == 0:
                branch = "不变"
            else:
                branch = "过穿增伤"
            self.formula_damage_result_var.set(f"{format_number(final_damage)}（{branch}，有效防御 {format_number(effective)}）")
        except Exception as error:
            self.formula_damage_result_var.set("")
            if show_error:
                messagebox.showerror("伤害公式输入有误", str(error))

    def calculate_stat_formula(self, show_error=True):
        try:
            level = parse_formula_float(self.formula_level_var.get(), "等级")
            initial = parse_formula_float(self.formula_initial_stat_var.get(), "初始属性")
            growth = parse_formula_float(self.formula_growth_stat_var.get(), "每级成长")
            level_index = level - 1
            base_stat = initial + level_index * growth
            current_text = self.formula_current_stat_var.get().strip()
            stat_value = parse_formula_float(current_text, "当前属性", default=base_stat)
            percent_bonus = parse_formula_float(self.formula_percent_bonus_var.get(), "百分比加成")
            stat_type = "AttackSpeed" if self.formula_percent_type_var.get() == "AttackSpeed" else "普通属性"
            final_stat = apply_percent_bonus(stat_type, base_stat, stat_value, percent_bonus)
            self.formula_stat_result_var.set(
                f"成长={format_number(base_stat)}；修正后={format_number(final_stat)}；levelIndex={format_number(level_index)}"
            )
        except Exception as error:
            self.formula_stat_result_var.set("")
            if show_error:
                messagebox.showerror("属性公式输入有误", str(error))

    def calculate_orchard_formula(self, show_error=True):
        try:
            seed_id = self._selected_formula_seed_id()
            high_tier_bonus = parse_formula_float(self.formula_high_tier_bonus_var.get(), "5阶额外概率")
            growth_bonus = parse_formula_float(self.formula_growth_bonus_var.get(), "生长加成")
            grade = int(parse_formula_float(self.formula_tree_grade_var.get(), "树等级"))
            if grade not in ORCHARD_TREES:
                raise ValueError("树等级必须是 1 到 5")

            seed = ORCHARD_SEEDS[seed_id]
            weights, base_probs, final_probs = orchard_probabilities(seed_id, high_tier_bonus)
            tree, rate_multiplier, grade_multiplier, growth_multiplier, growth_seconds = orchard_growth_seconds(grade, growth_bonus)
            probability_lines = []
            for index in range(5):
                probability_lines.append(
                    f"{index + 1}阶：权重 {format_number(weights[index])}，基础 {format_number(base_probs[index] * 100)}%，最终 {format_number(final_probs[index] * 100)}%"
                )
            lines = [
                f"种子：{seed['name']} / {seed['seedId']} / {seed_id}",
                "等级概率：",
                *probability_lines,
                "",
                f"树等级：{grade}阶 / {tree['name']} / {tree['treeId']} / 掉落表 {tree['drop']}",
                f"基础生长时间：{format_number(tree['time'])} 秒",
                f"速度倍率：{format_number(rate_multiplier)}，等级倍率：{format_number(grade_multiplier)}，最终倍率：{format_number(growth_multiplier)}",
                f"实际生长时间：{format_number(growth_seconds)} 秒（{format_number(growth_seconds / 60)} 分钟）",
                "",
                "公式来源：docs/reverse/32-internal-orchard-formulas.md；5阶额外概率来自 HighTierTreeChance 与全局果园加成。",
            ]
            self._set_text(self.formula_orchard_text, "\n".join(lines))
        except Exception as error:
            if hasattr(self, "formula_orchard_text"):
                self._set_text(self.formula_orchard_text, "")
            if show_error:
                messagebox.showerror("果园公式输入有误", str(error))

    def _selected_formula_seed_id(self):
        text = self.formula_seed_var.get()
        for seed_id in ORCHARD_SEEDS:
            if seed_id in text:
                return seed_id
        return next(iter(ORCHARD_SEEDS))

    def refresh_raw_text(self):
        section = self.raw_section_var.get()
        if not section or section not in self.bundle.data:
            self._set_text(self.raw_text, "")
            return
        self._set_text(self.raw_text, pretty_json(self.bundle.data[section]), editable=True)

    def apply_raw_json(self):
        section = self.raw_section_var.get()
        if not section or section not in self.bundle.data:
            messagebox.showwarning("未选择分段", "请先选择一个已加载分段。")
            return
        text = self.raw_text.get("1.0", "end").strip()
        try:
            self.bundle.data[section] = json.loads(text)
        except Exception as error:
            messagebox.showerror("JSON 不合法", str(error))
            return
        self.refresh_all()
        self.status_var.set(f"{section} JSON 已应用到内存，点击“保存写回”才会落盘。")

    def _current_folder(self):
        folder_text = self.folder_var.get().strip()
        if not folder_text:
            messagebox.showwarning("缺少目录", "请先选择存档目录。")
            return None
        folder = Path(folder_text)
        if not folder.exists():
            messagebox.showwarning("目录不存在", "当前存档目录不存在。")
            return None
        return folder

    def _refresh_weapon_and_forge_values(self):
        weapon_ids = set(WEAPON_NAME_MAP)
        forge_ids = set(FORGE_NAME_MAP) | {"FORGE_0_0"}
        for _iid, _source, weapon in self._iter_weapons():
            weapon_id = weapon.get("weaponDefId")
            if weapon_id:
                weapon_ids.add(weapon_id)
            for slot in weapon.get("forgeSlots", []):
                if isinstance(slot, dict) and slot.get("forgeDefId"):
                    forge_ids.add(parse_bound_id(slot["forgeDefId"]))
        current_weapon_ids = []
        current_forge_ids = []
        for field, (var, _target_type) in self.weapon_vars.items():
            if field == "weaponDefId":
                widget_value = var.get()
                if widget_value:
                    current_weapon_ids.append(widget_value)
        for forge_var, _locked_var, _combo in self.weapon_slot_vars:
            widget_value = forge_var.get()
            if widget_value:
                current_forge_ids.append(widget_value)
        self.weapon_id_values = make_id_choices(WEAPON_NAME_MAP, [*weapon_ids, *current_weapon_ids])
        self.forge_id_values = make_id_choices(FORGE_NAME_MAP, [*forge_ids, *current_forge_ids])
        if self.weapon_id_combo is not None:
            self.weapon_id_combo.configure(values=self.weapon_id_values)
        for _forge_var, _locked_var, combo in self.weapon_slot_vars:
            combo.configure(values=self.forge_id_values)


    def _iter_weapons(self):
        core = self.bundle.data.get("core", {})
        if isinstance(core, dict):
            bag = list(enumerate(core.get("inventoryWeapons", [])))
            # 仓库内部：按 weaponDefId 字典序 → forgedCount 降序
            bag.sort(key=lambda pair: (
                str(pair[1].get("weaponDefId", "")) if isinstance(pair[1], dict) else "",
                -(pair[1].get("forgedCount") if isinstance(pair[1], dict) and isinstance(pair[1].get("forgedCount"), (int, float)) else 0),
                pair[0],
            ))
            for index, weapon in bag:
                if isinstance(weapon, dict):
                    yield f"bag:{index}", f"仓库 #{index + 1}", weapon
        units = self.bundle.data.get("units", {})
        if isinstance(units, dict):
            group_names = (("units", "英雄"), ("reserveHeroes", "后备"), ("returnedHeroes", "已回归"))
            for group_key, group_label in group_names:
                for index, hero in enumerate(units.get(group_key, [])):
                    weapon = hero.get("weapon") if isinstance(hero, dict) else None
                    if isinstance(weapon, dict):
                        hero_name = hero.get("unitName") or hero.get("unitDefId") or f"#{index + 1}"
                        yield f"hero:{group_key}:{index}", f"{group_label}: {hero_name}", weapon

    def _selected_weapon(self, required=False):
        selected = self.weapons_tree.selection()
        if not selected:
            if required:
                messagebox.showwarning("未选择", "请先在列表中选择一个装备。")
            return None, ""
        iid = selected[0]
        if iid.startswith("bag:"):
            index = int(iid.split(":", 1)[1])
            core = self.bundle.data.get("core", {})
            return core.get("inventoryWeapons", [])[index], f"仓库 #{index + 1}"
        if iid.startswith("hero:"):
            _prefix, group_key, index_text = iid.split(":", 2)
            index = int(index_text)
            units = self.bundle.data.get("units", {})
            hero = units.get(group_key, [])[index]
            source = hero.get("unitName") or hero.get("unitDefId") or f"#{index + 1}"
            return hero.get("weapon"), source
        return None, ""

    def _user_data(self, required=False):
        core = self.bundle.data.get("core")
        if isinstance(core, dict):
            user_data = core.setdefault("userData", {})
            if isinstance(user_data, dict):
                return user_data
        if required:
            raise ValueError("core.userData 不存在或格式不正确")
        return {}

    def _selected_item(self, required=False):
        selected = self.items_tree.selection()
        if not selected:
            if required:
                messagebox.showwarning("未选择", "请先在列表中选择一个物品。")
            return None
        index = int(selected[0])
        core = self.bundle.data.get("core", {})
        return core.get("inventoryItems", [])[index]

    def _selected_hero(self, required=False):
        ref = self._selected_hero_ref(required)
        if not ref:
            return None
        return ref[2]

    def _selected_hero_ref(self, required=False):
        selected = self.heroes_tree.selection()
        if not selected:
            if required:
                messagebox.showwarning("未选择", "请先在列表中选择一个英雄。")
            return None
        key, index_text = selected[0].split(":", 1)
        units = self.bundle.data.get("units", {})
        index = int(index_text)
        heroes = units.get(key, []) if isinstance(units, dict) else []
        if index < 0 or index >= len(heroes):
            if required:
                messagebox.showwarning("选择失效", "当前英雄列表已刷新，请重新选择。")
            return None
        return key, index, heroes[index]

    def _selected_building(self, required=False):
        selected = self.buildings_tree.selection()
        if not selected:
            if required:
                messagebox.showwarning("未选择", "请先在列表中选择一个建筑。")
            return None
        index = int(selected[0])
        buildings_data = self.bundle.data.get("buildings", {})
        return buildings_data.get("buildings", [])[index]

    def _set_text(self, widget, text, editable=False):
        previous_state = str(widget.cget("state"))
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="normal" if editable else "disabled")
        if editable and previous_state == "disabled":
            widget.edit_reset()


def main():
    root = tk.Tk()
    SaveEditorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()