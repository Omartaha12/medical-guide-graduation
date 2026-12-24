import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'core/network/api_client.dart';
import 'core/services/share_service.dart';
import 'core/services/voice_input_service.dart';
import 'core/storage/server_config_storage.dart';
import 'core/storage/theme_storage.dart';
import 'core/storage/token_storage.dart';
import 'core/theme/app_theme.dart';
import 'core/theme/theme_controller.dart';
import 'features/auth/auth_controller.dart';
import 'features/history/history_controller.dart';
import 'features/home/home_shell.dart';
import 'features/providers/providers_controller.dart';
import 'features/radiology/radiology_controller.dart';
import 'features/triage/triage_controller.dart';
import 'repositories/api_auth_repository.dart';
import 'repositories/api_providers_repository.dart';
import 'repositories/api_radiology_repository.dart';
import 'repositories/api_triage_repository.dart';
import 'repositories/base_auth_repository.dart';
import 'repositories/base_providers_repository.dart';
import 'repositories/base_radiology_repository.dart';
import 'repositories/base_triage_repository.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const MedicalGuideMobileApp());
}

class MedicalGuideMobileApp extends StatefulWidget {
  const MedicalGuideMobileApp({
    super.key,
    this.apiClient,
    this.serverConfigStorage,
    this.themeStorage,
    this.voiceInputService,
    this.shareService,
    this.authRepository,
    this.triageRepository,
    this.radiologyRepository,
    this.providersRepository,
    this.healthChecker,
  });

  final ApiClient? apiClient;
  final BaseServerConfigStorage? serverConfigStorage;
  final BaseThemeStorage? themeStorage;
  final BaseVoiceInputService? voiceInputService;
  final BaseShareService? shareService;
  final BaseAuthRepository? authRepository;
  final BaseTriageRepository? triageRepository;
  final BaseRadiologyRepository? radiologyRepository;
  final BaseProvidersRepository? providersRepository;
  final Future<bool> Function()? healthChecker;

  @override
  State<MedicalGuideMobileApp> createState() => _MedicalGuideMobileAppState();
}

class _MedicalGuideMobileAppState extends State<MedicalGuideMobileApp> {
  bool _isArabic = true;

  late final ApiClient _apiClient;
  late final ThemeController _themeController;
  late final BaseVoiceInputService _voiceInputService;
  late final BaseShareService _shareService;
  late final BaseAuthRepository _authRepository;
  late final BaseTriageRepository _triageRepository;
  late final BaseRadiologyRepository _radiologyRepository;
  late final BaseProvidersRepository _providersRepository;

  @override
  void initState() {
    super.initState();
    _apiClient = widget.apiClient ??
        ApiClient(
          tokenStorage: SecureTokenStorage(),
          serverConfigStorage:
              widget.serverConfigStorage ?? SecureServerConfigStorage(),
        );
    _themeController = ThemeController(
      widget.themeStorage ?? SharedPrefsThemeStorage(),
    );
    _voiceInputService =
        widget.voiceInputService ?? DeviceSpeechToTextService();
    _shareService = widget.shareService ?? DeviceShareService();
    _authRepository =
        widget.authRepository ?? ApiAuthRepository(_apiClient);
    _triageRepository =
        widget.triageRepository ?? ApiTriageRepository(_apiClient);
    _radiologyRepository =
        widget.radiologyRepository ?? ApiRadiologyRepository(_apiClient);
    _providersRepository =
        widget.providersRepository ?? ApiProvidersRepository(_apiClient);
  }

  @override
  void dispose() {
    _themeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<ApiClient>.value(value: _apiClient),
        Provider<BaseShareService>.value(value: _shareService),
        ChangeNotifierProvider<ThemeController>.value(value: _themeController),
        ChangeNotifierProvider<AuthController>(
          create: (_) => AuthController(_authRepository),
        ),
        ChangeNotifierProvider<TriageController>(
          create: (_) => TriageController(_triageRepository),
        ),
        ChangeNotifierProvider<RadiologyController>(
          create: (_) => RadiologyController(_radiologyRepository),
        ),
        ChangeNotifierProvider<ProvidersController>(
          create: (_) => ProvidersController(_providersRepository),
        ),
        ChangeNotifierProvider<HistoryController>(
          create: (_) => HistoryController(
            triageRepository: _triageRepository,
            radiologyRepository: _radiologyRepository,
          ),
        ),
      ],
      child: Consumer<ThemeController>(
        builder: (context, themeController, _) {
          return MaterialApp(
            title: 'ابن النيل | Ebn El Nil',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.buildLightTheme(isArabic: _isArabic),
            darkTheme: AppTheme.buildDarkTheme(isArabic: _isArabic),
            themeMode: themeController.themeMode,
            home: HomeShell(
              isArabic: _isArabic,
              healthChecker: widget.healthChecker,
              voiceInputService: _voiceInputService,
              onLanguageChanged: (val) {
                if (_isArabic != val) {
                  setState(() => _isArabic = val);
                }
              },
            ),
          );
        },
      ),
    );
  }
}
