# PDFBlood extraction library

Source: [ohernandezdev/pdfblood 0.3.1](https://github.com/ohernandezdev/pdfblood/tree/9b7b15aa141f09f7d95a88b937743067682be5cc), commit 9b7b15aa141f09f7d95a88b937743067682be5cc. Copyright 2026 Omar Hernandez. Keep [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md) with redistributions, including binaries.

This workspace member contains the in-memory reader and its tables. It omits the executable entry points, process management, FFI bindings, HTML conversion, editing and unrelated data. The upstream executable needs capabilities unavailable to a fetched Blood library. The local manifest declares no FFI. All retained source files use the upstream paths except for these adaptations.

- src/cli.blood retains constants and option types through the end of Options.
- src/helpers.blood collects declarations used by the reader from upstream cli, copier, edit_outline, edit_source, output, read, system and writer modules.
- package.blood defines a library without a main function.

The host calls run_document directly. The standalone CLI's worker isolation and memory controls do not apply. Use an externally sandboxed process with resource limits for untrusted files. When updating, compare retained files to the pinned tree, review helper dependencies and run the PDF integration checks.
