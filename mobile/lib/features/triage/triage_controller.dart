import 'package:flutter/foundation.dart' show ChangeNotifier;

import '../../core/network/api_client.dart';
import '../../models/assessment_model.dart';
import '../../repositories/base_triage_repository.dart';
import 'body_systems_data.dart';

/// State controller for symptom triage, body-system picker, & interactive
/// follow-up questions backed by [BaseTriageRepository].
class TriageController extends ChangeNotifier {
  TriageController(this._triageRepository);

  final BaseTriageRepository _triageRepository;

  String _symptomText = '';
  String _selectedSystemId = BodySystemsCatalog.systems.first.id;
  final Set<String> _selectedSystemSymptoms = <String>{};
  String _ageGroup = 'adult';
  String _sex = 'male';
  String _duration = 'acute';
  int _severity = 5;

  AssessmentModel? _assessment;
  final Map<String, bool> _followUpAnswers = <String, bool>{};
  bool _isLoading = false;
  String? _errorMessage;

  String get symptomText => _symptomText;
  String get selectedSystemId => _selectedSystemId;
  BodySystemCategory get selectedSystem =>
      BodySystemsCatalog.systemById(_selectedSystemId);
  Set<String> get selectedSystemSymptoms =>
      Set<String>.unmodifiable(_selectedSystemSymptoms);
  String get ageGroup => _ageGroup;
  String get sex => _sex;
  String get duration => _duration;
  int get severity => _severity;
  AssessmentModel? get assessment => _assessment;
  Map<String, bool> get followUpAnswers =>
      Map<String, bool>.unmodifiable(_followUpAnswers);
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  static const List<Map<String, String>> quickExamples = <Map<String, String>>[
    <String, String>{
      'labelAr': 'حموضة وحرقان معدة',
      'labelEn': 'Acid reflux & heartburn',
      'text': 'عندي حموضة شديدة وحرقان في المعدة وارتجاع بعد الأكل',
    },
    <String, String>{
      'labelAr': 'صداع ودوخة',
      'labelEn': 'Headache & dizziness',
      'text': 'حاسس بصداع ودوخة خفيفة من الصبح',
    },
    <String, String>{
      'labelAr': 'طوارئ ألم الصدر',
      'labelEn': 'Emergency chest pain',
      'text': 'ألم ضاغط وشديد في الصدر بيمتد للذراع الأيسر مع عرق غزير وضيق تنفس',
    },
  ];

  void setSymptomText(String value) {
    _symptomText = value;
  }

  void selectBodySystem(String systemId) {
    if (_selectedSystemId == systemId) return;
    _selectedSystemId = systemId;
    notifyListeners();
  }

  /// Toggles a symptom from the Body-Systems dropdown list and updates
  /// both [_selectedSystemSymptoms] (`confirmed_symptoms`) and [_symptomText].
  void toggleSystemSymptom(
    BodySystemSymptom symptom, {
    required bool isArabic,
  }) {
    final label = symptom.localizedName(isArabic: isArabic);
    if (_selectedSystemSymptoms.contains(symptom.key)) {
      _selectedSystemSymptoms.remove(symptom.key);
      _removeSymptomLabelFromText(symptom);
    } else {
      _selectedSystemSymptoms.add(symptom.key);
      final current = _symptomText.trim();
      if (!current.contains(symptom.nameAr) &&
          !current.toLowerCase().contains(symptom.nameEn.toLowerCase())) {
        final sep = isArabic ? '، ' : ', ';
        _symptomText = current.isEmpty ? label : '$current$sep$label';
      }
    }
    notifyListeners();
  }

  void _removeSymptomLabelFromText(BodySystemSymptom symptom) {
    var parts = _symptomText
        .split(RegExp(r'[،,]'))
        .map((e) => e.trim())
        .where((e) =>
            e.isNotEmpty &&
            e != symptom.nameAr &&
            e.toLowerCase() != symptom.nameEn.toLowerCase())
        .toList(growable: false);
    _symptomText = parts.join('، ');
  }

  void clearSelectedSystemSymptoms() {
    if (_selectedSystemSymptoms.isEmpty) return;
    _selectedSystemSymptoms.clear();
    notifyListeners();
  }

  void updateIntake({
    String? ageGroup,
    String? sex,
    String? duration,
    int? severity,
  }) {
    if (ageGroup != null) _ageGroup = ageGroup;
    if (sex != null) _sex = sex;
    if (duration != null) _duration = duration;
    if (severity != null) _severity = severity;
    notifyListeners();
  }

  Map<String, dynamic> get _patientContext => <String, dynamic>{
        'age_group': _ageGroup,
        'sex': _sex,
        'duration': _duration,
        'severity': _severity,
      };

  Future<void> analyzeSymptoms({
    required String text,
    double? patientLat,
    double? patientLng,
    bool isArabic = true,
  }) async {
    var clean = text.trim();
    if (clean.isEmpty && _selectedSystemSymptoms.isNotEmpty) {
      clean = _selectedSystemSymptoms
          .map((key) => BodySystemsCatalog.findSymptomByKey(key))
          .whereType<BodySystemSymptom>()
          .map((s) => s.localizedName(isArabic: isArabic))
          .join(isArabic ? '، ' : ', ');
    }

    if (clean.length < 2) {
      _errorMessage = isArabic
          ? 'يرجى كتابة الأعراض بوضوح أو اختيارها من أجهزة الجسم (حرفين على الأقل).'
          : 'Please describe your symptoms or pick from body systems (min 2 chars).';
      notifyListeners();
      return;
    }

    _symptomText = clean;
    _isLoading = true;
    _errorMessage = null;
    _followUpAnswers.clear();
    notifyListeners();

    try {
      _assessment = await _triageRepository.createAssessment(
        text: clean,
        confirmedSymptoms: _selectedSystemSymptoms.isEmpty
            ? null
            : _selectedSystemSymptoms.toList(growable: false),
        patientLat: patientLat ?? 30.7965,
        patientLng: patientLng ?? 31.0004,
        patientContext: _patientContext,
      );
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void toggleFollowUpAnswer(String symptomKey, bool isYes) {
    if (_followUpAnswers[symptomKey] == isYes) {
      _followUpAnswers.remove(symptomKey);
    } else {
      _followUpAnswers[symptomKey] = isYes;
    }
    notifyListeners();
  }

  Future<void> submitFollowUpAnswers({
    double? patientLat,
    double? patientLng,
    bool isArabic = true,
  }) async {
    final current = _assessment;
    if (current == null) return;

    final confirmed = <String>{
      ...current.confirmedSymptoms,
      ..._selectedSystemSymptoms,
    };
    final denied = <String>{...current.deniedSymptoms};

    _followUpAnswers.forEach((symptom, isYes) {
      if (isYes) {
        confirmed.add(symptom);
        denied.remove(symptom);
      } else {
        denied.add(symptom);
        confirmed.remove(symptom);
      }
    });

    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _assessment = await _triageRepository.submitFollowUp(
        assessmentId: current.id,
        confirmedSymptoms: confirmed.toList(growable: false),
        deniedSymptoms: denied.toList(growable: false),
        patientLat: patientLat ?? 30.7965,
        patientLng: patientLng ?? 31.0004,
        patientContext: _patientContext,
      );
      _followUpAnswers.clear();
    } catch (error) {
      _errorMessage = ApiClient.formatError(error, isArabic: isArabic);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void clearResult() {
    _assessment = null;
    _followUpAnswers.clear();
    _selectedSystemSymptoms.clear();
    _errorMessage = null;
    notifyListeners();
  }
}
