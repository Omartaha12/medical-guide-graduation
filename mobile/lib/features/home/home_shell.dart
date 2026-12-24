import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/network/api_client.dart';
import '../../core/services/voice_input_service.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/theme_controller.dart';
import '../../shared/widgets/nile_brand_widgets.dart';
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
    this.voiceInputService,
  });

  final bool isArabic;
  final ValueChanged<bool> onLanguageChanged;
  final Future<bool> Function()? healthChecker;
  final BaseVoiceInputService? voiceInputService;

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
      final themeController = context.read<ThemeController>();

      await themeController.load();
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

  Future<void> _openServerSettings(bool isAr) async {
    final updated = await showServerConfigDialog(
      context,
      isArabic: isAr,
    );
    if (updated && mounted) {
      await _checkBackendHealth();
    }
  }

  void _openAuthModal(bool isAr) {
    final p = AppTheme.of(context);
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
              decoration: BoxDecoration(
                color: p.bgPage,
                borderRadius: const BorderRadius.vertical(
                  top: Radius.circular(18),
                ),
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

  Future<void> _dialEmergency(String number) async {
    await launchUrl(
      Uri(scheme: 'tel', path: number),
      mode: LaunchMode.externalApplication,
    );
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final p = AppTheme.of(context);
    final auth = context.watch<AuthController>();
    final themeController = context.watch<ThemeController>();

    return Directionality(
      textDirection: isAr ? TextDirection.rtl : TextDirection.ltr,
      child: Scaffold(
        backgroundColor: p.bgFrame,
        body: Center(
          child: Container(
            constraints: const BoxConstraints(maxWidth: AppTheme.maxPhoneWidth),
            decoration: BoxDecoration(
              color: p.bgPage,
              border: Border.symmetric(
                vertical: BorderSide(color: p.border),
              ),
            ),
            child: Column(
              children: <Widget>[
                _buildTopBar(auth, themeController, p, isAr),
                _buildDirectEmergencyBar(p, isAr),
                if (_isBackendOnline == false) _buildOfflineBanner(p, isAr),
                Expanded(
                  child: IndexedStack(
                    index: _currentIndex,
                    children: <Widget>[
                      TriageScreen(
                        isArabic: isAr,
                        voiceInputService: widget.voiceInputService,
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
            decoration: BoxDecoration(
              color: p.bgCard,
              border: Border(
                top: BorderSide(color: p.border),
                left: BorderSide(color: p.border),
                right: BorderSide(color: p.border),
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
              backgroundColor: p.bgCard,
              elevation: 0,
              selectedItemColor: p.primary,
              unselectedItemColor: p.textSecondary,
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

  Widget _buildTopBar(
    AuthController auth,
    ThemeController themeController,
    NilePalette p,
    bool isAr,
  ) {
    return Container(
      padding: const EdgeInsets.fromLTRB(10, 8, 10, 8),
      decoration: BoxDecoration(
        color: p.bgCard,
        border: Border(bottom: BorderSide(color: p.border)),
      ),
      child: SafeArea(
        bottom: false,
        child: Row(
          children: <Widget>[
            const NileCrossLogo(size: 30),
            const SizedBox(width: 8),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  Text(
                    isAr ? 'ابن النيل' : 'Ebn El Nil',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                      color: p.textMain,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                  Text(
                    isAr ? 'المساعد الطبي الذكي' : 'Smart Clinical Guide',
                    style: TextStyle(
                      fontSize: 10,
                      color: p.textSecondary,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
              ),
            ),
            NileThemeToggle(
              isDark: themeController.isDark,
              isArabic: isAr,
              onToggle: themeController.toggleTheme,
            ),
            const SizedBox(width: 5),
            OutlinedButton(
              onPressed: _toggleLanguage,
              style: OutlinedButton.styleFrom(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 0),
                minimumSize: const Size(34, 28),
                side: BorderSide(color: p.borderStrong),
              ),
              child: Text(
                isAr ? 'EN' : 'AR',
                style: AppTheme.monoStyle(
                  fontSize: 11,
                  color: p.textMain,
                ),
              ),
            ),
            const SizedBox(width: 2),
            IconButton(
              key: const ValueKey<String>('header_server_settings_button'),
              onPressed: () => _openServerSettings(isAr),
              tooltip: isAr ? 'إعدادات السيرفر' : 'Server Settings',
              padding: EdgeInsets.zero,
              constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
              icon: Icon(
                Icons.settings_outlined,
                size: 19,
                color: p.textSecondary,
              ),
            ),
            const SizedBox(width: 2),
            auth.isAuthenticated
                ? ActionChip(
                    avatar: Icon(
                      Icons.verified_user_outlined,
                      size: 14,
                      color: p.primary,
                    ),
                    label: Text(
                      isAr ? 'متصل' : 'Signed In',
                      style: TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w700,
                        color: p.primaryHover,
                      ),
                    ),
                    padding: EdgeInsets.zero,
                    visualDensity: VisualDensity.compact,
                    backgroundColor: p.primaryLight,
                    side: BorderSide(color: p.primaryBorder),
                    onPressed: () => _openAuthModal(isAr),
                  )
                : FilledButton.tonal(
                    onPressed:
                        auth.isLoading ? null : () => _openAuthModal(isAr),
                    style: FilledButton.styleFrom(
                      backgroundColor: p.primaryLight,
                      foregroundColor: p.primaryHover,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 0,
                      ),
                      minimumSize: const Size(0, 28),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                        side: BorderSide(color: p.primaryBorder),
                      ),
                    ),
                    child: Text(
                      isAr ? 'تسجيل الدخول' : 'Sign In',
                      style: const TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
          ],
        ),
      ),
    );
  }

  /// Sleek, uncluttered direct-dial bar directly below the top header with only
  /// 2 buttons: الإسعاف 123 and النجدة 122.
  Widget _buildDirectEmergencyBar(NilePalette p, bool isAr) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: p.bgCreamAccent,
        border: Border(bottom: BorderSide(color: p.border)),
      ),
      child: Row(
        children: <Widget>[
          Expanded(
            child: InkWell(
              key: const ValueKey<String>('quick_dial_123'),
              onTap: () => _dialEmergency('123'),
              borderRadius: BorderRadius.circular(AppTheme.radiusSm),
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 6, vertical: 6),
                decoration: BoxDecoration(
                  color: p.crimsonBg,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  border: Border.all(color: p.crimsonBorder),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: <Widget>[
                    Icon(
                      Icons.emergency_outlined,
                      size: 14,
                      color: p.crimson,
                    ),
                    const SizedBox(width: 4),
                    Flexible(
                      child: Text(
                        isAr ? 'الإسعاف 123' : 'Ambulance 123',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w700,
                          color: p.crimsonText,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: InkWell(
              key: const ValueKey<String>('quick_dial_122'),
              onTap: () => _dialEmergency('122'),
              borderRadius: BorderRadius.circular(AppTheme.radiusSm),
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 6, vertical: 6),
                decoration: BoxDecoration(
                  color: p.primaryLight,
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  border: Border.all(color: p.primaryBorder),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: <Widget>[
                    Icon(
                      Icons.local_police_outlined,
                      size: 14,
                      color: p.nileBlue,
                    ),
                    const SizedBox(width: 4),
                    Flexible(
                      child: Text(
                        isAr ? 'النجدة 122' : 'Emergency 122',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w700,
                          color: p.isDark ? p.textMain : p.nileBlue,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildOfflineBanner(NilePalette p, bool isAr) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: p.crimsonBg,
        border: Border(bottom: BorderSide(color: p.crimsonBorder)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Row(
            children: <Widget>[
              Icon(
                Icons.cloud_off_outlined,
                size: 16,
                color: p.crimson,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  isAr
                      ? 'الخادم غير متصل — يرجى تشغيل FastAPI ثم المحاولة'
                      : 'Backend unreachable — check server connection',
                  style: TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                    color: p.crimsonText,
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
                    : () => _openServerSettings(isAr),
                style: TextButton.styleFrom(
                  foregroundColor: p.crimsonText,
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
                  foregroundColor: p.crimsonText,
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
