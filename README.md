# TSF 的《克鲁赛德战记 : 英雄之城》存档编辑器

> Crusaders Quest : Hero Town（Steam AppID `4126220`）单机存档可视化编辑工具
> 作者：**TSF** · 当前版本：**v1.1.4**

一个本地 GUI 工具，用来查看和修改《克鲁赛德战记 : 英雄之城》的本地存档（`gamesave_*.dat`），
内置 AES-CBC + SHA256 校验的加解密层，所见即所得地编辑金币、宝石、英雄、装备、建筑等内容。

仅供个人离线学习与单机娱乐使用。**请勿用于联机/排行/竞技作弊。**

---

## ✨ 特性

- 🔐 **完整加解密 roundtrip**：AES-CBC + PKCS7，自动重算 `##CHECKSUM:` 行，写回不破坏校验。
- 🧭 **10 个分页**：使用须知 / 概览 / 资源·进度 / 物品 / 英雄 / 装备·词条 / 建筑 / 公式·果园 / 备份·恢复 / 原始 JSON。
- 📦 **物品按类别排序**：种子 → 面包 → 水果 → 金币，组内按编号自然排序。
- 🦸 **英雄按等级降序** + 名称二级排序，支持修改英雄 ID、新增 / 复制英雄、删除英雄。
- 🧬 **英雄本体与自定义名称分离**：英雄本体用 `unitDefId` 绑定，界面显示中文本体名和星级；`unitName` 可任意修改。
- ⚔️ **装备按 `weaponDefId` 字典序** + 强化次数，并区分仓库装备与英雄佩戴。
- 🗡️ **装备 ID 与名称绑定**：装备选择器显示中文装备名，写回真实 `weaponDefId`。
- 🧩 **英雄特性 / 装备改造词条映射**：词条选择器显示中文效果描述，保存时仍写回真实 ID。
- 📍 **自动定位当前存档**：优先使用 LocalLow 运行存档，再回退到 Steam userdata，减少读到旧云存档的情况。
- 🏠 **建筑按 `buildingDefId` + 等级降序** 排列，便于定位。
- 🧮 **逆向公式计算器**：内置战斗减伤、属性成长/百分比修正、果园种子概率和生长时间预估。
- 💾 **一键备份 / 恢复**：自动维护 `manual_backup_*` / `backup_before_edit_*` / `restore_safety_*` 三类备份目录。
- 🌐 **常见物品 / 装备 / 词条中文翻译表**，果实、种子、金币道具名称已按逆向本地化表修正，未翻译 ID 仍以原文显示。

---

## ⚠️ 使用须知（务必先读）

1. **先备份再操作**：本工具会自动备份，但仍建议你手动整目录复制一份。
2. **关闭游戏再编辑**：游戏运行时内存会覆盖磁盘存档；Steam 云同步也可能回滚改动。
3. **修改流程**：加载 → 各页修改 → 点击对应「应用到内存」→ 顶部「保存写回」才会真正落盘。
4. **数值不要乱拉满**：使用游戏内可达到的合理范围，过大数值可能导致读档失败。
5. **加密与校验**：本工具会自动重新加密并写校验；如果手改过 `.dat`，概览页会提示「校验不匹配」。
6. **风险与免责**：因修改导致的封号、存档损坏、进度丢失，作者不承担责任，**使用即视为同意**。

---

## 🚀 直接使用（推荐）

打包好的 Windows 可执行文件位于 [`dist/cq_hero_town_save_editor.exe`](dist/cq_hero_town_save_editor.exe)，
双击即可运行，不需要 Python 环境。

启动后：

1. 启动后会自动定位存档；如需手动选择，一般位于 `%USERPROFILE%\AppData\LocalLow\Loadcomplete\CQ Hero Town\<SteamID>`。
2. 在「使用须知」页阅读注意事项。
3. 在各分页修改后，点「应用到内存」。
4. 顶部「保存写回」 → 确认即可写回磁盘。

---

## 🛠 从源码运行

需要 Python 3.11+，依赖只有 `cryptography`：

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install cryptography==44.0.3
python .\src\cq_hero_town_save_editor.pyw
```

## 📦 自行打包 EXE

```powershell
pip install pyinstaller==6.20.0
pyinstaller .\cq_hero_town_save_editor.spec --noconfirm
# 产物：dist\cq_hero_town_save_editor.exe
```

---

## 📁 目录结构

```text
cq_hero_town_save_editor/
├── src/
│   └── cq_hero_town_save_editor.pyw    # 主源文件（GUI + 加解密）
├── data/
│   └── reverse_names.json               # 英雄本体与装备名称映射
├── cq_hero_town_save_editor.spec       # PyInstaller 打包配置
├── dist/cq_hero_town_save_editor.exe   # 打包产物
└── README.md
```

---

## 🗒 版本日志

### v1.1.4

- ✅ 自动存档定位加入 LocalLow 当前运行存档，并优先于 Steam userdata，避免读到旧的 remote 目录
- ✅ 修正 `FORGE_UTL_3_10` 等已确认的改造词条显示，最高级攻击速度现在显示为「攻击速度 -0.8」
- ✅ 清理未确认 `FORGE_*` 词条的错误英雄特性文案，改为「标识 / 等级（待逆向）」避免误导

### v1.1.3

- ✅ 英雄 `traitIds` 选择器接入逆向本地化映射，显示「中文效果 (真实ID)」，保存时写回真实特性 ID
- ✅ 装备 `forgeSlots[].forgeDefId` 选择器接入改造词条映射，显示「改造组 - 中文效果 (真实ID)」，保存时写回真实改造 ID
- ✅ `data/reverse_names.json` 新增 `traits` 与 `forges` 分组，打包 EXE 会一并带入

### v1.1.2

- ✅ 英雄本体选择器按 `CHA_职业_星级_序号` 解析星级，例如 `CHA_WI_6_5` 显示为「桂香 · 6星 (CHA_WI_6_5)」
- ✅ 4 星以上英雄形态缺少独立 `_NAME` 本地化时，会按同职业、同序号继承进阶线名称，避免高星本体回退成纯 ID
- ✅ 打包配置改为仓库相对路径，避免提交本机绝对路径

### v1.1.1

- ✅ 英雄页将 `unitDefId` 改为「本体/ID」选择器，显示「中文本体名 (ID)」，保存时写回真实 ID
- ✅ 英雄 `unitName` 改为「自定义名称」，可独立任意修改，不再和本体混用
- ✅ 新增/复制英雄时也使用本体选择器，未填写自定义名称时默认使用本体中文名
- ✅ 装备页将 `weaponDefId` 改为「中文装备名 (ID)」选择器，保存时写回真实装备 ID
- ✅ 新增 `data/reverse_names.json`，从逆向本地化表提供英雄本体名和装备名映射

### v1.1.0

- ✅ 新增「公式/果园」页：可计算防御/穿透减伤、过穿增伤和最终伤害
- ✅ 新增属性成长与百分比修正计算：支持普通属性与 AttackSpeed 负向过量规则
- ✅ 新增果园种子概率与生长时间计算：内置 `Seed` 权重、`Tree` 基础时间、5 阶扁平概率加成和等级生长倍率
- ✅ 按逆向本地化表修正果实、金币道具显示名

### v1.0.1

- ✅ 英雄页支持直接修改 `unitDefId` 英雄 ID
- ✅ 支持基于选中英雄复制新增，保留完整英雄结构后替换 ID / 名称
- ✅ 支持无选中英雄时创建最小默认英雄
- ✅ 支持删除选中英雄

### v1.0.0 — 首发版本

- ✅ AES-CBC + PKCS7 加解密 + SHA256 校验 roundtrip
- ✅ 8 个分页 GUI（含使用须知首页）
- ✅ 物品 / 英雄 / 装备 / 建筑全列表自然排序
- ✅ 物品 / 装备 / 词条中文翻译表
- ✅ 一键备份 / 恢复 + 自动安全备份
- ✅ JSON `indent=4` 友好可读

---

## 📜 许可证与免责声明

- 本工具仅供个人离线、单机娱乐用途。
- 使用本工具产生的一切后果由使用者自行承担。
- 项目与游戏开发商、发行商、Steam 平台均无任何关联。

---

作者 **TSF** · 仓库 <https://github.com/TheSaliestFish/cq_hero_town_save_editor>
