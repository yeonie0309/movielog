import 'package:dio/dio.dart';

/// Public workbook API; each Service selects v5 (legacy) or v6 explicitly.
/// Never attach the TMDB bearer token or request/response body logger here.
const movieLogApiBaseUrl = String.fromEnvironment(
  'MOVIELOG_API_BASE_URL',
  defaultValue: 'https://workbook.devnoco.com',
);

Uri movieLogApiOrigin([String value = movieLogApiBaseUrl]) {
  final uri = Uri.tryParse(value);
  if (uri == null ||
      !['http', 'https'].contains(uri.scheme) ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      uri.hasQuery ||
      uri.hasFragment ||
      (uri.path.isNotEmpty && uri.path != '/')) {
    throw ArgumentError('MovieLog API 주소에는 HTTP(S) Origin만 지정해 주세요.');
  }
  return uri;
}

Dio createWorkbookClient() => Dio(
  BaseOptions(
    baseUrl: movieLogApiOrigin().origin,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 10),
  ),
);
