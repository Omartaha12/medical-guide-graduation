import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:material_ui/material_ui.dart';
import 'package:medical_guide_mobile/core/config/api_config.dart';
import 'package:medical_guide_mobile/core/network/api_client.dart';
import 'package:medical_guide_mobile/core/services/share_service.dart';
import 'package:medical_guide_mobile/core/services/voice_input_service.dart';
import 'package:medical_guide_mobile/core/storage/server_config_storage.dart';
import 'package:medical_guide_mobile/core/storage/theme_storage.dart';
import 'package:medical_guide_mobile/core/storage/token_storage.dart';
import 'package:medical_guide_mobile/main.dart';
import 'package:medical_guide_mobile/models/assessment_model.dart';
import 'package:medical_guide_mobile/models/auth_model.dart';
import 'package:medical_guide_mobile/models/image_analysis_model.dart';
import 'package:medical_guide_mobile/models/provider_model.dart';
import 'package:medical_guide_mobile/models/radiology_model.dart';
import 'package:medical_guide_mobile/repositories/base_auth_repository.dart';
import 'package:medical_guide_mobile/repositories/base_providers_repository.dart';
import 'package:medical_guide_mobile/repositories/base_radiology_repository.dart';
import 'package:medical_guide_mobile/repositories/base_triage_repository.dart';

class _InMemoryTokenStorage implements BaseTokenStorage {
  String? _token;
  String? _lang = 'ar';

  @override
  Future<void> clearToken() async => _token = null;

  @override
  Future<String?> readLanguage() async => _lang;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> saveLanguage(String languageCode) async => _lang = languageCode;

  @override
  Future<void> saveToken(String token) async => _token = token;
}

class _FakeServerConfigStorage implements BaseServerConfigStorage {
  _FakeServerConfigStorage([this._savedUrl]);

  String? _savedUrl;

  @override
  Future<void> clearBaseUrl() async => _savedUrl = null;

  @override
  Future<String?> getBaseUrl() async => _savedUrl;

  @override
  Future<void> saveBaseUrl(String url) async => _savedUrl = url;
}

class _FakeThemeStorage implements BaseThemeStorage {
  _FakeThemeStorage([this.savedDark]);

  bool? savedDark;

  @override
  Future<bool?> readIsDarkMode() async => savedDark;

  @override
  Future<void> saveIsDarkMode(bool isDark) async => savedDark = isDark;
}

class _FakeShareService implements BaseShareService {
  _FakeShareService({this.succeedNatively = false});

  final bool succeedNatively;
  String? lastText;
  String? lastSubject;

  @override
  Future<bool> shareText({
    required String text,
    String? subject,
  }) async {
    lastText = text;
    lastSubject = subject;
    return succeedNatively;
  }
}

class _FakeVoiceInputService implements BaseVoiceInputService {
  _FakeVoiceInputService({
    this.available = true,
    this.simulatedSpeech = 'ألم شديد في المعدة وحموضة',
  });

  final bool available;
  final String simulatedSpeech;
  bool _listening = false;
  bool? lastArabicLocaleRequested;
  void Function(String status)? _onStatus;
  void Function(String recognizedText, bool isFinal)? _onResult;

  @override
  bool get isListening => _listening;

  @override
  Future<bool> initialize({
    void Function(String status)? onStatus,
    void Function(String error)? onError,
  }) async {
    _onStatus = onStatus;
    return available;
  }

  @override
  Future<void> startListening({
    required bool isArabic,
    required void Function(String recognizedText, bool isFinal) onResult,
  }) async {
    lastArabicLocaleRequested = isArabic;
    _listening = true;
    _onResult = onResult;
  }

  void emitTranscript({bool isFinal = true}) {
    _onResult?.call(simulatedSpeech, isFinal);
    if (isFinal) {
      _listening = false;
      _onStatus?.call('done');
    }
  }

  @override
  Future<void> stopListening() async {
    _listening = false;
    _onStatus?.call('notListening');
  }
}

class _FakeAuthRepository implements BaseAuthRepository {
  UserModel? _user;
  final Map<String, ({String name, String password})> _accounts =
      <String, ({String name, String password})>{};

  @override
  Future<AuthModel> register({
    required String fullName,
    required String email,
    required String password,
  }) async {
    final normalized = email.trim().toLowerCase();
    _accounts[normalized] = (name: fullName.trim(), password: password);
    _user = UserModel(
      id: 10,
      fullName: fullName.trim(),
      email: normalized,
      role: 'patient',
      isDemo: false,
    );
    return AuthModel(
      accessToken: 'fake-registered-jwt',
      tokenType: 'bearer',
      user: _user!,
    );
  }

  @override
  Future<AuthModel> login({
    required String email,
    required String password,
  }) async {
    final normalized = email.trim().toLowerCase();
    final stored = _accounts[normalized];
    if (stored == null || stored.password != password) {
      throw Exception('Invalid email or password.');
    }
    _user = UserModel(
      id: 10,
      fullName: stored.name,
      email: normalized,
      role: 'patient',
      isDemo: false,
    );
    return AuthModel(
      accessToken: 'fake-login-jwt',
      tokenType: 'bearer',
      user: _user!,
    );
  }

  @override
  Future<AuthModel> loginDemoPatient() async {
    _user = const UserModel(
      id: 1,
      fullName: 'Demo Patient',
      email: 'demo@medicalguide.eg',
      role: 'patient',
      isDemo: true,
    );
    return AuthModel(
      accessToken: 'fake-jwt-token',
      tokenType: 'bearer',
      user: _user!,
    );
  }

  @override
  Future<void> logout() async => _user = null;

  @override
  Future<UserModel?> restoreSession() async => _user;
}

class _FakeTriageRepository implements BaseTriageRepository {
  final List<AssessmentModel> _history = <AssessmentModel>[
    AssessmentModel(
      id: 77,
      rawText: 'ألم في المعدة',
      status: 'success',
      top1DiseaseAr: 'التهاب المعدة',
      top1DiseaseEn: 'Gastritis',
      specialty: 'Gastroenterology',
      specialtyDisplayAr: 'جهاز هضمي وكبد',
      urgency: 'Normal',
      createdAt: DateTime(2026, 12, 10),
    ),
  ];
  List<String>? lastConfirmedSymptoms;
  String? lastSubmittedText;

  @override
  Future<AssessmentModel> createAssessment({
    required String text,
    List<String>? confirmedSymptoms,
    List<String>? deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  }) async {
    lastSubmittedText = text;
    lastConfirmedSymptoms = confirmedSymptoms;
    if (text.contains('الصدر') || text.toLowerCase().contains('chest pain')) {
      return AssessmentModel(
        id: 99,
        rawText: text,
        status: 'emergency_alert',
        urgency: 'Emergency',
        isEmergency: true,
        emergencyInstructions: 'توجه فوراً لأقرب قسم طوارئ.',
        homeCareTips: const <String>['Should never appear'],
        homeCareTipsAr: const <String>['نصيحة مخفية للطوارئ'],
        createdAt: DateTime(2026, 12, 10),
      );
    }

    return AssessmentModel(
      id: 42,
      rawText: text,
      status: 'more_symptoms_needed',
      conceptCount: 1,
      followUpQuestions: const <FollowUpQuestionModel>[
        FollowUpQuestionModel(
          symptom: 'acidity',
          symptomAr: 'حموضة المعدة',
          symptomEn: 'heartburn',
          questionAr: 'هل تعاني من حموضة المعدة؟',
          questionEn: 'Are you experiencing heartburn?',
        ),
      ],
      createdAt: DateTime(2026, 12, 10),
    );
  }

  @override
  Future<AssessmentModel> submitFollowUp({
    required int assessmentId,
    required List<String> confirmedSymptoms,
    required List<String> deniedSymptoms,
    double? patientLat,
    double? patientLng,
    Map<String, dynamic>? patientContext,
  }) async {
    final completed = AssessmentModel(
      id: assessmentId,
      rawText: 'حرقان في المعدة',
      status: 'success',
      top1Disease: 'GERD',
      top1DiseaseEn: 'Gastroesophageal Reflux Disease',
      top1DiseaseAr: 'ارتجاع المريء',
      specialty: 'Gastroenterology',
      specialtyDisplayAr: 'جهاز هضمي وكبد',
      confidenceLevel: 'High',
      confidenceLevelAr: 'عالي',
      top3Diseases: const <DiseaseCandidateModel>[
        DiseaseCandidateModel(
          disease: 'GERD',
          diseaseAr: 'ارتجاع المريء',
          diseaseEn: 'GERD',
          confidenceLevel: 'High',
        ),
      ],
      homeCareTipsAr: const <String>['تجنب الاستلقاء بعد الأكل مباشرة.'],
      homeCareTipsEn: const <String>['Avoid lying down right after meals.'],
      createdAt: DateTime(2026, 12, 10),
    );
    _history.add(completed);
    return completed;
  }

  @override
  Future<List<AssessmentModel>> listAssessments({
    int skip = 0,
    int limit = 50,
  }) async {
    return _history;
  }
}

class _FakeRadiologyRepository implements BaseRadiologyRepository {
  @override
  Future<RadiologyResultModel> analyzeScan({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    return const RadiologyResultModel(
      modality: 'chest_xray',
      status: 'screened_chest_xray',
      confidence: 0.94,
      findings: <RadiologyFindingModel>[
        RadiologyFindingModel(
          pathology: 'Lung Opacity',
          labelEn: 'Pulmonary Opacity',
          labelAr: 'عتامة رئوية استرشادية',
          score: 0.72,
          confidenceLevel: 'Moderate',
          confidenceLevelAr: 'متوسط',
          positiveIndicator: true,
        ),
      ],
      recommendedSpecialty: 'Pulmonology',
      homeCareTips: <String>['Consult pulmonologist'],
      homeCareTipsAr: <String>['استشر طبيب الصدرية'],
      disclaimer: 'Clinical Screening Only',
      disclaimerAr: 'تنبيه طبي استرشادي فقط',
    );
  }

  @override
  Future<ImageUploadModel> analyzeDocument({
    required Uint8List imageBytes,
    required String filename,
  }) {
    return analyzeSample(sampleType: 'prescription');
  }

  @override
  Future<ImageUploadModel> analyzeSample({required String sampleType}) async {
    if (sampleType == 'medical_scan') {
      return ImageUploadModel(
        id: 3,
        originalFilename: 'sample_chest.png',
        modality: 'Medical_Scan',
        stage1Confidence: 0.93,
        createdAt: DateTime(2026, 12, 10),
        radiologyResult: const RadiologyResultModel(
          modality: 'chest_xray',
          status: 'screened_chest_xray',
          confidence: 0.93,
          findings: <RadiologyFindingModel>[
            RadiologyFindingModel(
              pathology: 'Lung Opacity',
              labelEn: 'Pulmonary Opacity Indicator',
              labelAr: 'عتامة رئوية استرشادية',
              score: 0.72,
              confidenceLevel: 'Moderate',
              confidenceLevelAr: 'متوسط',
              positiveIndicator: true,
            ),
          ],
          recommendedSpecialty: 'Pulmonology',
          homeCareTips: <String>['Consult pulmonologist'],
          homeCareTipsAr: <String>['استشر طبيب الصدرية'],
          summaryAr: 'تم فحص أشعة الصدر في المرحلة الثانية.',
          summaryEn: 'Chest radiograph screened via Stage 2.',
          disclaimer: 'Clinical Screening Only',
          disclaimerAr: 'تنبيه طبي استرشادي فقط',
        ),
      );
    }

    if (sampleType == 'lab_report') {
      return ImageUploadModel(
        id: 2,
        originalFilename: 'sample_lab_report.png',
        modality: 'Lab_Report',
        stage1Confidence: 0.96,
        createdAt: DateTime(2026, 12, 10),
        stage2Result: const <String, dynamic>{
          'ocr_engine': 'gemini_vision',
          'suggested_specialty': 'Internal Medicine',
          'analytes': <Map<String, dynamic>>[
            <String, dynamic>{
              'name': 'Hemoglobin',
              'name_ar': 'الهيموجلوبين',
              'value': 10.2,
              'unit': 'g/dL',
              'reference_range': '12.0 - 16.0',
              'status': 'LOW',
            },
          ],
        },
      );
    }

    return ImageUploadModel(
      id: 1,
      originalFilename: 'sample_prescription.png',
      modality: 'Prescription',
      stage1Confidence: 0.95,
      createdAt: DateTime(2026, 12, 10),
      stage2Result: const <String, dynamic>{
        'ocr_engine': 'gemini_vision',
        'suggested_specialty': 'Pulmonology',
        'detected_medications': <Map<String, dynamic>>[
          <String, dynamic>{
            'drug': 'Bioticflux 750',
            'dosage': 'قرص كل 12 ساعة',
            'dosage_form': 'Tablets',
            'active_ingredient': 'Levofloxacin',
            'match_confidence': 0.95,
          },
        ],
      },
      extractedText: 'Rx\nBioticflux 750 cap',
    );
  }

  @override
  Future<List<ImageUploadModel>> listAnalyses({
    int skip = 0,
    int limit = 20,
  }) async {
    return <ImageUploadModel>[
      ImageUploadModel(
        id: 10,
        originalFilename: 'saved_rx.png',
        modality: 'Prescription',
        stage1Confidence: 0.95,
        createdAt: DateTime(2026, 12, 10),
        extractedText: 'Bioticflux 750 cap',
      ),
    ];
  }
}

class _FakeProvidersRepository implements BaseProvidersRepository {
  static const List<ProviderModel> _items = <ProviderModel>[
    ProviderModel(
      id: 99,
      doctorName: 'طبيب تجريبي',
      doctorTitle: 'أخصائي',
      specialty: 'Cardiology',
      facilityName: 'عيادة تجريبية للقلب',
      providerType: 'private_clinic',
      city: 'Tanta',
      address: 'طنطا',
      phone: '01099999999',
      rating: 5.0,
      latitude: 30.7965,
      longitude: 31.0004,
      isSample: true,
      source: 'seed_sample',
    ),
    ProviderModel(
      id: 1,
      doctorName: 'أحمد منصور',
      doctorTitle: 'استشاري',
      specialty: 'Gastroenterology',
      facilityName: 'عيادة الدلتا التخصصية',
      providerType: 'private_clinic',
      city: 'Tanta',
      address: 'شارع البحر، طنطا',
      phone: '01000000001',
      fees: 250,
      rating: 4.9,
      distanceKm: 1.4,
      estimatedDriveMinutes: 5,
      latitude: 30.7965,
      longitude: 31.0004,
      isSample: false,
      source: 'tabibak_delta_directory',
    ),
  ];

  @override
  Future<List<ProviderModel>> getNearbyProviders({
    required double lat,
    required double lng,
    String? specialty,
    String? city,
    String? providerType,
    bool? isEmergency,
    double radiusKm = 15.0,
    int limit = 20,
    bool includeLiveMap = true,
  }) async {
    return _items;
  }

  @override
  Future<List<ProviderModel>> listProviders({
    String? specialty,
    String? city,
    String? providerType,
    bool? isEmergency,
    String? search,
    double? lat,
    double? lng,
    bool includeLiveMap = true,
    int limit = 60,
  }) async {
    return _items;
  }
}

void main() {
  String? lastCopiedText;

  setUpAll(() {
    GoogleFonts.config.allowRuntimeFetching = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'Clipboard.setData') {
        final args = call.arguments as Map<dynamic, dynamic>?;
        lastCopiedText = args?['text'] as String?;
      }
      return null;
    });
  });

  Widget buildTestApp({
    Future<bool> Function()? healthChecker,
    _FakeThemeStorage? themeStorage,
    BaseVoiceInputService? voiceInputService,
    BaseShareService? shareService,
  }) {
    final storage = _InMemoryTokenStorage();
    final serverStorage = _FakeServerConfigStorage();
    final apiClient = ApiClient(
      tokenStorage: storage,
      serverConfigStorage: serverStorage,
    );
    return MedicalGuideMobileApp(
      apiClient: apiClient,
      serverConfigStorage: serverStorage,
      themeStorage: themeStorage ?? _FakeThemeStorage(),
      voiceInputService: voiceInputService ?? _FakeVoiceInputService(),
      shareService: shareService ?? _FakeShareService(),
      authRepository: _FakeAuthRepository(),
      triageRepository: _FakeTriageRepository(),
      radiologyRepository: _FakeRadiologyRepository(),
      providersRepository: _FakeProvidersRepository(),
      healthChecker: healthChecker ?? () async => true,
    );
  }

  testWidgets('Full Auth journey supports Register, Logout, Login, and History',
      (WidgetTester tester) async {
    await tester.pumpWidget(buildTestApp());
    await tester.pumpAndSettle();

    // Open Auth Modal from top bar
    await tester.tap(find.text('تسجيل الدخول'));
    await tester.pumpAndSettle();

    // Register a new account
    await tester.tap(find.text('إنشاء حساب'));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextFormField).at(0), 'عمر طه');
    await tester.enterText(find.byType(TextFormField).at(1), 'omar@test.eg');
    await tester.enterText(find.byType(TextFormField).at(2), 'secret123');

    await tester.ensureVisible(find.text('إنشاء الحساب والدخول'));
    await tester.tap(find.text('إنشاء الحساب والدخول'));
    await tester.pumpAndSettle();

    expect(find.text('متصل'), findsOneWidget);

    // Navigate to History & Account tab and inspect saved triage + imaging
    await tester.tap(find.text('السجل'));
    await tester.pumpAndSettle();

    expect(find.text('عمر طه'), findsOneWidget);
    expect(find.text('التهاب المعدة • جهاز هضمي وكبد'), findsOneWidget);

    await tester.tap(find.text('الأشعة والتحاليل (1)'));
    await tester.pumpAndSettle();
    expect(find.text('saved_rx.png'), findsOneWidget);

    // Logout from History tab
    await tester.ensureVisible(find.text('تسجيل الخروج'));
    await tester.tap(find.text('تسجيل الخروج'));
    await tester.pumpAndSettle();

    expect(find.text('دخول'), findsOneWidget);

    // Log back in using registered credentials
    await tester.enterText(find.byType(TextFormField).at(0), 'omar@test.eg');
    await tester.enterText(find.byType(TextFormField).at(1), 'secret123');
    await tester.ensureVisible(find.text('دخول'));
    await tester.tap(find.text('دخول'));
    await tester.pumpAndSettle();

    expect(find.text('عمر طه'), findsOneWidget);
  });

  testWidgets(
      'Ebn El Nil header, 2-button Emergency Bar, Dark/Light Theme & Nile Wave render cleanly without overflow',
      (WidgetTester tester) async {
    tester.view.physicalSize = const Size(360, 780);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final themeStorage = _FakeThemeStorage(false);
    await tester.pumpWidget(buildTestApp(themeStorage: themeStorage));
    await tester.pumpAndSettle();

    // Branding & Header actions
    expect(find.text('ابن النيل'), findsOneWidget);
    expect(
      find.byKey(const ValueKey<String>('theme_toggle_button')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey<String>('header_server_settings_button')),
      findsOneWidget,
    );
    expect(find.byKey(const ValueKey<String>('nile_wave_banner')), findsOneWidget);

    // Sleek 2-button Direct Emergency Bar directly below header
    expect(find.text('الإسعاف 123'), findsOneWidget);
    expect(find.text('النجدة 122'), findsOneWidget);

    // Toggle Dark Mode and confirm persistence
    await tester.tap(find.byKey(const ValueKey<String>('theme_toggle_button')));
    await tester.pumpAndSettle();
    expect(themeStorage.savedDark, isTrue);

    // Tap persistent Server Settings gear icon even while backend is online
    await tester.tap(
      find.byKey(const ValueKey<String>('header_server_settings_button')),
    );
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsOneWidget);
    await tester.tap(find.text('إلغاء'));
    await tester.pumpAndSettle();
  });

  testWidgets(
      'Symptom Triage follow-up, Doctor Share Summary, Copy Summary, and emergency actions work cleanly',
      (WidgetTester tester) async {
    final fakeShare = _FakeShareService(succeedNatively: false);
    await tester.pumpWidget(buildTestApp(shareService: fakeShare));
    await tester.pumpAndSettle();

    expect(find.text('ابن النيل'), findsOneWidget);
    expect(find.text('الفرز السريري الذكي للأعراض'), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, 'حرقان في المعدة');
    final initialAnalyze = find.text('تحليل الأعراض');
    await tester.ensureVisible(initialAnalyze);
    await tester.tap(initialAnalyze);
    await tester.pumpAndSettle();

    expect(find.text('هل تعاني من حموضة المعدة؟'), findsOneWidget);
    final yesFinder = find.text('نعم');
    await tester.ensureVisible(yesFinder);
    await tester.tap(yesFinder);
    await tester.pump();

    final submitFollowUp = find.text('متابعة التحليل (1/1)');
    await tester.ensureVisible(submitFollowUp);
    await tester.tap(submitFollowUp);
    await tester.pumpAndSettle();

    expect(find.text('ارتجاع المريء'), findsOneWidget);
    expect(find.textContaining('تجنب الاستلقاء'), findsOneWidget);

    // Share Summary for Doctor button (falls back cleanly to Clipboard when OS sheet unavailable)
    lastCopiedText = null;
    final shareBtn = find.text('مشاركة ملخص الحالة للطبيب');
    await tester.ensureVisible(shareBtn);
    await tester.tap(shareBtn);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 250));
    expect(fakeShare.lastText, contains('ابن النيل'));
    expect(fakeShare.lastText, contains('ارتجاع المريء'));
    expect(fakeShare.lastText, contains('2026-12-10'));
    expect(lastCopiedText, contains('ابن النيل'));
    expect(find.text('تم نسخ ملخص الحالة للمشاركة مع الطبيب'), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();

    // Copy Report Summary button
    lastCopiedText = null;
    final copyBtn = find.text('نسخ ملخص التقرير');
    await tester.ensureVisible(copyBtn);
    await tester.tap(copyBtn);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 250));
    await tester.pump(const Duration(milliseconds: 250));
    expect(lastCopiedText, contains('ارتجاع المريء'));
    expect(find.text('تم نسخ ملخص التقرير الطبي بنجاح'), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
  });

  testWidgets(
      'Emergency red-flag alert renders 1-tap Call 123, Nearest Hospital, and suppresses home-care tips',
      (WidgetTester tester) async {
    await tester.pumpWidget(buildTestApp());
    await tester.pumpAndSettle();

    await tester.tap(find.text('طوارئ ألم الصدر'));
    await tester.pumpAndSettle();

    final analyzeBtn = find.text('تحليل الأعراض');
    await tester.ensureVisible(analyzeBtn);
    await tester.pumpAndSettle();
    await tester.tap(analyzeBtn);
    await tester.pumpAndSettle();

    expect(find.text('اتصل بالإسعاف 123 فوراً'), findsOneWidget);
    expect(find.text('أقرب مستشفى طوارئ'), findsOneWidget);
    expect(find.textContaining('نصيحة مخفية للطوارئ'), findsNothing);
  });

  testWidgets(
      'Egyptian Arabic voice input populates symptom box cleanly',
      (WidgetTester tester) async {
    final fakeVoice = _FakeVoiceInputService(
      available: true,
      simulatedSpeech: 'ألم شديد في المعدة',
    );
    await tester.pumpWidget(buildTestApp(voiceInputService: fakeVoice));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const ValueKey<String>('voice_mic_button')));
    await tester.pump(const Duration(milliseconds: 150));

    expect(fakeVoice.lastArabicLocaleRequested, isTrue);
    expect(
      find.text('جاري الاستماع باللهجة المصرية... تحدّث الآن'),
      findsOneWidget,
    );

    fakeVoice.emitTranscript(isFinal: true);
    await tester.pumpAndSettle();

    expect(find.text('ألم شديد في المعدة'), findsOneWidget);
  });

  testWidgets(
      'Voice input handles denied microphone permission gracefully',
      (WidgetTester tester) async {
    final deniedVoice = _FakeVoiceInputService(available: false);
    await tester.pumpWidget(buildTestApp(voiceInputService: deniedVoice));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const ValueKey<String>('voice_mic_button')));
    await tester.pumpAndSettle();

    expect(
      find.textContaining('تعذر تشغيل الميكروفون أو تم رفض الإذن'),
      findsOneWidget,
    );
  });

  testWidgets(
      'Unified Diagnostics renders Radiology, Copy Summary, Prescription, and Lab OCR',
      (WidgetTester tester) async {
    await tester.pumpWidget(buildTestApp());
    await tester.pumpAndSettle();

    await tester.tap(find.text('الأشعة والروشتات'));
    await tester.pumpAndSettle();

    // Radiology Sample + Copy Summary
    await tester.ensureVisible(find.text('تجربة عينة أشعة صدر'));
    await tester.tap(find.text('تجربة عينة أشعة صدر'));
    await tester.pumpAndSettle();

    expect(find.text('عتامة رئوية استرشادية'), findsOneWidget);
    lastCopiedText = null;
    final copyRad = find.text('نسخ ملخص التقرير');
    await tester.ensureVisible(copyRad);
    await tester.tap(copyRad);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 250));
    expect(lastCopiedText, contains('chest_xray'));
    expect(find.text('تم نسخ ملخص التقرير الطبي بنجاح'), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();

    // Prescription OCR
    await tester.ensureVisible(find.text('روشتة'));
    await tester.tap(find.text('روشتة'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('تجربة عينة روشتة'));
    await tester.tap(find.text('تجربة عينة روشتة'));
    await tester.pumpAndSettle();

    expect(find.text('Bioticflux 750'), findsOneWidget);
    expect(find.textContaining('Levofloxacin'), findsOneWidget);

    // Lab OCR
    await tester.ensureVisible(find.text('تحاليل'));
    await tester.tap(find.text('تحاليل'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('تجربة عينة تحاليل'));
    await tester.tap(find.text('تجربة عينة تحاليل'));
    await tester.pumpAndSettle();

    expect(find.text('الهيموجلوبين'), findsOneWidget);
    expect(find.text('↓ منخفض LOW'), findsOneWidget);
  });

  testWidgets(
      'Providers directory sorts verified doctors before samples and EN switch works',
      (WidgetTester tester) async {
    await tester.pumpWidget(buildTestApp());
    await tester.pumpAndSettle();

    await tester.tap(find.text('الأطباء'));
    await tester.pumpAndSettle();

    expect(find.text('عيادة الدلتا التخصصية'), findsOneWidget);
    expect(find.text('عيادة تجريبية للقلب'), findsOneWidget);
    expect(find.text('موثّق'), findsOneWidget);
    expect(find.text('بيانات تجريبية'), findsOneWidget);

    final verifiedTop =
        tester.getTopLeft(find.text('عيادة الدلتا التخصصية')).dy;
    final sampleTop = tester.getTopLeft(find.text('عيادة تجريبية للقلب')).dy;
    expect(verifiedTop, lessThan(sampleTop));

    expect(find.text('الكشف: 250 ج.م'), findsOneWidget);
    expect(find.text('اتجاهات الخريطة'), findsNWidgets(2));

    await tester.tap(find.text('EN'));
    await tester.pumpAndSettle();

    expect(find.text('Ebn El Nil'), findsOneWidget);
    expect(find.text('Verified'), findsOneWidget);
    expect(find.text('Sample'), findsOneWidget);
    expect(find.text('Fee: 250 EGP'), findsOneWidget);
    expect(find.text('Maps Directions'), findsNWidgets(2));
  });

  testWidgets('Body-Systems visual icon grid selects system and submits symptoms',
      (WidgetTester tester) async {
    final triageRepo = _FakeTriageRepository();
    final serverStorage = _FakeServerConfigStorage();
    final apiClient = ApiClient(
      tokenStorage: _InMemoryTokenStorage(),
      serverConfigStorage: serverStorage,
    );

    await tester.pumpWidget(
      MedicalGuideMobileApp(
        apiClient: apiClient,
        serverConfigStorage: serverStorage,
        themeStorage: _FakeThemeStorage(),
        voiceInputService: _FakeVoiceInputService(),
        authRepository: _FakeAuthRepository(),
        triageRepository: triageRepo,
        radiologyRepository: _FakeRadiologyRepository(),
        providersRepository: _FakeProvidersRepository(),
        healthChecker: () async => true,
      ),
    );
    await tester.pumpAndSettle();

    final respiratoryCard =
        find.byKey(const ValueKey<String>('body_system_respiratory'));
    await tester.ensureVisible(respiratoryCard);
    await tester.tap(respiratoryCard);
    await tester.pumpAndSettle();

    final coughChip = find.text('سعال وكحة مستمرة');
    await tester.ensureVisible(coughChip);
    await tester.tap(coughChip);
    await tester.pumpAndSettle();

    expect(find.text('1 محدد'), findsOneWidget);

    final analyzeBtn = find.text('تحليل الأعراض');
    await tester.ensureVisible(analyzeBtn);
    await tester.tap(analyzeBtn);
    await tester.pumpAndSettle();

    expect(triageRepo.lastConfirmedSymptoms, contains('cough'));
  });

  testWidgets('Offline health banner displays and clears on Retry',
      (WidgetTester tester) async {
    var backendOnline = false;
    await tester.pumpWidget(
      buildTestApp(healthChecker: () async => backendOnline),
    );
    await tester.pumpAndSettle();

    expect(
      find.text('الخادم غير متصل — يرجى تشغيل FastAPI ثم المحاولة'),
      findsOneWidget,
    );
    expect(find.text('إعادة المحاولة'), findsOneWidget);

    backendOnline = true;
    await tester.tap(find.text('إعادة المحاولة'));
    await tester.pumpAndSettle();

    expect(
      find.text('الخادم غير متصل — يرجى تشغيل FastAPI ثم المحاولة'),
      findsNothing,
    );
  });

  test('ApiClient loads, updates, validates, and resets BaseServerConfigStorage',
      () async {
    final serverStorage =
        _FakeServerConfigStorage('http://192.168.1.40:8000/api/v1/');
    final client = ApiClient(
      tokenStorage: _InMemoryTokenStorage(),
      serverConfigStorage: serverStorage,
    );

    final loaded = await client.loadPersistedBaseUrl();
    expect(loaded, 'http://192.168.1.40:8000/api/v1');
    expect(client.dio.options.baseUrl, 'http://192.168.1.40:8000/api/v1');

    await client.updateBaseUrl('https://api.ebnelnil.eg/api/v1/');
    expect(client.baseUrl, 'https://api.ebnelnil.eg/api/v1');
    expect(await serverStorage.getBaseUrl(), 'https://api.ebnelnil.eg/api/v1');

    expect(
      () => client.updateBaseUrl('not-a-valid-url'),
      throwsFormatException,
    );

    await client.resetBaseUrl();
    expect(client.baseUrl, ApiConfig.baseUrl);
    expect(await serverStorage.getBaseUrl(), isNull);
  });

  testWidgets('Server URL dialog validates, updates, and refreshes connection',
      (WidgetTester tester) async {
    final serverStorage = _FakeServerConfigStorage();
    final apiClient = ApiClient(
      tokenStorage: _InMemoryTokenStorage(),
      serverConfigStorage: serverStorage,
    );
    var backendOnline = false;

    await tester.pumpWidget(
      MedicalGuideMobileApp(
        apiClient: apiClient,
        serverConfigStorage: serverStorage,
        themeStorage: _FakeThemeStorage(),
        voiceInputService: _FakeVoiceInputService(),
        authRepository: _FakeAuthRepository(),
        triageRepository: _FakeTriageRepository(),
        radiologyRepository: _FakeRadiologyRepository(),
        providersRepository: _FakeProvidersRepository(),
        healthChecker: () async => backendOnline,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('إعدادات السيرفر'), findsOneWidget);
    await tester.tap(find.text('إعدادات السيرفر'));
    await tester.pumpAndSettle();

    final urlField = find.descendant(
      of: find.byType(AlertDialog),
      matching: find.byType(TextFormField),
    );
    await tester.enterText(urlField, 'invalid-url');
    await tester.tap(find.text('حفظ'));
    await tester.pumpAndSettle();
    expect(
      find.text('أدخل رابطاً صالحاً يبدأ بـ http:// أو https://'),
      findsOneWidget,
    );

    backendOnline = true;
    await tester.enterText(urlField, 'http://192.168.1.88:8000/api/v1');
    await tester.tap(find.text('حفظ'));
    await tester.pumpAndSettle();

    expect(apiClient.baseUrl, 'http://192.168.1.88:8000/api/v1');
    expect(
      find.text('الخادم غير متصل — يرجى تشغيل FastAPI ثم المحاولة'),
      findsNothing,
    );

    // Verify Server URL setting is also shown and configurable in History tab
    await tester.tap(find.text('السجل'));
    await tester.pumpAndSettle();
    expect(find.text('http://192.168.1.88:8000/api/v1'), findsOneWidget);
    expect(find.text('إعدادات السيرفر'), findsOneWidget);
  });
}
