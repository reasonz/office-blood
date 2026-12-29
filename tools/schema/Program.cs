using DocumentFormat.OpenXml;
using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;

// The CLI consumes the first line and forwards diagnostics. Never open for editing.
if (args.Length != 1) return 2;
try
{
    using OpenXmlPackage package = Path.GetExtension(args[0]).ToLowerInvariant() switch
    {
        ".docx" => WordprocessingDocument.Open(args[0], false),
        ".xlsx" => SpreadsheetDocument.Open(args[0], false),
        ".pptx" => PresentationDocument.Open(args[0], false),
        _ => throw new ArgumentException("Expected DOCX, XLSX or PPTX")
    };
    var validator = new OpenXmlValidator(FileFormatVersions.Office2019) { MaxNumberOfErrors = 0 };
    int count = 0;
    foreach (var error in validator.Validate(package))
    {
        count++;
        Console.WriteLine($"ERROR {error.Id} {error.Part?.Uri} {error.Path?.XPath} {error.Description}");
    }
    Console.WriteLine(count == 0 ? "ok Open XML SDK Office2019" : $"invalid ({count} errors)");
}
catch (Exception ex)
{
    Console.WriteLine($"ERROR {ex.Message}");
}
return 0;
