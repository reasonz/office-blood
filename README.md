# office-blood

English · [简体中文](README.zh-CN.md)

A command-line tool and stdio MCP server written in [Blood](https://github.com/anomalyco/blood) for working with DOCX, XLSX and PPTX files. It reads and writes Office Open XML packages directly. Microsoft Office and LibreOffice are not required at runtime.

This is an independent project. It uses [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) as a reference in selected integration tests. Commands, selectors and output formats differ.

## Install

The [0.1.3 release](https://github.com/reasonz/office-blood/releases/tag/v0.1.3) includes a macOS arm64 build for Apple Silicon. Download the archive and its checksum file into the same directory, then run the following commands.

~~~sh
shasum -a 256 -c SHA256SUMS
tar -xzf office-blood-0.1.3-macos-arm64.tar.gz
./office-blood-0.1.3-macos-arm64/office-blood --help
~~~

The executable is ad hoc signed and has not been notarized by Apple. Other platforms have not been verified for this release.

## Build from source

The build was tested with Blood 0.0.25 on macOS arm64. The repository includes a dependency lockfile and the fixtures used by the tests.

~~~sh
git clone https://github.com/reasonz/office-blood.git
cd office-blood
git checkout v0.1.3
blood check
blood test
blood build --release --opt=z --lto=full -o office-blood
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

### MCP

Run `./office-blood mcp` as a stdio subprocess. Configure the MCP client with an absolute path to the executable and `["mcp"]` as its arguments. The server exposes tools that can read and modify local files with the permissions of the running process.

## Format support and limits

| Format | Supported examples | Limitations |
| --- | --- | --- |
| DOCX | Paragraphs, common character formatting, lists, hyperlinks, images and merged cells | Partial style inheritance and numbering. Complex fields, nested tables, floating objects and pagination may differ. |
| XLSX | Multiple sheets, common number formats, selected conditional styles, A1 references, ranges and a subset of formulas | Existing cached values are retained. Changes to inputs may leave dependent caches stale. External workbooks and full Excel recalculation are unsupported. |
| PPTX | Slide order, text, tables, notes extraction, images, basic shapes and placeholder geometry | Partial theme and layout support. Group transforms, cropping and animations are not fully reproduced. |

HTML is a preview. Column charts support selected data sources. Excel drawings appear below the sheet. Creating a document from text supports fewer features than reading an existing package. Structural validation does not establish full Open XML schema conformance.

## Verification

Run `blood test` for the Blood tests. The optional comparison suite requires Python 3.9+ and an OfficeCLI executable. It was tested with OfficeCLI 1.0.169.

~~~sh
./bench/verify.sh /absolute/path/to/officecli
~~~

The suite checks selected text, values, styles and edits against expected results and reference output. It also compares uncompressed package entries after `dump --parts` and `replay`. See [integration fixtures](bench/integration), [rendered examples](bench/previews) and the [comparison scripts](bench). These checks do not measure pixel-level fidelity.

## License

[Apache License 2.0](LICENSE)
