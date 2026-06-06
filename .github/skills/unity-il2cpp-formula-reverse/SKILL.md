---
name: unity-il2cpp-formula-reverse
description: "Use when: 逆向 Unity IL2CPP 游戏公式、GameAssembly.dll、global-metadata.dat、Il2CppDumper、UnityPy TextAsset、script.json RVA、反汇编恢复伤害/属性/概率公式，并生成 Markdown/JSON 归档。"
---

# Unity IL2CPP 公式逆向归档

用于已授权、本地游戏文件的 Unity IL2CPP 公式和数据表逆向。目标是把可复跑脚本、结构化 JSON、中文 Markdown 文档和编辑器可用公式沉淀下来。

## 工作流

1. 先确认游戏形态：Unity 版本、IL2CPP、`GameAssembly.dll`、`global-metadata.dat`、主资源包和 Addressables/AssetBundle 位置。
2. 如果 Cpp2IL 因 metadata 版本不支持失败，改用 Il2CppDumper；保留失败日志和成功命令。
3. 用 `dump.cs` 定位类、字段、枚举和签名，用 `script.json` 取方法 RVA/VA，用 `il2cpp.h` 辅助确认结构布局。
4. 真实内部公式不要只信本地化文本；用 `pefile + capstone` 或等价工具按 RVA 反汇编目标函数，优先小函数和调用链关键节点。
5. 用 UnityPy 抽 TextAsset 表；处理 `m_Script` 既可能是 `bytes` 也可能是 `str`，并对文本先 `lstrip("\ufeff")`。
6. 将输出分层：结构总览、存档 schema、字符串映射、本地化公式文本、内部公式方法索引、公式文档、原始表 JSON。

## 文档规范

- 每个公式文档要写明来源文件、确认方式、方法 RVA/VA 和确认状态。
- 数学公式与代码/伪代码公式分开展示。
- 数学公式区采用“公式 -> 解释 -> 公式 -> 解释”的逐行插入结构；不要只在公式块后集中解释。
- 每个函数小节包含：简单解释、传入参数、代码公式、风险/未展开分支。
- 对尚未完全展开的函数使用 `located_not_fully_expanded`，不要伪装成已确认公式。

## 常见坑

- `dump.cs` 没有方法体，只能作为签名、字段和枚举索引；内部公式要看 native 反汇编。
- Unity/IL2CPP metadata 版本较新时，Cpp2IL 可能只支持旧版本；Il2CppDumper 通常更稳。
- Windows 路径有空格时所有游戏路径都要加引号。
- PowerShell 读取部分工具日志可能要指定 UTF-16/Unicode 编码。
- Python f-string 中写 LaTeX 花括号必须转义；更稳的做法是避免在 f-string 数学模板里使用裸 `{}`。
- 反汇编输出容易很长，优先按函数 RVA 小范围 dump，再逐个确认常数和分支。

## 验证

- 新增或修改提取脚本后先跑 `python -m py_compile <script>`。
- 再重跑脚本生成 Markdown/JSON。
- 抽查生成文档和 JSON 中的关键公式、RVA、权重、时间、枚举。
- 如果公式要接入编辑器，先做不写存档的计算器或预览，再考虑自动修改存档字段。