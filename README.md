# Wiki Skills

用中文建设和维护 Wiki 的三个 Codex 技能。可以单独请审阅者看一篇稿件，组织编辑与独立审阅者完成修订，也可以从一批散落的材料开始，逐步建立项目知识库。

## 选哪个入口

| 想做的事 | 使用的技能 | 你会先看到什么 |
| --- | --- | --- |
| 从零整理散落的资料，或重新规划一套知识库 | [`$project-wiki`](skills/project-wiki/SKILL.md) | 调研范围建议。确认后再开始读原始资料 |
| 写一篇条目、整合多页或修订已有文章 | [`$wiki-editor`](skills/wiki-editor/SKILL.md) | 编辑和独立审阅者共同认可的稿件，或未能交付的具体原因 |
| 判断现有稿件有哪些问题，暂不改文 | [`$wiki-reviewer`](skills/wiki-reviewer/SKILL.md) | 能定位到原句、说明影响的只读审阅意见 |

## 安装

把 [skills](skills/) 下的三个目录并排复制到你的技能目录，保留各自的文件和子目录。使用 `$CODEX_HOME/skills` 的环境可以按下面的布局安装。若没有设置 `CODEX_HOME`，下面的示例使用 `~/.codex/skills`。

```text
skills/
├── project-wiki/
├── wiki-editor/
└── wiki-reviewer/
```

可以手动复制，也可以在仓库根目录用 Python 运行下面的代码。如果目标中已存在同名技能，先检查现有版本，避免覆盖自己的修改。

```python
import os
import shutil
from pathlib import Path

home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
target = home / "skills"
names = ("project-wiki", "wiki-editor", "wiki-reviewer")
for name in names:
    if not (Path("skills") / name / "SKILL.md").is_file():
        raise SystemExit("Run from the repository root.")
    if os.path.lexists(target / name):
        raise SystemExit(f"Already installed: {name}")

target.mkdir(exist_ok=True, parents=True)
for name in names:
    shutil.copytree(Path("skills") / name, target / name)
```

安装后在新会话中检查三个技能名能否被识别。只用独立审稿时可以单装 `wiki-reviewer`。

## 试一试

**建库。** 在一个可以访问资料目录的会话里输入下面的请求。

> 请用 $project-wiki 帮我为志愿讲解员整理一部海岛地名志。资料有两版导览图和一份更名记录。先提议调查范围，不要修改原件。

确认范围后，依次审阅分组词条、事项树和 Wiki。每个阶段都可以指出遗漏或提出新材料。一个分支可以合写成一页，重要的是读者找得到关键关系。参见[一个地名对应两处地点的虚构例子](skills/project-wiki/references/example.md)。

**改稿。** 在能启动独立审阅会话的环境中提供待改稿和必要原件。

> 请用 $wiki-editor 重写这篇观测站的介绍。读者是第一次到访的学生。保留历史变化和仍然存疑的判断，给我一份审阅通过的稿件，不写回原库。

**只读审阅。** 建议在没参与写作的新会话中提供文章和依据。

> 请用 $wiki-reviewer 审阅这篇作品介绍，检查读者能否分清作品情节、作者自述和后人的解读。指出会改变理解的原句，暂不改稿。

## 编辑与审阅如何配合

编辑先判断本页最值得讲什么。总览帮助初读者理解整体，具体步骤和例外可在相应专题展开。结论所需的条件保留在正文，纯粹交代证据位置的信息放在引用中。篇幅和章节由题材决定。

成套文章首次送审时，独立审阅者先只看任务、读者和主题，判断读者需要知道什么。然后单读上层页面，最后才收到完整稿件与依据。前两步只形成阅读意见。单篇文章直接审全文。

- 完整裁决为 `REVISE`，或审阅者给出 `PASS` 但编辑仍不认可这一版，各计一次分歧。出现第三次分歧即停止并报告任务未完成。
- 只有用户提出新的实质反馈并要求修订，才开启新周期。换稿、换人、技术重试不重置分歧次数。
- 编辑交稿需要独立子代理或等效的空白会话，能够隔离编辑上下文、继续同一审阅并取得真实回复。环境不具备这些能力时，不能把自查当作独立审阅通过。可以在空白会话中单独使用只读审稿功能。
- 用户确认内容、允许修改原文、允许公开发布是独立的决定。技能不自带对文档平台、远程服务或私人资料的访问权限。

## 辅助脚本与验证

两个脚本均只使用 Python 标准库。可用 Python 3.7 或更高版本运行。脚本不连接外部服务。

| 文件 | 用途 |
| --- | --- |
| [review_gate.py](skills/wiki-editor/scripts/review_gate.py) | 保存审阅编号、稿件摘要与分歧记录，检查通过的版本。详见[送审命令](skills/wiki-editor/references/review.md) |
| [check_progress.py](skills/project-wiki/scripts/check_progress.py) | 只读核对人工确认、阶段和版本依赖。详见[记录示例](skills/project-wiki/references/progress.md) |

把实际送审稿、记录和私有材料放在仓库外。脚本校验文件和记录的一致性，审阅者身份、隔离情况、证据和用户授权仍需实际核实。多文件稿件应在主文件列明附件版本和摘要，送审及交付前分别核对附件。

在仓库根目录运行测试。测试只使用临时目录和虚构数据。

```sh
python -m unittest discover -s tests -v
```

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
