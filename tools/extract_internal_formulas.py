from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import UnityPy


ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs" / "reverse"
IL2CPP_DIR = ROOT / "_reverse_work" / "il2cppdumper"
SCRIPT_JSON = IL2CPP_DIR / "script.json"
GAME_ROOT = Path(os.environ.get("CQ_HERO_TOWN_GAME_ROOT", "<GAME_ROOT>"))
DATA_UNITY3D = GAME_ROOT / "CQ Hero Town_Data" / "data.unity3d"


METHOD_SPECS: list[dict[str, str]] = [
    {
        "category": "combat",
        "class": "DamageCalculator",
        "method": "GetReducedDamage",
        "suffix": "DamageCalculator$$GetReducedDamage",
        "status": "disassembly_confirmed",
        "notes": "已恢复防御/穿透减伤与过穿增伤公式。",
    },
    {
        "category": "combat",
        "class": "SkillContext",
        "method": "ApplyDamageVariance",
        "suffix": "SkillContext$$ApplyDamageVariance",
        "status": "disassembly_confirmed",
        "notes": "每段命中最终伤害带正负 5% 随机浮动，浮动范围最低为 1。",
    },
    {
        "category": "combat",
        "class": "SkillContext",
        "method": "CalculateIndividualHitDamage",
        "suffix": "SkillContext$$CalculateIndividualHitDamage",
        "status": "disassembly_confirmed",
        "notes": "先应用技能上下文倍率和溢出暴击倍率，再应用伤害浮动。",
    },
    {
        "category": "combat",
        "class": "SkillContext",
        "method": "CalculateOverflowCrit",
        "suffix": "SkillContext$$CalculateOverflowCrit",
        "status": "disassembly_confirmed",
        "notes": "暴击率超过 100% 后，整百溢出提供确定半份暴伤加成，余数再随机提供半份。",
    },
    {
        "category": "combat",
        "class": "DamageModule",
        "method": "DealDamageToTarget",
        "suffix": "DamageModule$$DealDamageToTarget",
        "status": "disassembly_confirmed",
        "notes": "基础伤害为施法者属性 * 模块倍率 + 固定附加伤害，然后进入上下文暴击/浮动。",
    },
    {
        "category": "combat",
        "class": "DamageModule",
        "method": "ApplyDamageToUnit",
        "suffix": "DamageModule$$ApplyDamageToUnit",
        "status": "disassembly_confirmed",
        "notes": "物理伤害走防御/物穿，魔法伤害走抗性/魔穿，真实伤害跳过减伤。",
    },
    {
        "category": "stats",
        "class": "UnitStat",
        "method": "GetBaseStat",
        "suffix": "UnitStat$$GetBaseStat",
        "status": "disassembly_confirmed",
        "notes": "有成长的战斗属性使用 Initial + (level - 1) * Growth；无成长属性直接读字段。",
    },
    {
        "category": "stats",
        "class": "UnitStat",
        "method": "ApplyPercentBonus",
        "suffix": "UnitStat$$ApplyPercentBonus",
        "status": "disassembly_confirmed",
        "notes": "百分比加成通常为乘法缩放，攻速有单独的负向过量处理。",
    },
    {
        "category": "stats",
        "class": "UnitStat",
        "method": "RecalculateStats",
        "suffix": "UnitStat$$RecalculateStats",
        "status": "located_not_fully_expanded",
        "notes": "已定位修正器聚合入口；精确叠加顺序需要下一轮继续展开。",
    },
    {
        "category": "stats",
        "class": "UnitStat",
        "method": "GetStat",
        "suffix": "UnitStat$$GetStat",
        "status": "located",
        "notes": "缓存属性访问器；脏标记存在时会触发重新计算。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "ComputeGrowthMultiplier",
        "suffix": "OrchardTreeRuntime$$ComputeGrowthMultiplier",
        "status": "disassembly_confirmed",
        "notes": "生长速度倍率由工人/全局生长百分比与树等级加成共同组成。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "RecalculateGrowthSeconds",
        "suffix": "OrchardTreeRuntime$$RecalculateGrowthSeconds",
        "status": "disassembly_confirmed",
        "notes": "实际生长秒数为基础秒数除以倍率，最低 5 秒。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "RollTreeGrade",
        "suffix": "OrchardTreeRuntime$$RollTreeGrade",
        "status": "disassembly_confirmed",
        "notes": "种子权重会归一化；5 阶扁平概率加成直接加到 5 阶，低阶概率按比例压缩。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "ShouldForceLegendaryGrade",
        "suffix": "OrchardTreeRuntime$$ShouldForceLegendaryGrade",
        "status": "located_not_fully_expanded",
        "notes": "已定位强制传奇等级分支，但尚未还原为最终条件表达式。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "TryPlantFromSoil",
        "suffix": "OrchardTreeRuntime$$TryPlantFromSoil",
        "status": "disassembly_confirmed",
        "notes": "调用 RollTreeGrade 前会汇总工人 HighTierTreeChance 与全局果园加成。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "TryHarvest",
        "suffix": "OrchardTreeRuntime$$TryHarvest",
        "status": "located_not_fully_expanded",
        "notes": "已定位可收获判断与入库流程；掉落数量分支仍需继续展开。",
    },
    {
        "category": "orchard",
        "class": "OrchardTreeRuntime",
        "method": "GrantTreeDrop",
        "suffix": "OrchardTreeRuntime$$GrantTreeDrop",
        "status": "located_not_fully_expanded",
        "notes": "已定位掉落定义分发；精确奖励分支仍需专项反汇编。",
    },
    {
        "category": "orchard",
        "class": "UserSkillEffectManager",
        "method": "GetOrchardTreeGrowthBonus",
        "suffix": "UserSkillEffectManager$$GetOrchardTreeGrowthBonus",
        "status": "disassembly_confirmed",
        "notes": "返回缓存的全局果树生长百分比加成。",
    },
    {
        "category": "orchard",
        "class": "UserSkillEffectManager",
        "method": "GetOrchardHighTierTreeChanceBonus",
        "suffix": "UserSkillEffectManager$$GetOrchardHighTierTreeChanceBonus",
        "status": "disassembly_confirmed",
        "notes": "返回缓存的高阶果树扁平概率加成。",
    },
]


STAT_TYPES = {
    0: "HP",
    1: "Attack",
    2: "Defense",
    3: "Resist",
    4: "CritProb",
    5: "CritPower",
    6: "AttackSpeed",
    7: "Speed",
    8: "Evade",
    9: "PenetrateDef",
    10: "PenetrateRst",
    11: "DamageReduce",
    12: "Vamp",
    13: "HealReceived",
    14: "KnockBackResistanceRate",
    15: "GoldRate",
    16: "StarveRate",
    17: "ExpRate",
    18: "TreeGrowthRate",
    19: "HighTierTreeChance",
}


DAMAGE_TYPES = {0: "Physical", 1: "Magic", 2: "True"}


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_script_methods() -> list[dict[str, Any]]:
    data = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    return data["ScriptMethod"]


def build_method_index(methods: list[dict[str, Any]]) -> dict[str, Any]:
    indexed: list[dict[str, Any]] = []
    for spec in METHOD_SPECS:
        matches = [method for method in methods if method.get("Name", "").endswith(spec["suffix"])]
        method = matches[0] if matches else None
        row = {
            "category": spec["category"],
            "class": spec["class"],
            "method": spec["method"],
            "il2cpp_name": method.get("Name") if method else None,
            "rva": f"0x{method['Address']:X}" if method else None,
            "va": f"0x{0x180000000 + method['Address']:X}" if method else None,
            "signature": method.get("Signature") if method else None,
            "status": spec["status"] if method else "missing_from_script_json",
            "notes": spec["notes"],
        }
        indexed.append(row)
    return {
        "source": str(SCRIPT_JSON.relative_to(ROOT)),
        "image_base": "0x180000000",
        "stat_types": {str(key): value for key, value in STAT_TYPES.items()},
        "damage_types": {str(key): value for key, value in DAMAGE_TYPES.items()},
        "methods": indexed,
    }


def read_text_asset_tables() -> dict[str, Any]:
    env = UnityPy.load(str(DATA_UNITY3D))
    wanted = {"Seed", "Tree", "Drop"}
    tables: dict[str, Any] = {}
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        data = obj.read()
        name = str(getattr(data, "m_Name", "") or getattr(data, "name", ""))
        if name not in wanted:
            continue
        script = getattr(data, "m_Script", "")
        text = script if isinstance(script, str) else bytes(script).decode("utf-8-sig")
        tables[name] = json.loads(text.lstrip("\ufeff"))
    return tables


def build_orchard_tables() -> dict[str, Any]:
    tables = read_text_asset_tables()
    tree_drop_ids = {row["drop"] for row in tables.get("Tree", []) if row.get("drop")}
    drops = [row for row in tables.get("Drop", []) if row.get("id") in tree_drop_ids]
    seeds = sorted(tables.get("Seed", []), key=lambda row: row.get("id", ""))
    trees = sorted(tables.get("Tree", []), key=lambda row: row.get("id", ""))
    return {
        "source": str(DATA_UNITY3D),
        "seeds": seeds,
        "trees": trees,
        "tree_drops": sorted(drops, key=lambda row: row.get("id", "")),
        "notes": {
            "seed_weights": "RollTreeGrade 将五个权重视为 1..5 阶的基础概率，再应用 5 阶扁平概率加成。",
            "tree_time": "TreeDefinition.time 是应用工人/全局/等级生长倍率前的基础生长秒数。",
            "tree_drop": "TreeDefinition.drop 指向 Drop TextAsset；相关 DROP_TREE_* 行已收录在 tree_drops。",
        },
    }


def method_ref(index: dict[str, Any], class_name: str, method_name: str) -> str:
    for row in index["methods"]:
        if row["class"] == class_name and row["method"] == method_name:
            return f"{class_name}.{method_name} ({row['rva'] or 'missing'})"
    return f"{class_name}.{method_name}"


def write_combat_doc(index: dict[str, Any]) -> None:
    text = f"""# 内部战斗公式

来源：`GameAssembly.dll`、Il2CppDumper 的 `script.json`、针对关键函数的 x64 反汇编。状态标签同步记录在 `internal_formula_methods.json`。

## 数学公式速查

$$
D_base = S_caster(T_multiplier) × M_module + A_module
$$
解释：基础伤害等于施法者指定属性值乘以伤害模块倍率，再加上模块固定附加伤害。

$$
D_raw = D_base × M_context × M_crit
$$
解释：命中原始伤害等于基础伤害继续乘以技能上下文倍率和本次暴击倍率。

$$
R = max(1, D_raw × 0.05)
$$
解释：随机浮动半径取原始命中伤害的 5%，但最低为 1。

$$
D_roll = max(1, D_raw + Random(-R, R))
$$
解释：浮动后伤害等于原始命中伤害加上 `[-R, R]` 区间随机值，最终最低为 1。

$$
Reduce(def, pen, d) = d × 100 ÷ (100 + def - pen), 当 def > pen
$$
解释：防御大于穿透时进入减伤分支，有效防御越高，最终伤害越低。

$$
Reduce(def, pen, d) = d, 当 def = pen
$$
解释：防御等于穿透时没有减伤也没有过穿增伤，伤害保持不变。

$$
Reduce(def, pen, d) = d × (1 + 0.5 × (pen - def) ÷ (100 + pen - def)), 当 def < pen
$$
解释：穿透大于防御时进入过穿增伤分支，增伤随过穿值提高，但该分支本身趋近最多 +50%。

$$
D_final(Physical) = Reduce(Defense_target, PenetrateDef_caster, D_roll)
$$
解释：物理伤害使用目标防御和施法者物理穿透进入减伤函数。

$$
D_final(Magic) = Reduce(Resist_target, PenetrateRst_caster, D_roll)
$$
解释：魔法伤害使用目标抗性和施法者魔法穿透进入减伤函数。

$$
D_final(True) = D_roll
$$
解释：真实伤害跳过防御/抗性减伤，直接使用随机浮动后的伤害。

## 代码公式速查

```text
D_base = S_caster(T_multiplier) * M_module + A_module
D_raw = D_base * M_context * M_crit
R = max(1, D_raw * 0.05)
D_roll = max(1, D_raw + Random.Range(-R, R))

Reduce(def, pen, d) =
    d * 100 / (100 + def - pen),                     if def > pen
    d,                                                if def == pen
    d * (1 + 0.5 * (pen - def) / (100 + pen - def)), if def < pen

D_final(Physical) = Reduce(Defense_target, PenetrateDef_caster, D_roll)
D_final(Magic)    = Reduce(Resist_target, PenetrateRst_caster, D_roll)
D_final(True)     = D_roll
```

## 伤害类型分流

已由 `{method_ref(index, 'DamageModule', 'ApplyDamageToUnit')}` 确认。

```text
if damageType == Physical:
    defense = target.GetStat(Defense)          # StatType 2，目标防御
    penetration = caster.GetStat(PenetrateDef) # StatType 9，施法者物理穿透
    final = GetReducedDamage(defense, penetration, rolledDamage)
elif damageType == Magic:
    defense = target.GetStat(Resist)           # StatType 3，目标抗性
    penetration = caster.GetStat(PenetrateRst) # StatType 10，施法者魔法穿透
    final = GetReducedDamage(defense, penetration, rolledDamage)
else: # True，真实伤害
    final = rolledDamage
target.TakeDamage(caster, final, isCritical, critLevel, ...)
```

`dump.cs` 中的 `DamageType` 枚举：`Physical=0`、`Magic=1`、`True=2`。

### 传入参数

- `__this`：当前 `DamageModule` 实例，保存伤害倍率、伤害类型、附加伤害等配置。
- `context`：本次技能释放上下文，主要用于读取施法者、上下文伤害倍率、暴击计算等。
- `target`：被命中的目标单位。
- `damage` / `rolledDamage`：已经经过基础倍率、暴击和随机浮动后的伤害，尚未走防御/抗性减伤。
- `isCritical`：本次命中是否暴击。
- `critLevel`：暴击显示等级，最高显示为 3。
- `damageCenter`：伤害中心点，后续击退和特效位置会用到。
- `method`：IL2CPP 生成的隐藏方法元数据参数，公式本身不使用。

### 代码公式

```text
Physical: finalDamage = Reduce(targetDefense, casterPenetrateDef, rolledDamage)
Magic:    finalDamage = Reduce(targetResist, casterPenetrateRst, rolledDamage)
True:     finalDamage = rolledDamage
```

## 防御与穿透

已由 `{method_ref(index, 'DamageCalculator', 'GetReducedDamage')}` 确认。

### 简单解释

`GetReducedDamage` 只做一件事：根据目标防御和施法者穿透，把传入伤害换算成减伤后伤害。如果穿透高于防御，会进入过穿增伤分支。

### 传入参数

- `defense`：目标用于本次伤害类型的防御值。物理伤害传 `Defense`，魔法伤害传 `Resist`。
- `penetration`：施法者对应穿透值。物理伤害传 `PenetrateDef`，魔法伤害传 `PenetrateRst`。
- `damage`：进入减伤公式前的伤害。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
effective = defense - penetration
if effective > 0:
    damage = damage * 100 / (100 + effective)
elif effective == 0:
    damage = damage
else:
    over = penetration - defense
    damage = damage * (1 + 0.5 * over / (100 + over))
```

负有效防御分支由 `0.5 * over / (100 + over)` 控制，单靠过穿公式提供的增伤会趋近但不会超过 +50%。

## 基础伤害链路

已由 `{method_ref(index, 'DamageModule', 'DealDamageToTarget')}` 与 `{method_ref(index, 'SkillContext', 'CalculateIndividualHitDamage')}` 确认。

### 简单解释

`DealDamageToTarget` 先按模块配置计算基础伤害，再交给 `SkillContext` 处理上下文倍率、暴击倍率和伤害浮动，最后交给 `ApplyDamageToUnit` 做伤害类型分流与减伤。

### 传入参数

- `__this`：当前 `DamageModule`，包含 `damageMultiplier`、`multiplierStatType`、`damageType`、`additionalDamage`。
- `context`：技能上下文，包含施法者和上下文伤害倍率。
- `target`：目标单位。
- `damageCenter`：伤害中心点。
- `baseDamage`：传入 `CalculateIndividualHitDamage` 的基础伤害。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
baseDamage = caster.GetStat(multiplierStatType) * damageMultiplier + additionalDamage
rawHit = baseDamage * context.damageMultiplier * critMultiplier
rolledDamage = ApplyDamageVariance(rawHit)
ApplyDamageToUnit(context, target, rolledDamage, isCritical, critLevel, damageCenter)
```

在 dump 出来的 `DamageModule` 布局中，`damageMultiplier` 偏移为 `0x40`，`multiplierStatType` 为 `0x44`，`damageType` 为 `0x48`，`additionalDamage` 为 `0x4C`。

## 暴击与溢出暴击

已由 `{method_ref(index, 'SkillContext', 'CalculateOverflowCrit')}` 确认。运行时代码以百分比值为口径，阈值常数为 `100`；如果原始数据表中出现 `0.2/0.5` 这类小数，需要以解析后的运行时属性为准。

### 简单解释

普通暴击率不超过 100% 时，只做一次随机判定。超过 100% 后，先保证一次基础暴击，再把溢出的每个完整 100% 转成半份暴伤加成，剩余不足 100% 的部分再随机判定半份暴伤加成。

### 传入参数

- `critProb`：运行时暴击率，按百分比口径参与计算，例如 `100` 表示 100%。
- `critPower`：运行时暴击伤害强度，按百分比口径参与计算，例如 `50` 表示额外 50% 暴伤。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
critPowerFactor = critPower / 100
if critProb <= 100:
    if Random.value * 100 < critProb:
        critMultiplier = 1 + critPowerFactor
        critLevel = 1
    else:
        critMultiplier = 1
        critLevel = 0
else:
    overflow = critProb - 100
    guaranteedOverflowLevels = floor(overflow / 100)
    remainder = overflow - guaranteedOverflowLevels * 100
    critMultiplier = 1 + critPowerFactor + guaranteedOverflowLevels * 0.5 * critPowerFactor
    if Random.value * 100 < remainder:
        critMultiplier += 0.5 * critPowerFactor
    critLevel = min(3, 1 + guaranteedOverflowLevels + randomRemainderSuccess)
```

显示用暴击等级最高封顶为 3，但倍率累加按上面的运行时算术执行。

## 伤害浮动

已由 `{method_ref(index, 'SkillContext', 'ApplyDamageVariance')}` 确认。

### 简单解释

最终命中伤害会在正负 5% 内随机浮动；如果伤害太低，浮动范围也至少为 1，并且最终伤害最低为 1。

### 传入参数

- `damage`：暴击和上下文倍率处理后的伤害。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
range = max(1, damage * 0.05)
damage = max(1, damage + Random.Range(-range, range))
```

该浮动发生在技能/上下文倍率与暴击倍率之后、防御/抗性减伤之前。
"""
    (DOCS_DIR / "30-internal-combat-formulas.md").write_text(text, encoding="utf-8")


def write_stat_doc(index: dict[str, Any]) -> None:
    text = f"""# 内部属性公式

来源：`GameAssembly.dll`、`dump.cs`、`CharacterStat` TextAsset。本页只记录已由重点反汇编确认的公式，并单独标记“已定位但尚未完全展开”的区域。

## 数学公式速查

$$
levelIndex = level - 1
$$
解释：等级索引从 0 开始计算，所以 1 级对应 0 次成长，2 级对应 1 次成长。

$$
Stat_growing = InitialStat + levelIndex × GrowthStat
$$
解释：有成长字段的属性等于初始值加上“成长次数 × 每级成长值”。

$$
Stat_fixed = DefinedStat
$$
解释：没有等级成长字段的属性直接读取定义表里的固定值。

$$
PercentBonus_normal = statValue × (1 + percentBonus ÷ 100)
$$
解释：普通属性百分比修正等于当前值乘以百分比倍率，`20` 表示乘以 `1.2`，`-50` 表示乘以 `0.5`。

$$
AttackSpeed_delta = baseStat × percentBonus ÷ 100
$$
解释：攻速先用基础攻速计算本次百分比变化量，而不是直接把当前攻速整体相乘。

$$
AttackSpeed_final = max(statValue + AttackSpeed_delta, -2.5), 当 statValue + AttackSpeed_delta >= 0
$$
解释：攻速修正后仍为非负时，直接取修正结果并套用 `-2.5` 下限。

$$
AttackSpeed_final = max((statValue + AttackSpeed_delta) × 0.5, -2.5), 当 statValue + AttackSpeed_delta < 0
$$
解释：攻速修正后低于 0 时，负向过量部分按 0.5 效率折半，再套用 `-2.5` 下限。


## 代码公式速查

```text
levelIndex = level - 1
Stat_growing = InitialStat + levelIndex * GrowthStat
Stat_fixed = DefinedStat

PercentBonus(normal) = statValue * (1 + percentBonus / 100)
AttackSpeed_delta = baseStat * percentBonus / 100
AttackSpeed_value = statValue + AttackSpeed_delta
AttackSpeed_final = max(AttackSpeed_value, -2.5),      if AttackSpeed_value >= 0
AttackSpeed_final = max(AttackSpeed_value * 0.5, -2.5), if AttackSpeed_value < 0
```

## 属性枚举

```text
0 HP, 1 Attack, 2 Defense, 3 Resist, 4 CritProb, 5 CritPower,
6 AttackSpeed, 7 Speed, 8 Evade, 9 PenetrateDef, 10 PenetrateRst,
11 DamageReduce, 12 Vamp, 13 HealReceived, 14 KnockBackResistanceRate,
15 GoldRate, 16 StarveRate, 17 ExpRate, 18 TreeGrowthRate, 19 HighTierTreeChance
```

## 基础属性成长

已由 `{method_ref(index, 'UnitStat', 'GetBaseStat')}` 确认。运行时字段来自 `UnitStatDefinition`，由 `CharacterStat` TextAsset 解析得到。

### 简单解释

`GetBaseStat` 根据请求的属性类型返回角色当前等级下的基础属性。有成长字段的属性按等级线性增长；没有成长字段的属性直接读取定义表中的固定值。

### 传入参数

- `__this`：当前 `UnitStat` 实例，内部保存 `statDefinition` 和 `currentLevel`。
- `statType`：要读取的属性枚举，例如 `HP=0`、`Attack=1`、`Defense=2`。
- `method`：IL2CPP 隐藏参数，不参与计算。
- `currentLevel`：单位当前等级，是 `UnitStat` 的内部字段，不是函数显式参数。
- `Initial*`：定义表里的初始属性字段。
- `Growth*`：定义表里的每级成长字段。

### 代码公式

```text
levelIndex = currentLevel - 1

HP           = InitialHP      + levelIndex * GrowthHP
Attack       = InitialAttack  + levelIndex * GrowthAttack
Defense      = InitialDefense + levelIndex * GrowthDefense
Resist       = InitialResist  + levelIndex * GrowthResist
PenetrateDef = PenetrateDef   + levelIndex * GrowthPenetrateDef
PenetrateRst = PenetrateRst   + levelIndex * GrowthPenetrateRst

CritProb     = InitialCritProb
CritPower    = InitialCritPower
AttackSpeed  = AttackSpeed
Speed        = Speed
Evade        = Evade
DamageReduce = DamageReduce
Vamp         = Vamp
HealReceived = HealReceived
GoldRate     = GoldRate
StarveRate   = StarveRate
ExpRate      = ExpRate
```

TextAsset 字段名与运行时字段名略有差异：`InitialAttDmg -> InitialAttack`、`GrowthAttDmg -> GrowthAttack`、`InitialHp -> InitialHP`、`GrowthHp -> GrowthHP`、`DmgReduce -> DamageReduce`、`CritProb -> InitialCritProb`、`CritPower -> InitialCritPower`、`attackSpeed -> AttackSpeed`、`runSpeed -> Speed`。

## 百分比修正器

已由 `{method_ref(index, 'UnitStat', 'ApplyPercentBonus')}` 确认。

### 简单解释

`ApplyPercentBonus` 用来把百分比加成应用到某个属性上。大多数属性就是普通百分比乘法；攻速单独处理负向过量，避免负攻速无限下探。

### 传入参数

- `statType`：被修正的属性类型。
- `baseStat`：该属性的基础值，攻速负向过量时会用它计算变化量。
- `statValue`：应用本次百分比前的当前属性值。
- `percentBonus`：百分比加成值，例如 `20` 表示 +20%，`-50` 表示 -50%。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
if statType != AttackSpeed:
    return statValue * (1 + percentBonus / 100)

delta = baseStat * percentBonus / 100
value = statValue + delta
if value < 0:
    value = value * 0.5
return max(value, -2.5)
```

`UnitStat` 中的常量为 `MinAttackSpeedOvercap = -2.5`、`AttackSpeedOvercapEfficiency = 0.5`。也就是说，攻速负向过量会先按 0.5 效率折半，再以 `-2.5` 为下限。

## 重新计算状态

`{method_ref(index, 'UnitStat', 'RecalculateStats')}` 已定位并完成部分追踪。该类分别保存 `activeBuffs`、`activeTraits`、`activeEquipment`、`userSkillBonuses`、`userSkillFlatBonuses`、`cachedStats`。编辑器要模拟完整 buff 前，还需要继续展开精确聚合顺序与堆叠处理。
"""
    (DOCS_DIR / "31-internal-stat-formulas.md").write_text(text, encoding="utf-8")


def write_orchard_doc(index: dict[str, Any], orchard: dict[str, Any]) -> None:
    seed_lines = []
    for seed in orchard["seeds"]:
        total = sum(max(0, value) for value in seed["weights"])
        probs = [round(max(0, value) / total * 100, 4) if total else 0 for value in seed["weights"]]
        seed_lines.append(f"| {seed['id']} | {seed['rootId']} | {seed['weights']} | {probs} |")
    tree_lines = []
    for tree in orchard["trees"]:
        tree_lines.append(f"| {tree['id']} | {tree['name']} | {tree['time']} | {tree['drop']} | {tree['texture']} | {tree['face']} |")
    text = f"""# 内部果园公式

来源：`GameAssembly.dll`、`data.unity3d` 中的 `Seed`、`Tree`、`Drop` TextAsset。抽出的原始表数据见 `orchard_tables.json`。

## 数学公式速查

$$
w_i = max(0, rawWeight_i)
$$
解释：第 `i` 阶树的有效权重等于原始权重和 0 取较大值，负权重按 0 处理。

$$
p_i = w_i ÷ sum(w_1..w_5)
$$
解释：第 `i` 阶树的基础概率等于该阶有效权重除以 1 到 5 阶有效权重总和。

$$
p'_5 = clamp(p_5 + grade5FlatChanceBonusPercent ÷ 100, 0, 1)
$$
解释：5 阶树新概率等于基础 5 阶概率加上扁平概率加成，并限制在 0 到 1 之间。

$$
p'_i = (1 - p'_5) × p_i ÷ (p_1 + p_2 + p_3 + p_4), i = 1..4
$$
解释：1 到 4 阶树共享 5 阶之外的剩余概率，并按原始低阶相对比例重新分配。

$$
treeGrowthRateBonusPercent = sum(worker.TreeGrowthRate) + globalGrowthBonus
$$
解释：总生长速度加成等于所有工人的 `TreeGrowthRate` 之和加上全局果园生长加成。

$$
rateMultiplier = max(0, 1 + treeGrowthRateBonusPercent ÷ 100)
$$
解释：百分比生长加成换算成倍率，最低压到 0，避免出现负倍率。

$$
gradeMultiplier = 1 + max(0, grade) × 0.1
$$
解释：树等级提供额外生长倍率，每 1 阶增加 10%，负等级按 0 处理。

$$
growthMultiplier = max(1, rateMultiplier × gradeMultiplier)
$$
解释：最终生长倍率等于速度倍率和等级倍率相乘，但最低为 1，不会让树比基础时间更慢。

$$
growthSeconds = max(5, baseGrowthSeconds ÷ growthMultiplier)
$$
解释：实际生长时间等于基础生长秒数除以最终生长倍率，但最低保留 5 秒。

## 代码公式速查

```text
w_i = max(0, rawWeight_i)
p_i = w_i / sum(w_1..w_5)
p_5' = clamp(p_5 + grade5FlatChanceBonusPercent / 100, 0, 1)
p_i' = (1 - p_5') * p_i / (p_1 + p_2 + p_3 + p_4), for i = 1..4

treeGrowthRateBonusPercent = sum(worker.TreeGrowthRate) + globalGrowthBonus
rateMultiplier = max(0, 1 + treeGrowthRateBonusPercent / 100)
gradeMultiplier = 1 + max(0, grade) * 0.1
growthMultiplier = max(1, rateMultiplier * gradeMultiplier)
growthSeconds = max(5, baseGrowthSeconds / growthMultiplier)
```

## 种植流程

已由 `{method_ref(index, 'OrchardTreeRuntime', 'TryPlantFromSoil')}` 确认。

### 简单解释

`TryPlantFromSoil` 根据种子权重和高阶树概率加成抽出树等级，再由种子根物品和等级拼出树 ID，读取树定义中的生长时间和掉落表。

### 传入参数

- `soilOwner`：当前被种植的土地建筑。
- `seed`：种子定义，包含 `id`、`rootId`、`weights`。
- `assignedUnits`：分配到果园的工人/英雄列表，用于汇总 `HighTierTreeChance`。
- `plantedTree`：输出参数，种植成功后写入新树建筑。
- `consumeSeed`：是否消耗种子。
- `assignWorkersImmediately`：是否把工人立即分配到新树。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
workerChance = sum(worker.GetStat(HighTierTreeChance) for worker in assignedWorkers)
globalChance = UserSkillEffectManager.GetOrchardHighTierTreeChanceBonus()
grade5FlatChanceBonusPercent = workerChance + globalChance

seed = SeedDefinition(seedId)
grade = RollTreeGrade(seed.weights, grade5FlatChanceBonusPercent)
treeId = BuildTreeId(seed.rootId, grade)
tree = TreeDefinition(treeId)

baseGrowthSeconds = tree.time
dropId = tree.drop
```

`HighTierTreeChance` 是 `StatType 19`。全局加成读取函数为 `{method_ref(index, 'UserSkillEffectManager', 'GetOrchardHighTierTreeChanceBonus')}`。

## 树等级抽取

已由 `{method_ref(index, 'OrchardTreeRuntime', 'RollTreeGrade')}` 确认。

### 简单解释

`RollTreeGrade` 把种子五个权重归一化成 1 到 5 阶基础概率，然后把高阶树加成直接加到 5 阶概率上，低阶概率按比例压缩。

### 传入参数

- `weights`：五个整数权重，分别对应 1、2、3、4、5 阶树。
- `grade5FlatChanceBonusPercent`：5 阶树扁平概率加成，百分比口径，例如 `10` 表示额外 +10% 的 5 阶概率。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
weights = [max(0, w) for w in weights[0:5]]
baseProb[i] = weights[i] / sum(weights)

flat = max(0, grade5FlatChanceBonusPercent) / 100
p5 = clamp(baseProb[4] + flat, 0, 1)
remaining = 1 - p5
lowerTotal = baseProb[0] + baseProb[1] + baseProb[2] + baseProb[3]

for i in 0..3:
    prob[i] = remaining * baseProb[i] / lowerTotal
prob[4] = p5

r = Random.Range(0, 1)
return first grade where cumulativeProb >= r  # 返回 1..5 阶
```

负权重会按 0 处理。高阶加成是直接加到 5 阶概率上的扁平概率；1 到 4 阶在剩余概率池里保持原相对比例。

## 生长速度

已由 `{method_ref(index, 'OrchardTreeRuntime', 'ComputeGrowthMultiplier')}` 与 `{method_ref(index, 'OrchardTreeRuntime', 'RecalculateGrowthSeconds')}` 确认。

### 简单解释

果树实际生长时间等于基础时间除以生长倍率。生长倍率由工人/全局生长加成和树等级加成共同决定，最终生长时间最低 5 秒。

### 传入参数

- `totalGrade` / `grade`：树等级，公式中每 1 阶提供 10% 生长倍率。
- `treeGrowthRateBonusPercent`：总生长速度百分比加成，来自工人 `TreeGrowthRate` 与全局果园加成。
- `treeOwner`：当前树建筑，用于读取树状态和工人。
- `state`：果树状态，保存基础生长时间、当前已生长时间、树 ID、掉落 ID 等。
- `baseGrowthSeconds`：树定义中的基础生长秒数，即 `TreeDefinition.time`。
- `oldActiveGrowthSeconds` / `oldGrowthSeconds`：重算前的进度，用于按比例保留已有生长进度。
- `method`：IL2CPP 隐藏参数，不参与计算。

### 代码公式

```text
workerGrowth = sum(worker.GetStat(TreeGrowthRate) for worker in assignedWorkers)
globalGrowth = UserSkillEffectManager.GetOrchardTreeGrowthBonus()
treeGrowthRateBonusPercent = workerGrowth + globalGrowth

rateMultiplier = max(0, 1 + treeGrowthRateBonusPercent / 100)
gradeMultiplier = 1 + max(0, grade) * 0.1
multiplier = max(1, rateMultiplier * gradeMultiplier)

growthSeconds = max(5, baseGrowthSeconds / multiplier)
activeGrowthSeconds = growthSeconds * clamp(oldActiveGrowthSeconds / oldGrowthSeconds, 0, 1)
```

`TreeGrowthRate` 是 `StatType 18`。全局生长加成读取函数为 `{method_ref(index, 'UserSkillEffectManager', 'GetOrchardTreeGrowthBonus')}`。

## 种子权重

| 种子 | 根物品 | 1..5 阶原始权重 | 基础概率 % |
|---|---:|---:|---:|
{chr(10).join(seed_lines)}

## 树定义

| 树 | 名称 key | 基础秒数 | 掉落 id | 贴图 | 表情 |
|---|---|---:|---|---|---|
{chr(10).join(tree_lines)}

## 收获状态

`{method_ref(index, 'OrchardTreeRuntime', 'TryHarvest')}` 与 `{method_ref(index, 'OrchardTreeRuntime', 'GrantTreeDrop')}` 已定位但尚未完全还原。已确认的是 `TreeDefinition.drop` 就是奖励表 key；精确数量、保底和入库分支需要下一轮结合这两个方法与 `orchard_tables.json` 中的 `DROP_TREE_*` 行继续展开。
"""
    (DOCS_DIR / "32-internal-orchard-formulas.md").write_text(text, encoding="utf-8")


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    method_index = build_method_index(load_script_methods())
    orchard_tables = build_orchard_tables()
    write_json(DOCS_DIR / "internal_formula_methods.json", method_index)
    write_json(DOCS_DIR / "orchard_tables.json", orchard_tables)
    write_combat_doc(method_index)
    write_stat_doc(method_index)
    write_orchard_doc(method_index, orchard_tables)


if __name__ == "__main__":
    main()