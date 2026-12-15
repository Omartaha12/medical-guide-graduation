import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/theme/app_theme.dart';
import '../../core/utils/clinical_labels.dart';
import '../../models/assessment_model.dart';
import '../../models/provider_model.dart';
import '../../shared/widgets/clinical_widgets.dart';
import '../providers/provider_card_tile.dart';
import 'body_systems_data.dart';
import 'triage_controller.dart';

class TriageScreen extends StatefulWidget {
  const TriageScreen({
    super.key,
    required this.isArabic,
    required this.onViewDoctorsForSpecialty,
  });

  final bool isArabic;
  final ValueChanged<String> onViewDoctorsForSpecialty;

  @override
  State<TriageScreen> createState() => _TriageScreenState();
}

class _TriageScreenState extends State<TriageScreen> {
  final TextEditingController _textController = TextEditingController();
  bool _showBodySystems = true;
  bool _showIntakeOptions = false;

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  Future<void> _callHotline(String number) async {
    final uri = Uri(scheme: 'tel', path: number);
    await launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  int _differentialWeight(String? level, int rank, int total) {
    final lower = (level ?? '').toLowerCase();
    final base = lower == 'high'
        ? 76
        : lower == 'medium'
            ? 54
            : 34;
    if (rank == 0) return base;
    final decay = rank == 1 ? (base * 0.45).round() : (base * 0.24).round();
    return total > 1 ? decay.clamp(8, 95) : base;
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final controller = context.watch<TriageController>();
    final assessment = controller.assessment;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          _buildInputCard(controller, isAr),
          if (controller.errorMessage != null) ...<Widget>[
            const SizedBox(height: 12),
            ClinicalErrorBanner(message: controller.errorMessage!),
          ],
          if (controller.isLoading) ...<Widget>[
            const SizedBox(height: 14),
            ClinicalCard(
              child: Row(
                children: <Widget>[
                  const SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.5,
                      color: AppTheme.primary,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      isAr
                          ? 'جاري تحليل الأعراض ومطابقتها سريرياً...'
                          : 'Evaluating symptoms with calibrated triage model...',
                      style: const TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
          if (assessment != null) ...<Widget>[
            const SizedBox(height: 14),
            if (assessment.status == 'safety_alert')
              _buildCrisisAlertCard(controller, isAr)
            else if (assessment.status == 'emergency_alert')
              _buildEmergencyCard(assessment, controller, isAr)
            else if (assessment.status == 'more_symptoms_needed')
              _buildFollowUpCard(assessment, controller, isAr)
            else
              _buildDossierCard(assessment, controller, isAr),
          ],
        ],
      ),
    );
  }

  Widget _buildInputCard(TriageController controller, bool isAr) {
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.primaryLight,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  border: Border.all(color: AppTheme.primaryBorder),
                ),
                child: const Icon(
                  Icons.health_and_safety_outlined,
                  color: AppTheme.primary,
                  size: 20,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      isAr ? 'الفرز السريري الذكي للأعراض' : 'Clinical Symptom Triage',
                      style: const TextStyle(
                        fontSize: 15.5,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textMain,
                      ),
                    ),
                    Text(
                      isAr
                          ? 'صف ما تشعر به بالعربية أو الإنجليزية للحصول على توجيه مبدئي دقيق'
                          : 'Describe symptoms in Arabic or English for clinical triage routing',
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          TextField(
            controller: _textController,
            maxLines: 3,
            minLines: 2,
            onChanged: controller.setSymptomText,
            decoration: InputDecoration(
              hintText: isAr
                  ? 'مثال: عندي صداع ودوخة وحرقان في المعدة من الصبح...'
                  : 'e.g., severe burning stomach pain and acid reflux after eating...',
              hintStyle: const TextStyle(
                fontSize: 12.5,
                color: AppTheme.textMuted,
              ),
            ),
          ),
          const SizedBox(height: 10),

          // Quick Example Chips
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: TriageController.quickExamples.map((preset) {
              final label = isAr ? preset['labelAr']! : preset['labelEn']!;
              return ActionChip(
                label: Text(
                  label,
                  style: const TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textMain,
                  ),
                ),
                backgroundColor: AppTheme.bgSubtle,
                side: const BorderSide(color: AppTheme.border),
                onPressed: controller.isLoading
                    ? null
                    : () {
                        final text = preset['text']!;
                        _textController.text = text;
                        controller.setSymptomText(text);
                      },
              );
            }).toList(growable: false),
          ),
          const SizedBox(height: 12),

          // Body-Systems Symptom Dropdown & Interactive Picker
          _buildBodySystemsSection(controller, isAr),
          const SizedBox(height: 10),

          // Collapsible Patient Profile Controls
          InkWell(
            onTap: () =>
                setState(() => _showIntakeOptions = !_showIntakeOptions),
            borderRadius: BorderRadius.circular(AppTheme.radiusSm),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: BoxDecoration(
                color: AppTheme.bgPage,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: AppTheme.border),
              ),
              child: Row(
                children: <Widget>[
                  const Icon(
                    Icons.tune,
                    size: 16,
                    color: AppTheme.primary,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      isAr
                          ? 'بيانات المريض المبدئية (العمر، الشدة، المدة)'
                          : 'Intake Profile (Age, Sex, Duration, Severity)',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ),
                  Icon(
                    _showIntakeOptions ? Icons.expand_less : Icons.expand_more,
                    size: 18,
                    color: AppTheme.textSecondary,
                  ),
                ],
              ),
            ),
          ),

          if (_showIntakeOptions) ...<Widget>[
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.bgPage,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: AppTheme.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: <Widget>[
                      _choicePill(
                        label: isAr ? 'بالغ' : 'Adult',
                        selected: controller.ageGroup == 'adult',
                        onTap: () => controller.updateIntake(ageGroup: 'adult'),
                      ),
                      _choicePill(
                        label: isAr ? 'طفل' : 'Child',
                        selected: controller.ageGroup == 'child',
                        onTap: () => controller.updateIntake(ageGroup: 'child'),
                      ),
                      _choicePill(
                        label: isAr ? 'كبير سن' : 'Elderly',
                        selected: controller.ageGroup == 'elderly',
                        onTap: () =>
                            controller.updateIntake(ageGroup: 'elderly'),
                      ),
                      _choicePill(
                        label: isAr ? 'ذكر' : 'Male',
                        selected: controller.sex == 'male',
                        onTap: () => controller.updateIntake(sex: 'male'),
                      ),
                      _choicePill(
                        label: isAr ? 'أنثى' : 'Female',
                        selected: controller.sex == 'female',
                        onTap: () => controller.updateIntake(sex: 'female'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: <Widget>[
                      Text(
                        isAr
                            ? 'شدة الأعراض: ${controller.severity}/10'
                            : 'Severity: ${controller.severity}/10',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      Expanded(
                        child: Slider(
                          value: controller.severity.toDouble(),
                          min: 1,
                          max: 10,
                          divisions: 9,
                          activeColor: AppTheme.primary,
                          onChanged: (v) =>
                              controller.updateIntake(severity: v.round()),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],

          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: controller.isLoading
                  ? null
                  : () => controller.analyzeSymptoms(
                        text: _textController.text,
                        isArabic: isAr,
                      ),
              icon: const Icon(Icons.search, size: 18),
              label: Text(
                isAr ? 'تحليل الأعراض وتوجيه الحالة' : 'Analyze Symptoms',
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCrisisAlertCard(TriageController controller, bool isAr) {
    return ClinicalCard(
      color: AppTheme.amberBg,
      borderColor: AppTheme.amberBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(Icons.support_agent, color: AppTheme.amberText),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'دعم فوري متاح — لست وحدك'
                      : 'Immediate Support Available — You Are Not Alone',
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            isAr
                ? 'يرجى التواصل فوراً مع خط الدعم النفسي السري في مصر أو خدمة الإسعاف والطوارئ.'
                : 'Please contact confidential mental health crisis support or emergency medical services right away.',
            style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
          ),
          const SizedBox(height: 12),
          Row(
            children: <Widget>[
              Expanded(
                child: FilledButton.icon(
                  onPressed: () => _callHotline('16328'),
                  style: FilledButton.styleFrom(
                    backgroundColor: const Color(0xFF1D4ED8),
                  ),
                  icon: const Icon(Icons.phone, size: 16),
                  label: Text(isAr ? 'الدعم: 16328' : 'Support: 16328'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: FilledButton.icon(
                  onPressed: () => _callHotline('123'),
                  style: FilledButton.styleFrom(
                    backgroundColor: AppTheme.crimson,
                  ),
                  icon: const Icon(Icons.emergency, size: 16),
                  label: Text(isAr ? 'الإسعاف: 123' : 'Ambulance: 123'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          TextButton(
            onPressed: controller.clearResult,
            child: Text(isAr ? 'تقييم جديد' : 'New Assessment'),
          ),
        ],
      ),
    );
  }

  Widget _buildEmergencyCard(
    AssessmentModel assessment,
    TriageController controller,
    bool isAr,
  ) {
    final sortedEmergency = assessment.recommendedProviders
        .where((p) => p.isEmergency)
        .toList()
      ..sort(ProviderModel.compareByVerifiedPriority);
    final emergencyFacilities =
        sortedEmergency.take(3).toList(growable: false);

    return ClinicalCard(
      color: AppTheme.crimsonBg,
      borderColor: AppTheme.crimsonBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.crimson,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                ),
                child: const Icon(
                  Icons.warning_amber_rounded,
                  color: Colors.white,
                  size: 20,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      isAr ? 'إنذار طوارئ عاجل' : 'CRITICAL RED-FLAG EMERGENCY',
                      style: AppTheme.monoStyle(
                        fontSize: 10.5,
                        color: AppTheme.crimsonText,
                      ),
                    ),
                    Text(
                      isAr
                          ? 'توجه فوراً لأقرب قسم طوارئ'
                          : 'Seek Immediate Emergency Care',
                      style: const TextStyle(
                        fontSize: 15.5,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.crimsonText,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if ((assessment.emergencyInstructions ?? '').isNotEmpty)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: AppTheme.crimsonBorder),
              ),
              child: Text(
                assessment.emergencyInstructions!,
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: AppTheme.textMain,
                ),
              ),
            )
          else
            Text(
              isAr
                  ? 'الأعراض المدخلة قد تشير إلى حالة طبية طارئة. لا تنتظر ولا تعتمد على الرعاية المنزلية.'
                  : 'Entered symptoms suggest a potentially urgent condition. Do not delay emergency evaluation.',
              style: const TextStyle(
                fontSize: 13,
                color: AppTheme.crimsonText,
              ),
            ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: () => _callHotline('123'),
              style: FilledButton.styleFrom(backgroundColor: AppTheme.crimson),
              icon: const Icon(Icons.phone_in_talk, size: 17),
              label: Text(
                isAr ? 'اتصل بالإسعاف فوراً: 123' : 'Call Ambulance Now: 123',
              ),
            ),
          ),
          if (emergencyFacilities.isNotEmpty) ...<Widget>[
            const SizedBox(height: 14),
            Text(
              isAr ? 'أقرب مستشفيات الطوارئ:' : 'Nearest Emergency Hospitals:',
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: AppTheme.crimsonText,
              ),
            ),
            const SizedBox(height: 8),
            ...emergencyFacilities.map(
              (p) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: ProviderCardTile(provider: p, isArabic: isAr),
              ),
            ),
          ],
          const SizedBox(height: 6),
          TextButton.icon(
            onPressed: controller.clearResult,
            icon: const Icon(Icons.rotate_left, size: 16),
            label: Text(isAr ? 'إعادة البدء' : 'Start Over'),
          ),
        ],
      ),
    );
  }

  Widget _buildFollowUpCard(
    AssessmentModel assessment,
    TriageController controller,
    bool isAr,
  ) {
    final answers = controller.followUpAnswers;
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(
                Icons.quiz_outlined,
                color: AppTheme.primary,
                size: 20,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'أسئلة استيضاحية لتضييق الاحتمالات'
                      : 'Clinical Follow-Up Questions',
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
              ClinicalBadge(
                label: isAr
                    ? '${assessment.conceptCount} أعراض'
                    : '${assessment.conceptCount} concepts',
                isMono: true,
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            isAr
                ? 'أجب بنعم أو لا لتأكيد الأعراض الإضافية قبل التوجيه النهائي:'
                : 'Select Yes or No for each symptom to refine triage accuracy:',
            style: const TextStyle(fontSize: 12.5, color: AppTheme.textSecondary),
          ),
          const SizedBox(height: 12),
          ...assessment.followUpQuestions.map((q) {
            final current = answers[q.symptom];
            final borderColor = current == true
                ? AppTheme.emerald
                : current == false
                    ? AppTheme.borderStrong
                    : AppTheme.border;
            final bgColor = current == true
                ? AppTheme.emeraldBg
                : current == false
                    ? AppTheme.bgSubtle
                    : Colors.white;

            return Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: bgColor,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: borderColor),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Text(
                    q.localizedQuestion(isArabic: isAr),
                    style: const TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                      color: AppTheme.textMain,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: <Widget>[
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () =>
                              controller.toggleFollowUpAnswer(q.symptom, true),
                          style: OutlinedButton.styleFrom(
                            backgroundColor: current == true
                                ? AppTheme.emerald
                                : Colors.white,
                            foregroundColor: current == true
                                ? Colors.white
                                : AppTheme.emeraldText,
                            side: BorderSide(
                              color: current == true
                                  ? AppTheme.emerald
                                  : AppTheme.emeraldBorder,
                            ),
                          ),
                          icon: const Icon(Icons.thumb_up_outlined, size: 14),
                          label: Text(isAr ? 'نعم' : 'Yes'),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () =>
                              controller.toggleFollowUpAnswer(q.symptom, false),
                          style: OutlinedButton.styleFrom(
                            backgroundColor: current == false
                                ? AppTheme.textMain
                                : Colors.white,
                            foregroundColor: current == false
                                ? Colors.white
                                : AppTheme.textSecondary,
                            side: const BorderSide(color: AppTheme.borderStrong),
                          ),
                          icon: const Icon(Icons.thumb_down_outlined, size: 14),
                          label: Text(isAr ? 'لا' : 'No'),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            );
          }),
          const SizedBox(height: 6),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              TextButton.icon(
                onPressed: controller.isLoading ? null : controller.clearResult,
                icon: const Icon(Icons.rotate_left, size: 16),
                label: Text(isAr ? 'بدء جديد' : 'Reset'),
              ),
              FilledButton.icon(
                onPressed: controller.isLoading
                    ? null
                    : () => controller.submitFollowUpAnswers(isArabic: isAr),
                icon: const Icon(Icons.check_circle_outline, size: 17),
                label: Text(
                  isAr
                      ? 'متابعة التحليل (${answers.length}/${assessment.followUpQuestions.length})'
                      : 'Submit (${answers.length}/${assessment.followUpQuestions.length})',
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDossierCard(
    AssessmentModel assessment,
    TriageController controller,
    bool isAr,
  ) {
    final isUrgent = assessment.isUrgent;
    final isEmerg = assessment.isCriticalEmergency;
    final specialtyKey = assessment.specialty ?? 'Internal Medicine';
    final specialtyDisplay = isAr
        ? (assessment.specialtyDisplayAr ??
            assessment.specialtyAr ??
            ClinicalLabels.translateSpecialty(specialtyKey, isArabic: true))
        : (assessment.specialtyDisplay ??
            ClinicalLabels.translateSpecialty(specialtyKey, isArabic: false));

    final topDiseaseTitle = isAr
        ? (assessment.top1DiseaseAr ??
            assessment.top1NameAr ??
            assessment.top1Disease ??
            '')
        : (assessment.top1DiseaseEn ?? assessment.top1Disease ?? '');

    final description = isAr
        ? (assessment.descriptionAr ?? assessment.description ?? '')
        : (assessment.descriptionEn ?? assessment.description ?? '');

    final precautions = assessment.localizedPrecautions(isArabic: isAr);
    final homeTips = assessment.localizedHomeCareTips(isArabic: isAr);
    final watchSigns = assessment.localizedWatchOutSigns(isArabic: isAr);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        // Urgency Strip
        ClinicalCard(
          color: isEmerg
              ? AppTheme.crimsonBg
              : isUrgent
                  ? AppTheme.amberBg
                  : AppTheme.emeraldBg,
          borderColor: isEmerg
              ? AppTheme.crimsonBorder
              : isUrgent
                  ? AppTheme.amberBorder
                  : AppTheme.emeraldBorder,
          child: Row(
            children: <Widget>[
              Icon(
                isEmerg
                    ? Icons.shield_outlined
                    : isUrgent
                        ? Icons.warning_amber_rounded
                        : Icons.check_circle_outline,
                color: isEmerg
                    ? AppTheme.crimson
                    : isUrgent
                        ? AppTheme.amber
                        : AppTheme.emerald,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      isAr
                          ? (isEmerg
                              ? 'أولوية طوارئ عاجلة'
                              : isUrgent
                                  ? 'تستدعي فحصاً عاجلاً خلال 24 ساعة'
                                  : 'حالة مستقرة — مراجعة العيادة المختصة')
                          : (isEmerg
                              ? 'Emergency Evaluation Recommended'
                              : isUrgent
                                  ? 'Urgent Evaluation (Within 24h)'
                                  : 'Routine Outpatient Consultation'),
                      style: TextStyle(
                        fontSize: 13.5,
                        fontWeight: FontWeight.w700,
                        color: isEmerg
                            ? AppTheme.crimsonText
                            : isUrgent
                                ? AppTheme.amberText
                                : AppTheme.emeraldText,
                      ),
                    ),
                    if ((assessment.confidenceLevel ?? '').isNotEmpty)
                      Text(
                        isAr
                            ? 'مستوى الثقة: ${assessment.confidenceLevelAr ?? assessment.confidenceLevel}'
                            : 'Confidence: ${assessment.confidenceLevel}',
                        style: const TextStyle(
                          fontSize: 11.5,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                  ],
                ),
              ),
              IconButton(
                onPressed: controller.clearResult,
                tooltip: isAr ? 'فحص جديد' : 'New Check',
                icon: const Icon(Icons.refresh, size: 18),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Primary Impression & Specialty CTA
        ClinicalCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Text(
                isAr ? 'الاحتمال السريري الأول' : 'PRIMARY CLINICAL IMPRESSION',
                style: AppTheme.monoStyle(
                  fontSize: 10.5,
                  color: AppTheme.textMuted,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                topDiseaseTitle,
                style: const TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textMain,
                ),
              ),
              if (isAr && (assessment.top1DiseaseEn ?? '').isNotEmpty)
                Text(
                  assessment.top1DiseaseEn!,
                  style: AppTheme.monoStyle(
                    fontSize: 11.5,
                    color: AppTheme.textSecondary,
                  ),
                ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: <Widget>[
                  ClinicalBadge(
                    label: specialtyDisplay,
                    backgroundColor: AppTheme.primaryLight,
                    foregroundColor: AppTheme.primaryHover,
                    borderColor: AppTheme.primaryBorder,
                    icon: Icons.medical_services_outlined,
                  ),
                  ClinicalBadge(
                    label: assessment.modelName ?? 'MultinomialNB',
                    isMono: true,
                  ),
                ],
              ),
              if (description.isNotEmpty) ...<Widget>[
                const SizedBox(height: 12),
                Text(
                  description,
                  style: const TextStyle(
                    fontSize: 13,
                    height: 1.5,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
              const SizedBox(height: 14),
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: () =>
                      widget.onViewDoctorsForSpecialty(specialtyKey),
                  icon: const Icon(Icons.local_hospital_outlined, size: 17),
                  label: Text(
                    isAr
                        ? 'عرض أطباء ($specialtyDisplay)'
                        : 'View Matching Doctors ($specialtyDisplay)',
                  ),
                ),
              ),
              const SizedBox(height: 8),
              SizedBox(
                width: double.infinity,
                child: CopySummaryButton(
                  summaryText: ClinicalLabels.formatTriageSummary(
                    assessment: assessment,
                    isArabic: isAr,
                  ),
                  isArabic: isAr,
                ),
              ),
            ],
          ),
        ),

        // Top 3 Differential Candidates
        if (assessment.top3Diseases.isNotEmpty) ...<Widget>[
          const SizedBox(height: 12),
          ClinicalCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text(
                  isAr ? 'الاحتمالات التفريقية (Top-3)' : 'Differential Candidates',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
                const SizedBox(height: 10),
                ...List<Widget>.generate(assessment.top3Diseases.length, (i) {
                  final candidate = assessment.top3Diseases[i];
                  final pct = _differentialWeight(
                    candidate.confidenceLevel ?? assessment.confidenceLevel,
                    i,
                    assessment.top3Diseases.length,
                  );
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Row(
                          children: <Widget>[
                            Expanded(
                              child: Text(
                                '#${i + 1} ${candidate.localizedName(isArabic: isAr)}',
                                style: const TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                            Text(
                              '$pct%',
                              style: AppTheme.monoStyle(
                                fontSize: 11.5,
                                color: AppTheme.primaryHover,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(4),
                          child: LinearProgressIndicator(
                            value: pct / 100.0,
                            minHeight: 6,
                            backgroundColor: AppTheme.bgSubtle,
                            valueColor: const AlwaysStoppedAnimation<Color>(
                              AppTheme.primary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  );
                }),
              ],
            ),
          ),
        ],

        // Precautions + Home Care (strictly suppressed if emergency)
        if (precautions.isNotEmpty || homeTips.isNotEmpty || watchSigns.isNotEmpty) ...<Widget>[
          const SizedBox(height: 12),
          ClinicalCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                if (precautions.isNotEmpty) ...<Widget>[
                  Text(
                    isAr ? 'الاحتياطات والتوصيات' : 'Clinical Precautions',
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.textMain,
                    ),
                  ),
                  const SizedBox(height: 8),
                  ...precautions.map(
                    (tip) => Padding(
                      padding: const EdgeInsets.only(bottom: 5),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          const Text(
                            '• ',
                            style: TextStyle(
                              color: AppTheme.primary,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          Expanded(
                            child: Text(
                              tip,
                              style: const TextStyle(
                                fontSize: 12.5,
                                color: AppTheme.textSecondary,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
                if (homeTips.isNotEmpty) ...<Widget>[
                  if (precautions.isNotEmpty) const SizedBox(height: 10),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.primaryLight,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                      border: Border.all(color: AppTheme.primaryBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Text(
                          isAr
                              ? 'إرشادات مبدئية لحين زيارة الطبيب'
                              : 'Temporary Home-Care Guidance',
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.primaryHover,
                          ),
                        ),
                        const SizedBox(height: 6),
                        ...homeTips.map(
                          (tip) => Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: Text(
                              '• $tip',
                              style: const TextStyle(
                                fontSize: 12.5,
                                color: AppTheme.textMain,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
                if (watchSigns.isNotEmpty) ...<Widget>[
                  const SizedBox(height: 10),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: AppTheme.amberBg,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                      border: Border.all(color: AppTheme.amberBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Text(
                          isAr
                              ? 'علامات إنذار تستدعي الطوارئ'
                              : 'Watch-Out Signs (Seek Immediate ER Care)',
                          style: const TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.amberText,
                          ),
                        ),
                        const SizedBox(height: 4),
                        ...watchSigns.map(
                          (sign) => Text(
                            '• $sign',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppTheme.textMain,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],

        if (assessment.recommendedProviders.isNotEmpty) ...<Widget>[
          const SizedBox(height: 12),
          Text(
            isAr ? 'مقدمو الرعاية المقترحون' : 'Recommended Providers Nearby',
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: AppTheme.textMain,
            ),
          ),
          const SizedBox(height: 8),
          ...(List<ProviderModel>.of(assessment.recommendedProviders)
                ..sort(ProviderModel.compareByVerifiedPriority))
              .take(3)
              .map(
                (provider) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: ProviderCardTile(
                    provider: provider,
                    isArabic: isAr,
                  ),
                ),
              ),
        ],
      ],
    );
  }

  Widget _buildBodySystemsSection(TriageController controller, bool isAr) {
    final activeSystem = controller.selectedSystem;
    final selectedKeys = controller.selectedSystemSymptoms;

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.bgPage,
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: AppTheme.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          InkWell(
            onTap: () => setState(() => _showBodySystems = !_showBodySystems),
            child: Row(
              children: <Widget>[
                const Icon(
                  Icons.category_outlined,
                  size: 16,
                  color: AppTheme.primary,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    isAr
                        ? 'أجهزة الجسم واختيار الأعراض'
                        : 'Body Systems & Symptom Picker',
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.textMain,
                    ),
                  ),
                ),
                if (selectedKeys.isNotEmpty) ...<Widget>[
                  ClinicalBadge(
                    label: isAr
                        ? '${selectedKeys.length} محدد'
                        : '${selectedKeys.length} selected',
                    backgroundColor: AppTheme.primaryLight,
                    foregroundColor: AppTheme.primaryHover,
                    borderColor: AppTheme.primaryBorder,
                    isMono: true,
                  ),
                  const SizedBox(width: 6),
                ],
                Icon(
                  _showBodySystems ? Icons.expand_less : Icons.expand_more,
                  size: 18,
                  color: AppTheme.textSecondary,
                ),
              ],
            ),
          ),
          if (_showBodySystems) ...<Widget>[
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: activeSystem.id,
              isExpanded: true,
              decoration: InputDecoration(
                filled: true,
                fillColor: Colors.white,
                labelText: isAr ? 'اختر الجهاز الطبي' : 'Select Body System',
                labelStyle: const TextStyle(
                  fontSize: 12,
                  color: AppTheme.textSecondary,
                ),
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 10,
                ),
              ),
              items: BodySystemsCatalog.systems
                  .map(
                    (sys) => DropdownMenuItem<String>(
                      value: sys.id,
                      child: Text(
                        sys.localizedName(isArabic: isAr),
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.textMain,
                        ),
                      ),
                    ),
                  )
                  .toList(growable: false),
              onChanged: controller.isLoading
                  ? null
                  : (id) {
                      if (id != null) controller.selectBodySystem(id);
                    },
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: activeSystem.symptoms.map((sym) {
                final isSelected = selectedKeys.contains(sym.key);
                return FilterChip(
                  selected: isSelected,
                  label: Text(
                    sym.localizedName(isArabic: isAr),
                    style: TextStyle(
                      fontSize: 11.5,
                      fontWeight:
                          isSelected ? FontWeight.w700 : FontWeight.w500,
                      color: isSelected
                          ? AppTheme.primaryHover
                          : AppTheme.textMain,
                    ),
                  ),
                  backgroundColor: Colors.white,
                  selectedColor: AppTheme.primaryLight,
                  checkmarkColor: AppTheme.primary,
                  side: BorderSide(
                    color:
                        isSelected ? AppTheme.primary : AppTheme.borderStrong,
                  ),
                  onSelected: controller.isLoading
                      ? null
                      : (_) {
                          controller.toggleSystemSymptom(sym, isArabic: isAr);
                          _textController.text = controller.symptomText;
                        },
                );
              }).toList(growable: false),
            ),
          ],
        ],
      ),
    );
  }

  Widget _choicePill({
    required String label,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return ChoiceChip(
      label: Text(label, style: const TextStyle(fontSize: 11.5)),
      selected: selected,
      selectedColor: AppTheme.primaryLight,
      checkmarkColor: AppTheme.primary,
      onSelected: (_) => onTap(),
    );
  }
}
