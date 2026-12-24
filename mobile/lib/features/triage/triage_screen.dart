import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/services/voice_input_service.dart';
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
    this.voiceInputService,
  });

  final bool isArabic;
  final ValueChanged<String> onViewDoctorsForSpecialty;
  final BaseVoiceInputService? voiceInputService;

  @override
  State<TriageScreen> createState() => _TriageScreenState();
}

class _TriageScreenState extends State<TriageScreen>
    with SingleTickerProviderStateMixin {
  final TextEditingController _textController = TextEditingController();
  late BaseVoiceInputService _voiceService;
  late final AnimationController _micPulseController;

  bool _showBodySystems = true;
  bool _showIntakeOptions = false;
  bool _isListening = false;
  bool _isDisposed = false;
  String? _voiceError;
  String _voicePrefix = '';

  @override
  void initState() {
    super.initState();
    _voiceService = widget.voiceInputService ?? DeviceSpeechToTextService();
    _micPulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    );
  }

  @override
  void didUpdateWidget(covariant TriageScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.voiceInputService != widget.voiceInputService) {
      _voiceService.stopListening();
      _stopPulse();
      _voiceService = widget.voiceInputService ?? DeviceSpeechToTextService();
    }
  }

  @override
  void dispose() {
    _isDisposed = true;
    _micPulseController.dispose();
    _voiceService.stopListening();
    _textController.dispose();
    super.dispose();
  }

  Future<void> _callHotline(String number) async {
    final uri = Uri(scheme: 'tel', path: number);
    await launchUrl(uri, mode: LaunchMode.externalApplication);
  }

  Future<void> _openNearestEmergencyHospital(AssessmentModel assessment) async {
    final sortedEmergency = assessment.recommendedProviders
        .where((p) => p.isEmergency)
        .toList()
      ..sort(ProviderModel.compareByVerifiedPriority);
    final candidate = sortedEmergency.isNotEmpty
        ? sortedEmergency.first
        : (assessment.recommendedProviders.isNotEmpty
            ? assessment.recommendedProviders.first
            : null);

    final targetUrl = candidate?.bestMapsUrl ??
        'https://www.google.com/maps/search/?api=1&query=emergency+hospital+near+me';
    final uri = Uri.tryParse(targetUrl);
    if (uri == null) return;
    final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            widget.isArabic
                ? 'تعذر فتح خرائط الطوارئ على هذا الجهاز.'
                : 'Unable to open emergency maps on this device.',
          ),
        ),
      );
    }
  }

  Future<void> _toggleVoiceInput(
    TriageController controller,
    bool isAr,
  ) async {
    if (_isListening) {
      await _voiceService.stopListening();
      _stopPulse();
      return;
    }

    setState(() {
      _voiceError = null;
      _voicePrefix = _textController.text.trim();
    });

    final available = await _voiceService.initialize(
      onStatus: (status) {
        if (_isDisposed || !mounted) return;
        if (status == 'done' || status == 'notListening') {
          _stopPulse();
        }
      },
      onError: (errMsg) {
        if (_isDisposed || !mounted) return;
        _stopPulse();
        setState(() {
          _voiceError = _friendlyVoiceError(errMsg, isAr);
        });
      },
    );

    if (_isDisposed || !mounted) return;
    if (!available) {
      setState(() {
        _voiceError = isAr
            ? 'تعذر تشغيل الميكروفون أو تم رفض الإذن. يمكنك كتابة الأعراض يدوياً.'
            : 'Voice input unavailable or microphone permission denied. Please type symptoms.';
      });
      return;
    }

    setState(() => _isListening = true);
    _micPulseController.repeat(reverse: true);

    try {
      await _voiceService.startListening(
        isArabic: isAr,
        onResult: (words, isFinal) {
          if (_isDisposed || !mounted) return;
          final cleanWords = words.trim();
          if (cleanWords.isNotEmpty) {
            final sep = isAr ? '، ' : ', ';
            final combined = _voicePrefix.isEmpty
                ? cleanWords
                : '$_voicePrefix$sep$cleanWords';
            _textController.value = TextEditingValue(
              text: combined,
              selection: TextSelection.collapsed(offset: combined.length),
            );
            controller.setSymptomText(combined);
          }
          if (isFinal) {
            _stopPulse();
          }
        },
      );
    } catch (_) {
      if (_isDisposed || !mounted) return;
      _stopPulse();
      setState(() {
        _voiceError = isAr
            ? 'حدث خطأ أثناء التسجيل الصوتي. يرجى المحاولة أو الكتابة.'
            : 'Voice recording failed. Please try again or type manually.';
      });
    }
  }

  void _stopPulse() {
    if (_isDisposed) return;
    if (_micPulseController.isAnimating) {
      _micPulseController.stop();
      _micPulseController.value = 0.0;
    }
    if (mounted && _isListening) {
      setState(() => _isListening = false);
    }
  }

  String _friendlyVoiceError(String raw, bool isAr) {
    final lower = raw.toLowerCase();
    if (lower.contains('permission')) {
      return isAr
          ? 'تم رفض إذن الميكروفون. فعّل إذن التسجيل الصوتي من إعدادات التطبيق.'
          : 'Microphone permission denied. Enable audio permission in settings.';
    }
    if (lower.contains('no_match') || lower.contains('timeout')) {
      return isAr
          ? 'لم يتم سماع كلام واضح. اضغط الميكروفون وتحدث مرة أخرى.'
          : 'No speech detected. Tap the microphone and try speaking clearly.';
    }
    return isAr
        ? 'تعذر إتمام الإدخال الصوتي حالياً. يمكنك كتابة الأعراض يدوياً.'
        : 'Voice recognition unavailable right now. Please type symptoms.';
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
    final p = AppTheme.of(context);
    final controller = context.watch<TriageController>();
    final assessment = controller.assessment;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(14, 4, 14, 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          _buildInputCard(controller, p, isAr),
          if (controller.errorMessage != null) ...<Widget>[
            const SizedBox(height: 12),
            ClinicalErrorBanner(message: controller.errorMessage!),
          ],
          if (controller.isLoading) ...<Widget>[
            const SizedBox(height: 14),
            ClinicalCard(
              child: Row(
                children: <Widget>[
                  SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.5,
                      color: p.primary,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      isAr
                          ? 'جاري تحليل الأعراض ومطابقتها سريرياً...'
                          : 'Evaluating symptoms with calibrated triage model...',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w500,
                        color: p.textMain,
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
              _buildCrisisAlertCard(controller, p, isAr)
            else if (assessment.status == 'emergency_alert')
              _buildEmergencyCard(assessment, controller, p, isAr)
            else if (assessment.status == 'more_symptoms_needed')
              _buildFollowUpCard(assessment, controller, p, isAr)
            else
              _buildDossierCard(assessment, controller, p, isAr),
          ],
          const SizedBox(height: 16),
          _buildBodySystemsSection(controller, p, isAr),
          const SizedBox(height: 12),
          _buildIntakeOptionsCard(controller, p, isAr),
        ],
      ),
    );
  }

  Widget _buildInputCard(
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    return ClinicalCard(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Text(
            isAr
                ? 'الفرز السريري الذكي للأعراض'
                : 'Clinical Symptom Triage',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 16.5,
              fontWeight: FontWeight.w700,
              color: p.textMain,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            isAr
                ? 'اكتب الأعراض أو اضغط الميكروفون للتحدث باللهجة المصرية'
                : 'Type your symptoms or tap the mic for voice input',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 11.5,
              height: 1.35,
              color: p.textSecondary,
            ),
          ),
          const SizedBox(height: 12),

          // Symptom Input with Integrated Egyptian Arabic Voice Mic
          TextField(
            controller: _textController,
            maxLines: 3,
            minLines: 2,
            onChanged: (val) {
              controller.setSymptomText(val);
              setState(() {});
            },
            style: TextStyle(color: p.textMain, fontSize: 13.5),
            decoration: InputDecoration(
              hintText: isAr
                  ? 'مثال: عندي صداع ودوخة وحرقان في المعدة من الصبح...'
                  : 'e.g., severe burning stomach pain and acid reflux after eating...',
              hintStyle: TextStyle(
                fontSize: 12,
                color: p.textMuted,
              ),
              suffixIcon: Row(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  if (_textController.text.isNotEmpty)
                    IconButton(
                      onPressed: controller.isLoading
                          ? null
                          : () {
                              _textController.clear();
                              controller.setSymptomText('');
                              setState(() {});
                            },
                      tooltip: isAr ? 'مسح' : 'Clear',
                      icon: Icon(Icons.close, size: 17, color: p.textMuted),
                    ),
                  _buildMicSuffixButton(controller, p, isAr),
                ],
              ),
            ),
          ),

          if (_isListening) ...<Widget>[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
              decoration: BoxDecoration(
                color: p.crimsonBg,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: p.crimsonBorder),
              ),
              child: Row(
                children: <Widget>[
                  Icon(Icons.graphic_eq, size: 16, color: p.crimson),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      isAr
                          ? 'جاري الاستماع باللهجة المصرية... تحدّث الآن'
                          : 'Listening... speak your symptoms clearly',
                      style: TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w600,
                        color: p.crimsonText,
                      ),
                    ),
                  ),
                  TextButton(
                    onPressed: () => _toggleVoiceInput(controller, isAr),
                    style: TextButton.styleFrom(
                      foregroundColor: p.crimsonText,
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                      minimumSize: const Size(0, 26),
                    ),
                    child: Text(
                      isAr ? 'إيقاف' : 'Stop',
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],

          if (_voiceError != null) ...<Widget>[
            const SizedBox(height: 8),
            ClinicalErrorBanner(
              message: _voiceError!,
              onDismiss: () => setState(() => _voiceError = null),
            ),
          ],

          const SizedBox(height: 10),

          // Quick Symptom Example Chips (mockup pill tags)
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 7,
            runSpacing: 7,
            children: TriageController.quickExamples.map((preset) {
              final label = isAr ? preset['labelAr']! : preset['labelEn']!;
              return ActionChip(
                shape: StadiumBorder(
                  side: BorderSide(color: p.border),
                ),
                backgroundColor: p.isDark
                    ? const Color(0xFF132E40)
                    : const Color(0xFFEEF6F8),
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                visualDensity: VisualDensity.compact,
                label: Text(
                  label,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: p.textMain,
                  ),
                ),
                onPressed: controller.isLoading
                    ? null
                    : () {
                        final text = preset['text']!;
                        _textController.text = text;
                        controller.setSymptomText(text);
                        setState(() {});
                      },
              );
            }).toList(growable: false),
          ),

          const SizedBox(height: 14),

          // Primary Full-Width Gradient CTA directly below input & quick chips (above the fold)
          Opacity(
            opacity: controller.isLoading ? 0.65 : 1.0,
            child: Container(
              height: 48,
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: p.isDark
                      ? const <Color>[Color(0xFF0C7484), Color(0xFF14B8A6)]
                      : const <Color>[Color(0xFF0D4F6B), Color(0xFF0F766E)],
                  begin: AlignmentDirectional.centerStart,
                  end: AlignmentDirectional.centerEnd,
                ),
                borderRadius: BorderRadius.circular(14),
                boxShadow: <BoxShadow>[
                  BoxShadow(
                    color: (p.isDark
                            ? const Color(0xFF14B8A6)
                            : const Color(0xFF0F766E))
                        .withValues(alpha: 0.28),
                    blurRadius: 12,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Material(
                color: Colors.transparent,
                child: InkWell(
                  key: const ValueKey<String>('analyze_symptoms_cta'),
                  borderRadius: BorderRadius.circular(14),
                  onTap: controller.isLoading
                      ? null
                      : () => controller.analyzeSymptoms(
                            text: _textController.text,
                            isArabic: isAr,
                          ),
                  child: Center(
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: <Widget>[
                        const Icon(
                          Icons.monitor_heart_outlined,
                          size: 19,
                          color: Colors.white,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          isAr ? 'تحليل الأعراض' : 'Analyze Symptoms',
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                            color: Colors.white,
                          ),
                        ),
                        const SizedBox(width: 8),
                        const Icon(
                          Icons.medical_services_outlined,
                          size: 17,
                          color: Colors.white70,
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildIntakeOptionsCard(
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        InkWell(
          onTap: () =>
              setState(() => _showIntakeOptions = !_showIntakeOptions),
          borderRadius: BorderRadius.circular(AppTheme.radiusSm),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
            decoration: BoxDecoration(
              color: p.bgCard,
              borderRadius: BorderRadius.circular(AppTheme.radiusMd),
              border: Border.all(color: p.border),
            ),
            child: Row(
              children: <Widget>[
                Icon(Icons.tune, size: 16, color: p.primary),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    isAr
                        ? 'بيانات المريض المبدئية (العمر، الشدة، المدة)'
                        : 'Intake Profile (Age, Sex, Duration, Severity)',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: p.textSecondary,
                    ),
                  ),
                ),
                Icon(
                  _showIntakeOptions ? Icons.expand_less : Icons.expand_more,
                  size: 18,
                  color: p.textSecondary,
                ),
              ],
            ),
          ),
        ),
        if (_showIntakeOptions) ...<Widget>[
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: p.bgCard,
              borderRadius: BorderRadius.circular(AppTheme.radiusMd),
              border: Border.all(color: p.border),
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
                      p: p,
                      onTap: () => controller.updateIntake(ageGroup: 'adult'),
                    ),
                    _choicePill(
                      label: isAr ? 'طفل' : 'Child',
                      selected: controller.ageGroup == 'child',
                      p: p,
                      onTap: () => controller.updateIntake(ageGroup: 'child'),
                    ),
                    _choicePill(
                      label: isAr ? 'كبير سن' : 'Elderly',
                      selected: controller.ageGroup == 'elderly',
                      p: p,
                      onTap: () =>
                          controller.updateIntake(ageGroup: 'elderly'),
                    ),
                    _choicePill(
                      label: isAr ? 'ذكر' : 'Male',
                      selected: controller.sex == 'male',
                      p: p,
                      onTap: () => controller.updateIntake(sex: 'male'),
                    ),
                    _choicePill(
                      label: isAr ? 'أنثى' : 'Female',
                      selected: controller.sex == 'female',
                      p: p,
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
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: p.textMain,
                      ),
                    ),
                    Expanded(
                      child: Slider(
                        value: controller.severity.toDouble(),
                        min: 1,
                        max: 10,
                        divisions: 9,
                        activeColor: p.primary,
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
      ],
    );
  }

  Widget _buildMicSuffixButton(
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    return AnimatedBuilder(
      animation: _micPulseController,
      builder: (context, child) {
        final scale =
            _isListening ? 1.0 + (_micPulseController.value * 0.16) : 1.0;
        return Transform.scale(
          scale: scale,
          child: Container(
            margin: const EdgeInsetsDirectional.only(end: 6),
            decoration: _isListening
                ? BoxDecoration(
                    shape: BoxShape.circle,
                    color: p.crimsonBg,
                    border: Border.all(color: p.crimson, width: 1.4),
                  )
                : BoxDecoration(
                    shape: BoxShape.circle,
                    color: p.primaryLight,
                  ),
            child: IconButton(
              key: const ValueKey<String>('voice_mic_button'),
              onPressed: controller.isLoading
                  ? null
                  : () => _toggleVoiceInput(controller, isAr),
              tooltip: _isListening
                  ? (isAr ? 'إيقاف التسجيل' : 'Stop Listening')
                  : (isAr
                      ? 'إدخال صوتي باللهجة المصرية'
                      : 'Egyptian Arabic Voice Input'),
              constraints: const BoxConstraints(minWidth: 36, minHeight: 36),
              padding: EdgeInsets.zero,
              icon: Icon(
                _isListening ? Icons.mic : Icons.mic_none_rounded,
                size: 20,
                color: _isListening ? p.crimson : p.primary,
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildCrisisAlertCard(
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    return ClinicalCard(
      color: p.amberBg,
      borderColor: p.amberBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Icon(Icons.support_agent, color: p.amberText),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'دعم فوري متاح — لست وحدك'
                      : 'Immediate Support Available — You Are Not Alone',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: p.textMain,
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
            style: TextStyle(fontSize: 13, color: p.textSecondary),
          ),
          const SizedBox(height: 12),
          Row(
            children: <Widget>[
              Expanded(
                child: FilledButton.icon(
                  onPressed: () => _callHotline('16328'),
                  style: FilledButton.styleFrom(
                    backgroundColor: const Color(0xFF0D4F6B),
                    foregroundColor: Colors.white,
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
                    backgroundColor: p.crimson,
                    foregroundColor: Colors.white,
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

  Widget _buildRedFlagBannerActions(
    AssessmentModel assessment,
    NilePalette p,
    bool isAr,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            key: const ValueKey<String>('emergency_call_123_btn'),
            onPressed: () => _callHotline('123'),
            style: FilledButton.styleFrom(
              backgroundColor: p.crimson,
              foregroundColor: Colors.white,
            ),
            icon: const Icon(Icons.phone_in_talk, size: 17),
            label: Text(
              isAr ? 'اتصل بالإسعاف 123 فوراً' : 'Call Ambulance 123 Now',
            ),
          ),
        ),
        const SizedBox(height: 8),
        SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            key: const ValueKey<String>('nearest_er_hospital_btn'),
            onPressed: () => _openNearestEmergencyHospital(assessment),
            style: OutlinedButton.styleFrom(
              backgroundColor: p.bgCard,
              foregroundColor: p.crimsonText,
              side: BorderSide(color: p.crimsonBorder),
            ),
            icon: Icon(Icons.local_hospital_rounded, size: 17, color: p.crimson),
            label: Text(
              isAr ? 'أقرب مستشفى طوارئ' : 'Nearest Emergency Hospital',
              style: TextStyle(
                color: p.crimsonText,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildEmergencyCard(
    AssessmentModel assessment,
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    final sortedEmergency = assessment.recommendedProviders
        .where((prov) => prov.isEmergency)
        .toList()
      ..sort(ProviderModel.compareByVerifiedPriority);
    final emergencyFacilities =
        sortedEmergency.take(3).toList(growable: false);

    return ClinicalCard(
      color: p.crimsonBg,
      borderColor: p.crimsonBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: p.crimson,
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
                        color: p.crimsonText,
                      ),
                    ),
                    Text(
                      isAr
                          ? 'توجه فوراً لأقرب قسم طوارئ'
                          : 'Seek Immediate Emergency Care',
                      style: TextStyle(
                        fontSize: 15.5,
                        fontWeight: FontWeight.w700,
                        color: p.crimsonText,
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
                color: p.bgCard,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: p.crimsonBorder),
              ),
              child: Text(
                assessment.emergencyInstructions!,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: p.textMain,
                ),
              ),
            )
          else
            Text(
              isAr
                  ? 'الأعراض المدخلة قد تشير إلى حالة طبية طارئة. لا تنتظر ولا تعتمد على الرعاية المنزلية.'
                  : 'Entered symptoms suggest a potentially urgent condition. Do not delay emergency evaluation.',
              style: TextStyle(
                fontSize: 13,
                color: p.crimsonText,
              ),
            ),
          const SizedBox(height: 12),
          _buildRedFlagBannerActions(assessment, p, isAr),
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: ShareDoctorSummaryButton(
              summaryText: ClinicalLabels.formatTriageSummary(
                assessment: assessment,
                isArabic: isAr,
              ),
              isArabic: isAr,
            ),
          ),
          if (emergencyFacilities.isNotEmpty) ...<Widget>[
            const SizedBox(height: 14),
            Text(
              isAr ? 'أقرب مستشفيات الطوارئ:' : 'Nearest Emergency Hospitals:',
              style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: p.crimsonText,
              ),
            ),
            const SizedBox(height: 8),
            ...emergencyFacilities.map(
              (prov) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: ProviderCardTile(provider: prov, isArabic: isAr),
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
    NilePalette p,
    bool isAr,
  ) {
    final answers = controller.followUpAnswers;
    return ClinicalCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Icon(Icons.quiz_outlined, color: p.primary, size: 20),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'أسئلة استيضاحية لتضييق الاحتمالات'
                      : 'Clinical Follow-Up Questions',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: p.textMain,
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
            style: TextStyle(fontSize: 12.5, color: p.textSecondary),
          ),
          const SizedBox(height: 12),
          ...assessment.followUpQuestions.map((q) {
            final current = answers[q.symptom];
            final borderColor = current == true
                ? p.emerald
                : current == false
                    ? p.borderStrong
                    : p.border;
            final bgColor = current == true
                ? p.emeraldBg
                : current == false
                    ? p.bgSubtle
                    : p.bgPage;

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
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                      color: p.textMain,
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
                            backgroundColor:
                                current == true ? p.emerald : p.bgCard,
                            foregroundColor:
                                current == true ? Colors.white : p.emeraldText,
                            side: BorderSide(
                              color:
                                  current == true ? p.emerald : p.emeraldBorder,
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
                            backgroundColor:
                                current == false ? p.nileBlue : p.bgCard,
                            foregroundColor: current == false
                                ? Colors.white
                                : p.textSecondary,
                            side: BorderSide(color: p.borderStrong),
                          ),
                          icon:
                              const Icon(Icons.thumb_down_outlined, size: 14),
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
    NilePalette p,
    bool isAr,
  ) {
    final isUrgent = assessment.isUrgent;
    final isEmerg = assessment.isCriticalEmergency;
    final hasRedFlag = isEmerg || isUrgent;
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
    final summaryText = ClinicalLabels.formatTriageSummary(
      assessment: assessment,
      isArabic: isAr,
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        // Prominent Red Flag Emergency Card at the top when high urgency / red flags detected
        if (hasRedFlag) ...<Widget>[
          ClinicalCard(
            color: p.crimsonBg,
            borderColor: p.crimsonBorder,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Row(
                  children: <Widget>[
                    Container(
                      padding: const EdgeInsets.all(7),
                      decoration: BoxDecoration(
                        color: p.crimson,
                        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                      ),
                      child: const Icon(
                        Icons.warning_amber_rounded,
                        color: Colors.white,
                        size: 18,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text(
                            isAr
                                ? (isEmerg
                                    ? 'تنبيه طوارئ: أعراض خطورة عالية'
                                    : 'حالة تستدعي تقييماً طبياً عاجلاً')
                                : (isEmerg
                                    ? 'RED-FLAG EMERGENCY ALERT'
                                    : 'URGENT CLINICAL EVALUATION'),
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: p.crimsonText,
                            ),
                          ),
                          Text(
                            isAr
                                ? 'لا تؤجل الفحص الطبي أو التوجه للطوارئ عند اشتداد الأعراض.'
                                : 'Do not delay urgent medical evaluation or emergency care.',
                            style: TextStyle(
                              fontSize: 11.5,
                              color: p.crimsonText,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                _buildRedFlagBannerActions(assessment, p, isAr),
              ],
            ),
          ),
          const SizedBox(height: 12),
        ],

        // Urgency Strip
        ClinicalCard(
          color: isEmerg
              ? p.crimsonBg
              : isUrgent
                  ? p.amberBg
                  : p.emeraldBg,
          borderColor: isEmerg
              ? p.crimsonBorder
              : isUrgent
                  ? p.amberBorder
                  : p.emeraldBorder,
          child: Row(
            children: <Widget>[
              Icon(
                isEmerg
                    ? Icons.shield_outlined
                    : isUrgent
                        ? Icons.warning_amber_rounded
                        : Icons.check_circle_outline,
                color: isEmerg
                    ? p.crimson
                    : isUrgent
                        ? p.amber
                        : p.emerald,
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
                            ? p.crimsonText
                            : isUrgent
                                ? p.amberText
                                : p.emeraldText,
                      ),
                    ),
                    if ((assessment.confidenceLevel ?? '').isNotEmpty)
                      Text(
                        isAr
                            ? 'مستوى الثقة: ${assessment.confidenceLevelAr ?? assessment.confidenceLevel}'
                            : 'Confidence: ${assessment.confidenceLevel}',
                        style: TextStyle(
                          fontSize: 11.5,
                          color: p.textSecondary,
                        ),
                      ),
                  ],
                ),
              ),
              IconButton(
                onPressed: controller.clearResult,
                tooltip: isAr ? 'فحص جديد' : 'New Check',
                icon: Icon(Icons.refresh, size: 18, color: p.textMain),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Primary Impression, Specialty CTA & Share Summary for Doctor
        ClinicalCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Text(
                isAr ? 'الاحتمال السريري الأول' : 'PRIMARY CLINICAL IMPRESSION',
                style: AppTheme.monoStyle(
                  fontSize: 10.5,
                  color: p.textMuted,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                topDiseaseTitle,
                style: TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.w700,
                  color: p.textMain,
                ),
              ),
              if (isAr && (assessment.top1DiseaseEn ?? '').isNotEmpty)
                Text(
                  assessment.top1DiseaseEn!,
                  style: AppTheme.monoStyle(
                    fontSize: 11.5,
                    color: p.textSecondary,
                  ),
                ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: <Widget>[
                  ClinicalBadge(
                    label: specialtyDisplay,
                    backgroundColor: p.primaryLight,
                    foregroundColor: p.primaryHover,
                    borderColor: p.primaryBorder,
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
                  style: TextStyle(
                    fontSize: 13,
                    height: 1.5,
                    color: p.textSecondary,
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
                child: ShareDoctorSummaryButton(
                  summaryText: summaryText,
                  isArabic: isAr,
                ),
              ),
              const SizedBox(height: 8),
              SizedBox(
                width: double.infinity,
                child: CopySummaryButton(
                  summaryText: summaryText,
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
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: p.textMain,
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
                                style: TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w600,
                                  color: p.textMain,
                                ),
                              ),
                            ),
                            Text(
                              '$pct%',
                              style: AppTheme.monoStyle(
                                fontSize: 11.5,
                                color: p.primaryHover,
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
                            backgroundColor: p.bgSubtle,
                            valueColor: AlwaysStoppedAnimation<Color>(p.primary),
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
        if (precautions.isNotEmpty ||
            homeTips.isNotEmpty ||
            watchSigns.isNotEmpty) ...<Widget>[
          const SizedBox(height: 12),
          ClinicalCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                if (precautions.isNotEmpty) ...<Widget>[
                  Text(
                    isAr ? 'الاحتياطات والتوصيات' : 'Clinical Precautions',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: p.textMain,
                    ),
                  ),
                  const SizedBox(height: 8),
                  ...precautions.map(
                    (tip) => Padding(
                      padding: const EdgeInsets.only(bottom: 5),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text(
                            '• ',
                            style: TextStyle(
                              color: p.primary,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          Expanded(
                            child: Text(
                              tip,
                              style: TextStyle(
                                fontSize: 12.5,
                                color: p.textSecondary,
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
                      color: p.primaryLight,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                      border: Border.all(color: p.primaryBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Text(
                          isAr
                              ? 'إرشادات مبدئية لحين زيارة الطبيب'
                              : 'Temporary Home-Care Guidance',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: p.primaryHover,
                          ),
                        ),
                        const SizedBox(height: 6),
                        ...homeTips.map(
                          (tip) => Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: Text(
                              '• $tip',
                              style: TextStyle(
                                fontSize: 12.5,
                                color: p.textMain,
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
                      color: p.amberBg,
                      borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                      border: Border.all(color: p.amberBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Text(
                          isAr
                              ? 'علامات إنذار تستدعي الطوارئ'
                              : 'Watch-Out Signs (Seek Immediate ER Care)',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w700,
                            color: p.amberText,
                          ),
                        ),
                        const SizedBox(height: 4),
                        ...watchSigns.map(
                          (sign) => Text(
                            '• $sign',
                            style: TextStyle(
                              fontSize: 12,
                              color: p.textMain,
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
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: p.textMain,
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

  ({Color iconColor, Color wellBg}) _organVisualStyle(
    String id,
    NilePalette p,
  ) {
    if (p.isDark) {
      return switch (id) {
        'cardiac' || 'respiratory' => (
            iconColor: const Color(0xFF22D3EE),
            wellBg: const Color(0xFF103346),
          ),
        'digestive' || 'general' => (
            iconColor: const Color(0xFF2DD4BF),
            wellBg: const Color(0xFF0E333E),
          ),
        'neuro' || 'urinary' => (
            iconColor: const Color(0xFF38BDF8),
            wellBg: const Color(0xFF102E46),
          ),
        _ => (
            iconColor: const Color(0xFF34D399),
            wellBg: const Color(0xFF0F353A),
          ),
      };
    }

    return switch (id) {
      'cardiac' || 'respiratory' => (
          iconColor: const Color(0xFFE11D48),
          wellBg: const Color(0xFFFFF1F2),
        ),
      'digestive' || 'general' => (
          iconColor: const Color(0xFFD97706),
          wellBg: const Color(0xFFFEF3C7),
        ),
      'neuro' || 'urinary' => (
          iconColor: const Color(0xFF0284C7),
          wellBg: const Color(0xFFE0F2FE),
        ),
      _ => (
          iconColor: const Color(0xFF0F766E),
          wellBg: const Color(0xFFCCFBF1),
        ),
    };
  }

  Widget _buildBodySystemsSection(
    TriageController controller,
    NilePalette p,
    bool isAr,
  ) {
    final activeSystem = controller.selectedSystem;
    final selectedKeys = controller.selectedSystemSymptoms;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        InkWell(
          onTap: () => setState(() => _showBodySystems = !_showBodySystems),
          borderRadius: BorderRadius.circular(10),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 2, vertical: 4),
            child: Row(
              children: <Widget>[
                Expanded(
                  child: Text(
                    isAr
                        ? 'أجهزة الجسم وأعضاء الإنسان'
                        : 'Human Body Systems',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      color: p.textMain,
                    ),
                  ),
                ),
                if (selectedKeys.isNotEmpty) ...<Widget>[
                  ClinicalBadge(
                    label: isAr
                        ? '${selectedKeys.length} محدد'
                        : '${selectedKeys.length} selected',
                    backgroundColor: p.primaryLight,
                    foregroundColor: p.primaryHover,
                    borderColor: p.primaryBorder,
                    isMono: true,
                  ),
                  const SizedBox(width: 6),
                ],
                Icon(
                  _showBodySystems ? Icons.expand_less : Icons.expand_more,
                  size: 20,
                  color: p.textSecondary,
                ),
              ],
            ),
          ),
        ),
        if (_showBodySystems) ...<Widget>[
          const SizedBox(height: 8),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: BodySystemsCatalog.systems.length,
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 3,
              crossAxisSpacing: 8,
              mainAxisSpacing: 8,
              childAspectRatio: 0.84,
            ),
            itemBuilder: (context, index) {
              final sys = BodySystemsCatalog.systems[index];
              final isSelected = sys.id == activeSystem.id;
              final visual = _organVisualStyle(sys.id, p);
              return InkWell(
                key: ValueKey<String>('body_system_${sys.id}'),
                onTap: controller.isLoading
                    ? null
                    : () => controller.selectBodySystem(sys.id),
                borderRadius: BorderRadius.circular(16),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    color: isSelected ? p.primaryLight : p.bgCard,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(
                      color: isSelected
                          ? (p.isDark ? p.aquaAccent : p.primary)
                          : p.border,
                      width: isSelected ? 1.6 : 1.0,
                    ),
                    boxShadow: p.isDark
                        ? null
                        : <BoxShadow>[
                            BoxShadow(
                              color: p.nileBlue.withValues(alpha: 0.05),
                              blurRadius: 10,
                              offset: const Offset(0, 3),
                            ),
                          ],
                  ),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: <Widget>[
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          color: isSelected ? p.primary : visual.wellBg,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: isSelected
                                ? Colors.transparent
                                : visual.iconColor.withValues(
                                    alpha: p.isDark ? 0.35 : 0.18,
                                  ),
                          ),
                        ),
                        child: Icon(
                          sys.icon,
                          size: 22,
                          color: isSelected ? Colors.white : visual.iconColor,
                        ),
                      ),
                      const SizedBox(height: 7),
                      Text(
                        sys.localizedName(isArabic: isAr),
                        textAlign: TextAlign.center,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 10.8,
                          height: 1.2,
                          fontWeight:
                              isSelected ? FontWeight.w700 : FontWeight.w600,
                          color: isSelected ? p.primaryHover : p.textMain,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: p.bgCard,
              borderRadius: BorderRadius.circular(AppTheme.radiusMd),
              border: Border.all(color: p.border),
            ),
            child: Wrap(
              spacing: 6,
              runSpacing: 6,
              children: activeSystem.symptoms.map((sym) {
                final isSelected = selectedKeys.contains(sym.key);
                return FilterChip(
                  selected: isSelected,
                  shape: StadiumBorder(
                    side: BorderSide(
                      color: isSelected ? p.primary : p.borderStrong,
                    ),
                  ),
                  label: Text(
                    sym.localizedName(isArabic: isAr),
                    style: TextStyle(
                      fontSize: 11.5,
                      fontWeight:
                          isSelected ? FontWeight.w700 : FontWeight.w500,
                      color: isSelected ? p.primaryHover : p.textMain,
                    ),
                  ),
                  backgroundColor: p.bgSubtle,
                  selectedColor: p.primaryLight,
                  checkmarkColor: p.primary,
                  onSelected: controller.isLoading
                      ? null
                      : (_) {
                          controller.toggleSystemSymptom(sym, isArabic: isAr);
                          _textController.text = controller.symptomText;
                        },
                );
              }).toList(growable: false),
            ),
          ),
        ],
      ],
    );
  }

  Widget _choicePill({
    required String label,
    required bool selected,
    required NilePalette p,
    required VoidCallback onTap,
  }) {
    return ChoiceChip(
      label: Text(
        label,
        style: TextStyle(fontSize: 11.5, color: p.textMain),
      ),
      selected: selected,
      selectedColor: p.primaryLight,
      checkmarkColor: p.primary,
      onSelected: (_) => onTap(),
    );
  }
}
