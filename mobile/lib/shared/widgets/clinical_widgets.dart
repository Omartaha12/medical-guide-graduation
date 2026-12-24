import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/services/share_service.dart';
import '../../core/theme/app_theme.dart';

/// Copies a formatted clinical summary to clipboard with a localized confirmation bar.
Future<void> copyClinicalSummary(
  BuildContext context, {
  required String summaryText,
  required bool isArabic,
}) async {
  await Clipboard.setData(ClipboardData(text: summaryText));
  if (!context.mounted) return;
  final palette = AppTheme.of(context);
  ScaffoldMessenger.of(context)
    ..removeCurrentSnackBar()
    ..clearSnackBars()
    ..showSnackBar(
      SnackBar(
        behavior: SnackBarBehavior.floating,
        duration: const Duration(seconds: 2),
        backgroundColor: palette.isDark ? palette.bgSubtle : palette.primaryHover,
        content: Text(
          isArabic
              ? 'تم نسخ ملخص التقرير الطبي بنجاح'
              : 'Clinical summary copied to clipboard',
          style: TextStyle(
            color: palette.isDark ? palette.textMain : Colors.white,
          ),
        ),
      ),
    );
}

/// Shares formatted clinical summary via injected [BaseShareService] with clipboard fallback.
Future<void> shareSummaryForDoctor(
  BuildContext context, {
  required String summaryText,
  required bool isArabic,
}) async {
  BaseShareService? service;
  try {
    service = context.read<BaseShareService>();
  } catch (_) {
    service = null;
  }
  final p = AppTheme.of(context);
  await shareSummaryWithFallback(
    context,
    shareService: service ?? DeviceShareService(),
    summaryText: summaryText,
    isArabic: isArabic,
    snackBgColor: p.isDark ? p.bgSubtle : p.nileBlue,
    snackTextColor: p.isDark ? p.textMain : Colors.white,
  );
}

class CopySummaryButton extends StatelessWidget {
  const CopySummaryButton({
    super.key,
    required this.summaryText,
    required this.isArabic,
  });

  final String summaryText;
  final bool isArabic;

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.of(context);
    return OutlinedButton.icon(
      onPressed: () => copyClinicalSummary(
        context,
        summaryText: summaryText,
        isArabic: isArabic,
      ),
      icon: Icon(
        Icons.copy_all_outlined,
        size: 16,
        color: p.primary,
      ),
      label: Text(
        isArabic ? 'نسخ ملخص التقرير' : 'Copy Summary',
        style: TextStyle(
          color: p.primary,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}

class ShareDoctorSummaryButton extends StatelessWidget {
  const ShareDoctorSummaryButton({
    super.key,
    required this.summaryText,
    required this.isArabic,
  });

  final String summaryText;
  final bool isArabic;

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.of(context);
    return OutlinedButton.icon(
      onPressed: () => shareSummaryForDoctor(
        context,
        summaryText: summaryText,
        isArabic: isArabic,
      ),
      style: OutlinedButton.styleFrom(
        backgroundColor: p.primaryLight,
        side: BorderSide(color: p.primaryBorder),
      ),
      icon: Icon(
        Icons.share_outlined,
        size: 16,
        color: p.primaryHover,
      ),
      label: Text(
        isArabic ? 'مشاركة ملخص الحالة للطبيب' : 'Share Summary for Doctor',
        style: TextStyle(
          color: p.primaryHover,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}

class ClinicalCard extends StatelessWidget {
  const ClinicalCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.color,
    this.borderColor,
    this.radius = AppTheme.radiusLg,
    this.elevated = true,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color? color;
  final Color? borderColor;
  final double radius;
  final bool elevated;

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.of(context);
    return Container(
      padding: padding,
      decoration: AppTheme.cardDecoration(
        color: color ?? p.bgCard,
        borderColor: borderColor ?? p.border,
        shadowColor: p.shadowColor,
        radius: radius,
        elevated: elevated,
      ),
      child: child,
    );
  }
}

class ClinicalBadge extends StatelessWidget {
  const ClinicalBadge({
    super.key,
    required this.label,
    this.backgroundColor,
    this.foregroundColor,
    this.borderColor,
    this.icon,
    this.isMono = false,
  });

  final String label;
  final Color? backgroundColor;
  final Color? foregroundColor;
  final Color? borderColor;
  final IconData? icon;
  final bool isMono;

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.of(context);
    final fg = foregroundColor ?? p.textSecondary;
    final bg = backgroundColor ?? p.bgSubtle;
    final bd = borderColor ?? p.border;

    final textStyle = isMono
        ? AppTheme.monoStyle(
            fontSize: 11,
            fontWeight: FontWeight.w600,
            color: fg,
          )
        : TextStyle(
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            color: fg,
          );

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: bd),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          if (icon != null) ...<Widget>[
            Icon(icon, size: 12.5, color: fg),
            const SizedBox(width: 4),
          ],
          Flexible(
            child: Text(
              label,
              style: textStyle,
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
    );
  }
}

class ClinicalErrorBanner extends StatelessWidget {
  const ClinicalErrorBanner({
    super.key,
    required this.message,
    this.onDismiss,
  });

  final String message;
  final VoidCallback? onDismiss;

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.of(context);
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: p.crimsonBg,
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: p.crimsonBorder),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Icon(Icons.error_outline, color: p.crimson, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: TextStyle(
                color: p.crimsonText,
                fontSize: 12.5,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          if (onDismiss != null)
            InkWell(
              onTap: onDismiss,
              child: Icon(
                Icons.close,
                size: 16,
                color: p.crimsonText,
              ),
            ),
        ],
      ),
    );
  }
}
