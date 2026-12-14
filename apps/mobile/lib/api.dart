import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:file_picker/file_picker.dart';

typedef RowData = Map<String, dynamic>;

class TraceApi {
  static const endpoint = String.fromEnvironment('TRACE_API');
  String? token;
  Uri url(String path) {
    final base = endpoint.isNotEmpty
        ? endpoint
        : kIsWeb
        ? Uri.base.origin
        : 'http://10.0.2.2:8000';
    return Uri.parse('$base/api/v1/$path');
  }

  Map<String, String> get headers => {
    if (kIsWeb && endpoint.isEmpty) 'X-Trace-Web': '1',
    if (token != null) 'Authorization': 'Bearer $token',
  };
  Future<dynamic> call(
    String path, {
    String method = 'GET',
    RowData? body,
  }) async {
    final req = http.Request(method, url(path));
    req.headers.addAll(headers);
    if (body != null) {
      req.headers['content-type'] = 'application/json';
      req.bodyBytes = utf8.encode(jsonEncode(body));
    }
    final res = await http.Response.fromStream(
      await req.send().timeout(const Duration(seconds: 20)),
    );
    if (res.statusCode == 204) return null;
    final obj = jsonDecode(utf8.decode(res.bodyBytes));
    if (res.statusCode >= 400) {
      if (res.statusCode == 401) token = null;
      throw Exception(obj['error']?['message'] ?? '請求失敗');
    }
    return obj;
  }

  Future<void> attach(String key) async {
    final files = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: [
        'jpg',
        'jpeg',
        'png',
        'webp',
        'pdf',
        'docx',
        'txt',
        'wav',
      ],
    );
    if (files.isEmpty) return;
    final file = files.first;
    if ((await file.length() ?? 0) > 10485760) throw Exception('附件超過 10 MB');
    await upload(key, await file.readAsBytes(), file.name);
  }

  Future<String> upload(String key, Uint8List data, String filename) async {
    final request = http.MultipartRequest('POST', url('records/$key/evidence'))
      ..headers.addAll(headers)
      ..files.add(
        http.MultipartFile.fromBytes('file', data, filename: filename),
      );
    final res = await http.Response.fromStream(await request.send());
    if (res.statusCode != 201) throw Exception('無法上傳，請確認檔案格式與大小');
    return jsonDecode(utf8.decode(res.bodyBytes))['id'];
  }

  Future<void> download(String path, String name, {RowData? body}) async {
    final uri = url(path);
    final response = body == null
        ? await http.get(uri, headers: headers)
        : await http.post(
            uri,
            headers: {...headers, 'Content-Type': 'application/json'},
            body: utf8.encode(jsonEncode(body)),
          );
    if (response.statusCode != 200) throw Exception('下載失敗，請確認服務及附件權限');
    await FilePicker.saveFile(
      fileName: name,
      bytes: response.bodyBytes,
      mimeType: response.headers['content-type'] ?? 'application/octet-stream',
    );
  }
}
