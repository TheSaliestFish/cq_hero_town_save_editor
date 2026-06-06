# 逆向结构总览

生成时间：`2026-06-06T19:48:17`

## 已确认入口

- 游戏根目录：`<GAME_ROOT>`
- Unity 数据目录：`<GAME_ROOT>\CQ Hero Town_Data`
- 运行时形态：Unity IL2CPP（存在 `GameAssembly.dll` 与 `global-metadata.dat`，无可直接反编译的 Managed DLL）。
- 资源系统：Unity Addressables（`StreamingAssets/aa/catalog.bin` + `StandaloneWindows64/*.bundle`）。
- 本地化：Unity Localization，`TextString Shared Data` 提供数字 ID 到 key，`TextString_zh` 提供数字 ID 到简体中文。

## 关键文件

| 文件 | 大小(MB) | 主要对象类型 |
|---|---:|---|
| `CQ Hero Town_Data\data.unity3d` | 62.722 | MonoBehaviour:8429, Sprite:6220, GameObject:5054, MonoScript:3728, RectTransform:2816, Transform:2238 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\594a6bba48654cb4919cc857f3757cf1_monoscripts_a47ff11a909e997d5db7b989685f6027.bundle` | 0.01 | MonoScript:174, AssetBundle:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\594a6bba48654cb4919cc857f3757cf1_unitybuiltinassets_f5a375cdf6e5c2d699d3704e25945edc.bundle` | 0.019 | Shader:2, AssetBundle:1, Material:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\defaultlocalgroup_assets_all_455341cde1a32800b7f58e7647d9a120.bundle` | 61.007 | GameObject:51768, Transform:34324, MonoBehaviour:25360, RectTransform:17444, CanvasRenderer:12265, ParticleSystem:9899 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-asset-tables-chinese(simplified)(zh)_assets_all.bundle` | 0.002 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-asset-tables-chinese(traditional)(zh-tw)_assets_all.bundle` | 0.002 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-asset-tables-english(en)_assets_all.bundle` | 0.002 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-asset-tables-japanese(ja)_assets_all.bundle` | 0.002 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-asset-tables-korean(ko)_assets_all.bundle` | 0.002 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-assets-shared_assets_all.bundle` | 0.032 | MonoBehaviour:2, AssetBundle:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-locales_assets_all.bundle` | 0.003 | MonoBehaviour:11, AssetBundle:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-chinese(simplified)(zh)_assets_all.bundle` | 0.081 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-chinese(traditional)(zh-tw)_assets_all.bundle` | 0.094 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-english(en)_assets_all.bundle` | 0.081 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-french(fr)_assets_all.bundle` | 0.084 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-german(de)_assets_all.bundle` | 0.085 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-japanese(ja)_assets_all.bundle` | 0.084 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-korean(ko)_assets_all.bundle` | 0.086 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-portuguese(brazil)(pt-br)_assets_all.bundle` | 0.081 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-russian(ru)_assets_all_5649e94f5d9165e242d985913127a997.bundle` | 0.093 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-spanish(es)_assets_all.bundle` | 0.082 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\StreamingAssets\aa\StandaloneWindows64\localization-string-tables-thai(th)_assets_all.bundle` | 0.089 | AssetBundle:1, MonoBehaviour:1 |
| `CQ Hero Town_Data\resources.resource` | 29.353 |  |
| `CQ Hero Town_Data\sharedassets0.resource` | 8.878 |  |
| `CQ Hero Town_Data\sharedassets1.resource` | 0.024 |  |

## 产物索引

- `reverse_structure.json`：Unity 文件与对象计数、样例对象名。
- `localization_zh.json`：完整 `key -> 简体中文` 映射。
- `localization_categories.json`：按物品、英雄、装备、建筑、UI 分组的字符串映射。
- `save_schema.json`：当前本地存档的分段 schema、已观察 ID、候选本地化匹配。
- `metadata_keywords.json`：从 IL2CPP metadata / GameAssembly / Unity 数据 / catalog 提取的公式和表名关键字符串。
- `localized_formula_texts.json`：从本地化描述中抽取的明面倍率、概率、攻击/生命/防御文本。

## 本地化提取统计

- Shared key 数：`3215`
- zh value 数：`3212`
- 合并映射数：`3211`

## 分类映射计数

| 分类 | 条目数 |
|---|---:|
| `items` | 68 |
| `heroes_units` | 370 |
| `weapons_forges_skills_traits` | 513 |
| `buildings_orchard` | 233 |
| `ui_system` | 221 |
| `other` | 1806 |

## 明文公式文本计数

| 分类 | 条目数 |
|---|---:|
| `upgrades_traits_items` | 408 |
| `skills` | 86 |
