# office-blood

[English](README.md) · 简体中文

使用 [Blood](https://github.com/anomalyco/blood) 编写的命令行工具和 stdio MCP 服务端，用于处理 DOCX、XLSX 和 PPTX 文件。程序直接读写 Office Open XML 文档包，运行时无需安装 Microsoft Office 或 LibreOffice。

本项目独立开发，部分集成测试使用 [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) 作为对照。两者的命令、选择器和输出格式存在差异。

## 体积、性能与输出效果

**0.1.3 的 macOS arm64 可执行文件为 1.22 MB**，相较 OfficeCLI 1.0.169 的 34.03 MB，体积减少 96.4%。包含文档和许可证的[发布压缩包](https://github.com/reasonz/office-blood/releases/download/v0.1.3/office-blood-0.1.3-macos-arm64.tar.gz)为 680 KiB。

### 命令耗时

测试环境为 Apple M4、macOS 27.2.1。每款工具先在独立副本上运行一次，再对同一路径运行 20 次。下表取后 20 次的中位数。每次调用均启动新的 CLI 进程，允许 OfficeCLI 复用常驻进程。

| 测试任务 | office-blood 0.1.3 | OfficeCLI 1.0.169 | 加速倍数 |
| --- | ---: | ---: | ---: |
| DOCX 文本 · 5 段 | 3.67 ms | 127.17 ms | 34.6× |
| DOCX 文本 · 5,001 段 | 9.19 ms | 149.30 ms | 16.3× |
| XLSX 取值 · 20,010 格 | 13.89 ms | 154.21 ms | 11.1× |
| PPTX 文本 · 100 页 | 3.85 ms | 131.53 ms | 34.1× |
| DOCX 转 HTML · 5 段 | 3.92 ms | 137.53 ms | 35.1× |
| 替换首段并写盘 · 5 段 | 11.82 ms | 457.50 ms | 38.7× |

双方使用相同的源文件，输出格式有所不同。HTML 一项仅计生成耗时，不含浏览器绘制。编辑耗时包含写盘。[首次耗时、P95、原始数据与复测方法](bench/results/README.md)

### 输出验证

- **文本与数值**。去除标签后，两款工具在四份读取样本上的结果均与源 XML 一致。其中包括 Word 的 5,001 段、Excel 的 20,010 个单元格，以及 PPT 的 100 页共 400 段文字。
- **编辑与渲染**。5 份综合样本通过了指定项目的检查，涵盖合并单元格、日期与货币格式、跨表引用、图片和图表数据等。编辑后，目标部件以外的内容均保持不变。
- **文档回放**。使用 `dump --parts` 和 `replay` 重建 30 份文件后，**794 个部件的解压内容均与原件逐字节一致**。这项结果验证了文档包内容的保留情况，不能推导出视觉效果完全一致。

下图展示[同一份演示文稿](bench/integration/review.pptx)在 Chrome 800 × 650 视口中的实际效果。office-blood 直接标注柱状图数值，OfficeCLI 使用坐标轴和网格线。

| office-blood | OfficeCLI |
| --- | --- |
| ![带数值标签的幻灯片](bench/previews/review.png) | ![带坐标轴和网格线的幻灯片](bench/previews/ref-review.png) |

[Word 预览](bench/previews/report.png) · [Excel 预览](bench/previews/formats.png) · [综合对照样本](bench/integration) · [已知限制](#格式支持与限制)

## 安装

[0.1.3 发布页](https://github.com/reasonz/office-blood/releases/tag/v0.1.3) 提供适用于 Apple Silicon 的 macOS arm64 构建。将压缩包和校验文件下载到同一目录后执行以下命令。

~~~sh
shasum -a 256 -c SHA256SUMS
tar -xzf office-blood-0.1.3-macos-arm64.tar.gz
./office-blood-0.1.3-macos-arm64/office-blood --help
~~~

可执行文件采用临时签名（ad hoc），未经 Apple 公证。此版本未验证其他平台。

## 从源码构建

项目在 macOS arm64 上使用 Blood 0.0.25 完成构建验证。仓库包含依赖锁文件和测试所需的样本。

~~~sh
git clone https://github.com/reasonz/office-blood.git
cd office-blood
git checkout v0.1.3
blood check
blood test
blood build --release --opt=z --lto=full -o office-blood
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

### MCP

将 `./office-blood mcp` 作为 stdio 子进程运行。配置 MCP 客户端时，使用可执行文件的绝对路径，参数为 `["mcp"]`。服务端提供本地文件读写工具，其权限与运行进程相同。

## 格式支持与限制

| 格式 | 支持示例 | 已知限制 |
| --- | --- | --- |
| DOCX | 段落、常用字符格式、列表、超链接、图片和合并单元格 | 样式继承和编号仅部分支持。复杂域、嵌套表格、浮动对象和分页可能与原文档不同。 |
| XLSX | 多工作表、常用数字格式、部分条件样式、A1 引用、区域和部分公式 | 保留现有公式缓存。修改输入后，依赖单元格的缓存可能过期。不支持外部工作簿和完整的 Excel 重算。 |
| PPTX | 幻灯片顺序、文本、表格、备注提取、图片、基本形状和占位符位置与尺寸 | 主题和版式仅部分支持。组合变换、裁剪和动画无法完整还原。 |

HTML 用于预览。柱状图支持部分数据来源。Excel 图片和图表显示在工作表下方。从文本新建文档支持的功能少于读取现有文档。结构校验通过并不保证文档符合全部 Open XML 架构约束。

## 验证

运行 `blood test` 执行 Blood 测试。可选的对照测试需要 Python 3.9 或更高版本，以及 OfficeCLI 可执行文件。已验证的对照版本为 OfficeCLI 1.0.169。

~~~sh
./bench/verify.sh /absolute/path/to/officecli
~~~

测试对照预期值和参考输出，检查选定的文本、数值、样式与编辑结果，并比较 `dump --parts` 和 `replay` 前后各部件解压后的内容。参见[集成测试样本](bench/integration)、[渲染示例](bench/previews)和[对照脚本](bench)。测试不衡量像素级还原度。

## 许可证

[Apache License 2.0](LICENSE)
