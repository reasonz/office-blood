# office-blood

[English](README.md) · 简体中文

使用 [Blood](https://github.com/anomalyco/blood) 编写的命令行工具和 stdio MCP 服务端，用于处理 DOCX、XLSX 和 PPTX 文件。程序直接读写 Office Open XML 文档包，运行时无需安装 Microsoft Office 或 LibreOffice。内嵌 [PDFBlood](vendor/pdfblood)，可将带文本层的 PDF 转成 Markdown 或纯文本。

本项目独立开发，部分集成测试使用 [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) 作为对照。两者的命令、选择器和输出格式存在差异。

## 体积、性能与输出效果

**0.1.8 源码构建版为 4.99 MB**（macOS arm64，含 PDFBlood 和原生架构表），OfficeCLI 1.0.169 为 34.03 MB。此前的 [0.1.3](bench/results/README.md) 为 1.22 MB。以下测试仅涵盖 Office 命令。 [0.1.4 基线](bench/results/0.1.4.md)

### 命令耗时

测试环境为 Apple M4、macOS 27.2.1。每款工具先在独立副本上运行一次，再对同一路径运行 20 次。下表取后 20 次的中位数。每次调用均启动新的 CLI 进程，允许 OfficeCLI 复用常驻进程。

| 测试任务 | office-blood 0.1.8 | OfficeCLI 1.0.169 | 加速倍数 |
| --- | ---: | ---: | ---: |
| DOCX 文本 · 5 段 | 4.28 ms | 147.97 ms | 34.5× |
| DOCX 文本 · 5,001 段 | 11.98 ms | 165.05 ms | 13.8× |
| XLSX 取值 · 20,010 格 | 15.41 ms | 163.51 ms | 10.6× |
| PPTX 文本 · 100 页 | 4.23 ms | 145.35 ms | 34.3× |
| DOCX 转 HTML · 5 段 | 5.44 ms | 147.23 ms | 27.1× |
| 替换首段并写盘 · 5 段 | 10.88 ms | 475.44 ms | 43.7× |

双方使用相同的源文件，输出格式有所不同。HTML 一项仅计生成耗时，不含浏览器绘制。编辑耗时包含写盘。[首次耗时、P95、原始数据与复测方法](bench/results/main.md)

### 输出验证

**逐页视觉对比**覆盖新增的 26 份 Apache POI 公开样本和上版退步的两份样本。以 LibreOffice 导出的全部 135 页 PDF 为参照，将截图缩至 256 × 256 后计算 RGB 平均绝对误差，越低越接近参照。均值只统计三个程序均有输出的同序号页面。

| Format / 格式 | Reference / 参考页 | Paired / 配对页 | 0.1.7 | 0.1.8 | OfficeCLI 1.0.169 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Word | 96 | 69 | 21.29 | 17.29 | 13.94 |
| Excel | 9 | 8 | 4.29 | 4.29 | 4.77 |
| PowerPoint | 30 | 30 | 64.95 | 17.45 | 50.56 |

启用 JavaScript 后，浏览器可对 Word 预览分页，处理显式分页符、超长表格行和重复页眉。按文档分别统计，Word 比参照少出的页数从 27 降至 9，多出的页数从 3 降至 0。配对页误差仍高于 OfficeCLI。脚注表单恢复为两页，两页误差由 24.48、26.43 降至 21.80、21.26，首页仍略高于 0.1.6 的 21.33。标题幻灯片误差从 2.89 降至 1.36。

旧版 Word 连续预览和工作表按参考页高度切片。空白可能掩盖内容缺失。这批开发样本没有使用微软 Office 作为参照。[方法、页数及例外](bench/field) · [逐页数据](bench/field/pages.json)

[98 份外部文档](bench/field/results.json)中，office-blood 生成 98 份非空 HTML，OfficeCLI 生成 96 份。[29 个函数的 108 项独立数值计算](bench/field/scalar.json)与缓存值一致，[6 项条件公式测试](bench/field/criteria.py)通过。测试仅覆盖部分 Excel 功能。

- **文本与数值**。去除标签后，两款工具在四份读取样本上的结果均与源 XML 一致。其中包括 Word 的 5,001 段、Excel 的 20,010 个单元格，以及 PPT 的 100 页共 400 段文字。
- **编辑与渲染**。5 份综合样本通过了指定项目的检查，涵盖合并单元格、日期与货币格式、跨表引用、图片和图表数据等。编辑后，目标部件以外的内容均保持不变。
- **文档回放**。使用 `dump --parts` 和 `replay` 重建 30 份文件后，**794 个部件的解压内容均与原件逐字节一致**。这项结果验证了文档包内容的保留情况，不能推导出视觉效果完全一致。

## 安装

| 平台 | 0.1.8 |
| --- | --- |
| macOS · Apple Silicon | [macOS ARM64](https://github.com/reasonz/office-blood/releases/download/v0.1.8/office-blood-0.1.8-macos-arm64.tar.gz) |
| Linux · x86-64 | [Linux x64](https://github.com/reasonz/office-blood/releases/download/v0.1.8/office-blood-0.1.8-linux-x64.tar.gz) |
| Windows · x86-64 | [Windows x64](https://github.com/reasonz/office-blood/releases/download/v0.1.8/office-blood-0.1.8-windows-x64.zip) |

下载对应平台的压缩包，与 [SHA256SUMS.txt](https://github.com/reasonz/office-blood/releases/download/v0.1.8/SHA256SUMS.txt) 核对 SHA-256 后解压。进入解压目录，运行 `./office-blood --version`，Windows PowerShell 用户运行 `.\office-blood.exe --version`。macOS 构建未经 Apple 公证。

## 从源码构建

项目在 macOS arm64 上使用 Blood 0.0.26 完成构建验证。仓库包含依赖锁文件和测试所需的样本。

~~~sh
git clone https://github.com/reasonz/office-blood.git
cd office-blood
blood toolchain install 0.0.26
blood --version  # 0.0.26
blood check
blood test
blood build office_blood.main --release --opt=z --lto=full -o office-blood
~~~

## 使用示例

以下命令在仓库根目录执行。含方括号的选择器应加引号，避免被 Shell 展开。

~~~sh
./office-blood read real.docx -f markdown
./office-blood read real.xlsx -f tsv
./office-blood read real.pptx -f html -o slides.html
./office-blood get real.xlsx B2
./office-blood query real.docx 'p[0]'
./office-blood validate real.docx
~~~

段落、幻灯片和工作表索引从 0 开始。电子表格使用 A1 地址，默认读取第一张工作表。使用子命令的 `--help` 查看参数。

**编辑命令会直接修改输入文件。** 如需保留原件，请先复制文件。以下示例创建一份文档，替换第二段并读取结果。

~~~sh
printf '# Notes\nDraft\n' > notes.md
./office-blood create docx notes.docx notes.md
./office-blood edit notes.docx set 'p[1]' 'Reviewed'
./office-blood read notes.docx
~~~

| 操作 | 命令 |
| --- | --- |
| 提取文本、Markdown、HTML 或工作表 TSV | `read` |
| 查看结构、读取指定元素、按选择器查询 | `info`、`get`、`query` |
| 从简单 Markdown、TSV、CSV 或幻灯片文本创建文档 | `create` |
| 修改元素、执行批量编辑脚本、替换模板占位符 | `edit`、`batch`、`merge` |
| 导出 JSON Lines 并重建文档 | `dump`、`replay` |
| 读取或替换文档包中的单个部件 | `raw`、`raw-set` |
| 检查 ZIP 完整性、必需部件、XML 语法和内容类型 | `validate` |

### 导出与回放

默认的 `dump` 只导出数据模型覆盖的文档内容。需要保留 XML、关系、样式、嵌入媒体和其他部件时，使用 `--parts`。

~~~sh
./office-blood dump real.pptx --parts -o slides.jsonl
./office-blood replay slides.jsonl rebuilt.pptx
./office-blood validate rebuilt.pptx
~~~

UTF-8 XML 以 JSON 字符串存储，二进制数据以 Base64 存储。重新打包可能改变 ZIP 元数据和压缩方式。完整导出可能包含隐藏工作表、批注、作者信息和附件，分享前请检查内容。

### 批量编辑、Word 审阅与公式重算

以下命令使用 0.1.8 源码构建版。编辑会直接修改文件，请使用副本。

~~~sh
cp real.docx review.docx
./office-blood edit review.docx track on
./office-blood edit review.docx revise 'p[1]' Alice 'Revised paragraph'
./office-blood edit review.docx comment 'p[1]' Bob 'Please verify this statement.'
./office-blood edit review.docx track off
./office-blood batch review.docx --commands '[{"command":"set","path":"/p[3]","props":{"text":"Next topic"}}]'
cp formula.xlsx calculations.xlsx
./office-blood batch calculations.xlsx --commands '[{"command":"set","path":"/公式/A1","props":{"value":"8"}}]'
./office-blood recalc calculations.xlsx
~~~

- `batch` 保留逐行脚本，也接受 `--input commands.json`、`--commands` 或标准输入。支持部分 OfficeCLI JSON 命令，包含 Word 的 `set/add/remove/move/swap`、Excel 的 `set/remove`、幻灯片标题 `set`。`/p[1]`、`/slide[1]/title` 从 1 开始，原生 `p[0]`、`slide[0].title` 从 0 开始。单元格使用 `/工作表名/A1` 或 `A1` 加数字 `sheet`。一个命令失败即放弃此次批处理。支持段落加粗、PPT 文本形状新增、文字和加粗修改及删除。形状按 XML 中 p:sp 的顺序计数。尚未兼容所有 OfficeCLI 命令或属性。
- `track` 设置 Word 交互编辑的修订开关。`set` 直接替换，`revise` 写入文本修订并保留分离的图片和书签。`accept` 和 `reject` 接受段落路径或 `all`，仅处理主文档文本修订。复杂嵌套修订、域和混合图文片段仍有限制。`comment` 创建段落批注，`reply`、`resolve`、`reopen` 使用 `office-blood comments FILE` 返回的批注 ID。
- Word 预览支持继承样式、罗马编号、混合多级占位符（如 `%1.%2`）和部分编号重启规则。
- `recalc` 忽略已有缓存并按依赖关系刷新受支持的普通公式，保留公式和无关部件。支持算术、跨表引用和部分函数。检测到循环或无法求值时不写盘。支持常规 A1 共享公式的相对与绝对引用，并增加 SUMSQ、DEVSQ、VAR、VARP、STDEV、STDEVP。数组公式、外部工作簿和完整 Excel 语义不在支持范围内。读取和普通编辑仍沿用原有缓存。支持显式矩形区域上的 COUNTIF、SUMIF、AVERAGEIF、COUNTIFS、SUMIFS、AVERAGEIFS、MINIFS、MAXIFS，文本条件支持 `*`、`?` 和 `~` 转义。
- MCP 提供 `batch_edit`（`commands` 为 JSON 数组字符串）、`revise_paragraph`、`comment_paragraph`（均传 `file,target,author,text`）、`recalculate_workbook` 和 `validate_schema`（传 `file`）。

~~~sh
./office-blood edit review.docx accept 'p[1]'
./office-blood comments review.docx
# 将 10 替换为上方显示的批注 ID。
./office-blood edit review.docx reply 10 Alice 'Checked'
./office-blood edit review.docx resolve 10
./office-blood edit review.docx reopen 10
cp real.pptx slides.pptx
./office-blood batch slides.pptx --commands '[{"command":"add","parent":"/slide[1]","type":"shape","props":{"text":"Summary","x":"2cm","y":"3cm","bold":true}}]'
~~~

### Open XML 架构校验

`validate` 检查文档包结构，`validate --schema` 和 MCP `validate_schema` 进一步使用 Blood 原生校验器检查子元素顺序、必填属性、部分类型、重复 ID 和内部关系目标。架构数据随可执行文件分发，运行时无需 .NET、Python 或网络。诊断包含部件路径与字节位置。

[原生校验复测](bench/results/schema.json)包含 3 份正常样本和 24 份单项错误样本。两款工具均接受正常样本，Blood 拒绝全部 24 份错误样本，OfficeCLI 拒绝 18 份。[98 份外部文件](bench/field/schema-results.json)中双方均通过 80 份，均报告问题 18 份。判断一致不能证明架构和应用语义覆盖完整。[规则与限制](tools/openxml)

~~~sh
./office-blood validate review.docx --schema
python3 bench/review.py ./office-blood --schema
~~~

`comments` 与 MCP `list_comments` 返回批注 ID、作者、文本、段落标识、父批注 ID 和解决状态。无批注时返回空数组。

### PDF → Markdown

~~~sh
./office-blood read bench/pdf/example.pdf -o report.md
./office-blood read bench/pdf/example.pdf -f text
./office-blood info bench/pdf/example.pdf
~~~

默认输出 Markdown，可显式指定 `-f markdown`。`info` 返回 JSON，含页数、尺寸、旋转角度和各页文本标记。解析在本地进程内执行，无需安装 PDFBlood。处理不可信文件时请在受限进程中运行。

### MCP 与 Agent

参见 [Agent 使用说明](skills/office-blood/SKILL.md)。MCP 返回内容字符串。以下为 `tools/call` 的参数示例。

~~~json
{"name":"read_document","arguments":{"file":"/data/report.pdf","format":"markdown"}}
~~~

~~~json
{"name":"document_info","arguments":{"file":"/data/report.pdf"}}
~~~

将 `./office-blood mcp` 作为 stdio 子进程运行。配置 MCP 客户端时，使用可执行文件的绝对路径，参数为 `["mcp"]`。服务端提供本地文件读写工具，其权限与运行进程相同。

## 格式支持与限制

| 格式 | 支持示例 | 已知限制 |
| --- | --- | --- |
| PDF | 只读，识别文本层、标题、链接和部分表格 | 无 OCR、密码参数或编辑功能。多栏顺序和复杂表格可能有误。 |
| DOCX | 段落、常用字符格式、列表、超链接、图片和合并单元格 | 样式继承和编号仅部分支持。复杂域、嵌套表格、浮动对象和分页可能与原文档不同。 |
| XLSX | 多工作表、常用数字格式、部分条件样式、A1 引用、区域和部分公式 | 保留现有公式缓存。修改输入后，依赖单元格的缓存可能过期。不支持外部工作簿和完整的 Excel 重算。 |
| PPTX | 幻灯片顺序、文本、表格、备注提取、图片、基本形状和占位符位置与尺寸 | 主题和版式仅部分支持。组合变换、裁剪和动画无法完整还原。 |

HTML 用于预览。支持部分页眉页脚、脚注、批注、组合变换及柱状图、条形图、折线图和饼图。多系列图表可能分开显示，SmartArt 和矢量图形可能缺失。Excel 图片和图表显示在工作表下方。从文本新建文档支持的功能少于读取现有文档。结构校验通过并不保证文档符合全部 Open XML 架构约束。

## 验证

运行 `blood test` 执行 Blood 测试。可选的对照测试需要 Python 3.9 或更高版本，以及 OfficeCLI 可执行文件。已验证的对照版本为 OfficeCLI 1.0.169。

~~~sh
./bench/verify.sh /absolute/path/to/officecli
~~~

测试对照预期值和参考输出，检查选定的文本、数值、样式与编辑结果，并比较 `dump --parts` 和 `replay` 前后各部件解压后的内容。参见[集成测试样本](bench/integration)、[渲染示例](bench/previews)和[对照脚本](bench)。测试不衡量像素级还原度。

## 许可证

[Apache License 2.0](LICENSE)

分发二进制时请附带[PDFBlood MIT license](vendor/pdfblood/LICENSE) · [Third-party notices](vendor/pdfblood/THIRD_PARTY.md)

[Open XML schema metadata · MIT](tools/openxml/LICENSE)
