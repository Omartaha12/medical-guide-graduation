import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/server_config_dialog.dart';
import '../auth/auth_controller.dart';
import '../auth/auth_screen.dart';
import '../history/history_controller.dart';
import '../history/history_screen.dart';
import '../providers/providers_controller.dart';
import '../providers/providers_screen.dart';
import '../radiology/radiology_screen.dart';
import '../triage/triage_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({
    super.key,
    required this.isArabic,
    required this.onLanguageChanged,
    this.healthChecker,
  });

  final bool isArabic;
  final ValueChanged<bool> onLanguageChanged;
  final Future<bool> Function()? healthChecker;

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _currentIndex = 0;
  bool? _isBackendOnline;
  bool _checkingHealth = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      if (!mounted) return;
      final apiClient = context.read<ApiClient>();
      final authController = context.read<AuthController>();

      await apiClient.loadPersistedBaseUrl();
      final storedLang = await apiClient.loadPersistedLanguage();
      if (mounted) {
        widget.onLanguageChanged(storedLang != 'en');
      }
      await Future.wait(<Future<void>>[
        authController.initialize(),
        _checkBackendHealth(),
      ]);
    });
  }

  Future<void> _checkBackendHealth() async {
    if (_checkingHealth) return;
    setState(() => _checkingHealth = true);
    final checker = widget.healthChecker ?? context.read<ApiClient>().checkHealth;
    final ok = await checker();
    if (!mounted) return;
    setState(() {
      _isBackendOnline = ok;
      _checkingHealth = false;
    });
  }

  void _openAuthModal(bool isAr) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) {
        return Directionality(
          textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
          child: Center(
            heightFactor: 1,
            child: Container(
              constraints: const BoxConstraints(maxWidth: AppTheme.maxPhoneWidth),
              padding: EdgeInsets.only(
                left: 16,
                right: 16,
                top: 12,
                bottom: MediaQuery.of(sheetCtx).viewInsets.bottom + 16,
              ),
              decoration: const BoxDecoration(
                color: AppTheme.bgPage,
                borderRadius: BorderRadius.vertical(top: Radius.circular(18)),
              ),
              child: SingleChildScrollView(
                child: AuthScreen(
                  isArabic: isAr,
                  isModal: true,
                  onAuthSuccess: () {
                    if (Navigator.of(sheetCtx).canPop()) {
                      Navigator.of(sheetCtx).pop();
                    }
                  },
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  Future<void> _toggleLanguage() async {
    final nextArabic = !widget.isArabic;
    widget.onLanguageChanged(nextArabic);
    await context.read<ApiClient>().setLanguage(nextArabic ? 'ar' : 'en');
  }

  void _navigateToProvidersWithSpecialty(String specialty) {
    final cleanSpec = specialty.split('/').first.trim();
    context.read<ProvidersController>().selectSpecialty(
          cleanSpec,
          isArabic: widget.isArabic,
        );
    setState(() => _currentIndex = 2);
  }

  Future<void> _callEmergency123() async {
    await launchUrl(
      Uri(scheme: 'tel', path: '123'),
      mode: LaunchMode.externalApplication,
    );
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final auth = context.watch<AuthController>();

    return Directionality(
      textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        backgroundColor: AppTheme.bgSubtle,
        body: Center(
          child: Container(
            constraints: const BoxConstraints(maxWidth: AppTheme.maxPhoneWidth),
            decoration: const BoxDecoration(
              color: AppTheme.bgPage,
              border: Border.symmetric(
                vertical: BorderSide(color: AppTheme.border),
              ),
            ),
            child: Column(
              children: <Widget>[
                _buildTopBar(auth, isAr),
                _buildCompactNoticeBar(isAr),
                if (_isBackendOnline == false) _buildOfflineBanner(isAr),
                Expanded(
                  child: IndexedStack(
                    index: _currentIndex,
                    children: <Widget>[
                      TriageScreen(
                        isArabic: isAr,
                        onViewDoctorsForSpecialty:
                            _navigateToProvidersWithSpecialty,
                      ),
                      RadiologyScreen(
                        isArabic: isAr,
                        onViewDoctorsForSpecialty:
                            _navigateToProvidersWithSpecialty,
                      ),
                      ProvidersScreen(isArabic: isAr),
                      HistoryScreen(
                        isArabic: isAr,
                        onToggleLanguage: _toggleLanguage,
                        onServerConfigUpdated: _checkBackendHealth,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        bottomNavigationBar: Center(
          heightFactor: 1,
          child: Container(
            constraints: const BoxConstraints(maxWidth: AppTheme.maxPhoneWidth),
            decoration: const BoxDecoration(
              color: Colors.white,
              border: Border(
                top: BorderSide(color: AppTheme.border),
                left: BorderSide(color: AppTheme.border),
                right: BorderSide(color: AppTheme.border),
              ),
            ),
            child: BottomNavigationBar(
              currentIndex: _currentIndex,
              onTap: (idx) {
                setState(() => _currentIndex = idx);
                if (idx == 3) {
                  context.read<HistoryController>().refreshHistory(
                        isAuthenticated: auth.isAuthenticated,
                        isArabic: isAr,
                      );
                }
              },
              type: BottomNavigationBarType.fixed,
              backgroundColor: Colors.white,
              elevation: 0,
              selectedItemColor: AppTheme.primary,
              unselectedItemColor: AppTheme.textSecondary,
              selectedLabelStyle: const TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w700,
              ),
              unselectedLabelStyle: const TextStyle(fontSize: 11),
              items: <BottomNavigationBarItem>[
                BottomNavigationBarItem(
                  icon: const Icon(Icons.health_and_safety_outlined),
                  activeIcon: const Icon(Icons.health_and_safety),
                  label: isAr ? 'الأعراض' : 'Triage',
                ),
                BottomNavigationBarItem(
                  icon: const Icon(Icons.biotech_outlined),
                  activeIcon: const Icon(Icons.biotech),
                  label: isAr ? 'الأشعة والروشتات' : 'Diagnostics',
                ),
                BottomNavigationBarItem(
                  icon: const Icon(Icons.local_hospital_outlined),
                  activeIcon: const Icon(Icons.local_hospital),
                  label: isAr ? 'الأطباء' : 'Providers',
                ),
                BottomNavigationBarItem(
                  icon: const Icon(Icons.history_outlined),
                  activeIcon: const Icon(Icons.history),
                  label: isAr ? 'السجل' : 'History',
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildTopBar(AuthController auth, bool isAr) {
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(bottom: BorderSide(color: AppTheme.border)),
      ),
      child: SafeArea(
        bottom: false,
        child: Row(
          children: <Widget>[
            Container(
              width: 32,
              height: 32,
              decoration: BoxDecoration(
                color: AppTheme.primary,
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(
                Icons.local_hospital,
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
                    isAr ? 'دليل طبي' : 'Medical Guide',
                    style: const TextStyle(
                      fontSize: 15.5,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.textMain,
                    ),
                  ),
                  Text(
                    isAr
                        ? 'الفرز والتوجيه السريري'
                        : 'Clinical Triage & Diagnostics',
                    style: const TextStyle(
                      fontSize: 10.5,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
            OutlinedButton(
              onPressed: _toggleLanguage,
              style: OutlinedButton.styleFrom(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                minimumSize: const Size(42, 32),
              ),
              child: Text(
                isAr ? 'EN' : 'AR',
                style: AppTheme.monoStyle(
                  fontSize: 11.5,
                  color: AppTheme.textMain,
                ),
              ),
            ),
            const SizedBox(width: 6),
            auth.isAuthenticated
                ? ActionChip(
                    avatar: const Icon(
                      Icons.verified_user_outlined,
                      size: 15,
                      color: AppTheme.primary,
                    ),
                    label: Text(
                      isAr ? 'متصل' : 'Signed In',
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.primaryHover,
                      ),
                    ),
                    backgroundColor: AppTheme.primaryLight,
                    side: const BorderSide(color: AppTheme.primaryBorder),
                    onPressed: () => _openAuthModal(isAr),
                  )
                : FilledButton.tonal(
                    onPressed:
                        auth.isLoading ? null : () => _openAuthModal(isAr),
                    style: FilledButton.styleFrom(
                      backgroundColor: AppTheme.primaryLight,
                      foregroundColor: AppTheme.primaryHover,
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      minimumSize: const Size(0, 32),
                    ),
                    child: Text(
                      isAr ? 'تسجيل الدخول' : 'Sign In',
                      style: const TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
          ],
        ),
      ),
    );
  }

  Widget _buildCompactNoticeBar(bool isAr) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
      decoration: const BoxDecoration(
        color: AppTheme.bgCreamAccent,
        border: Border(bottom: BorderSide(color: AppTheme.border)),
      ),
      child: Row(
        children: <Widget>[
          const Icon(
            Icons.info_outline,
            size: 14,
            color: AppTheme.amber,
          ),
          const SizedBox(width: 6),
          Expanded(
            child: Text(
              isAr
                  ? 'للتوجيه الاسترشادي فقط ولا يغني عن استشارة الطبيب'
                  : 'Decision support only — not a final medical diagnosis',
              style: const TextStyle(
                fontSize: 11,
                color: AppTheme.textSecondary,
              ),
              overflow: TextOverflow.ellipsis,
            ),
          ),
          const SizedBox(width: 8),
          InkWell(
            onTap: _callEmergency123,
            child: Text(
              isAr ? 'طوارئ: 123' : 'ER: 123',
              style: AppTheme.monoStyle(
                fontSize: 11,
                fontWeight: FontWeight.w700,
                color: AppTheme.crimsonText,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildOfflineBanner(bool isAr) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: const BoxDecoration(
        color: AppTheme.crimsonBg,
        border: Border(bottom: BorderSide(color: AppTheme.crimsonBorder)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(
                Icons.cloud_off_outlined,
                size: 16,
                color: AppTheme.crimson,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'الخادم غير متصل — يرجى تشغيل FastAPI ثم المحاولة'
                      : 'Backend unreachable — check server connection',
                  style: const TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.crimsonText,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: 4,
            children: <Widget>[
              TextButton(
                onPressed: _checkingHealth
                    ? null
                    : () async {
                        final updated = await showServerConfigDialog(
                          context,
                          isArabic: isAr,
                        );
                        if (updated && mounted) {
                          await _checkBackendHealth();
                        }
                      },
                style: TextButton.styleFrom(
                  foregroundColor: AppTheme.crimsonText,
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  minimumSize: const Size(0, 28),
                ),
                child: Text(
                  isAr ? 'إعدادات السيرفر' : 'Server URL',
                  style: const TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
              TextButton(
                onPressed: _checkingHealth ? null : _checkBackendHealth,
                style: TextButton.styleFrom(
                  foregroundColor: AppTheme.crimsonText,
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  minimumSize: const Size(0, 28),
                ),
                child: Text(
                  _checkingHealth
                      ? '...'
                      : (isAr ? 'إعادة المحاولة' : 'Retry'),
                  style: const TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
