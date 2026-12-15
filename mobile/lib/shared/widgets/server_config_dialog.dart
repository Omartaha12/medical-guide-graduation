import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/config/api_config.dart';
import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';

/// Shared runtime Server URL configuration dialog used across the Offline
/// Connection Banner and the Account/History tab.
Future<bool> showServerConfigDialog(
  BuildContext context, {
  required bool isArabic,
}) async {
  final apiClient = context.read<ApiClient>();
  final result = await showDialog<bool>(
    context: context,
    builder: (dialogContext) => _ServerConfigDialog(
      isArabic: isArabic,
      apiClient: apiClient,
    ),
  );
  return result ?? false;
}

class _ServerConfigDialog extends StatefulWidget {
  const _ServerConfigDialog({
    required this.isArabic,
    required this.apiClient,
  });

  final bool isArabic;
  final ApiClient apiClient;

  @override
  State<_ServerConfigDialog> createState() => _ServerConfigDialogState();
}

class _ServerConfigDialogState extends State<_ServerConfigDialog> {
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  late final TextEditingController _urlController;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: widget.apiClient.baseUrl);
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() => _saving = true);
    try {
      await widget.apiClient.updateBaseUrl(_urlController.text);
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _resetToDefault() async {
    setState(() => _saving = true);
    try {
      await widget.apiClient.resetBaseUrl();
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;

    return Directionality(
      textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
      child: AlertDialog(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppTheme.radiusMd),
        ),
        title: Row(
          children: <Widget>[
            const Icon(Icons.dns_outlined, color: AppTheme.primary, size: 20),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                isAr ? 'إعدادات السيرفر' : 'Server URL Settings',
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textMain,
                ),
              ),
            ),
          ],
        ),
        content: Form(
          key: _formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Text(
                isAr
                    ? 'أدخل رابط FastAPI المحلي (مثل عنوان الشبكة المحلية Wi-Fi) أو رابط الإنتاج HTTPS:'
                    : 'Enter FastAPI backend URL (e.g., LAN Wi-Fi IP or HTTPS server):',
                style: const TextStyle(
                  fontSize: 12,
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _urlController,
                textDirection: TextDirection.ltr,
                keyboardType: TextInputType.url,
                style: AppTheme.monoStyle(fontSize: 12.5),
                decoration: InputDecoration(
                  labelText: isAr ? 'رابط API الأساسي' : 'Backend Base URL',
                  hintText: 'http://192.168.1.10:8000/api/v1',
                  hintStyle: AppTheme.monoStyle(
                    fontSize: 11.5,
                    color: AppTheme.textMuted,
                  ),
                ),
                validator: (value) {
                  if (ApiClient.normalizeUrl(value ?? '') == null) {
                    return isAr
                        ? 'أدخل رابطاً صالحاً يبدأ بـ http:// أو https://'
                        : 'Enter a valid URL starting with http:// or https://';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 8),
              Text(
                '${isAr ? 'الافتراضي:' : 'Default:'} ${ApiConfig.baseUrl}',
                style: AppTheme.monoStyle(
                  fontSize: 10.5,
                  color: AppTheme.textMuted,
                ),
              ),
            ],
          ),
        ),
        actions: <Widget>[
          TextButton(
            onPressed: _saving ? null : _resetToDefault,
            child: Text(isAr ? 'استعادة الافتراضي' : 'Reset Default'),
          ),
          TextButton(
            onPressed: _saving ? null : () => Navigator.of(context).pop(false),
            child: Text(isAr ? 'إلغاء' : 'Cancel'),
          ),
          FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(isAr ? 'حفظ' : 'Save'),
          ),
        ],
      ),
    );
  }
}
