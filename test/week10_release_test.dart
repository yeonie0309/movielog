import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:provider/provider.dart';
import 'package:movielog/data/services/app_info_service.dart';
import 'package:movielog/movie_log_app.dart';
import 'package:movielog/router/app_router.dart';
import 'package:movielog/screens/about_screen.dart';
import 'package:movielog/view_models/about_view_model.dart';
import 'package:movielog/view_models/auth_view_model.dart';

class DelayedAppInfo extends AppInfoService {
  final response = Completer<String>();
  @override
  Future<String> getVersionLabel() => response.future;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    PackageInfo.setMockInitialValues(
      appName: 'MovieLog',
      packageName: 'com.lea.movielog',
      version: '1.0.0',
      buildNumber: '1',
      buildSignature: '',
    );
  });

  test('signed-out sessions cannot open protected release routes', () {
    for (final path in ['/my', '/my/about', '/my/favorites', '/movies/550']) {
      expect(authRedirect(AuthStatus.signedOut, path), '/login');
    }
  });

  test('version is read from installed package metadata', () async {
    expect(await AppInfoService().getVersionLabel(), '1.0.0 (1)');
  });

  testWidgets(
    'my page opens About with attribution and returns without bottom tabs',
    (t) async {
      final router = AppRouter.create(initialLocation: '/my');
      await t.pumpWidget(MovieLogApp(routerConfig: router));
      await t.pumpAndSettle();
      await t.tap(find.byKey(const Key('open-about')));
      await t.pumpAndSettle();
      expect(find.byType(AboutScreen), findsOneWidget);
      expect(find.text('버전 1.0.0 (1)'), findsOneWidget);
      expect(find.text(AboutScreen.attribution), findsOneWidget);
      expect(find.bySemanticsLabel('TMDB 로고'), findsOneWidget);
      expect(find.byType(NavigationBar), findsNothing);
      await t.pageBack();
      await t.pumpAndSettle();
      expect(router.routerDelegate.currentConfiguration.uri.path, '/my');
      expect(find.byKey(const Key('open-about')), findsOneWidget);
      await t.pumpWidget(const SizedBox());
      router.dispose();
    },
  );

  testWidgets(
    'version failure is explicit instead of showing a fabricated version',
    (t) async {
      final service = DelayedAppInfo();
      final model = AboutViewModel(service)..load();
      await t.pumpWidget(
        ChangeNotifierProvider.value(
          value: model,
          child: const MaterialApp(home: AboutScreen()),
        ),
      );
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      service.response.completeError(StateError('platform unavailable'));
      await t.pump();
      expect(find.text('버전 정보를 확인하지 못했습니다.'), findsOneWidget);
      expect(find.text('버전 1.0.0 (1)'), findsNothing);
      expect(find.text('다시 시도'), findsOneWidget);
      await t.pumpWidget(const SizedBox());
      model.dispose();
    },
  );

  test(
    'leaving About during platform request does not notify disposed state',
    () async {
      final service = DelayedAppInfo();
      final model = AboutViewModel(service);
      final pending = model.load();
      model.dispose();
      service.response.complete('1.0.0 (1)');
      await pending;
      expect(model.versionLabel, isNull);
    },
  );
}
