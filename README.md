# 英语小课堂 · English Classroom

可调用的双语英语故事绘本制作 Skill，以《The Open Day Surprise》最终版的阅读舒适度和治愈2D画风为质量参考。

## 包含内容

- **63份独立知识 Markdown**，沿用原主题编号；共376个规则单元。
- 规则、使用条件、必要例外、双语例句、常见错误、小老师讲解、生活对话及练习答案素材。
- 内容规划、自由画布排版、PDF输出、知识覆盖与排版检查脚本。
- Demo参考、小老师透明人物图、字体及字体许可证。
- 制作记录示例，用于避免不同期的故事、人物和场景重复。

## 使用

在支持 Skills 的 Codex / ChatGPT 环境安装或读取 `make-english-classroom/SKILL.md`，例如：

> 使用 $make-english-classroom 制作第33个主题，完成双语内容、全新故事、排版、插画和检查后，交付完整PDF。

也可以直接要求：

> 读取本仓库的 make-english-classroom/SKILL.md，制作第09个英语主题。

完整主题目录见 [63个知识主题](make-english-classroom/references/knowledge-index.md)。

## 制作原则

每一期重新设计故事、角色、动物、具体场景和版式。固定的是画风、小老师身份与气泡、双语标签、阅读层级及单页双列答案。

先完成内容和布局，以灰色占位图实测试排；通过检查后才按需生成插画。故事与知识自然穿插，再进入更多用法、日常对话、练习和答案。

**封面到答案合计不超过26页。** 如完整保留知识后仍需超页，先向用户说明页数及取舍选项，取得决定后再继续。

语言简单不代表知识缩水，也不代表所有进阶语法都属于CEFR A1–A2。小老师用口语讲懂关键疑问，正式规则和例外保留。

制作前和交付前都读取 [Demo质量判断](make-english-classroom/references/demo-quality.md)：图示要解释关系，小老师要解决具体疑问，说明文字本身也要容易懂；颜色、气泡和留白齐全并不代表阅读体验合格。每期自由设计，不能只换图片、颜色或气泡位置。

最终验收保留六项简短的实际页码对照，写入源文件中的 `reader-review.json` 并绑定实际审阅的PDF。缺少记录、仍有待改问题或PDF修改后记录过期，会阻断最终检查。脚本只校验版本与记录，阅读质量仍须实际看图、读全文后判断；不把模型审阅称为真实学员测试。旧作品修订同样适用，不自动补填通过。

## 人物与动物画风

完整目录包含人物/整体画风参考、动物参考，以及固定小老师原图。生成新人物或动物时，要按工具支持方式实际附上相关参考图；文字描述或文件名不能替代图像输入。本期首张合格插画可兼作后续角色身份参照，保持线条、轮廓比例、五官与上色协调，同时每期创作新角色。

见 [人物与动物风格规范](make-english-classroom/references/subject-style.md)。PNG透明、边缘渐隐、满版或局部插画等按页面需要选择，不固定组合，也不固定增加角色立绘或试验图。不同生成工具仍需实际看图验收。

## 本地辅助工具

需要 Python；PDF排版和预览另需 WeasyPrint、PyMuPDF、Pillow：

```bash
python -m pip install -r make-english-classroom/scripts/requirements.txt
python make-english-classroom/scripts/check_knowledge.py
python make-english-classroom/scripts/new_issue.py --topic 33 --out work/topic-33
```

随后由执行模型按知识库写入本期完整 `issue.json`，按照 [制作步骤与数据格式](make-english-classroom/references/workflow-and-data.md) 执行预检、灰盒试排、按需生图、PDF输出和逐页验收。

这些脚本负责排版和检查；完整制作还需要执行模型及可用图像生成工具。

## 文件位置

| 路径 | 内容 |
|---|---|
| `make-english-classroom/SKILL.md` | 制作入口 |
| `make-english-classroom/references/knowledge/` | 63份知识正文 |
| `make-english-classroom/references/topics.json` | 编号、原范围与规则ID |
| `make-english-classroom/references/` | 阅读、视觉、生成成本、验收及恢复规范 |
| `make-english-classroom/scripts/` | 初始化、预检、排版、PDF检查和缓存键工具 |
| `make-english-classroom/assets/` | 参考PDF、画风、小老师、字体 |
| `examples/English-Classroom-Issue-Ledger.json` | 制作记录起始示例 |

当前制作记录的在线文件身份与原账号关联。迁移至其他账号或运行环境时，先把示例记录保存为该环境可持续访问的文件，并更新 `references/runtime-state.md` 中的记录位置。后续制作保存自己的角色、情节、素材与成品记录。

Demo用于参考质量，不作为固定页面模板。字体许可证位于 `assets/fonts/` 对应的OFL文件中。

