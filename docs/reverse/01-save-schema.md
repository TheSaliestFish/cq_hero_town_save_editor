# 存档结构与已观察 ID

生成时间：`2026-06-06T19:48:17`

存档目录：`<SAVE_DIR>`

## 分段文件

| Section | 文件 | 大小 | 校验 | 顶层类型 |
|---|---|---:|---|---|
| `header` | `gamesave_header.dat` | 336 | `True` | `dict` |
| `core` | `gamesave_core.dat` | 487076 | `True` | `dict` |
| `buildings` | `gamesave_buildings.dat` | 180600 | `True` | `dict` |
| `units` | `gamesave_units.dat` | 147556 | `True` | `dict` |
| `settings` | `gamesave_settings.dat` | 1272 | `True` | `dict` |

## ID 计数

| 桶 | 数量 |
|---|---:|
| `itemIds` | 19 |
| `inventoryWeaponDefIds` | 6 |
| `inventoryForgeDefIds` | 1 |
| `heroGroups` | 3 |
| `unitDefIds` | 61 |
| `traitIds` | 105 |
| `heroWeaponDefIds` | 17 |
| `heroForgeDefIds` | 27 |
| `buildingDefIds` | 49 |
| `buildingFields` | 24 |

## 说明

- `save_schema.json` 只保存结构、字段、ID 与候选本地化，不归档完整金币/数量等个人进度值。
- `localization_candidates` 使用 ID 子串匹配，属于候选关系；最终应以后续反编译出的定义表字段为准。
