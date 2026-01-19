import 'dart:typed_data';
import 'package:http/http.dart' as http;
import 'package:html/parser.dart' show parse;
import 'package:syncfusion_flutter_pdf/pdf.dart';
import 'package:docx_to_text/docx_to_text.dart';

class ContentService {
  /// Extracts text from a web URL
  static Future<String> fromUrl(String url) async {
    if (!url.startsWith('http')) url = 'https://$url';

    try {
      final response = await http.get(Uri.parse(url));
      if (response.statusCode == 200) {
        var document = parse(response.body);
        // Remove non-content tags
        document.querySelectorAll('script, style, nav, header, footer, aside').forEach((e) => e.remove());
        return _cleanText(document.body?.text);
      }
      throw Exception("Failed to load URL: ${response.statusCode}");
    } catch (e) {
      throw Exception("Error fetching URL: $e");
    }
  }

  /// Extracts text from PDF bytes
  static String fromPdf(Uint8List bytes) {
    try {
      final PdfDocument document = PdfDocument(inputBytes: bytes);
      String text = PdfTextExtractor(document).extractText();
      document.dispose();
      return _cleanText(text);
    } catch (e) {
      return "Error reading PDF: $e";
    }
  }

  /// Extracts text from DOCX bytes
  static String fromDocx(Uint8List bytes) {
    try {
      return _cleanText(docxToText(bytes));
    } catch (e) {
      return "Error reading DOCX: $e";
    }
  }

  /// Extracts text from TXT bytes
  static String fromTxt(Uint8List bytes) {
    return _cleanText(String.fromCharCodes(bytes));
  }

  /// Helper to clean up whitespace
  static String _cleanText(String? text) {
    if (text == null) return "";
    return text.replaceAll(RegExp(r'\s+'), ' ').trim();
  }
}