# 内部战斗公式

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

已由 `DamageModule.ApplyDamageToUnit (0x4CA6A0)` 确认。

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

已由 `DamageCalculator.GetReducedDamage (0x4CA630)` 确认。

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

已由 `DamageModule.DealDamageToTarget (0x4CB050)` 与 `SkillContext.CalculateIndividualHitDamage (0x4D2990)` 确认。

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

已由 `SkillContext.CalculateOverflowCrit (0x4D2AE0)` 确认。运行时代码以百分比值为口径，阈值常数为 `100`；如果原始数据表中出现 `0.2/0.5` 这类小数，需要以解析后的运行时属性为准。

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

已由 `SkillContext.ApplyDamageVariance (0x4D2930)` 确认。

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
