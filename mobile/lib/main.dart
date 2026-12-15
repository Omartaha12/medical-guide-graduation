import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'core/network/api_client.dart';
import 'core/storage/server_config_storage.dart';
import 'core/storage/token_storage.dart';
import 'core/theme/app_theme.dart';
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
    this.authRepository,
    this.triageRepository,
    this.radiologyRepository,
    this.providersRepository,
    this.healthChecker,
  });

  final ApiClient? apiClient;
  final BaseServerConfigStorage? serverConfigStorage;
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
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<ApiClient>.value(value: _apiClient),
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
      child: MaterialApp(
        title: 'Medical Guide | دليل طبي',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.buildTheme(isArabic: _isArabic),
        home: HomeShell(
          isArabic: _isArabic,
          healthChecker: widget.healthChecker,
          onLanguageChanged: (val) {
            if (_isArabic != val) {
              setState(() => _isArabic = val);
            }
          },
        ),
      ),
    );
  }
}
