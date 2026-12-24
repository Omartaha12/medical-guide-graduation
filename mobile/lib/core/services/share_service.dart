import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:share_plus/share_plus.dart';

/// Abstraction for sharing formatted clinical summaries with doctors via
/// platform share sheet (`share_plus`) with graceful clipboard fallback.
abstract class BaseShareService {
  Future<bool> shareText({
    required String text,
    String? subject,
  });
}

class DeviceShareService implements BaseShareService {
  @override
  Future<bool> shareText({
    required String text,
    String? subject,
  }) async {
    try {
      final result = await SharePlus.instance.share(
        ShareParams(
          text: text,
          subject: subject,
        ),
      );
      return result.status == ShareResultStatus.success;
    } catch (_) {
      return false;
    }
  }
}

Future<void> shareSummaryWithFallback(
  BuildContext context, {
  required BaseShareService shareService,
  required String summaryText,
  required bool isArabic,
  required Color snackBgColor,
  required Color snackTextColor,
}) async {
  final shared = await shareService.shareText(
    text: summaryText,
    subject: isArabic
        ? 'ملخص الحالة الطبية — ابن النيل'
        : 'Doctor Case Summary — Ebn El Nil',
  );
  if (shared) return;

  await Clipboard.setData(ClipboardData(text: summaryText));
  if (!context.mounted) return;
  ScaffoldMessenger.of(context)
    ..removeCurrentSnackBar()
    ..clearSnackBars()
    ..showSnackBar(
      SnackBar(
        behavior: SnackBarBehavior.floating,
        duration: const Duration(seconds: 2),
        backgroundColor: snackBgColor,
        content: Text(
          isArabic
              ? 'تم نسخ ملخص الحالة للمشاركة مع الطبيب'
              : 'Doctor case summary copied for sharing',
          style: TextStyle(color: snackTextColor),
        ),
      ),
    );
}
