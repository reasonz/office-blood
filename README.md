# office-blood

English · [简体中文](README.zh-CN.md)

A command-line tool and stdio MCP server written in [Blood](https://github.com/anomalyco/blood) for working with DOCX, XLSX and PPTX files. It reads and writes Office Open XML packages directly. Microsoft Office and LibreOffice are not required at runtime. Embedded [PDFBlood](vendor/pdfblood) converts PDFs with a text layer to Markdown or plain text.

This is an independent project. It uses [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) as a reference in selected integration tests. Commands, selectors and output formats differ.

## Size, performance and fidelity

**The 0.1.6 source build is 4.87 MB** on macOS arm64 including PDFBlood and native schema tables, compared with 34.03 MB for OfficeCLI 1.0.169 and 1.22 MB for [office-blood 0.1.3](bench/results/README.md). Timings cover Office workloads only. [0.1.4 baseline](bench/results/0.1.4.md)

### Command latency

Median elapsed time on an Apple M4 running macOS 27.2.1. Each tool ran once on a fresh copy, then 20 times on the same path. Only the latter 20 runs count toward the median. Each call starts a CLI process. OfficeCLI can reuse its resident process.

| Workload | office-blood 0.1.6 | OfficeCLI 1.0.169 | Speedup |
| --- | ---: | ---: | ---: |
| DOCX text · 5 paragraphs | 3.98 ms | 137.46 ms | 34.5× |
| DOCX text · 5,001 paragraphs | 10.75 ms | 165.68 ms | 15.4× |
| XLSX values · 20,010 cells | 15.45 ms | 160.88 ms | 10.4× |
| PPTX text · 100 slides | 4.42 ms | 146.70 ms | 33.2× |
| DOCX to HTML · 5 paragraphs | 4.20 ms | 148.24 ms | 35.3× |
| Replace first paragraph and save · 5 paragraphs | 11.07 ms | 480.12 ms | 43.4× |

Both tools read the same files. Output conventions differ. The HTML row measures generation only, excluding browser rendering. The edit row includes saving the file. [First-run timings, P95, raw samples and reproduction steps](bench/results/main.md)

### Output checks

**[54 external fixtures](bench/field)** produced 54 nonempty HTML previews with 0.1.6, 53 with 0.1.5 and 53 with OfficeCLI. On the 53 previews shared by 0.1.6 and OfficeCLI, source text matches were 10,018/10,018 and 9,996/10,018. The three builds passed 27, 21 and 23 of 27 targeted checks respectively. These development checks measure selected text, markup and style features. They do not measure pixel fidelity.

0.1.6 adds Word run shading and capitalization, spreadsheet bold, indentation and vertical alignment, and slide baseline offsets and text decorations. A 50,000-row worksheet that exceeded the 45-second timeout in 0.1.5 now renders all 50,000 two-column spans.

The formula evaluator adds ROUNDUP, ROUNDDOWN, TRUNC, SIGN, QUOTIENT and scientific notation. In [42 isolated calculations](bench/field/scalar.json) covering 11 functions, all results matched numeric caches from a public workbook. The test substitutes numeric inputs and excludes errors, ranges and nested expressions.

- **Text and values.** Both tools matched the source XML on the four read fixtures after removing labels. These included 5,001 Word paragraphs, 20,010 Excel cells and 400 text paragraphs across 100 slides.
- **Editing and rendering.** Five integration fixtures passed checks for selected features such as merged cells, date and currency formats, cross-sheet references, images and chart data. Edits preserved the contents of all unrelated package parts in those files.
- **Package round trips.** With `dump --parts` and `replay`, all **794 uncompressed entries across 30 files** matched the originals byte for byte. This measures package content preservation, not visual equivalence.

These archived screenshots show version 0.1.3. The same [presentation](bench/integration/review.pptx) rendered in Chrome at 800 × 650 shows one difference. office-blood labels the bars directly. OfficeCLI uses an axis and gridlines.

| office-blood | OfficeCLI |
| --- | --- |
| ![Slide with labeled bars](bench/previews/review.png) | ![Slide with an axis and gridlines](bench/previews/ref-review.png) |

[Word preview](bench/previews/report.png) · [Excel preview](bench/previews/formats.png) · [All comparison fixtures](bench/integration) · [Known limitations](#format-support-and-limits)

## Install

| Platform | 0.1.6 |
| --- | --- |
| macOS · Apple Silicon | [macOS ARM64](https://github.com/reasonz/office-blood/releases/download/v0.1.6/office-blood-0.1.6-macos-arm64.tar.gz) |
| Linux · x86-64 | [Linux x64](https://github.com/reasonz/office-blood/releases/download/v0.1.6/office-blood-0.1.6-linux-x64.tar.gz) |
| Windows · x86-64 | [Windows x64](https://github.com/reasonz/office-blood/releases/download/v0.1.6/office-blood-0.1.6-windows-x64.zip) |

Download the archive for your platform, verify it against [SHA256SUMS.txt](https://github.com/reasonz/office-blood/releases/download/v0.1.6/SHA256SUMS.txt) and extract it. From the extracted directory, run `./office-blood --version` or `.\office-blood.exe --version` in Windows PowerShell. The macOS build is not notarized by Apple.

## Build from source

The build was tested with Blood 0.0.26 on macOS arm64. The repository includes a dependency lockfile and the fixtures used by the tests.

~~~sh
git clone https://github.com/reasonz/office-blood.git
cd office-blood
blood toolchain install 0.0.26
blood --version  # 0.0.26
blood check
blood test
blood build office_blood.main --release --opt=z --lto=full -o office-blood
~~~

## Usage

These examples run from the repository root. Quote selectors containing brackets to prevent shell expansion.

~~~sh
./office-blood read real.docx -f markdown
./office-blood read real.xlsx -f tsv
./office-blood read real.pptx -f html -o slides.html
./office-blood get real.xlsx B2
./office-blood query real.docx 'p[0]'
./office-blood validate real.docx
~~~

Paragraphs, slides and sheet indexes start at zero. Spreadsheet addresses use A1 notation. The first sheet is selected by default. Use `--help` on a subcommand for its arguments.

**Editing changes the input file.** Work on a copy when the original must be preserved. The following example creates a document, changes the second paragraph and prints the result.

~~~sh
printf '# Notes\nDraft\n' > notes.md
./office-blood create docx notes.docx notes.md
./office-blood edit notes.docx set 'p[1]' 'Reviewed'
./office-blood read notes.docx
~~~

| Task | Commands |
| --- | --- |
| Extract text, Markdown, HTML or spreadsheet TSV | `read` |
| Inspect structure, addresses and matching elements | `info`, `get`, `query` |
| Create from simple Markdown, TSV, CSV or slide text | `create` |
| Modify elements, apply an edit script or fill placeholders | `edit`, `batch`, `merge` |
| Export JSON Lines and rebuild a document | `dump`, `replay` |
| Inspect or replace an individual package part | `raw`, `raw-set` |
| Check ZIP integrity, required parts, XML syntax and content types | `validate` |

### Round trips

The default `dump` output represents selected document content. It omits features outside the data model. Use `--parts` to retain XML, relationships, styles, embedded media and other package entries.

~~~sh
./office-blood dump real.pptx --parts -o slides.jsonl
./office-blood replay slides.jsonl rebuilt.pptx
./office-blood validate rebuilt.pptx
~~~

UTF-8 XML is stored as JSON strings and binary data as Base64. Repacking can change ZIP metadata and compression. A full export can contain hidden sheets, comments, author metadata and attachments. Review it before sharing.

### Batch editing, Word review and formula recalculation

These examples use the 0.1.6 source build. Work on copies because edits change the input files.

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

- `batch` accepts line scripts, `--input commands.json`, `--commands` or stdin. The OfficeCLI JSON subset includes Word `set/add/remove/move/swap`, Excel `set/remove` and slide title `set`. Use one-based `/p[1]` and `/slide[1]/title` or native zero-based `p[0]` and `slide[0].title`. Address cells with `/Sheet name/A1` or `A1` and a numeric `sheet`. Failed operations abort the batch before saving. The batch editor also supports paragraph bold, adding text shapes, updating text or bold and removing shapes. Shape indexes follow p:sp XML order. Other OfficeCLI commands and properties may be unsupported.
- `track` controls tracking in Word. `set` edits directly. `revise` records text changes while retaining separate drawings and bookmarks. `accept` and `reject` take a paragraph path or `all` and apply to text revisions in the main document. Nested revisions, fields and mixed object/text runs remain limited. `comment` anchors a paragraph comment. Use the ID from `office-blood comments FILE` for `reply`, `resolve` and `reopen`.
- Word previews support inherited styles, Roman numbering, mixed multilevel labels such as `%1.%2` and selected restart rules.
- `recalc` bypasses caches and updates supported ordinary formulas in dependency order, preserving formulas and unrelated parts. It covers arithmetic, cross-sheet references and selected functions. Detected cycles or evaluation failures abort the save. Shared A1 formulas support relative and absolute references. Statistical functions include SUMSQ, DEVSQ, VAR, VARP, STDEV and STDEVP. Array formulas, external workbooks and full Excel semantics are unsupported. Ordinary reads and edits still use existing caches. COUNTIF, SUMIF and AVERAGEIF accept explicit rectangular ranges with simple criteria. Wildcards are unsupported.
- MCP exposes `batch_edit` (pass `commands` as a JSON array string), `revise_paragraph` and `comment_paragraph` (pass `file,target,author,text`), `recalculate_workbook` and `validate_schema` (pass `file`).

~~~sh
./office-blood edit review.docx accept 'p[1]'
./office-blood comments review.docx
# Replace 10 with the comment ID shown above.
./office-blood edit review.docx reply 10 Alice 'Checked'
./office-blood edit review.docx resolve 10
./office-blood edit review.docx reopen 10
cp real.pptx slides.pptx
./office-blood batch slides.pptx --commands '[{"command":"add","parent":"/slide[1]","type":"shape","props":{"text":"Summary","x":"2cm","y":"3cm","bold":true}}]'
~~~

### Open XML schema validation

`validate` checks package structure. `validate --schema` and MCP `validate_schema` use native Blood code for content order, required attributes, selected types, duplicate IDs and internal relationship targets. Schema data ships in the executable. No .NET, Python or network access is required at runtime. Diagnostics include part paths and byte offsets.

Both tools accepted 3 controls and rejected 14 single-fault files in the [targeted tests](bench/results/schema.json). This does not establish full schema compatibility. Version-specific rules, extensions, facets and application semantics remain incomplete. See [rule provenance and limits](tools/openxml) and [external document comparisons](bench/field). On the external development set, the tools agreed on 44 passes and 9 failures. Only the native tool returned a verdict for the deep table within 45 seconds.

~~~sh
./office-blood validate review.docx --schema
python3 bench/review.py ./office-blood --schema
~~~

`comments` and MCP `list_comments` return IDs, authors, text, paragraph identifiers, parent IDs and resolution status. Documents without comments return an empty array.

### PDF → Markdown

~~~sh
./office-blood read bench/pdf/example.pdf -o report.md
./office-blood read bench/pdf/example.pdf -f text
./office-blood info bench/pdf/example.pdf
~~~

PDF defaults to Markdown. Use `-f markdown` to select it explicitly. `info` returns JSON with page count, dimensions, rotation and per-page text flags. Conversion runs locally in-process without a separate PDFBlood installation. Use a sandbox with resource limits for untrusted files.

### MCP and agents

See the [agent instructions](skills/office-blood/SKILL.md). MCP returns content as text. Example `tools/call` parameters follow.

~~~json
{"name":"read_document","arguments":{"file":"/data/report.pdf","format":"markdown"}}
~~~

~~~json
{"name":"document_info","arguments":{"file":"/data/report.pdf"}}
~~~

Run `./office-blood mcp` as a stdio subprocess. Configure the MCP client with an absolute path to the executable and `["mcp"]` as its arguments. The server exposes tools that can read and modify local files with the permissions of the running process.

## Format support and limits

| Format | Supported examples | Limitations |
| --- | --- | --- |
| PDF | Read-only text extraction, headings, links and selected tables | No OCR, password option or edits. Reading order and complex tables may differ. |
| DOCX | Paragraphs, common character formatting, lists, hyperlinks, images and merged cells | Partial style inheritance and numbering. Complex fields, nested tables, floating objects and pagination may differ. |
| XLSX | Multiple sheets, common number formats, selected conditional styles, A1 references, ranges and a subset of formulas | Existing cached values are retained. Changes to inputs may leave dependent caches stale. External workbooks and full Excel recalculation are unsupported. |
| PPTX | Slide order, text, tables, notes extraction, images, basic shapes and placeholder geometry | Partial theme and layout support. Group transforms, cropping and animations are not fully reproduced. |

HTML is a preview. Previews include selected headers, footnotes, cell comments, group transforms, column, bar, line and pie charts. Series may render separately. SmartArt and vector graphics can be incomplete. Excel drawings appear below the sheet. Creating a document from text supports fewer features than reading an existing package. Structural validation does not establish full Open XML schema conformance.

## Verification

Run `blood test` for the Blood tests. The optional comparison suite requires Python 3.9+ and an OfficeCLI executable. It was tested with OfficeCLI 1.0.169.

~~~sh
./bench/verify.sh /absolute/path/to/officecli
~~~

The suite checks selected text, values, styles and edits against expected results and reference output. It also compares uncompressed package entries after `dump --parts` and `replay`. See [integration fixtures](bench/integration), [rendered examples](bench/previews) and the [comparison scripts](bench). These checks do not measure pixel-level fidelity.

## License

[Apache License 2.0](LICENSE)

Distribute binaries with the [PDFBlood MIT license](vendor/pdfblood/LICENSE) · [Third-party notices](vendor/pdfblood/THIRD_PARTY.md)

[Open XML schema metadata · MIT](tools/openxml/LICENSE)
