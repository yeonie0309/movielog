import 'package:flutter/foundation.dart';

import '../data/services/app_info_service.dart';

class AboutViewModel extends ChangeNotifier {
  AboutViewModel(this._service);

  final AppInfoService _service;
  String? versionLabel;
  bool loading = false;
  bool failed = false;
  bool _disposed = false;

  Future<void> load() async {
    if (loading) return;
    loading = true;
    failed = false;
    notifyListeners();
    try {
      final value = await _service.getVersionLabel();
      if (!_disposed) versionLabel = value;
    } catch (_) {
      if (!_disposed) failed = true;
    } finally {
      if (!_disposed) {
        loading = false;
        notifyListeners();
      }
    }
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
