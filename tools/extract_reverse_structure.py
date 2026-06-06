# pyright: reportUnknownParameterType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownLambdaType=false, reportUnknownIterableType=false, reportMissingTypeStubs=false
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import UnityPy
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

GAME_ROOT = Path(os.environ.get("CQ_HERO_TOWN_GAME_ROOT", "<GAME_ROOT>"))
DATA_ROOT = GAME_ROOT / "CQ Hero Town_Data"
AA_ROOT = DATA_ROOT / "StreamingAssets" / "aa" / "StandaloneWindows64"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "docs" / "reverse"

APP_ID = "4126220"
CHECKSUM_SEPARATOR = b"##CHECKSUM:"
KEY = b"CQ_T0WN_S3CR3T_K3Y_2026!@#$%^&*("
IV = b"CQ_T0WN_IV_16BY!"
SAVE_FILES = {
    "header": "gamesave_header.dat",
    "core": "gamesave_core.dat",
    "buildings": "gamesave_buildings.dat",
    "units": "gamesave_units.dat",
    "settings": "gamesave_settings.dat",
}

KEYWORD_GROUPS = {
    "combat_damage": re.compile(r"damage|attack|basicattack|skill|cooldown|critical|hit|shield", re.I),
    "stats_growth": re.compile(r"growth|attdmg|attack|defense|hp|health|penetrate|resist|stat", re.I),
    "orchard_fruit": re.compile(r"orchard|fruit|tree|soil|seed|generate|prob|rate|weight|harvest", re.I),
    "items": re.compile(r"item|ITEM_|bread|seed|fruit|gold|gem", re.I),
    "heroes_units": re.compile(r"unit|UNIT_|hero|party|trait", re.I),
    "weapons_forges": re.compile(r"weapon|WEP_|forge|FORGE_", re.I),
    "buildings": re.compile(r"building|BUD_|ORCHARD_|DECO_|portal|smithy|bakery", re.I),
}

STRING_RE = re.compile(rb"[\x20-\x7e]{4,}")
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]+)?(?:\.[A-Za-z_][A-Za-z0-9_]*)*|[A-Z]{2,}_[A-Z0-9_]+")


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def md_escape(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", "<br>")


def extract_ascii_strings(path: Path, min_len: int = 4) -> list[str]:
    if not path.exists():
        return []
    data = path.read_bytes()
    pattern = re.compile(rb"[\x20-\x7e]{%d,}" % min_len)
    seen: set[str] = set()
    out: list[str] = []
    for match in pattern.finditer(data):
        text = match.group(0).decode("utf-8", "replace").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def extract_domain_terms(path: Path) -> list[str]:
    raw_strings = extract_ascii_strings(path)
    seen: set[str] = set()
    out: list[str] = []
    domain = re.compile(r"damage|attack|defense|health|hp|growth|orchard|fruit|tree|prob|rate|weight|formula|unit|hero|item|weapon|forge|skill|trait|building|BUD_|ORCHARD_|ITEM_|UNIT_|WEP_|FORGE_", re.I)
    for chunk in raw_strings:
        parts = re.split(r"(?=\[[A-Za-z0-9_]+\])|(?=\[DamageModule\])|(?=\[PvpBattle\])|(?=\[GameSaveManager\])|(?=\[SaveDataConverter\])", chunk)
        for part in parts:
            part = part.strip()
            if 8 <= len(part) <= 220 and domain.search(part):
                if part not in seen:
                    seen.add(part)
                    out.append(part)
        for token in TOKEN_RE.findall(chunk):
            if 3 <= len(token) <= 120 and domain.search(token):
                if token not in seen:
                    seen.add(token)
                    out.append(token)
    return out


def walk_find_entries(obj: Any, required: set[str]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        if required.issubset(obj.keys()):
            found.append(obj)
        for value in obj.values():
            found.extend(walk_find_entries(value, required))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(walk_find_entries(item, required))
    return found


def load_typetrees(bundle_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    env = UnityPy.load(str(bundle_path))
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        try:
            tree = obj.read_typetree()
        except Exception:
            continue
        rows.append(tree)
    return rows


def extract_localization() -> tuple[dict[str, str], dict[str, Any]]:
    shared_path = AA_ROOT / "localization-assets-shared_assets_all.bundle"
    zh_path = AA_ROOT / "localization-string-tables-chinese(simplified)(zh)_assets_all.bundle"

    id_to_key: dict[int, str] = {}
    shared_debug: list[str] = []
    for tree in load_typetrees(shared_path):
        name = tree.get("m_Name", "")
        shared_debug.append(str(name))
        if name != "TextString Shared Data":
            continue
        for entry in walk_find_entries(tree, {"m_Id", "m_Key"}):
            try:
                id_to_key[int(entry["m_Id"])] = str(entry["m_Key"])
            except Exception:
                continue

    id_to_zh: dict[int, str] = {}
    zh_debug: list[str] = []
    for tree in load_typetrees(zh_path):
        name = tree.get("m_Name", "")
        zh_debug.append(str(name))
        if name != "TextString_zh":
            continue
        for entry in walk_find_entries(tree, {"m_Id", "m_Localized"}):
            try:
                id_to_zh[int(entry["m_Id"])] = str(entry["m_Localized"])
            except Exception:
                continue

    merged = {key: id_to_zh[id_] for id_, key in id_to_key.items() if id_ in id_to_zh}
    info = {
        "shared_bundle": str(shared_path),
        "zh_bundle": str(zh_path),
        "shared_typetrees": shared_debug,
        "zh_typetrees": zh_debug,
        "shared_key_count": len(id_to_key),
        "zh_value_count": len(id_to_zh),
        "merged_count": len(merged),
    }
    return dict(sorted(merged.items())), info


def categorize_localization(mapping: dict[str, str]) -> dict[str, dict[str, str]]:
    categories: dict[str, dict[str, str]] = {
        "items": {},
        "heroes_units": {},
        "weapons_forges_skills_traits": {},
        "buildings_orchard": {},
        "ui_system": {},
        "other": {},
    }
    for key, value in mapping.items():
        upper = key.upper()
        if "ITEM" in upper:
            categories["items"][key] = value
        elif "UNIT" in upper or "HERO" in upper:
            categories["heroes_units"][key] = value
        elif any(token in upper for token in ("WEP", "WEAPON", "FORGE", "SKILL", "TRAIT")):
            categories["weapons_forges_skills_traits"][key] = value
        elif any(token in upper for token in ("BUD", "BUILD", "ORCHARD", "TREE", "SOIL", "DECO")):
            categories["buildings_orchard"][key] = value
        elif upper.startswith("TEXT_UI") or upper.startswith("TEXT_POPUP") or upper.startswith("TEXT_TUTORIAL"):
            categories["ui_system"][key] = value
        else:
            categories["other"][key] = value
    return categories


def extract_localized_formula_texts(mapping: dict[str, str]) -> dict[str, dict[str, str]]:
    formula_value = re.compile(r"攻击力|生命|防御|伤害|恢复|概率|暴击|速度|冷却|金币|经验|%|\[[0-9/]+\]")
    formula_key = re.compile(r"SKILL|UPGRADE|TRAIT|FORGE|ITEM_FRUIT|ITEM_SEED|ORCHARD", re.I)
    rows: dict[str, dict[str, str]] = {}
    for key, value in mapping.items():
        if formula_key.search(key) and formula_value.search(value):
            bucket = "skills" if "SKILL" in key.upper() else "upgrades_traits_items"
            rows.setdefault(bucket, {})[key] = value
    return rows


def unity_file_list() -> list[Path]:
    files = [DATA_ROOT / "data.unity3d"]
    files.extend(sorted(AA_ROOT.glob("*.bundle")))
    files.extend([DATA_ROOT / "resources.resource", DATA_ROOT / "sharedassets0.resource", DATA_ROOT / "sharedassets1.resource"])
    return [path for path in files if path.exists()]


def summarize_unity_assets() -> dict[str, Any]:
    summaries: list[dict[str, Any]] = []
    for path in unity_file_list():
        rel = str(path.relative_to(GAME_ROOT))
        item: dict[str, Any] = {
            "path": rel,
            "size_mb": round(path.stat().st_size / 1024 / 1024, 3),
            "object_counts": {},
            "sample_names": defaultdict(list),
            "load_error": None,
        }
        try:
            env = UnityPy.load(str(path))
            counts: Counter[str] = Counter()
            samples: dict[str, list[str]] = defaultdict(list)
            for obj in env.objects:
                type_name = obj.type.name
                counts[type_name] += 1
                if len(samples[type_name]) >= 40:
                    continue
                try:
                    data = obj.read()
                    name = getattr(data, "m_Name", "") or getattr(data, "name", "") or ""
                    if name:
                        samples[type_name].append(str(name))
                except Exception:
                    pass
            item["object_counts"] = dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
            item["sample_names"] = {k: v for k, v in sorted(samples.items())}
        except Exception as exc:
            item["load_error"] = f"{type(exc).__name__}: {exc}"
        summaries.append(item)
    return {"files": summaries}


def decrypt_save_file(path: Path) -> tuple[Any, bool]:
    raw = path.read_bytes()
    payload_text, checksum_text = raw.split(CHECKSUM_SEPARATOR, 1)
    payload_text = payload_text.strip()
    checksum_text = checksum_text.strip()
    checksum_ok = hmac.compare_digest(hashlib.sha256(payload_text).digest(), base64.b64decode(checksum_text))
    encrypted = base64.b64decode(payload_text)
    decryptor = Cipher(algorithms.AES(KEY), modes.CBC(IV)).decryptor()
    padded = decryptor.update(encrypted) + decryptor.finalize()
    pad_len = padded[-1]
    plain = padded[:-pad_len]
    return json.loads(plain.decode("utf-8")), checksum_ok


def find_save_dir() -> Path | None:
    candidates: list[Path] = []
    local_low = Path.home() / "AppData" / "LocalLow" / "Loadcomplete" / "CQ Hero Town"
    if local_low.exists():
        for child in local_low.iterdir():
            if child.is_dir() and all((child / file_name).exists() for file_name in SAVE_FILES.values()):
                candidates.append(child)
    steam_roots = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Steam" / "userdata",
        Path(os.environ.get("ProgramFiles", "")) / "Steam" / "userdata",
    ]
    custom_steam_userdata = os.environ.get("CQ_HERO_TOWN_STEAM_USERDATA")
    if custom_steam_userdata:
        steam_roots.append(Path(custom_steam_userdata))
    for root in steam_roots:
        if root.exists():
            for remote in root.glob(f"*/{APP_ID}/remote"):
                if all((remote / file_name).exists() for file_name in SAVE_FILES.values()):
                    candidates.append(remote)
    if not candidates:
        return None
    candidates.sort(key=lambda p: max((p / file_name).stat().st_mtime for file_name in SAVE_FILES.values()), reverse=True)
    return candidates[0]


def schema_of(value: Any, depth: int = 0, max_depth: int = 5) -> Any:
    if depth >= max_depth:
        return type(value).__name__
    if isinstance(value, dict):
        return {
            "type": "dict",
            "key_count": len(value),
            "keys": {str(k): schema_of(v, depth + 1, max_depth) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))},
        }
    if isinstance(value, list):
        sample = value[:20]
        return {
            "type": "list",
            "length": len(value),
            "sample_item_schemas": [schema_of(v, depth + 1, max_depth) for v in sample[:3]],
        }
    return type(value).__name__


def collect_save_summary(localization: dict[str, str]) -> dict[str, Any]:
    save_dir = find_save_dir()
    result: dict[str, Any] = {
        "save_dir": str(save_dir) if save_dir else None,
        "sections": {},
        "observed_ids": {},
        "localization_candidates": {},
    }
    if save_dir is None:
        return result
    data_by_section: dict[str, Any] = {}
    for section, file_name in SAVE_FILES.items():
        path = save_dir / file_name
        if not path.exists():
            continue
        data, checksum_ok = decrypt_save_file(path)
        data_by_section[section] = data
        result["sections"][section] = {
            "file": file_name,
            "size": path.stat().st_size,
            "last_write_time": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            "checksum_ok": checksum_ok,
            "schema": schema_of(data),
        }

    observed: dict[str, Any] = {}
    core = data_by_section.get("core", {})
    if isinstance(core, dict):
        items = [item for item in core.get("inventoryItems", []) if isinstance(item, dict)]
        observed["itemIds"] = sorted({str(item.get("itemId")) for item in items if item.get("itemId")})
        weapons = [weapon for weapon in core.get("inventoryWeapons", []) if isinstance(weapon, dict)]
        observed["inventoryWeaponDefIds"] = sorted({str(weapon.get("weaponDefId")) for weapon in weapons if weapon.get("weaponDefId")})
        forge_ids: set[str] = set()
        for weapon in weapons:
            for slot in weapon.get("forgeSlots", []) or []:
                if isinstance(slot, dict) and slot.get("forgeDefId"):
                    forge_ids.add(str(slot["forgeDefId"]))
        observed["inventoryForgeDefIds"] = sorted(forge_ids)

    units = data_by_section.get("units", {})
    if isinstance(units, dict):
        groups: dict[str, Any] = {}
        all_unit_ids: set[str] = set()
        all_trait_ids: set[str] = set()
        all_weapon_ids: set[str] = set()
        all_forge_ids: set[str] = set()
        for group_key in ("units", "reserveHeroes", "returnedHeroes"):
            heroes = [hero for hero in units.get(group_key, []) or [] if isinstance(hero, dict)]
            group_rows = []
            field_counter: Counter[str] = Counter()
            for hero in heroes:
                field_counter.update(hero.keys())
                unit_id = hero.get("unitDefId")
                if unit_id:
                    all_unit_ids.add(str(unit_id))
                for trait in hero.get("traitIds", []) or []:
                    if trait:
                        all_trait_ids.add(str(trait))
                weapon = hero.get("weapon")
                if isinstance(weapon, dict):
                    if weapon.get("weaponDefId"):
                        all_weapon_ids.add(str(weapon["weaponDefId"]))
                    for slot in weapon.get("forgeSlots", []) or []:
                        if isinstance(slot, dict) and slot.get("forgeDefId"):
                            all_forge_ids.add(str(slot["forgeDefId"]))
                group_rows.append({"unitDefId": hero.get("unitDefId"), "unitName": hero.get("unitName")})
            groups[group_key] = {
                "count": len(heroes),
                "fields": dict(sorted(field_counter.items())),
                "units": sorted(group_rows, key=lambda row: (str(row.get("unitDefId")), str(row.get("unitName"))))[:500],
            }
        observed["heroGroups"] = groups
        observed["unitDefIds"] = sorted(all_unit_ids)
        observed["traitIds"] = sorted(all_trait_ids)
        observed["heroWeaponDefIds"] = sorted(all_weapon_ids)
        observed["heroForgeDefIds"] = sorted(all_forge_ids)

    buildings = data_by_section.get("buildings", {})
    if isinstance(buildings, dict):
        rows = [b for b in buildings.get("buildings", []) or [] if isinstance(b, dict)]
        observed["buildingDefIds"] = sorted({str(b.get("buildingDefId")) for b in rows if b.get("buildingDefId")})
        observed["buildingFields"] = sorted({str(key) for b in rows for key in b.keys()})

    result["observed_ids"] = observed

    def candidates(raw_id: str) -> list[dict[str, str]]:
        raw = raw_id.upper()
        compact = raw.replace("_", "")
        hits = []
        for key, value in localization.items():
            upper = key.upper()
            if raw in upper or compact in upper.replace("_", ""):
                hits.append({"key": key, "zh": value})
            if len(hits) >= 20:
                break
        return hits

    for bucket in ("itemIds", "unitDefIds", "traitIds", "heroWeaponDefIds", "inventoryWeaponDefIds", "heroForgeDefIds", "inventoryForgeDefIds", "buildingDefIds"):
        values = observed.get(bucket, [])
        if isinstance(values, list):
            result["localization_candidates"][bucket] = {value: candidates(value) for value in values[:500]}
    return result


def extract_metadata_keywords() -> dict[str, Any]:
    sources = {
        "global_metadata": DATA_ROOT / "il2cpp_data" / "Metadata" / "global-metadata.dat",
        "gameassembly": GAME_ROOT / "GameAssembly.dll",
        "data_unity3d": DATA_ROOT / "data.unity3d",
        "catalog_bin": DATA_ROOT / "StreamingAssets" / "aa" / "catalog.bin",
    }
    result: dict[str, Any] = {"sources": {k: str(v) for k, v in sources.items()}, "groups": {}}
    for source_name, path in sources.items():
        strings = extract_domain_terms(path)
        for group_name, regex in KEYWORD_GROUPS.items():
            bucket = result["groups"].setdefault(group_name, {}).setdefault(source_name, [])
            for text in strings:
                if regex.search(text):
                    bucket.append(text[:300])
                    if len(bucket) >= 500:
                        break
    return result


def write_mapping_md(path: Path, title: str, rows: dict[str, str]) -> None:
    lines = [f"# {title}", "", f"生成时间：`{now_iso()}`", "", f"条目数：`{len(rows)}`", "", "| Key | 简体中文 |", "|---|---|"]
    for key, value in rows.items():
        lines.append(f"| `{md_escape(key)}` | {md_escape(value)} |")
    write_text(path, "\n".join(lines) + "\n")


def write_formula_texts_md(path: Path, rows: dict[str, dict[str, str]]) -> None:
    lines = [
        "# 本地化明文公式文本",
        "",
        f"生成时间：`{now_iso()}`",
        "",
        "这些条目来自简体中文本地化表，属于游戏对玩家展示的明面倍率/效果描述；底层真实计算顺序、四舍五入、减防、防御穿透、伤害类型修正仍需继续反编译 `GameAssembly.dll` 验证。",
        "",
    ]
    for bucket, mapping in rows.items():
        lines.extend([f"## {bucket}", "", f"条目数：`{len(mapping)}`", "", "| Key | 描述 |", "|---|---|"])
        for key, value in mapping.items():
            lines.append(f"| `{md_escape(key)}` | {md_escape(value)} |")
        lines.append("")
    write_text(path, "\n".join(lines) + "\n")


def write_structure_docs(unity_summary: dict[str, Any], loc_info: dict[str, Any], save_summary: dict[str, Any], metadata: dict[str, Any], categories: dict[str, dict[str, str]], formula_texts: dict[str, dict[str, str]]) -> None:
    files = unity_summary["files"]
    structure_lines = [
        "# 逆向结构总览",
        "",
        f"生成时间：`{now_iso()}`",
        "",
        "## 已确认入口",
        "",
        f"- 游戏根目录：`{GAME_ROOT}`",
        f"- Unity 数据目录：`{DATA_ROOT}`",
        "- 运行时形态：Unity IL2CPP（存在 `GameAssembly.dll` 与 `global-metadata.dat`，无可直接反编译的 Managed DLL）。",
        "- 资源系统：Unity Addressables（`StreamingAssets/aa/catalog.bin` + `StandaloneWindows64/*.bundle`）。",
        "- 本地化：Unity Localization，`TextString Shared Data` 提供数字 ID 到 key，`TextString_zh` 提供数字 ID 到简体中文。",
        "",
        "## 关键文件",
        "",
        "| 文件 | 大小(MB) | 主要对象类型 |",
        "|---|---:|---|",
    ]
    for item in files:
        counts = item.get("object_counts") or {}
        top = ", ".join(f"{k}:{v}" for k, v in list(counts.items())[:6])
        structure_lines.append(f"| `{md_escape(item['path'])}` | {item['size_mb']} | {md_escape(top or item.get('load_error'))} |")
    structure_lines.extend([
        "",
        "## 产物索引",
        "",
        "- `reverse_structure.json`：Unity 文件与对象计数、样例对象名。",
        "- `localization_zh.json`：完整 `key -> 简体中文` 映射。",
        "- `localization_categories.json`：按物品、英雄、装备、建筑、UI 分组的字符串映射。",
        "- `save_schema.json`：当前本地存档的分段 schema、已观察 ID、候选本地化匹配。",
        "- `metadata_keywords.json`：从 IL2CPP metadata / GameAssembly / Unity 数据 / catalog 提取的公式和表名关键字符串。",
        "- `localized_formula_texts.json`：从本地化描述中抽取的明面倍率、概率、攻击/生命/防御文本。",
        "",
        "## 本地化提取统计",
        "",
        f"- Shared key 数：`{loc_info.get('shared_key_count')}`",
        f"- zh value 数：`{loc_info.get('zh_value_count')}`",
        f"- 合并映射数：`{loc_info.get('merged_count')}`",
        "",
        "## 分类映射计数",
        "",
        "| 分类 | 条目数 |",
        "|---|---:|",
    ])
    for name, rows in categories.items():
        structure_lines.append(f"| `{name}` | {len(rows)} |")
    structure_lines.extend(["", "## 明文公式文本计数", "", "| 分类 | 条目数 |", "|---|---:|"])
    for name, rows in formula_texts.items():
        structure_lines.append(f"| `{name}` | {len(rows)} |")
    write_text(OUT_DIR / "00-structure.md", "\n".join(structure_lines) + "\n")

    save_lines = [
        "# 存档结构与已观察 ID",
        "",
        f"生成时间：`{now_iso()}`",
        "",
        f"存档目录：`{save_summary.get('save_dir')}`",
        "",
        "## 分段文件",
        "",
        "| Section | 文件 | 大小 | 校验 | 顶层类型 |",
        "|---|---|---:|---|---|",
    ]
    for section, info in (save_summary.get("sections") or {}).items():
        top_type = (info.get("schema") or {}).get("type", type(info.get("schema")).__name__)
        save_lines.append(f"| `{section}` | `{info.get('file')}` | {info.get('size')} | `{info.get('checksum_ok')}` | `{top_type}` |")
    observed = save_summary.get("observed_ids") or {}
    save_lines.extend(["", "## ID 计数", "", "| 桶 | 数量 |", "|---|---:|"])
    for key, value in observed.items():
        if isinstance(value, list):
            save_lines.append(f"| `{key}` | {len(value)} |")
        elif isinstance(value, dict):
            save_lines.append(f"| `{key}` | {len(value)} |")
    save_lines.extend([
        "",
        "## 说明",
        "",
        "- `save_schema.json` 只保存结构、字段、ID 与候选本地化，不归档完整金币/数量等个人进度值。",
        "- `localization_candidates` 使用 ID 子串匹配，属于候选关系；最终应以后续反编译出的定义表字段为准。",
    ])
    write_text(OUT_DIR / "01-save-schema.md", "\n".join(save_lines) + "\n")

    formula_lines = [
        "# 公式与权重逆向锚点",
        "",
        f"生成时间：`{now_iso()}`",
        "",
        "## 当前结论",
        "",
        "本阶段先完成结构分析与关键字符串定位。已确认公式/权重相关名称存在于 IL2CPP metadata 和 Unity 数据中，但还没有把 `GameAssembly.dll` 的机器码反编译成可验证公式。后续需要用 Il2CppDumper/Cpp2IL/Ghidra/IDA 之一把 `global-metadata.dat + GameAssembly.dll` 对齐后，继续追踪这些锚点。",
        "",
        "## 关键分组",
        "",
    ]
    for group_name, per_source in (metadata.get("groups") or {}).items():
        formula_lines.append(f"### {group_name}")
        formula_lines.append("")
        for source_name, rows in per_source.items():
            formula_lines.append(f"**{source_name}**：`{len(rows)}` 条")
            for text in rows[:80]:
                formula_lines.append(f"- `{md_escape(text)}`")
            formula_lines.append("")
    write_text(OUT_DIR / "02-formula-anchors.md", "\n".join(formula_lines) + "\n")

    readme = [
        "# CQ Hero Town 逆向资料归档",
        "",
        f"生成时间：`{now_iso()}`",
        "",
        "## 文件",
        "",
        "- `00-structure.md`：游戏文件、Unity/IL2CPP/Addressables 结构总览。",
        "- `01-save-schema.md`：存档分段、schema 和已观察 ID。",
        "- `02-formula-anchors.md`：伤害、防御、血量、攻击、果树概率等后续反编译锚点。",
        "- `10-string-mapping-items.md`：物品相关字符串映射。",
        "- `11-string-mapping-heroes.md`：英雄/单位相关字符串映射。",
        "- `12-string-mapping-weapons-forges-skills.md`：装备、词条、技能相关字符串映射。",
        "- `13-string-mapping-buildings-orchard.md`：建筑、果树、果园相关字符串映射。",
        "- `20-localized-formula-texts.md`：从本地化描述中抽取的技能、升级、特性、种子/果实等明面倍率文本。",
        "- `*.json`：可供脚本继续处理的结构化数据。",
        "",
        "## 下一步建议",
        "",
        "1. 用 IL2CPP 反编译工具恢复方法地址和伪代码。",
        "2. 以 `DamageCalcula*`、`GrowthAttDmg/GrowthDefense/GrowthHp`、`ORCHARD_*`、`IFruitConfirm` 等锚点追踪公式函数。",
        "3. 将反编译得到的公式补入 `02-formula-anchors.md` 或拆分为 `20-combat-formulas.md`、`21-orchard-formulas.md`。",
    ]
    write_text(OUT_DIR / "README.md", "\n".join(readme) + "\n")


def main() -> None:
    if not GAME_ROOT.exists():
        raise SystemExit(f"game root not found: {GAME_ROOT}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    unity_summary = summarize_unity_assets()
    localization, loc_info = extract_localization()
    categories = categorize_localization(localization)
    formula_texts = extract_localized_formula_texts(localization)
    save_summary = collect_save_summary(localization)
    metadata = extract_metadata_keywords()

    write_json(OUT_DIR / "reverse_structure.json", {"generated_at": now_iso(), "game_root": str(GAME_ROOT), **unity_summary})
    write_json(OUT_DIR / "localization_zh.json", localization)
    write_json(OUT_DIR / "localization_categories.json", categories)
    write_json(OUT_DIR / "localized_formula_texts.json", formula_texts)
    write_json(OUT_DIR / "save_schema.json", save_summary)
    write_json(OUT_DIR / "metadata_keywords.json", metadata)

    write_mapping_md(OUT_DIR / "10-string-mapping-items.md", "物品字符串映射", categories["items"])
    write_mapping_md(OUT_DIR / "11-string-mapping-heroes.md", "英雄/单位字符串映射", categories["heroes_units"])
    write_mapping_md(OUT_DIR / "12-string-mapping-weapons-forges-skills.md", "装备/词条/技能字符串映射", categories["weapons_forges_skills_traits"])
    write_mapping_md(OUT_DIR / "13-string-mapping-buildings-orchard.md", "建筑/果园字符串映射", categories["buildings_orchard"])
    write_mapping_md(OUT_DIR / "14-string-mapping-ui-system.md", "UI/系统字符串映射", categories["ui_system"])
    write_formula_texts_md(OUT_DIR / "20-localized-formula-texts.md", formula_texts)

    write_structure_docs(unity_summary, loc_info, save_summary, metadata, categories, formula_texts)

    print(f"wrote {OUT_DIR}")
    print(json.dumps({
        "localization": loc_info,
        "save_dir": save_summary.get("save_dir"),
        "categories": {k: len(v) for k, v in categories.items()},
        "formula_texts": {k: len(v) for k, v in formula_texts.items()},
        "unity_files": len(unity_summary["files"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
