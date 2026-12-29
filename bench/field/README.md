# Office HTML regression checks / Office HTML 回归验证

54 public files from [Apache POI test-data](https://github.com/apache/poi/tree/03550aa15dccae910fde11a45585cf3112892c58/test-data), 18 per format. The [manifest](manifest.tsv) pins paths, sizes and Git blob IDs. Files include lecture and conference slides, tax and financial workbooks, focused regression fixtures and a depth stress case. The sample was selected for feature coverage and known problems in 0.1.3. No external documents or their generated previews are distributed here.

54 份公开样本来自 Apache POI，三类各 18 份，包含课程与会议演示、税率表、多工作表业务文件、专项回归样本和深度压力测试。样本针对功能覆盖及旧版已知问题挑选，结果不能外推到所有文档。仓库仅保留清单、脚本与[逐文件计数](results.json)。

The original 36 fixtures are joined by 18 more, including chart extensions, embedded video and a heavily merged sheet. Divino_Revelado.pptx was excluded before scoring because it was not a ZIP package and both readers failed. EmbeddedVideo.pptx replaced it.

新增 18 份样本，包含扩展图表、内嵌视频和大量合并单元格。Divino_Revelado.pptx 并非 ZIP 包，两款工具均无法读取，计分前换为 EmbeddedVideo.pptx。

| Check / 检查项 | 0.1.5 | 0.1.6 | OfficeCLI 1.0.169 |
| --- | ---: | ---: | ---: |
| Nonempty HTML / 非空 HTML | 53/54 | 54/54 | 53/54 |
| DOCX literals / 文本片段 (17 files) | 6946/6946 | 6946/6946 | 6945/6946 |
| XLSX literals (18) | 2157/2157 | 2157/2157 | 2137/2157 |
| PPTX literals (18) | 915/915 | 915/915 | 914/915 |
| deep-table-cell.docx | 5000/5000 | 5000/5000 | exit 1 |
| Targeted probes / 专项检查 | 21/27 | 27/27 | 23/27 |

The merged sheet has no eligible string literals. 0.1.5 timed out after 45 seconds. 0.1.6 produced 50,000 two-column spans and OfficeCLI produced 5,000. Six new checks cover these spans, bold, vertical alignment, uppercase, underline and a 30% baseline shift.

合并表没有符合条件的字符串。0.1.5 在 45 秒后超时，0.1.6 与 OfficeCLI 分别生成 50,000 和 5,000 个双列合并标记。新增六项检查覆盖合并、粗体、垂直对齐、大写、下划线和 30% 基线偏移。

[audit.py](audit.py) counts distinct source strings per file after whitespace removal, minimum four characters. It searches HTML text outside head, style, template and script. Sources are Word body, headers, footers and notes, slide text nodes, and shared or inline string values from visible sheets. Substring matches can count hidden, duplicated or misplaced text. Numbers, visual order, geometry, fonts and pixel fidelity are outside this measure. The 5,000-level file is separate because it dominates totals. The image-only header fixture has empty office-blood body text and is assessed by HTML image presence.

逐文件去空白、去重，取至少四字符的源文本，在 HTML 正文中按子串查找。Word 包括正文、页眉页脚和注释。Excel 只取可见工作表的共享或内联字符串。PPT 取幻灯片文本节点。命中可能包含隐藏、重复或位置错误的内容。深层表格单列，避免其主导总数。仅含页眉图片的文件在 office-blood 正文文本模式下为空，图片通过 HTML 检查。

The probes check presence of selected strings, image counts, SVG and CSS markers, including comments, dates, headers and chart labels. These can miss wrong placement, scales, colors, data series and layout. Some depend on a specific HTML representation. They are regression checks, not a visual quality ranking.

专项检查验证指定文字、图片数量、SVG 或 CSS 特征，部分依赖 HTML 的实现方式。无法判定位置、比例、颜色、全部数据系列或版式是否准确，不能当作视觉还原率排名。

## Reproduce / 复测

Use an isolated environment for external files. Run from the repository root with Python 3.9+, curl and the three binaries. Use the label officecli for the reference CLI. The downloaded files stay under dist/.

~~~sh
python3 bench/field/fetch.py
python3 bench/field/render.py /path/to/0.1.5/office-blood prior15
python3 bench/field/render.py ./office-blood new16
python3 bench/field/render.py /path/to/officecli officecli
python3 bench/field/audit.py prior15 new16 officecli
python3 bench/field/formulas.py ./office-blood
~~~

## Formula replay / 公式复测

[formulas.py](formulas.py) extracts selected single-function expressions from sheet1 of FormulaEvalTestData_Copy.xlsx, replaces scalar references with numeric values and writes the expressions to a separate workbook. All [42 results](scalar.json) matched cached numbers within absolute or relative tolerance 1e-12. No reference CLI was used for this check.

从工作簿第一张表选取单函数表达式，将标量引用替换为缓存数值，在独立工作簿中重算。42 项均符合绝对或相对误差 1e-12 的要求。此测试未对比 OfficeCLI，也不验证整本重算。

## Native schema checks / 原生架构校验

[Targeted cases](../results/schema.json) include three controls and 14 single-fault mutations on copies of the controls. Both CLIs accepted all three controls and rejected all fourteen mutations. The cases cover missing attributes, invalid values, misplaced and unknown children and repeated elements. See [the generator and comparison script](../schema.py).

[外部样本结果](schema-results.json)中，双方有明确结论的 53 份文件全部一致，44 份通过，9 份报告问题。另 1 份深层表格的 Blood 校验通过，对照程序在 45 秒内未返回有效结论。空值表示无结论。此数据衡量判断是否一致，不能视作准确率。该样本集用于排查和修复差异，并非独立盲测。

On the [external set](schema-results.json), the tools agreed on all 53 comparable verdicts, with 44 accepted and 9 flagged. For deep-table-cell.docx the native validator accepted the package and the reference did not deliver a verdict within 45 seconds. Null indicates no verdict. This suite informed fixes for directory entries, extension namespaces, fragment links and numeric bounds. Agreement on this development set does not measure general accuracy. The [native profile](../../tools/openxml) does not implement every semantic rule.

~~~sh
python3 bench/schema.py ./office-blood /path/to/officecli
python3 bench/field/validate.py ./office-blood /path/to/officecli
~~~
