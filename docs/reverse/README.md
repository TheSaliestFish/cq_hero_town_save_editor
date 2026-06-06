# CQ Hero Town 逆向资料归档

生成时间：`2026-06-06T19:48:17`

## 文件

- `00-structure.md`：游戏文件、Unity/IL2CPP/Addressables 结构总览。
- `01-save-schema.md`：存档分段、schema 和已观察 ID。
- `02-formula-anchors.md`：伤害、防御、血量、攻击、果树概率等后续反编译锚点。
- `10-string-mapping-items.md`：物品相关字符串映射。
- `11-string-mapping-heroes.md`：英雄/单位相关字符串映射。
- `12-string-mapping-weapons-forges-skills.md`：装备、词条、技能相关字符串映射。
- `13-string-mapping-buildings-orchard.md`：建筑、果树、果园相关字符串映射。
- `20-localized-formula-texts.md`：从本地化描述中抽取的技能、升级、特性、种子/果实等明面倍率文本。
- `30-internal-combat-formulas.md`：从 `GameAssembly.dll` 反汇编确认的战斗伤害、减伤、暴击、浮动公式。
- `31-internal-stat-formulas.md`：从 `UnitStat` 反汇编确认的属性成长和百分比修正公式。
- `32-internal-orchard-formulas.md`：从 `OrchardTreeRuntime` 反汇编确认的果树等级、概率、生长公式。
- `internal_formula_methods.json`：内部公式相关方法 RVA/VA、签名、确认状态索引。
- `orchard_tables.json`：从 `data.unity3d` 抽出的 `Seed`、`Tree`、`DROP_TREE_*` 原始表。
- `*.json`：可供脚本继续处理的结构化数据。

## 下一步建议

1. 继续展开 `UnitStat.RecalculateStats`，确认 buff、特性、装备、用户技能加成的精确叠加顺序。
2. 继续展开 `OrchardTreeRuntime.TryHarvest` 和 `GrantTreeDrop`，确认收获数量、保底和入库分支。
3. 将已确认公式逐步接入存档编辑器，用于英雄属性预览、伤害估算和果园概率/时间预估。
