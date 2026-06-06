# 内部果园公式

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

已由 `OrchardTreeRuntime.TryPlantFromSoil (0x3F18A0)` 确认。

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

`HighTierTreeChance` 是 `StatType 19`。全局加成读取函数为 `UserSkillEffectManager.GetOrchardHighTierTreeChanceBonus (0x5806D0)`。

## 树等级抽取

已由 `OrchardTreeRuntime.RollTreeGrade (0x3EFDC0)` 确认。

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

已由 `OrchardTreeRuntime.ComputeGrowthMultiplier (0x3EC230)` 与 `OrchardTreeRuntime.RecalculateGrowthSeconds (0x3EE9D0)` 确认。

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

`TreeGrowthRate` 是 `StatType 18`。全局生长加成读取函数为 `UserSkillEffectManager.GetOrchardTreeGrowthBonus (0x580720)`。

## 种子权重

| 种子 | 根物品 | 1..5 阶原始权重 | 基础概率 % |
|---|---:|---:|---:|
| SEED_1 | ITEM_SEED_1 | [70, 15, 10, 4, 1] | [70.0, 15.0, 10.0, 4.0, 1.0] |
| SEED_2 | ITEM_SEED_2 | [50, 25, 17, 6, 2] | [50.0, 25.0, 17.0, 6.0, 2.0] |
| SEED_3 | ITEM_SEED_3 | [30, 35, 22, 10, 3] | [30.0, 35.0, 22.0, 10.0, 3.0] |
| SEED_4 | ITEM_SEED_4 | [15, 30, 30, 20, 5] | [15.0, 30.0, 30.0, 20.0, 5.0] |
| SEED_5 | ITEM_SEED_5 | [10, 20, 35, 25, 10] | [10.0, 20.0, 35.0, 25.0, 10.0] |

## 树定义

| 树 | 名称 key | 基础秒数 | 掉落 id | 贴图 | 表情 |
|---|---|---:|---|---|---|
| TREE_1 | TEXT_TREE_1_NAME | 600.0 | DROP_TREE_1 | tree_common_ | face_tree_common_ |
| TREE_2 | TEXT_TREE_2_NAME | 1200.0 | DROP_TREE_2 | tree_green_ | face_tree_green_ |
| TREE_3 | TEXT_TREE_3_NAME | 2400.0 | DROP_TREE_3 | tree_blue_ | face_tree_blue_ |
| TREE_4 | TEXT_TREE_4_NAME | 4500.0 | DROP_TREE_4 | tree_violet_ | face_tree_violet_ |
| TREE_5 | TEXT_TREE_5_NAME | 6000.0 | DROP_TREE_5 | tree_yellow_ | face_tree_yellow_ |

## 收获状态

`OrchardTreeRuntime.TryHarvest (0x3F1530)` 与 `OrchardTreeRuntime.GrantTreeDrop (0x3EDC70)` 已定位但尚未完全还原。已确认的是 `TreeDefinition.drop` 就是奖励表 key；精确数量、保底和入库分支需要下一轮结合这两个方法与 `orchard_tables.json` 中的 `DROP_TREE_*` 行继续展开。
