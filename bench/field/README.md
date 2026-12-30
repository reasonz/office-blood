# Office preview and validation tests / Office 预览及校验测试

The [manifest](manifest.tsv) pins 98 public [Apache POI fixtures](https://github.com/apache/poi/tree/03550aa15dccae910fde11a45585cf3112892c58/test-data) by size and Git blob ID (44 DOCX, 27 XLSX, 27 PPTX). The documents and screenshots remain local. These are development fixtures, including stress cases. 98 份开发样本含压力测试文件，文档与截图仅在本地保存。

## 0.1.8
**Multi-page visual comparison.** We captured all 135 LibreOffice PDF pages from 26 additional Apache POI fixtures and two previous regressions. Scores are mean absolute RGB differences after resizing to 256 × 256. Lower is closer. Only matching page indices available from all three renderers contribute to the means.

| Format / 格式 | Reference / 参考页 | Paired / 配对页 | 0.1.7 | 0.1.8 | OfficeCLI 1.0.169 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Word | 96 | 69 | 21.29 | 17.29 | 13.94 |
| Excel | 9 | 8 | 4.29 | 4.29 | 4.77 |
| PowerPoint | 30 | 30 | 64.95 | 17.45 | 50.56 |

Word previews now paginate in browsers with JavaScript enabled. They handle explicit breaks, long table rows and repeating headers. Compared with the reference, Word page shortfalls fell from 27 to 9 and excess pages from 3 to 0. Word still trails OfficeCLI on paired pages. The footnote form now occupies two pages, with errors of 21.80 and 21.26 (previously 24.48 and 26.43). Its first page still exceeds the 0.1.6 error of 21.33. The title slide improved from 2.89 to 1.36.

The old continuous Word preview and worksheets are measured in page-height strips. Blank space can mask omissions. These are development samples with no Microsoft Office reference. [Method, page counts and exceptions](bench/field) · [Per-page measurements](bench/field/pages.json)

On [98 external files](bench/field/results.json), office-blood produced 98 nonempty HTML outputs and OfficeCLI produced 96. [108 isolated numeric calculations](bench/field/scalar.json) across 29 functions matched cached values. [Six conditional formula tests](bench/field/criteria.py) also passed. These checks cover a subset of Excel.

**逐页视觉对比**覆盖新增的 26 份 Apache POI 公开样本和上版退步的两份样本。以 LibreOffice 导出的全部 135 页 PDF 为参照，将截图缩至 256 × 256 后计算 RGB 平均绝对误差，越低越接近参照。均值只统计三个程序均有输出的同序号页面。

| Format / 格式 | Reference / 参考页 | Paired / 配对页 | 0.1.7 | 0.1.8 | OfficeCLI 1.0.169 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Word | 96 | 69 | 21.29 | 17.29 | 13.94 |
| Excel | 9 | 8 | 4.29 | 4.29 | 4.77 |
| PowerPoint | 30 | 30 | 64.95 | 17.45 | 50.56 |

启用 JavaScript 后，浏览器可对 Word 预览分页，处理显式分页符、超长表格行和重复页眉。按文档分别统计，Word 比参照少出的页数从 27 降至 9，多出的页数从 3 降至 0。配对页误差仍高于 OfficeCLI。脚注表单恢复为两页，两页误差由 24.48、26.43 降至 21.80、21.26，首页仍略高于 0.1.6 的 21.33。标题幻灯片误差从 2.89 降至 1.36。

旧版 Word 连续预览和工作表按参考页高度切片。空白可能掩盖内容缺失。这批开发样本没有使用微软 Office 作为参照。[方法、页数及例外](bench/field) · [逐页数据](bench/field/pages.json)

[98 份外部文档](bench/field/results.json)中，office-blood 生成 98 份非空 HTML，OfficeCLI 生成 96 份。[29 个函数的 108 项独立数值计算](bench/field/scalar.json)与缓存值一致，[6 项条件公式测试](bench/field/criteria.py)通过。测试仅覆盖部分 Excel 功能。

### Page coverage / 页数覆盖

Each cell reports shortfall / surplus summed separately per file. 每格按文件分别累加少出和多出的页数，不能据此判断内容丢失。

| Type | 0.1.7 | 0.1.8 | OfficeCLI |
| --- | ---: | ---: | ---: |
| DOCX | 27 / 3 | 9 / 0 | 18 / 5 |
| XLSX | 0 / 6 | 0 / 6 | 1 / 1 |
| PPTX | 0 / 0 | 0 / 0 | 0 / 0 |

[Capture script](pages.py) uses Chrome 160.0.8195.45 on macOS arm64 with scripts enabled and network requests blocked. LibreOffice 26.2.6.3 PDF pages are rasterized at 96 dpi. Slides scale to the first PDF page size. Other captures use CSS pixels, with cropping or white padding. Each paired page counts equally. Null scores indicate a missing reference or output. Different page breaks can shift all later comparisons. The 52-page bug59058.docx renders in 47 pages. The recovered gradient on 45545_Comment.pptx heavily affects the slide average. Font sizes, chart series and table spacing still differ.

Chrome 启用脚本以执行分页，阻止外部请求。PDF 按 96 dpi 栅格化。幻灯片缩放至参考首页尺寸，其他预览按 CSS 像素裁剪或补白。每个配对页等权，缺参照或缺输出时记为空值。错页会影响后续对照。bug59058.docx 的 52 页仍排成 47 页。45545_Comment.pptx 的渐变背景还原对 PPT 均值影响较大，字号、图表系列和表格间距仍有偏差。

[audit.py](audit.py) checks source literals of at least four non-space characters in HTML. Word matched 14,469/14,470, Excel 6,949/6,949 and slides 1,181/1,181. 此项仅检查静态 HTML 中的文本片段，不能验证布局。

## Calculation and validation / 公式与校验

[Formula replay](formulas.py) extracts numeric single-function expressions from the first sheet of FormulaEvalTestData_Copy.xlsx, substitutes numeric references and writes a fresh workbook. All [108 cases](scalar.json) across 29 functions matched cached results within absolute or relative tolerance 1e-12. This is independent of OfficeCLI and excludes ranges, nested expressions, text, errors and unsupported functions.

公式复测将源工作表的数值引用代入独立工作簿，覆盖 29 个函数，108 项均符合绝对或相对误差 1e-12 的要求。该项未对比 OfficeCLI，未覆盖区域、嵌套、文本、错误值和未支持的函数。

[Schema cases](../results/schema.json) cover three accepted controls and 24 mutations. Blood rejected 24 and OfficeCLI rejected 18. Both accepted 80 and flagged 18 [external files](schema-results.json). 一致性不能证明完整覆盖。详见[规则限制](../../tools/openxml)。

## Reproduction / 复测

Run in an isolated environment with Chrome, LibreOffice, Python, curl and all three executables. Set SOFFICE to the LibreOffice executable if needed. From the repository root run the following commands.

~~~sh
python3 -m pip install Pillow numpy pymupdf==1.24.14 playwright==1.48.0
python3 bench/field/fetch.py
python3 bench/field/render.py /path/to/0.1.7/office-blood prev17
python3 bench/field/render.py ./office-blood new18
python3 bench/field/render.py /path/to/officecli officecli
python3 bench/field/audit.py prev17 new18 officecli
for mode in export reference prev17 new18 officecli report; do
  python3 bench/field/pages.py "$mode"
done
python3 bench/field/criteria.py ./office-blood
python3 bench/field/formulas.py ./office-blood
python3 bench/schema.py ./office-blood /path/to/officecli
python3 bench/field/validate.py ./office-blood /path/to/officecli
~~~

[0.1.7 first-page report / 上版首页评测](https://github.com/reasonz/office-blood/blob/v0.1.7/bench/field/README.md)
