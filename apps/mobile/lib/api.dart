import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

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
}
