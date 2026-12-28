using DocumentFormat.OpenXml;
using DocumentFormat.OpenXml.Packaging;
using DocumentFormat.OpenXml.Validation;
using DocumentFormat.OpenXml.Spreadsheet;
using System.Security.Cryptography;
var files = Directory.GetFiles(args[0],"*.xlsx");
if (files.Length!=4) throw new Exception("Se esperaban cuatro libros.");
var count=0;
foreach (var file in files) {
    using var doc=SpreadsheetDocument.Open(file,false);
    var wb = doc.WorkbookPart ?? throw new Exception("Libro ausente");
    var sheets=wb.Workbook.Sheets!.Elements<Sheet>().ToList();
    if (sheets.Count==0 || sheets.Count!=wb.WorksheetParts.Count()) throw new Exception("Hojas incompletas");
    var errors=new OpenXmlValidator(FileFormatVersions.Office2019).Validate(doc).Take(12).ToList();
    Console.WriteLine($"{Path.GetFileName(file)} | {sheets.Count} hojas | {errors.Count} errores Open XML");
    foreach(var err in errors) Console.WriteLine($"{err.Part?.Uri} {err.Path?.XPath} {err.Description}");
    if (errors.Count>0) throw new Exception("Estructura de libro inválida.");
    count+=sheets.Count;
}
Console.WriteLine($"OK | Microsoft Open XML SDK. 4 libros, {count} hojas, sin errores de esquema.");
