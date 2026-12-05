# 执行步骤与自由画布数据

这是一条由执行模型自主完成的制作流程，脚本只承担初始化、排版和检查；它不会在没有模型、图像工具或PDF依赖时自行创造一本书。默认一次调用完成，不增加中途样板审批。

## 开始前

1. 在可写工作区创建一期目录，运行`python scripts/new_issue.py --topic 09 --out <目录>`。脚本以自身所在位置定位资源，技能安装后目录改名仍可用。
2. 读取本期`knowledge.md`，形成规则覆盖表。资料内的栏目不是页面。每个规则的条件、例外和中文中独有的细节，最终必须有意义相同的简单英文；不能只把英文摘要复制后就算双语完整。
3. 按runtime-state.md取回最新持久记录，保存为本期`ledger.json`。比较实际人物、物种、性格、场景、冲突、结局及构图，而不只是换标题或改设计签名。主角换名不等于新故事。
4. 写完整新故事、教学文案、对话和练习。正式规则清晰展示，小老师用短口语解决疑惑。不是每条规则都要小老师重复一遍。术语按需解释，不用be、subject等未讲词来缩短基础公式。
5. 按`continuity-and-scope.md`串读脚本，先解决事件、例句、知识和转场之间的因果，再排版。填写`instructional_scope`，区分基础、本期深入和后续预览，不把A1–A2易懂措辞等同于已具备后续语法知识。

## 排版计划先过关

把脚本放进`issue.json`，以794×1123 CSS像素的A4比例画布自由定位。先粗排，再运行`compose.py --draft`实测文字，灰盒用于缺失插画。只有预检和草稿排版都合格后，才生成付费图片。图像生成工具按可用能力选择，严格遵守图像工具的参考图读取和背景透明参数要求。

不能把“内容太多”交给缩小正文解决。先删同义重复、合并双语公式、把解释贴近对象、调整图文比例、控制练习数量、利用准确的图示承载信息；仍不够26页才提出实际取舍与用户决定。

### 顶层字段

| 字段 | 内容 |
|---|---|
| `schema_version`, `issue_id`, `topic_id` | 版本1、独立作品UUID、原目录两位编号 |
| `title` | `en`, `cn` |
| `story` | `setting`, `conflict`, `resolution`, `cast`；每个角色`name`, `species`, `appearance`，可补性格 |
| `design` | `signature`具体母题概述、`rationale`阅读安排、`palette`，及四项`series_plan`设计决定；签名不是造一个新字符串就通过判断 |
| `history_check` | `ledger_path`, `reviewed_issue_ids`, `novelty_notes`具体差异，及实际近期作品的`visual_comparison` |
| `coverage` | 每个`NN-Rxx`对应实际教学元素ID列表；不只填页码 |
| `pages` | 按阅读顺序排列的页对象，包含封面及答案 |
| `assets` | 按布局规划的图片与精确SVG清单 |
| `budget` | `planned_new_images`与`generate:true`数量一致；`notes`用途及复用决定，不编造工具价格 |
| `instructional_scope` | `basic_definition`说明当前主题及先修边界；`in_topic_more_uses`列本期必要深入；`optional_previews`列后续额外例子的`pages/topic_id或topic_ids/content`；`not_tested`列核心不考的后续结构；无预览时列表为空 |
| `tasks` | `id`, `mode`：meaning/correct/context/create/form等；题目放对应元素 |
| `answers` | 每题唯一`task_id`, `en`, `cn`；必要时简短理由写进答案，两种语言同义 |
| `review` | `english_only`, `bilingual`, `grammar`及实际已查看的`visual_pages`页码数组；`quality_report`为本期内的`reader-review.json`路径。仅实际完成后改true |
| `over_page_approval` | 默认null；超页时仅记录用户确切原话`user_message`和明确允许的`max_pages`，不能模型自批 |

### 页面

每页包含`id`, `kind`, `category`, `background`, `layout_intent`, `reading_order`, `elements`。

- kind：cover/story/learning/talk/practice/review/answers。
- category：封面和故事为null；其他用basics/more/talk/practice/review/answers，对应已固定的直白双语标签。
- background：本期配色，故事有画面一致性、学习/练习可分类；不要求全部白色，不强制每期相同颜色。
- reading_order：该页全部元素ID按实际希望阅读顺序列出，不能只在JSON里排好、视觉却引导相反。
- layout_intent：这页先看哪里、图和句子如何对应、哪段较轻；不能写“同上一页”当规划。
- 后续语法预览页另记`learning_role:optional_preview`与`assessment_required:false`，类别只用`more`；不能靠这种页面独占某条必需规则的覆盖。

### 通用元素

每个元素有唯一`id`、`type`、`role`、`bbox:[x,y,width,height]`。所有坐标和组合每期另定，不提供固定故事页/知识页模板。

| type | 使用方法 |
|---|---|
| text | `en`, `cn`；可写换行、`**加粗**`、`*斜体*`，源词用`*“helping”*`；公式可用`formula`加`cn`说明，不重复同一公式两遍 |
| teacher | `en`, `cn`全部讲话；`figure_id`指向同页全身小老师image；可选`tail:left/right`；不加小老师/Why标题 |
| image | `asset_id`；可选`fit:contain/cover`；小老师图设`teacher_identity:true`；调整安全区避免遮脸 |
| svg | `asset_id`指向本期可编辑SVG；配准确箭头、字母变化、时间或动作关系；知识文字尽量用可提取text元素叠排 |
| shape | 自由形状底衬，不含知识正文；可设颜色、圆角；不靠堆四方卡片组织整本书 |
| answers | 仅一个，`columns:2`，自动读取顶层answers；内容与高度实测，一页排下 |

role：title/story/rule/example/teacher/support/chat/question/answers/caption/diagram/art。语义归属明确，小老师讲话只能teacher；知识例句不能为了布局都塞进teacher。每个承担规则的text/teacher/svg加`rule_ids`。题目元素加`task_id`。

可选外观字段：`size:{en,cn}`、`line_height`、`padding`、`radius`、`fill`、`color`、`align`、`z`；封面标题可`cover_font:true`。补充说明可以比主例句小，实际阅读仍要舒服。小组标题用普通文字与低视觉权重，不强制每段再加标题。

一个独立元素示意（不是整页模板）：

```json
{"id":"rule-negation","type":"text","role":"rule","bbox":[50,240,650,125],
 "en":"Put not after am, is or are.","cn":"把not放在am、is或are后面。",
 "rule_ids":["18-R04"],"size":{"en":22,"cn":20}}
```

### 图片清单

每个asset有`id`, `kind`（story/teacher/teaching/decoration）, `path`, `purpose`, `aspect_ratio`, `generate`布尔。
故事图额外记录`issue_id`, `scene`, `camera`, `text_safe`。可补`prompt`, `cache_key`, `protected_boxes`, `status`, `source_reference`及已生成工具记录。`text_safe`明确左右/上下的留白与人物安全区，不能只是“有留白”。精确SVG不计图像生成次数。

每张`generate:true`的图再写`subject_types`（human/animal/teacher/none的实际类型数组），以及`reference_images:[{"path":"skill:assets/style-reference.jpg","use":"style"}]`。动物图附`skill:assets/animal-style-reference.jpg`作为style；小老师新姿势附原teacher图片作为identity；本期角色参照也写identity。生成工具必须实际收到相关图片，路径登记本身不算完成。

同一期身份参照可以先指向另一张已规划图；按依赖顺序先生成并检查参照图，再调用后续图。不要循环引用或引用自己。可直接用本期首张合格场景做角色参照，不固定增加额外立绘。

生成后写`generation_record:{"tool":"实际工具名","reference_images":["实际传入的路径"]}`，实际看图比对通过后才设`reference_fidelity_review:true`。记录要与真实工具调用一致。脚本可核对记录完整性，不能替代对实际画风和身份的目视检查。

固定资源路径写`skill:assets/teacher/teacher-open.png`等；本期路径如`art/scene-01.png`相对issue.json。固定教师身份可复用，新姿势按需生成，脸、比例、服装特征一致。Demo故事图不能作为下一期故事资产。

`asset_key.py issue.json scene-01`计算当前作品语义缓存键。只匹配键不等于图片内容合格，还要实际看图。画面变化、角色或镜头变化要更新键；只调整合适图片的排版不重新生图。

缓存键包含实际参考图的内容摘要。生成前所有参考必须可读取；角色参考改变后，旧键不能误命中。透明PNG、边缘渐隐等只是布局可选手法，不是所有图片的固定导出要求。

## 制作与验收命令

依赖用可用primary runtime安装：`python -m pip install -r <技能目录>/scripts/requirements.txt`。标准库检查无需这些PDF依赖。

Windows默认文本编码不是UTF-8时，用`python -X utf8`运行命令。WeasyPrint缺少Pango等原生依赖时，先修复依赖，或使用已可用的Chromium等效渲染并输出实际行边界；不要把缺依赖误写成稿件错误。切换渲染器后重新测量并看实际页面，不能沿用原审核；也不要为迁移环境重导出并覆盖已经认可的参考PDF。

```bash
python <技能目录>/scripts/preflight.py <本期目录>/issue.json
python <技能目录>/scripts/compose.py <本期目录>/issue.json --draft
# 草稿无溢出并确认布局后，按计划生成插画并填写真实文件路径。
python <技能目录>/scripts/compose.py <本期目录>/issue.json
python <技能目录>/scripts/audit_pdf.py <本期目录>/issue.json <本期目录>/output/English-Classroom.pdf --draft
# 看完实际PDF并对照Demo，写reader-review.json，补完review，再执行最终检查。
python <技能目录>/scripts/audit_pdf.py <本期目录>/issue.json <本期目录>/output/English-Classroom.pdf
```

先看输出的逐页PNG和完整PDF，再填写review，重新运行最终检查。脚本报告缺图、溢出、正文交叠、未审阅等就修正；不能仅改review标志假装检查。`compose.py --draft`会保留缺图占位，不交给学员；`audit_pdf.py --draft`只跳过最终审阅记录要求以便先产生预览，不能作为最终验收。

### 六项简短阅读证据

按`demo-quality.md`、`series-quality.md`及`continuity-and-scope.md`读实际成品，在本期`reader-review.json`保存版本2证据。记录当前`issue_id`、最终`pdf_sha256`、实际参考的`reference_digests`和六项`checks`。`reading_flow`项用`issue02`并实际比较认可第02期；至少另一项比较正式`issue01`，其余按同功能选择`issue01`、`demo`或`issue02`。

每项包含`focus`、本期`pages`、`reference_id`、`reference_pages`、`finding`、`action`及`status`。六个focus仍为`reading_flow`、`visual_teaching`、`teacher_voice`、`language_load`、`knowledge_and_redundancy`、`daily_use_and_practice`。每项一两句，实际阅读后记录，不为填表增加页数。另记录`series_review`的实际跨期观察与处理，结构见本文件末尾。

`reading_flow`项另含`transitions:[{from_page,to_page,bridge}]`，前后必须是实际相邻页；覆盖除封面入口外每次功能变化，允许补记同类别内的关键翻页。bridge写实际内容联系，例如“前页问船是否准备好，后页由Asha回答后拆解这句问法”，不写“自然衔接”。这只验证记录覆盖，不能替代完整串读。

另保存`scope-audit.json:{issue_id,pdf_sha256,pages:[{page,role,decision,optional}]}`；每页一条具体先修判断，optional与计划一致。摘要绑定实际检查的最终PDF。旧工程恢复时如缺少这些证据，先实际复查再迁移；不自动补pass或仅重算摘要。

有问题标`revise`并修正，实际复查后才改`pass`。摘要从实际文件计算。旧工程必须实际复查后迁移，不能只重算摘要或自动升级旧pass。记录证明版本和资料齐全，不证明审美判断或真实儿童试读。

审核报告的`reading_hints`列出教师出现页、无教学图片/SVG的知识页、句子色块页和同尺寸故事图页，帮助发现机械重复。它们不是错误或配图配额；用文字、HTML图示、统一构图有教学理由时可以保留，在相关证据里说明。不要为清空这些提示而添图、改坐标或删老师。

通用渲染器不是设计判断的替代，也可使用等效HTML/SVG/PDF方案；要提供等效的实际文字行边界报告，完成相同全页检查。不要改Demo专用程序来制造63份换皮作品。

## 保存与恢复

本期目录至少保留issue.json、knowledge.md、图片/SVG、最终PDF、可编辑HTML或等效源文件、审核记录。重要阶段保存源文件检查点；交付PDF和源文件包作为持久用户文件。读取/更新制作记录用可用文件服务和版本校验，不使用未经说明的网络脚本。

若工具不可用，保留已经完成的内容和布局，不声称PDF已完成。恢复时先读本期记录与缓存，避免重复付费。交付只给简短成品说明和PDF链接，内部设计备注留在源文件。

## 正式系列补充字段

按`series-quality.md`填写`design.series_plan`：`reading_rhythm`、`visual_direction`、`teaching_representation`、`art_direction`各一段短说明。把最近三份已完成作品（排除当前一期）的实际视觉比较放入`history_check.visual_comparison`；每项有`issue_id`、`reference`、`pages`、`finding`、`decision`，不足三份则比较已有作品。保存实际看过的资料，不用虚构的相似率或换名结论。

阅读证据使用`schema_version:2`。保留六项`focus`及本期`pages`、`finding`、`action`、`status`；每项用`reference_id`（`issue01`、`issue02`或`demo`）和`reference_pages`。顶层`reference_digests`记录实际比较的参考PDF摘要（至少包括`issue01`与`issue02`）；旧`demo_sha256`不能代替正式参考。另加`series_review:{compared_issue_ids,pages,finding,action,status}`，记录对最近作品实际翻阅及本期处理。参考页码必须属于所选参考。旧工程恢复时实际复查后迁移，不能自动把旧pass升级。

制作记录新增`layout_profile`对象，`cover/story/learning/talk/practice`各一句描述实际组织方式，并保存`contact_sheet`引用。全部交付引用与版本必须来自成功保存结果；未保存的新版本不预填数字。默认渲染器加完整版权页脚，其他渲染方式执行同样要求。
