import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/clinical_labels.dart';
import '../../models/assessment_model.dart';
import '../../models/image_analysis_model.dart';
import '../../shared/widgets/clinical_widgets.dart';
import '../../shared/widgets/server_config_dialog.dart';
import '../auth/auth_controller.dart';
import '../auth/auth_screen.dart';
import 'history_controller.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({
    super.key,
    required this.isArabic,
    required this.onToggleLanguage,
    this.onServerConfigUpdated,
  });

  final bool isArabic;
  final VoidCallback onToggleLanguage;
  final Future<void> Function()? onServerConfigUpdated;

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  int _segment = 0; // 0 = Triage History, 1 = Diagnostics History

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refresh();
    });
  }

  Future<void> _refresh() async {
    if (!mounted) return;
    final isAuth = context.read<AuthController>().isAuthenticated;
    await context.read<HistoryController>().refreshHistory(
          isAuthenticated: isAuth,
          isArabic: widget.isArabic,
        );
  }

  String _formatDate(DateTime dt) {
    final m = dt.month.toString().padLeft(2, '0');
    final d = dt.day.toString().padLeft(2, '0');
    return '${dt.year}-$m-$d';
  }

  Future<void> _openServerSettings() async {
    final updated = await showServerConfigDialog(
      context,
      isArabic: widget.isArabic,
    );
    if (!updated || !mounted) return;
    setState(() {});
    await widget.onServerConfigUpdated?.call();
    await _refresh();
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final auth = context.watch<AuthController>();
    final history = context.watch<HistoryController>();
    final apiClient = context.read<ApiClient>();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          AuthScreen(
            isArabic: isAr,
            onAuthSuccess: _refresh,
          ),
          const SizedBox(height: 12),
          ClinicalCard(
            padding: const EdgeInsets.all(14),
            child: Row(
              children: <Widget>[
                const Icon(
                  Icons.dns_outlined,
                  size: 18,
                  color: AppTheme.primary,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        isAr ? 'اتصال السيرفر الحالي' : 'Active Server URL',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.textMain,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Directionality(
                        textDirection: TextDirection.ltr,
                        child: Text(
                          apiClient.baseUrl,
                          style: AppTheme.monoStyle(
                            fontSize: 11,
                            color: AppTheme.textSecondary,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                OutlinedButton(
                  onPressed: _openServerSettings,
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 6,
                    ),
                  ),
                  child: Text(
                    isAr ? 'إعدادات السيرفر' : 'Server URL',
                    style: const TextStyle(
                      fontSize: 11.5,
                      color: AppTheme.primary,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          if (history.errorMessage != null) ...<Widget>[
            ClinicalErrorBanner(message: history.errorMessage!),
            const SizedBox(height: 12),
          ],
          Row(
            children: <Widget>[
              Expanded(
                child: SegmentedButton<int>(
                  showSelectedIcon: false,
                  segments: <ButtonSegment<int>>[
                    ButtonSegment<int>(
                      value: 0,
                      label: Text(
                        isAr
                            ? 'سجل الأعراض (${history.assessments.length})'
                            : 'Triage (${history.assessments.length})',
                        style: const TextStyle(fontSize: 12),
                      ),
                    ),
                    ButtonSegment<int>(
                      value: 1,
                      label: Text(
                        isAr
                            ? 'الأشعة والتحاليل (${history.images.length})'
                            : 'Imaging (${history.images.length})',
                        style: const TextStyle(fontSize: 12),
                      ),
                    ),
                  ],
                  selected: <int>{_segment},
                  onSelectionChanged: (sel) {
                    if (sel.isNotEmpty) setState(() => _segment = sel.first);
                  },
                ),
              ),
              const SizedBox(width: 8),
              IconButton(
                onPressed: history.isLoading ? null : _refresh,
                tooltip: isAr ? 'تحديث السجل' : 'Refresh',
                icon: const Icon(Icons.refresh, color: AppTheme.primary),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (history.isLoading)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 28),
              child: Center(
                child: CircularProgressIndicator(color: AppTheme.primary),
              ),
            )
          else if (_segment == 0)
            _buildAssessmentsList(auth, history.assessments, isAr)
          else
            _buildImagesList(history.images, isAr),
        ],
      ),
    );
  }

  Widget _buildAssessmentsList(
    AuthController auth,
    List<AssessmentModel> items,
    bool isAr,
  ) {
    if (!auth.isAuthenticated) {
      return ClinicalCard(
        child: Column(
          children: <Widget>[
            const Icon(Icons.lock_outline, size: 28, color: AppTheme.textMuted),
            const SizedBox(height: 8),
            Text(
              isAr
                  ? 'يتطلب سجل الأعراض تسجيل الدخول بحساب المريض التجريبي.'
                  : 'Sign in with Demo Patient to view personal triage records.',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 12.5,
                color: AppTheme.textSecondary,
              ),
            ),
          ],
        ),
      );
    }

    if (items.isEmpty) {
      return ClinicalCard(
        child: Text(
          isAr
              ? 'لا توجد فحوصات أعراض محفوظة حتى الآن.'
              : 'No clinical triage assessments recorded yet.',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
        ),
      );
    }

    return Column(
      children: items.map((a) {
        final isEmerg = a.isCriticalEmergency;
        final isUrgent = a.isUrgent;
        final diseaseLabel = isAr
            ? (a.top1DiseaseAr ?? a.top1NameAr ?? a.top1Disease ?? '')
            : (a.top1DiseaseEn ?? a.top1Disease ?? '');
        final specialtyLabel = ClinicalLabels.translateSpecialty(
          a.specialtyDisplay ?? a.specialty,
          isArabic: isAr,
        );

        return Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: ClinicalCard(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Row(
                  children: <Widget>[
                    ClinicalBadge(
                      label: isEmerg
                          ? (isAr ? 'طوارئ' : 'Emergency')
                          : isUrgent
                              ? (isAr ? 'عاجل' : 'Urgent')
                              : (isAr ? 'روتيني' : 'Routine'),
                      backgroundColor: isEmerg
                          ? AppTheme.crimsonBg
                          : isUrgent
                              ? AppTheme.amberBg
                              : AppTheme.emeraldBg,
                      foregroundColor: isEmerg
                          ? AppTheme.crimsonText
                          : isUrgent
                              ? AppTheme.amberText
                              : AppTheme.emeraldText,
                      borderColor: isEmerg
                          ? AppTheme.crimsonBorder
                          : isUrgent
                              ? AppTheme.amberBorder
                              : AppTheme.emeraldBorder,
                    ),
                    const Spacer(),
                    Text(
                      _formatDate(a.createdAt),
                      style: AppTheme.monoStyle(
                        fontSize: 11,
                        color: AppTheme.textMuted,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  a.rawText,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textMain,
                  ),
                ),
                if (diseaseLabel.isNotEmpty) ...<Widget>[
                  const SizedBox(height: 6),
                  Text(
                    '$diseaseLabel • $specialtyLabel',
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: AppTheme.primary,
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      }).toList(growable: false),
    );
  }

  Widget _buildImagesList(List<ImageUploadModel> items, bool isAr) {
    if (items.isEmpty) {
      return ClinicalCard(
        child: Text(
          isAr
              ? 'لا توجد تحاليل أشعة أو روشتات محفوظة حتى الآن.'
              : 'No saved imaging or OCR analyses found.',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
        ),
      );
    }

    return Column(
      children: items.map((img) {
        return Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: ClinicalCard(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Row(
                  children: <Widget>[
                    ClinicalBadge(
                      label: img.modality,
                      backgroundColor: AppTheme.primaryLight,
                      foregroundColor: AppTheme.primaryHover,
                      borderColor: AppTheme.primaryBorder,
                    ),
                    const Spacer(),
                    Text(
                      _formatDate(img.createdAt),
                      style: AppTheme.monoStyle(
                        fontSize: 11,
                        color: AppTheme.textMuted,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  img.originalFilename,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textMain,
                  ),
                ),
                if ((img.extractedText ?? '').trim().isNotEmpty) ...<Widget>[
                  const SizedBox(height: 4),
                  Text(
                    img.extractedText!.trim(),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 11.5,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      }).toList(growable: false),
    );
  }
}
