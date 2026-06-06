# 内部属性公式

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

已由 `UnitStat.GetBaseStat (0x4BF890)` 确认。运行时字段来自 `UnitStatDefinition`，由 `CharacterStat` TextAsset 解析得到。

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

已由 `UnitStat.ApplyPercentBonus (0x4ACA90)` 确认。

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

`UnitStat.RecalculateStats (0x4C0050)` 已定位并完成部分追踪。该类分别保存 `activeBuffs`、`activeTraits`、`activeEquipment`、`userSkillBonuses`、`userSkillFlatBonuses`、`cachedStats`。编辑器要模拟完整 buff 前，还需要继续展开精确聚合顺序与堆叠处理。
