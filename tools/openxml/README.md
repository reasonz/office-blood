# Native Open XML validation

The executable includes [schema_data.blood](../../schema_data.blood), derived from the MIT-licensed [Open XML SDK 3.3.0 schema metadata](https://github.com/dotnet/Open-XML-SDK/tree/fcdd9e4fa5a3c1136ed87196683c60f340ac5f62/data). Retain [the upstream notice](LICENSE) on redistribution. The implementation does not link, install or launch the SDK.

The generated table contains type-specific deterministic content models for sequences, choices and repeated groups, part roots, namespace bindings and selected attribute constraints. Source type names are resolved in parent context. Blood scans the package, checks relationships and walks those models. Errors identify parts and byte offsets. Diagnostics stop after the first 50 errors at token boundaries.

The generator is a maintainer tool. Neither building nor running office-blood requires Python or .NET. To reproduce the table, extract the upstream data directory from commit fcdd9e4fa5a3c1136ed87196683c60f340ac5f62 and run the following from the repository root.

~~~sh
python3 tools/openxml/generate.py /path/to/Open-XML-SDK/data
git diff --exit-code -- schema_data.blood
blood check
blood test
~~~

## Limits

- The SDK metadata contains multiple Office versions. The native profile does not select an Office version. It checks recognized roots under word, xl and ppt and does not validate arbitrary custom XML.
- The compiler approximates all-groups and upper bounds above 16, and treats wildcard subtrees as opaque. For mc:AlternateContent, the validator follows the fallback branch when present. It does not negotiate support for all extension namespaces.
- Required attributes, selected numeric types, hexadecimal values and byte lengths, booleans and enumerations are checked. Unsupported attribute types, some unknown attributes, string patterns, facets, text content and most application-specific semantic constraints are not checked.
- OPC checks cover required parts, content types, relationship IDs and internal targets. External relationships are never fetched. An accepted package can still have compatibility or rendering issues.
