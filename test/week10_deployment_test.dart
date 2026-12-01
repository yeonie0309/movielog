import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:movielog/core/network/auth_interceptor.dart';
import 'package:movielog/core/network/workbook_client.dart';
import 'package:movielog/data/token_storage.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('API 주소는 경로나 자격 증명이 없는 HTTP(S) Origin만 허용한다', () {
    expect(movieLogApiOrigin('http://127.0.0.1:3000').port, 3000);
    for (final value in [
      'ftp://example.com',
      'https://x.test/v8',
      'https://user:secret@x.test',
      'https://x.test?token=secret',
    ]) {
      expect(() => movieLogApiOrigin(value), throwsArgumentError);
    }
  });

  test('배포 서버 토큰은 다른 API 서버와 공개 경로에 전달하지 않는다', () async {
    FlutterSecureStorage.setMockInitialValues({});
    final origin = Uri.parse('http://127.0.0.1:3000');
    final storage = SecureTokenStorage.forApiOrigin(origin);
    await storage.saveAccessToken('test-only-deployment-token');
    expect(await SecureTokenStorage().readAccessToken(), isNull);
    expect(
      await SecureTokenStorage.forApiOrigin(Uri.parse('http://127.0.0.1:3001'))
          .readAccessToken(),
      isNull,
    );
    final dio = Dio(BaseOptions(baseUrl: origin.origin));
    addTearDown(dio.close);
    dio.interceptors.add(
      AuthInterceptor(
        storage,
        trustedOrigin: origin,
        sessionVersion: () => 1,
        onExpired: (_) async {},
      ),
    );
    final captured = <RequestOptions>[];
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          captured.add(options);
          handler.resolve(Response(requestOptions: options, statusCode: 200));
        },
      ),
    );
    for (final path in [
      '/v8/ratings',
      '/v8/auth/login',
      'http://127.0.0.1:3001/v8/ratings',
      'https://workbook.devnoco.com/v8/ratings',
      'https://api.themoviedb.org/3/movie/popular',
    ]) {
      await dio.get(path);
    }
    expect(
      captured.first.headers['Authorization'],
      'Bearer test-only-deployment-token',
    );
    expect(
      captured.skip(1).every((o) => !o.headers.containsKey('Authorization')),
      isTrue,
    );
    await storage.deleteAccessToken();
    expect(await storage.readAccessToken(), isNull);
  });
}
