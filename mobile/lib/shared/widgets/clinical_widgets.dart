import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/theme/app_theme.dart';

/// Shared helper to copy a clinical report summary and display confirmation feedback.
Future<void> copyClinicalSummary(
  BuildContext context, {
  required String summaryText,
  required bool isArabic,
}) async {
  await Clipboard.setData(ClipboardData(text: summaryText));
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    SnackBar(
      behavior: SnackBarBehavior.floating,
      duration: const Duration(seconds: 2),
      backgroundColor: AppTheme.primaryHover,
      content: Text(
        isArabic
            ? 'تم نسخ ملخص التقرير الطبي بنجاح'
            : 'Clinical summary copied to clipboard',
      ),
    ),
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
    return OutlinedButton.icon(
      onPressed: () => copyClinicalSummary(
        context,
        summaryText: summaryText,
        isArabic: isArabic,
      ),
      icon: const Icon(
        Icons.copy_all_outlined,
        size: 16,
        color: AppTheme.primary,
      ),
      label: Text(
        isArabic ? 'نسخ ملخص التقرير' : 'Copy Summary',
        style: const TextStyle(
          color: AppTheme.primary,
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
    this.color = AppTheme.bgCard,
    this.borderColor = AppTheme.border,
    this.elevated = true,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color color;
  final Color borderColor;
  final bool elevated;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: padding,
      decoration: AppTheme.cardDecoration(
        color: color,
        borderColor: borderColor,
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
    this.backgroundColor = AppTheme.bgSubtle,
    this.foregroundColor = AppTheme.textSecondary,
    this.borderColor = AppTheme.border,
    this.icon,
    this.isMono = false,
  });

  final String label;
  final Color backgroundColor;
  final Color foregroundColor;
  final Color borderColor;
  final IconData? icon;
  final bool isMono;

  @override
  Widget build(BuildContext context) {
    final textStyle = isMono
        ? AppTheme.monoStyle(
            fontSize: 11,
            fontWeight: FontWeight.w600,
            color: foregroundColor,
          )
        : TextStyle(
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            color: foregroundColor,
          );

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: borderColor),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          if (icon != null) ...<Widget>[
            Icon(icon, size: 12.5, color: foregroundColor),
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
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.crimsonBg,
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: AppTheme.crimsonBorder),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Icon(Icons.error_outline, color: AppTheme.crimson, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(
                color: AppTheme.crimsonText,
                fontSize: 12.5,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          if (onDismiss != null)
            InkWell(
              onTap: onDismiss,
              child: const Icon(
                Icons.close,
                size: 16,
                color: AppTheme.crimsonText,
              ),
            ),
        ],
      ),
    );
  }
}
