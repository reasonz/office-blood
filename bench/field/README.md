# Office preview and validation tests / Office 预览及校验测试

The [manifest](manifest.tsv) pins 72 public [Apache POI fixtures](https://github.com/apache/poi/tree/03550aa15dccae910fde11a45585cf3112892c58/test-data) by size and Git blob ID, 24 per format. This is a development set. The final 18 entries were added for 0.1.7 and used to tune the renderer. The external files and their previews remain local.

共 72 份外部开发样本，三类各 24 份。最后 18 份是本次新增的视觉测试集，参与了渲染调试，未作独立盲测。下载及生成的外部文档与截图仅保留在本地。

## Visual comparison / 视觉对比

| Format / 格式 | n | 0.1.6 | 0.1.7 | OfficeCLI 1.0.169 |
| --- | ---: | ---: | ---: | ---: |
| Word | 6 | 7.79 | 7.46 | 7.04 |
| Excel | 5 | 13.81 | 11.85 | 13.09 |
| PowerPoint | 6 | 64.89 | 10.48 | 12.76 |

[Per-file scores / 逐文件分数](visual/scores.json) · [Screenshot script / 复测脚本](visual.py)

Reference pages came from LibreOffice 26.2.6.3 PDF export on macOS arm64, rasterized at 96 dpi by PyMuPDF. Chrome 160.0.8195.45 rendered the HTML with scripts and external requests disabled. The viewport is at least 1280 × 1000. The script starts at the first page, sheet or slide element. Spreadsheets use the new page container for 0.1.7 and the first table for the two older rendering paths. Slide canvases scale to the reference dimensions. Other captures keep CSS pixels and crop or pad to the first PDF page. The first visible worksheet and the first printed sheet may differ.

Each image is box-resampled to 256 × 256. The score is mean absolute RGB channel difference on a 0–255 scale, averaged equally across comparable documents per format. Lower is closer to this reference. Blank space can dominate, and the metric can reward missing content. This is neither a perceptual similarity percentage nor a comparison to Microsoft Office. It does not assess pagination, animations or other pages. OfficeCLI failed to emit HTML for SimpleScatterChart.xlsx, recorded as null and excluded from the paired means. The three project-owned examples below are separate and excluded from those averages.

参照为 LibreOffice 导出的 PDF 首页，按 96 dpi 栅格化。Chrome 禁用脚本与外部请求，按首个页面、工作表或幻灯片定位。Excel 新版从页面容器开始，另外两版从首张表格开始，首个显示表与首个打印表可能不同。幻灯片缩放至参照尺寸，其他格式按 CSS 像素裁剪或补白。统一用方框滤波缩到 256 × 256，计算 RGB 三通道绝对差的均值，再按格式对文档等权平均。范围为 0 至 255，越低越接近参照。空白或缺失内容可能让误差偏低，结果不能换算为视觉还原率，也未验证后续分页、动画或与微软 Office 的一致性。OfficeCLI 未能生成 SimpleScatterChart.xlsx 的 HTML，该项记为空值，未进入配对均值。

### Observations / 观察

- In placeholder-layout-color.pptx the black master background and cyan title are visible again. The slide still differs in font metrics. The large improvement in this case heavily influences the PPTX mean.
- WithGIF.docx now places the floating image over its paragraph. form_footnotes.docx and copy-slide-demo.pptx have higher errors than 0.1.6. Form row spacing and title placement remain visible issues.
- The dashboard below illustrates chart anchoring. Native chart axes, shadows, textures and series labels can still differ from the reference.

母版黑底青字和浮动图片位置得到修复。黑底案例对 PPT 平均值影响较大。脚注表单与复制幻灯片示例的误差高于 0.1.6。表单行间距、标题定位、图表坐标轴、阴影和纹理仍会出现差异。

### Repository examples / 项目自带示例

These three contact sheets show LibreOffice, 0.1.6, 0.1.7 and OfficeCLI from left to right. They are excluded from the external averages.

下图从左至右为 LibreOffice、0.1.6、0.1.7 和 OfficeCLI，均未计入上表。

![Word](visual/report.docx.png)
![Excel](visual/dashboard.xlsx.png)
![PowerPoint](visual/review.pptx.png)

## Coverage / 覆盖情况

| Check | 0.1.6 | 0.1.7 | OfficeCLI |
| --- | ---: | ---: | ---: |
| Nonempty HTML | 72/72 | 72/72 | 70/72 |
| DOCX literals excluding deep-table-cell | 7123/7123 | 7123/7123 | 7122/7123 |
| deep-table-cell.docx | 5000/5000 | 5000/5000 | exit 1 |
| XLSX literals | 6928/6928 | 6928/6928 | 6907/6928 |
| PPTX literals | 1093/1093 | 1093/1093 | 1090/1093 |
| Targeted markup probes | 27/27 | 27/27 | 23/27 |

[audit.py](audit.py) checks distinct source strings of four or more non-whitespace characters per file against HTML text, excluding scripts, styles, head and template elements. Numbers, placement and order are outside this measure. [Results](results.json) include substring and representation-specific probes. 文本与标记检查按文档去重，取去空白后至少四个字符的片段，不能验证数字、位置、顺序或视觉一致性。

## Calculation and validation / 公式与校验

[Formula replay](formulas.py) extracts numeric single-function expressions from the first sheet of FormulaEvalTestData_Copy.xlsx, substitutes numeric references and writes a fresh workbook. All [108 cases](scalar.json) across 29 functions matched cached results within absolute or relative tolerance 1e-12. This is independent of OfficeCLI and excludes ranges, nested expressions, text, errors and unsupported functions.

公式复测将源工作表的数值引用代入独立工作簿，覆盖 29 个函数，108 项均符合绝对或相对误差 1e-12 的要求。该项未对比 OfficeCLI，未覆盖区域、嵌套、文本、错误值和未支持的函数。

[Schema cases](../results/schema.json) include 3 controls and 19 mutations. Both tools accepted all controls. Blood rejected all mutations. OfficeCLI accepted three mutations involving a workbook with no visible sheets, a column beyond XFD and duplicate shape IDs in a slide. These checks include application rules beyond XML grammar. On the [external corpus](schema-results.json), both accepted 56 and flagged 15 files. Only Blood returned a verdict for deep-table-cell.docx within 45 seconds. Agreement does not establish correctness. See [implementation limits](../../tools/openxml).

两款工具均接受 3 份正常样本。Blood 拒绝 19 份单项错误样本，OfficeCLI 接受其中的工作表全部隐藏、列号越界和单页形状 ID 重复三例。此处包含应用语义规则。外部样本中双方均通过 56 份，均报告问题 15 份。深层表格在 45 秒内仅 Blood 返回结论。判断一致不能证明校验完整。

## Reproduction / 复测

Run in an isolated environment with Chrome, LibreOffice, Python, curl and all three executables. Set SOFFICE to the LibreOffice executable if needed. From the repository root run the following commands.

~~~sh
python3 -m pip install Pillow numpy pymupdf==1.24.14 playwright==1.48.0
python3 bench/field/fetch.py
python3 bench/field/render.py /path/to/0.1.6/office-blood old16
python3 bench/field/render.py ./office-blood new17
python3 bench/field/render.py /path/to/officecli officecli
python3 bench/field/audit.py old16 new17 officecli
python3 bench/field/visual.py reference
python3 bench/field/visual.py old16 /path/to/0.1.6/office-blood
python3 bench/field/visual.py new17 ./office-blood
python3 bench/field/visual.py officecli /path/to/officecli
python3 bench/field/visual.py report
python3 bench/field/formulas.py ./office-blood
python3 bench/schema.py ./office-blood /path/to/officecli
python3 bench/field/validate.py ./office-blood /path/to/officecli
~~~
