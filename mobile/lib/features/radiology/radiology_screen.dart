import 'dart:typed_data';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_theme.dart';
import '../../core/utils/clinical_labels.dart';
import '../../models/image_analysis_model.dart';
import '../../models/radiology_model.dart';
import '../../shared/widgets/clinical_widgets.dart';
import '../auth/auth_controller.dart';
import 'radiology_controller.dart';

/// Unified Diagnostics Workspace:
/// Mode 1: Radiology (Chest X-Ray DenseNet121, Brain MRI, Bone X-Ray + Grad-CAM)
/// Mode 2: Prescription OCR (Gemini Vision + RapidOCR + 28,973 Egyptian Drugs)
/// Mode 3: Lab Report OCR (Reference Ranges + HIGH / LOW / NORMAL Badges)
class RadiologyScreen extends StatefulWidget {
  const RadiologyScreen({
    super.key,
    required this.isArabic,
    this.onViewDoctorsForSpecialty,
  });

  final bool isArabic;
  final ValueChanged<String>? onViewDoctorsForSpecialty;

  @override
  State<RadiologyScreen> createState() => _RadiologyScreenState();
}

class _RadiologyScreenState extends State<RadiologyScreen> {
  final ImagePicker _picker = ImagePicker();

  Future<bool> _ensureAuthenticated() async {
    final auth = context.read<AuthController>();
    if (auth.isAuthenticated) return true;
    return auth.loginDemoPatient(isArabic: widget.isArabic);
  }

  Future<void> _pickAndAnalyze(ImageSource source) async {
    final picked = await _picker.pickImage(source: source, imageQuality: 92);
    if (picked == null || !mounted) return;

    final bytes = await picked.readAsBytes();
    if (!mounted) return;

    final ok = await _ensureAuthenticated();
    if (!ok || !mounted) return;

    final filename = picked.name.isNotEmpty ? picked.name : 'upload.png';
    await context.read<RadiologyController>().analyzeBytesForActiveMode(
          imageBytes: bytes,
          filename: filename,
          isArabic: widget.isArabic,
        );
  }

  Future<void> _runSample(DiagnosticMode mode) async {
    final ok = await _ensureAuthenticated();
    if (!ok || !mounted) return;
    await context.read<RadiologyController>().analyzeSampleForMode(
          mode,
          isArabic: widget.isArabic,
        );
  }

  String _modalityTitle(RadiologyResultModel result, bool isAr) {
    switch (result.modality) {
      case 'chest_xray':
        return isAr ? 'أشعة صدر (Chest X-Ray)' : 'Chest X-Ray';
      case 'brain_mri':
        return isAr ? 'رنين مغناطيسي للمخ (Brain MRI)' : 'Brain MRI';
      case 'bone_xray':
        return isAr ? 'أشعة عظام ومفاصل (Bone X-Ray)' : 'Musculoskeletal X-Ray';
      default:
        return isAr
            ? (result.detectedScanCategoryAr ?? 'صورة أشعة غير مدعومة حالياً')
            : (result.detectedScanCategory ?? 'Unsupported Scan Modality');
    }
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final auth = context.watch<AuthController>();
    final controller = context.watch<RadiologyController>();
    final radResult = controller.result;
    final docResult = controller.documentResult;
    final gradcamBytes = controller.gradcamBytes;
    final selectedBytes = controller.selectedImageBytes;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          _buildModeAndUploadCard(isAr, auth, controller),
          if (controller.errorMessage != null) ...<Widget>[
            const SizedBox(height: 12),
            ClinicalErrorBanner(message: controller.errorMessage!),
          ],
          if (controller.isAnalyzing) ...<Widget>[
            const SizedBox(height: 12),
            _buildAnalyzingIndicator(isAr, controller),
          ],

          // Image Lightbox / Document Preview
          if (selectedBytes != null || gradcamBytes != null) ...<Widget>[
            const SizedBox(height: 14),
            if (controller.activeMode == DiagnosticMode.radiology ||
                gradcamBytes != null)
              _buildRadiologyLightboxCard(
                isAr: isAr,
                originalBytes: selectedBytes,
                gradcamBytes: gradcamBytes,
                controller: controller,
              )
            else if (selectedBytes != null)
              _buildDocumentPreviewCard(isAr, selectedBytes),
          ],

          // Radiology Stage 1 & Stage 2 Output
          if (radResult != null) ...<Widget>[
            const SizedBox(height: 14),
            if (!radResult.isSupported)
              _buildUnsupportedCard(radResult, isAr)
            else ...<Widget>[
              _buildRouterAndSpecialtyCard(radResult, isAr),
              const SizedBox(height: 12),
              _buildFindingsCard(radResult, isAr),
              if ((isAr ? radResult.homeCareTipsAr : radResult.homeCareTips)
                  .isNotEmpty) ...<Widget>[
                const SizedBox(height: 12),
                _buildHomeCareCard(radResult, isAr),
              ],
            ],
            const SizedBox(height: 12),
            _buildDisclaimerCard(
              isAr ? radResult.disclaimerAr : radResult.disclaimer,
            ),
          ],

          // Prescription / Lab Report Output
          if (docResult != null && radResult == null) ...<Widget>[
            const SizedBox(height: 14),
            _buildDocumentHeaderCard(docResult, isAr),
            const SizedBox(height: 12),
            if (docResult.modality == 'Prescription')
              _buildPrescriptionCard(docResult, isAr)
            else if (docResult.modality == 'Lab_Report')
              _buildLabReportCard(docResult, isAr)
            else
              _buildGenericDocCard(docResult, isAr),
            if (docResult.ocrLines.isNotEmpty) ...<Widget>[
              const SizedBox(height: 12),
              _buildRawOcrAccordion(docResult.ocrLines, isAr),
            ],
            if ((docResult.suggestedSpecialty ?? '').isNotEmpty &&
                widget.onViewDoctorsForSpecialty != null) ...<Widget>[
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: () => widget.onViewDoctorsForSpecialty!(
                  docResult.suggestedSpecialty!,
                ),
                icon: const Icon(Icons.local_hospital_outlined, size: 17),
                label: Text(
                  isAr
                      ? 'استشارة أطباء: ${ClinicalLabels.translateSpecialty(docResult.suggestedSpecialty, isArabic: true)}'
                      : 'Find Specialists: ${docResult.suggestedSpecialty}',
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildModeAndUploadCard(
    bool isAr,
    AuthController auth,
    RadiologyController controller,
  ) {
    final isBusy = controller.isAnalyzing || auth.isLoading;
    final mode = controller.activeMode;

    final subtitle = switch (mode) {
      DiagnosticMode.radiology => isAr
          ? 'توجيه ذكي + نموذج متخصص + خريطة حرارية Grad-CAM'
          : 'Stage 1 Modality Router + Specialist Model + Grad-CAM',
      DiagnosticMode.prescription => isAr
          ? 'قراءة الروشتة بالذكاء الاصطناعي ومطابقة 28,973 دواء مصري'
          : 'Handwritten Prescription OCR + Egyptian Drug Formulary Match',
      DiagnosticMode.labReport => isAr
          ? 'استخراج التحاليل الطبية ومقارنة المعدلات المرجعية'
          : 'Automated Blood Lab Panel Parser & Reference Range Audit',
    };

    final sampleLabel = switch (mode) {
      DiagnosticMode.radiology =>
        isAr ? 'تجربة عينة أشعة صدر' : 'Sample Chest X-Ray',
      DiagnosticMode.prescription =>
        isAr ? 'تجربة عينة روشتة' : 'Sample Prescription',
      DiagnosticMode.labReport =>
        isAr ? 'تجربة عينة تحاليل' : 'Sample Lab Report',
    };

    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            isAr ? 'التشخيص بالصور الطبية والمستندات' : 'Unified Clinical Imaging & OCR',
            style: const TextStyle(
              fontSize: 15.5,
              fontWeight: FontWeight.w700,
              color: AppTheme.textMain,
            ),
          ),
          const SizedBox(height: 3),
          Text(
            subtitle,
            style: const TextStyle(
              fontSize: 12,
              color: AppTheme.textSecondary,
            ),
          ),
          const SizedBox(height: 12),

          // 3-Mode Segmented Selector: أشعة | روشتة | تحاليل
          SizedBox(
            width: double.infinity,
            child: SegmentedButton<DiagnosticMode>(
              showSelectedIcon: false,
              segments: <ButtonSegment<DiagnosticMode>>[
                ButtonSegment<DiagnosticMode>(
                  value: DiagnosticMode.radiology,
                  icon: const Icon(Icons.layers_outlined, size: 15),
                  label: Text(
                    isAr ? 'أشعة' : 'Radiology',
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
                ButtonSegment<DiagnosticMode>(
                  value: DiagnosticMode.prescription,
                  icon: const Icon(Icons.medication_outlined, size: 15),
                  label: Text(
                    isAr ? 'روشتة' : 'Rx OCR',
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
                ButtonSegment<DiagnosticMode>(
                  value: DiagnosticMode.labReport,
                  icon: const Icon(Icons.biotech_outlined, size: 15),
                  label: Text(
                    isAr ? 'تحاليل' : 'Lab Report',
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
              ],
              selected: <DiagnosticMode>{mode},
              onSelectionChanged: isBusy
                  ? null
                  : (selection) {
                      if (selection.isNotEmpty) {
                        controller.setDiagnosticMode(selection.first);
                      }
                    },
            ),
          ),
          const SizedBox(height: 14),

          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              FilledButton.icon(
                onPressed:
                    isBusy ? null : () => _pickAndAnalyze(ImageSource.gallery),
                icon: const Icon(Icons.upload_file_outlined, size: 17),
                label: Text(
                  isAr ? 'رفع صورة وتحليلها' : 'Pick & Analyze Image',
                ),
              ),
              if (!kIsWeb)
                OutlinedButton.icon(
                  onPressed:
                      isBusy ? null : () => _pickAndAnalyze(ImageSource.camera),
                  icon: const Icon(Icons.camera_alt_outlined, size: 17),
                  label: Text(isAr ? 'كاميرا' : 'Camera'),
                ),
              OutlinedButton.icon(
                onPressed: isBusy ? null : () => _runSample(mode),
                icon: const Icon(
                  Icons.play_circle_outline,
                  size: 17,
                  color: AppTheme.primary,
                ),
                label: Text(
                  sampleLabel,
                  style: const TextStyle(color: AppTheme.primary),
                ),
              ),
              if (controller.selectedFilename != null)
                TextButton.icon(
                  onPressed: isBusy ? null : controller.reset,
                  icon: const Icon(Icons.refresh, size: 16),
                  label: Text(isAr ? 'مسح' : 'Clear'),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildAnalyzingIndicator(bool isAr, RadiologyController controller) {
    final stage = controller.progressStage;
    final mode = controller.activeMode;

    final String msg;
    final double progress;
    if (mode == DiagnosticMode.radiology) {
      if (stage == AnalysisProgressStage.routing) {
        msg = isAr
            ? '1/2 جاري توجيه نوع الأشعة (Stage 1 Router)...'
            : '1/2 Routing scan modality (Stage 1)...';
        progress = 0.4;
      } else {
        msg = isAr
            ? '2/2 جاري التحليل وتوليد خريطة Grad-CAM...'
            : '2/2 Analyzing & generating Grad-CAM...';
        progress = 0.8;
      }
    } else if (mode == DiagnosticMode.prescription) {
      msg = isAr
          ? 'جاري قراءة الروشتة ومطابقة الأدوية المصرية...'
          : 'Reading prescription text and matching Egyptian formulary...';
      progress = 0.65;
    } else {
      msg = isAr
          ? 'جاري استخراج نتائج التحاليل ومقارنتها بالنطاق المرجعي...'
          : 'Extracting lab analytes and checking reference ranges...';
      progress = 0.65;
    }

    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(
                  strokeWidth: 2.5,
                  color: AppTheme.primary,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  msg,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 5,
              backgroundColor: AppTheme.bgSubtle,
              valueColor:
                  const AlwaysStoppedAnimation<Color>(AppTheme.primary),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRadiologyLightboxCard({
    required bool isAr,
    required Uint8List? originalBytes,
    required Uint8List? gradcamBytes,
    required RadiologyController controller,
  }) {
    final hasOriginal = originalBytes != null;
    final hasGradcam = gradcamBytes != null;
    final mode = controller.viewMode;

    return ClinicalCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            isAr
                ? 'عارض الأشعة والانتباه البصري (Grad-CAM)'
                : 'Radiology Lightbox & Grad-CAM',
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: AppTheme.textMain,
            ),
          ),
          if (hasGradcam && hasOriginal) ...<Widget>[
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: SegmentedButton<RadiologyViewMode>(
                showSelectedIcon: false,
                segments: <ButtonSegment<RadiologyViewMode>>[
                  const ButtonSegment<RadiologyViewMode>(
                    value: RadiologyViewMode.gradcam,
                    label: Text('Grad-CAM', style: TextStyle(fontSize: 11.5)),
                  ),
                  ButtonSegment<RadiologyViewMode>(
                    value: RadiologyViewMode.original,
                    label: Text(
                      isAr ? 'الأصلية' : 'Original',
                      style: const TextStyle(fontSize: 11.5),
                    ),
                  ),
                  ButtonSegment<RadiologyViewMode>(
                    value: RadiologyViewMode.sideBySide,
                    label: Text(
                      isAr ? 'جنباً إلى جنب' : 'Side-by-Side',
                      style: const TextStyle(fontSize: 11.5),
                    ),
                  ),
                ],
                selected: <RadiologyViewMode>{mode},
                onSelectionChanged: (sel) {
                  if (sel.isNotEmpty) controller.setViewMode(sel.first);
                },
              ),
            ),
          ],
          const SizedBox(height: 12),
          if (mode == RadiologyViewMode.sideBySide &&
              hasOriginal &&
              hasGradcam)
            Row(
              children: <Widget>[
                Expanded(
                  child: _lightboxFrame(
                    bytes: originalBytes,
                    caption: isAr ? 'الأصلية' : 'Original',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _lightboxFrame(
                    bytes: gradcamBytes,
                    caption: 'Grad-CAM',
                  ),
                ),
              ],
            )
          else
            _lightboxFrame(
              bytes: (hasGradcam &&
                      (mode == RadiologyViewMode.gradcam || !hasOriginal))
                  ? gradcamBytes
                  : originalBytes!,
            ),
          if (controller.result?.gradcamTarget != null) ...<Widget>[
            const SizedBox(height: 8),
            Text(
              isAr
                  ? 'نقطة تركيز Grad-CAM: ${controller.result!.gradcamTarget}'
                  : 'Grad-CAM target region: ${controller.result!.gradcamTarget}',
              style: const TextStyle(
                fontSize: 11.5,
                color: AppTheme.textSecondary,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _lightboxFrame({required Uint8List bytes, String? caption}) {
    return Column(
      children: <Widget>[
        Container(
          width: double.infinity,
          height: 230,
          decoration: BoxDecoration(
            color: const Color(0xFF020617),
            borderRadius: BorderRadius.circular(AppTheme.radiusSm),
          ),
          clipBehavior: Clip.antiAlias,
          child: Image.memory(bytes, fit: BoxFit.contain),
        ),
        if (caption != null) ...<Widget>[
          const SizedBox(height: 4),
          Text(
            caption,
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: AppTheme.textSecondary,
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildDocumentPreviewCard(bool isAr, Uint8List bytes) {
    return ClinicalCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            isAr ? 'معاينة المستند الطبي' : 'Document Preview',
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Container(
            width: double.infinity,
            height: 200,
            decoration: BoxDecoration(
              color: AppTheme.bgSubtle,
              borderRadius: BorderRadius.circular(AppTheme.radiusSm),
              border: Border.all(color: AppTheme.border),
            ),
            clipBehavior: Clip.antiAlias,
            child: Image.memory(bytes, fit: BoxFit.contain),
          ),
        ],
      ),
    );
  }

  Widget _buildDocumentHeaderCard(ImageUploadModel doc, bool isAr) {
    final isRx = doc.modality == 'Prescription';
    final isLab = doc.modality == 'Lab_Report';
    final title = isRx
        ? (isAr ? 'روشتة علاجية دوائية' : 'Medical Prescription')
        : isLab
            ? (isAr ? 'تقرير تحاليل مخبرية' : 'Blood Laboratory Report')
            : doc.modality;

    final engine = doc.ocrEngine;
    final isGemini = engine == 'gemini_vision';

    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              ClinicalBadge(
                label: title,
                backgroundColor: AppTheme.primaryLight,
                foregroundColor: AppTheme.primaryHover,
                borderColor: AppTheme.primaryBorder,
                icon: isRx ? Icons.medication : Icons.biotech,
              ),
              if (engine != null && engine.isNotEmpty)
                ClinicalBadge(
                  label: isGemini
                      ? (isAr ? 'محرك: Gemini Vision' : 'Engine: Gemini Vision')
                      : (isAr ? 'محرك محلي: Offline OCR' : 'Engine: Offline OCR'),
                  backgroundColor:
                      isGemini ? AppTheme.emeraldBg : AppTheme.bgSubtle,
                  foregroundColor:
                      isGemini ? AppTheme.emeraldText : AppTheme.textSecondary,
                  borderColor:
                      isGemini ? AppTheme.emeraldBorder : AppTheme.border,
                ),
            ],
          ),
          if ((isAr ? doc.summaryAr : doc.summaryEn)?.isNotEmpty == true) ...<Widget>[
            const SizedBox(height: 10),
            Text(
              (isAr ? doc.summaryAr : doc.summaryEn)!,
              style: const TextStyle(
                fontSize: 13,
                color: AppTheme.textSecondary,
                height: 1.45,
              ),
            ),
          ],
          const SizedBox(height: 10),
          CopySummaryButton(
            summaryText: ClinicalLabels.formatDocumentSummary(
              document: doc,
              isArabic: isAr,
            ),
            isArabic: isAr,
          ),
        ],
      ),
    );
  }

  Widget _buildPrescriptionCard(ImageUploadModel doc, bool isAr) {
    final meds = doc.medications;
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(Icons.medication_outlined,
                  size: 18, color: AppTheme.primary),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  isAr
                      ? 'الأدوية المستخرجة والمطابقة'
                      : 'Extracted & Matched Medications',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
              Text(
                '${meds.length} ${isAr ? 'أصناف' : 'items'}',
                style: AppTheme.monoStyle(
                  fontSize: 11.5,
                  color: AppTheme.textSecondary,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (meds.isEmpty)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.bgPage,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: AppTheme.border),
              ),
              child: Text(
                isAr
                    ? 'لم يتم تأكيد أسماء أدوية تلقائياً بدقة كافية. يرجى مراجعة النص المقروء أدناه مع الصيدلي.'
                    : 'No high-confidence medication match confirmed. Review raw OCR text below with a pharmacist.',
                style: const TextStyle(
                  fontSize: 12.5,
                  color: AppTheme.textSecondary,
                ),
              ),
            )
          else
            ...List<Widget>.generate(meds.length, (i) {
              final m = meds[i];
              final pct = (m.matchConfidence * 100).round();
              final isHigh = m.matchConfidence >= 0.88;
              final formLabel = ClinicalLabels.translateDosageForm(
                m.dosageForm,
                isArabic: isAr,
              );

              return Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppTheme.bgPage,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  border: Border.all(color: AppTheme.border),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Row(
                      children: <Widget>[
                        Text(
                          '0${i + 1}',
                          style: AppTheme.monoStyle(
                            fontSize: 11,
                            color: AppTheme.textMuted,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Directionality(
                            textDirection: TextDirection.ltr,
                            child: Text(
                              m.name,
                              style: const TextStyle(
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                                color: AppTheme.textMain,
                              ),
                            ),
                          ),
                        ),
                        ClinicalBadge(
                          label: '$pct%',
                          backgroundColor:
                              isHigh ? AppTheme.emeraldBg : AppTheme.amberBg,
                          foregroundColor: isHigh
                              ? AppTheme.emeraldText
                              : AppTheme.amberText,
                          borderColor: isHigh
                              ? AppTheme.emeraldBorder
                              : AppTheme.amberBorder,
                          isMono: true,
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: <Widget>[
                        if ((m.activeIngredient ?? '').isNotEmpty)
                          ClinicalBadge(
                            label: isAr
                                ? 'المادة الفعالة: ${m.activeIngredient}'
                                : 'Active: ${m.activeIngredient}',
                            backgroundColor: AppTheme.primaryLight,
                            foregroundColor: AppTheme.primaryHover,
                            borderColor: AppTheme.primaryBorder,
                          ),
                        if (formLabel.isNotEmpty &&
                            m.dosageForm != 'Pharmaceutical Preparation' &&
                            m.dosageForm != 'Pharmacy Product')
                          ClinicalBadge(label: formLabel),
                      ],
                    ),
                    if (m.dosage.trim().isNotEmpty) ...<Widget>[
                      const SizedBox(height: 8),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 7,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius:
                              BorderRadius.circular(AppTheme.radiusSm),
                          border: Border.all(color: AppTheme.border),
                        ),
                        child: Text(
                          isAr
                              ? 'الجرعة: ${m.dosage}'
                              : 'Dosage: ${m.dosage}',
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w500,
                            color: AppTheme.textMain,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }

  Widget _buildLabReportCard(ImageUploadModel doc, bool isAr) {
    final analytes = doc.analytes;
    final abnormalCount = analytes.where((a) => !a.isNormal).length;

    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(Icons.analytics_outlined,
                  size: 18, color: AppTheme.primary),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  isAr ? 'مؤشرات التحاليل المخبرية' : 'Laboratory Analytes',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
              ClinicalBadge(
                label: abnormalCount > 0
                    ? (isAr
                        ? '$abnormalCount خارج النطاق'
                        : '$abnormalCount abnormal')
                    : (isAr ? 'ضمن النطاق' : 'All Normal'),
                backgroundColor:
                    abnormalCount > 0 ? AppTheme.amberBg : AppTheme.emeraldBg,
                foregroundColor: abnormalCount > 0
                    ? AppTheme.amberText
                    : AppTheme.emeraldText,
                borderColor: abnormalCount > 0
                    ? AppTheme.amberBorder
                    : AppTheme.emeraldBorder,
                isMono: true,
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (analytes.isEmpty)
            Text(
              isAr
                  ? 'تعذر مطابقة فحوصات مخبرية تلقائياً. راجع النص المستخرج أدناه.'
                  : 'No matching lab analytes parsed. Review extracted OCR text below.',
              style: const TextStyle(
                fontSize: 12.5,
                color: AppTheme.textSecondary,
              ),
            )
          else
            ...analytes.map((item) {
              final badgeBg = item.isHigh
                  ? AppTheme.crimsonBg
                  : item.isLow
                      ? AppTheme.amberBg
                      : AppTheme.emeraldBg;
              final badgeFg = item.isHigh
                  ? AppTheme.crimsonText
                  : item.isLow
                      ? AppTheme.amberText
                      : AppTheme.emeraldText;
              final badgeBorder = item.isHigh
                  ? AppTheme.crimsonBorder
                  : item.isLow
                      ? AppTheme.amberBorder
                      : AppTheme.emeraldBorder;
              final statusLabel = item.isHigh
                  ? (isAr ? '↑ مرتفع HIGH' : '↑ HIGH')
                  : item.isLow
                      ? (isAr ? '↓ منخفض LOW' : '↓ LOW')
                      : (isAr ? '✓ طبيعي NORMAL' : '✓ NORMAL');

              return Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppTheme.bgPage,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  border: Border.all(
                    color: item.isNormal ? AppTheme.border : badgeBorder,
                  ),
                ),
                child: Row(
                  children: <Widget>[
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text(
                            isAr ? (item.nameAr ?? item.name) : item.name,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.textMain,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Directionality(
                            textDirection: TextDirection.ltr,
                            child: Text(
                              '${item.value} ${item.unit}  •  Ref: ${item.referenceRange}',
                              style: AppTheme.monoStyle(
                                fontSize: 11.5,
                                color: AppTheme.textSecondary,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    ClinicalBadge(
                      label: statusLabel,
                      backgroundColor: badgeBg,
                      foregroundColor: badgeFg,
                      borderColor: badgeBorder,
                      isMono: true,
                    ),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }

  Widget _buildGenericDocCard(ImageUploadModel doc, bool isAr) {
    return ClinicalCard(
      child: Text(
        doc.extractedText ??
            (isAr ? 'تم استلام المستند للمراجعة.' : 'Document received.'),
        style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
      ),
    );
  }

  Widget _buildRawOcrAccordion(List<String> lines, bool isAr) {
    return ClinicalCard(
      padding: EdgeInsets.zero,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppTheme.radiusMd),
        child: Material(
          type: MaterialType.transparency,
          child: ExpansionTile(
            title: Text(
              isAr
                  ? 'النص المقروء من الصورة (${lines.length} سطر)'
                  : 'Raw Extracted OCR Text (${lines.length} lines)',
              style: const TextStyle(
                fontSize: 12.5,
                fontWeight: FontWeight.w700,
                color: AppTheme.textMain,
              ),
            ),
            children: <Widget>[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                color: AppTheme.bgSubtle,
                child: Directionality(
                  textDirection: TextDirection.ltr,
                  child: SelectableText(
                    lines.join('\n'),
                    style: AppTheme.monoStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w400,
                      color: AppTheme.textMain,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildUnsupportedCard(RadiologyResultModel result, bool isAr) {
    final summary = isAr ? result.summaryAr : result.summaryEn;
    return ClinicalCard(
      color: AppTheme.amberBg,
      borderColor: AppTheme.amberBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(Icons.warning_amber_rounded, color: AppTheme.amber),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  _modalityTitle(result, isAr),
                  style: const TextStyle(
                    fontSize: 14.5,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.amberText,
                  ),
                ),
              ),
            ],
          ),
          if (summary.isNotEmpty) ...<Widget>[
            const SizedBox(height: 8),
            Text(
              summary,
              style: const TextStyle(fontSize: 13, color: AppTheme.textMain),
            ),
          ],
          const SizedBox(height: 8),
          Text(
            isAr
                ? 'التخصص الموصى به: ${ClinicalLabels.translateSpecialty(result.recommendedSpecialty, isArabic: true)}'
                : 'Recommended Specialty: ${result.recommendedSpecialty}',
            style: const TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w700,
              color: AppTheme.primary,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRouterAndSpecialtyCard(RadiologyResultModel result, bool isAr) {
    final confidencePct = (result.confidence * 100).toStringAsFixed(1);
    final summary = isAr ? result.summaryAr : result.summaryEn;
    final specialtyLabel = ClinicalLabels.translateSpecialty(
      result.recommendedSpecialty,
      isArabic: isAr,
    );

    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              ClinicalBadge(
                label: _modalityTitle(result, isAr),
                backgroundColor: AppTheme.primaryLight,
                foregroundColor: AppTheme.primaryHover,
                borderColor: AppTheme.primaryBorder,
              ),
              ClinicalBadge(
                label: isAr
                    ? 'ثقة الموجه: $confidencePct%'
                    : 'Router: $confidencePct%',
                isMono: true,
              ),
              if (result.overallTier.isNotEmpty ||
                  result.overallTierAr.isNotEmpty)
                ClinicalBadge(
                  label: isAr ? result.overallTierAr : result.overallTier,
                ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: AppTheme.primaryLight,
              borderRadius: BorderRadius.circular(AppTheme.radiusSm),
              border: Border.all(color: AppTheme.primaryBorder),
            ),
            child: Row(
              children: <Widget>[
                const Icon(
                  Icons.local_hospital_outlined,
                  color: AppTheme.primary,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        isAr ? 'التخصص الموصى به' : 'Recommended Specialty',
                        style: const TextStyle(
                          fontSize: 11.5,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                      Text(
                        specialtyLabel,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.textMain,
                        ),
                      ),
                    ],
                  ),
                ),
                if (widget.onViewDoctorsForSpecialty != null)
                  TextButton(
                    onPressed: () => widget.onViewDoctorsForSpecialty!(
                      result.recommendedSpecialty,
                    ),
                    child: Text(isAr ? 'الأطباء' : 'Doctors'),
                  ),
              ],
            ),
          ),
          if (summary.isNotEmpty) ...<Widget>[
            const SizedBox(height: 10),
            Text(
              summary,
              style: const TextStyle(
                fontSize: 13,
                height: 1.45,
                color: AppTheme.textMain,
              ),
            ),
          ],
          if (result.specialistModel != null ||
              result.inferenceTimeMs != null) ...<Widget>[
            const SizedBox(height: 8),
            Text(
              '${result.specialistModel ?? ''} • ${result.inferenceTimeMs?.toStringAsFixed(0) ?? '-'} ms',
              style: AppTheme.monoStyle(
                fontSize: 11,
                fontWeight: FontWeight.w500,
                color: AppTheme.textMuted,
              ),
            ),
          ],
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: CopySummaryButton(
              summaryText: ClinicalLabels.formatRadiologySummary(
                result: result,
                isArabic: isAr,
              ),
              isArabic: isAr,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFindingsCard(RadiologyResultModel result, bool isAr) {
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            isAr
                ? 'المؤشرات الإشعاعية الأولية'
                : 'Clinical Screening Indicators',
            style: const TextStyle(
              fontSize: 14.5,
              fontWeight: FontWeight.w700,
              color: AppTheme.textMain,
            ),
          ),
          const SizedBox(height: 10),
          if (result.findings.isEmpty)
            Text(
              isAr
                  ? 'لم يتم رصد مؤشرات حادة غير طبيعية بارزة.'
                  : 'No acute pulmonary/radiological abnormality indicators elevated.',
              style: const TextStyle(
                fontSize: 13,
                color: AppTheme.textSecondary,
              ),
            )
          else
            ...result.findings.map((finding) {
              final pct = (finding.score * 100).clamp(0, 100).toDouble();
              final lower = finding.confidenceLevel.toLowerCase();
              final tierColor = lower == 'high'
                  ? AppTheme.crimson
                  : lower == 'moderate'
                      ? AppTheme.amber
                      : AppTheme.emerald;

              return Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Row(
                      children: <Widget>[
                        Expanded(
                          child: Text(
                            isAr ? finding.labelAr : finding.labelEn,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        ClinicalBadge(
                          label:
                              '${isAr ? finding.confidenceLevelAr : finding.confidenceLevel} (${pct.toStringAsFixed(1)}%)',
                          backgroundColor: tierColor.withValues(alpha: 0.1),
                          foregroundColor: tierColor,
                          borderColor: tierColor.withValues(alpha: 0.3),
                          isMono: true,
                        ),
                      ],
                    ),
                    const SizedBox(height: 5),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(4),
                      child: LinearProgressIndicator(
                        value: finding.score.clamp(0.0, 1.0),
                        minHeight: 6,
                        backgroundColor: AppTheme.bgSubtle,
                        valueColor: AlwaysStoppedAnimation<Color>(tierColor),
                      ),
                    ),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }

  Widget _buildHomeCareCard(RadiologyResultModel result, bool isAr) {
    final tips = isAr ? result.homeCareTipsAr : result.homeCareTips;
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            isAr
                ? 'إرشادات مؤقتة لحين مراجعة الطبيب'
                : 'Temporary Home-Care Guidance',
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 8),
          ...tips.map(
            (tip) => Padding(
              padding: const EdgeInsets.only(bottom: 5),
              child: Text(
                '• $tip',
                style: const TextStyle(
                  fontSize: 12.5,
                  color: AppTheme.textSecondary,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDisclaimerCard(String text) {
    if (text.isEmpty) return const SizedBox.shrink();
    return ClinicalCard(
      color: AppTheme.bgSubtle,
      elevated: false,
      padding: const EdgeInsets.all(12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Icon(
            Icons.info_outline,
            size: 17,
            color: AppTheme.textSecondary,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: const TextStyle(
                fontSize: 11.5,
                height: 1.45,
                color: AppTheme.textSecondary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
