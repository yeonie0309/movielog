import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../theme/app_colors.dart';
import '../theme/app_text_styles.dart';
import '../view_models/about_view_model.dart';

class AboutScreen extends StatelessWidget {
  const AboutScreen({super.key});

  static const attribution =
      'This product uses the TMDB API but is not endorsed or certified by TMDB.';

  @override
  Widget build(BuildContext context) {
    final model = context.watch<AboutViewModel>();
    return Scaffold(
      backgroundColor: AppColors.warmWhite,
      appBar: AppBar(title: const Text('앱 정보'), centerTitle: true),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 32),
          children: [
            Image.asset(
              'assets/logos/movielog_logo.png',
              height: 144,
              semanticLabel: 'MovieLog 로고',
            ),
            const SizedBox(height: 16),
            const Text(
              'MovieLog',
              textAlign: TextAlign.center,
              style: AppTextStyles.titleLarge,
            ),
            const SizedBox(height: 8),
            if (model.loading)
              const Center(child: CircularProgressIndicator())
            else if (model.failed) ...[
              const Text(
                '버전 정보를 확인하지 못했습니다.',
                textAlign: TextAlign.center,
                style: AppTextStyles.bodySmall,
              ),
              TextButton(
                onPressed: model.load,
                child: const Text('다시 시도', style: AppTextStyles.button),
              ),
            ] else
              Text(
                '버전 ${model.versionLabel ?? ''}',
                key: const Key('app-version'),
                textAlign: TextAlign.center,
                style: AppTextStyles.bodySmall,
              ),
            const SizedBox(height: 40),
            const Divider(),
            const SizedBox(height: 24),
            const Text('영화 데이터 출처', style: AppTextStyles.titleMedium),
            const SizedBox(height: 20),
            Center(
              child: Image.asset(
                'assets/logos/tmdb_logo.png',
                width: 100,
                semanticLabel: 'TMDB 로고',
              ),
            ),
            const SizedBox(height: 20),
            const Text(attribution, style: AppTextStyles.bodySmall),
            const SizedBox(height: 12),
            const Text(
              '영화 정보와 이미지는 TMDB에서 제공합니다.',
              style: AppTextStyles.bodySmall,
            ),
          ],
        ),
      ),
    );
  }
}
