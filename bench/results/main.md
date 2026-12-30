# office-blood 0.1.7 · Benchmark record / 评测记录

Apple M4 · macOS 27.2.1 arm64 · 2026-12-30 · [Raw samples / 原始记录](main-0.1.7-macos-arm64.jsonl)

The macOS release executable was built with Blood 0.0.26 and includes PDFBlood. Both tools ran locally on the same host. Sizes exclude system libraries.

本次评测使用 Blood 0.0.26 构建的 macOS 发布文件，包含 PDFBlood。两款工具在同一台机器上运行，体积不含系统库。

| Executable | Bytes | SHA-256 |
| --- | ---: | --- |
| office-blood 0.1.7 | 4,952,244 | e7e4927863d26617b4d9b7305812e6f88299e4b9b35c2c8e7461b53c1b66ea66 |
| OfficeCLI 1.0.169 | 34,028,640 | 5fe01601bef2292b47aae2e0326c5426edc1353184c82dabf22560a010edaed6 |

## Latency / 延迟

All pairs are **office-blood / OfficeCLI** in milliseconds. First use is a single observation per task on a fresh file copy. The filesystem cache was not cleared. P50 and P95 cover the following 20 calls per tool. P95 is the 19th smallest value. Ratios divide unrounded OfficeCLI P50 by office-blood P50.

各列按 **office-blood / OfficeCLI** 排列，单位为毫秒。首轮使用新文件副本，每项各测一次，未清空文件系统缓存。后续各 20 次计算 P50 与 P95。P95 取升序第 19 个值。倍数按未舍入的 OfficeCLI P50 除以 office-blood P50。

| Task | First / 首次 | P50 | P95 | Ratio / 倍数 |
| --- | ---: | ---: | ---: | ---: |
| DOCX text · 5 paragraphs | 4.92 / 638.66 | 4.23 / 141.79 | 4.70 / 145.68 | 33.5× |
| DOCX text · 5,001 paragraphs | 12.17 / 884.34 | 11.55 / 169.24 | 12.08 / 222.34 | 14.6× |
| XLSX values · 20,010 cells | 24.93 / 934.07 | 15.30 / 160.55 | 15.72 / 181.88 | 10.5× |
| PPTX text · 100 slides | 6.75 / 663.54 | 4.23 / 143.08 | 4.69 / 159.60 | 33.8× |
| DOCX to HTML · 5 paragraphs | 7.52 / 846.98 | 5.36 / 149.20 | 5.58 / 168.64 | 27.8× |
| Replace first paragraph and save · 5 paragraphs | 15.89 / 1216.95 | 11.75 / 482.06 | 12.63 / 501.44 | 41.0× |

Each invocation starts a new CLI process. The tools alternate order and reuse separate copies of the same input. OfficeCLI may keep a resident process. The timer includes process startup and output to a temporary file. It excludes copying, verification and final resident shutdown. Edits change the text each round with OFFICECLI_RESIDENT_FLUSH=each. The test verifies the saved ZIP and all five paragraphs after every edit.

每次启动新的 CLI 进程，交替执行顺序，各自复用独立副本。允许 OfficeCLI 自动常驻。计时包含启动及写入临时输出文件，不含复制、校验和最终关闭常驻进程。编辑每轮使用不同文字，设置 OFFICECLI_RESIDENT_FLUSH=each，每次均检查磁盘上的 ZIP 和全部五段文本。

Text checks normalize path, address and slide labels and compare ordered content against source XML. XLSX output uses TSV for office-blood and labeled text for OfficeCLI. The HTML test checks the five paragraphs in the first output. Output sizes were 1,676 and 64,803 bytes respectively. HTML timing excludes browser rendering and does not establish equivalent layout. The fixtures are synthetic. The results cover these commands and files only.

文本校验去掉路径、地址及页标后按顺序对照源 XML。XLSX 一侧输出 TSV，另一侧输出带地址的文本。HTML 首轮核对五段正文，输出分别为 1,676 和 64,803 字节。计时不含浏览器绘制，不能据此认定版式相同。测试采用合成样本，结果仅适用于所列命令和文件。

## Reproduce / 复测

Run from the repository root with Python 3.9+. The scripts overwrite local samples and first outputs under bench/. The archived record in results/ remains unchanged.

在仓库根目录使用 Python 3.9 或更高版本执行。脚本覆盖 bench/ 下本地采样与首轮输出，保留 results/ 下的归档。

~~~sh
python3 bench/run.py /path/to/office-blood /path/to/officecli 20 > bench/samples.jsonl
python3 bench/report.py
python3 bench/integration/check.py /path/to/office-blood /path/to/officecli
~~~

The JSONL header identifies the platform, reference version and both binaries. Each subsequent array records task, round (0 is first use), tool (0 is office-blood), elapsed milliseconds, output bytes, output SHA-256 and input SHA-256. Edit output is the saved paragraph text.

JSONL 首行记录平台、对照版本及二进制信息。后续每行依次为任务、轮次（0 为首次）、工具（0 为 office-blood）、毫秒、输出字节、输出 SHA-256 和原始输入 SHA-256。编辑输出取落盘后的段落文本。

## Schema checks / 架构校验

- [Controls and mutations / 正常与单项错误样本](schema.json)
- [External verdicts and methodology / 外部样本判断及方法](../field/README.md)
- [Earlier build / 0.1.4 历史基线](0.1.4.md)

~~~sh
python3 bench/schema.py /path/to/office-blood /path/to/officecli
~~~
