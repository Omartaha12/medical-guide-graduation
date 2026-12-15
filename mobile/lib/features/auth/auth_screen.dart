import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/widgets/clinical_widgets.dart';
import 'auth_controller.dart';

/// Full Patient Authentication & Profile Widget:
/// Supports Login, Register, Logout, and Quick Demo Patient shortcut.
class AuthScreen extends StatefulWidget {
  const AuthScreen({
    super.key,
    required this.isArabic,
    this.onAuthSuccess,
    this.isModal = false,
  });

  final bool isArabic;
  final VoidCallback? onAuthSuccess;
  final bool isModal;

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();

  bool _isRegister = false;
  bool _obscurePassword = true;

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _submitForm(AuthController auth) async {
    if (!(_formKey.currentState?.validate() ?? false)) return;

    final bool ok;
    if (_isRegister) {
      ok = await auth.register(
        fullName: _nameController.text,
        email: _emailController.text,
        password: _passwordController.text,
        isArabic: widget.isArabic,
      );
    } else {
      ok = await auth.login(
        email: _emailController.text,
        password: _passwordController.text,
        isArabic: widget.isArabic,
      );
    }
    if (ok && mounted) {
      widget.onAuthSuccess?.call();
    }
  }

  Future<void> _loginDemo(AuthController auth) async {
    final ok = await auth.loginDemoPatient(isArabic: widget.isArabic);
    if (ok && mounted) {
      widget.onAuthSuccess?.call();
    }
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final auth = context.watch<AuthController>();

    if (auth.isAuthenticated && auth.currentUser != null) {
      return _buildSignedInCard(auth, isAr);
    }

    return ClinicalCard(
      padding: const EdgeInsets.all(16),
      elevated: !widget.isModal,
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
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
                    Icons.person_outline,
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
                        _isRegister
                            ? (isAr ? 'إنشاء حساب مريض جديد' : 'Create Patient Account')
                            : (isAr ? 'تسجيل الدخول للمنصة' : 'Sign In to Medical Guide'),
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.textMain,
                        ),
                      ),
                      Text(
                        isAr
                            ? 'احفظ سجل الأعراض والتحاليل بأمان'
                            : 'Save and review your clinical triage and imaging records',
                        style: const TextStyle(
                          fontSize: 11.5,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),

            // Toggle Login | Register
            SegmentedButton<bool>(
              showSelectedIcon: false,
              segments: <ButtonSegment<bool>>[
                ButtonSegment<bool>(
                  value: false,
                  label: Text(
                    isAr ? 'تسجيل الدخول' : 'Login',
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
                ButtonSegment<bool>(
                  value: true,
                  label: Text(
                    isAr ? 'إنشاء حساب' : 'Register',
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
              ],
              selected: <bool>{_isRegister},
              onSelectionChanged: auth.isLoading
                  ? null
                  : (sel) {
                      if (sel.isNotEmpty) {
                        auth.clearError();
                        setState(() => _isRegister = sel.first);
                      }
                    },
            ),
            const SizedBox(height: 14),

            if (auth.errorMessage != null) ...<Widget>[
              ClinicalErrorBanner(
                message: auth.errorMessage!,
                onDismiss: auth.clearError,
              ),
              const SizedBox(height: 12),
            ],

            if (_isRegister) ...<Widget>[
              TextFormField(
                controller: _nameController,
                textInputAction: TextInputAction.next,
                decoration: InputDecoration(
                  labelText: isAr ? 'الاسم الكامل' : 'Full Name',
                  prefixIcon: const Icon(Icons.badge_outlined, size: 18),
                ),
                validator: (val) {
                  if ((val ?? '').trim().length < 2) {
                    return isAr
                        ? 'يرجى إدخال الاسم (حرفين على الأقل)'
                        : 'Please enter full name (min 2 chars)';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 10),
            ],

            TextFormField(
              controller: _emailController,
              keyboardType: TextInputType.emailAddress,
              textInputAction: TextInputAction.next,
              textDirection: TextDirection.ltr,
              decoration: InputDecoration(
                labelText: isAr ? 'البريد الإلكتروني' : 'Email Address',
                prefixIcon: const Icon(Icons.email_outlined, size: 18),
              ),
              validator: (val) {
                final email = (val ?? '').trim();
                if (!email.contains('@') || !email.contains('.')) {
                  return isAr
                      ? 'يرجى إدخال بريد إلكتروني صحيح'
                      : 'Please enter a valid email address';
                }
                return null;
              },
            ),
            const SizedBox(height: 10),

            TextFormField(
              controller: _passwordController,
              obscureText: _obscurePassword,
              textInputAction: TextInputAction.done,
              onFieldSubmitted: (_) => _submitForm(auth),
              decoration: InputDecoration(
                labelText: isAr ? 'كلمة المرور' : 'Password',
                prefixIcon: const Icon(Icons.lock_outline, size: 18),
                suffixIcon: IconButton(
                  onPressed: () =>
                      setState(() => _obscurePassword = !_obscurePassword),
                  icon: Icon(
                    _obscurePassword
                        ? Icons.visibility_outlined
                        : Icons.visibility_off_outlined,
                    size: 18,
                  ),
                ),
              ),
              validator: (val) {
                if ((val ?? '').length < 6) {
                  return isAr
                      ? 'كلمة المرور يجب ألا تقل عن 6 أحرف'
                      : 'Password must be at least 6 characters';
                }
                return null;
              },
            ),
            const SizedBox(height: 14),

            FilledButton.icon(
              onPressed: auth.isLoading ? null : () => _submitForm(auth),
              icon: auth.isLoading
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : Icon(
                      _isRegister ? Icons.person_add_outlined : Icons.login,
                      size: 17,
                    ),
              label: Text(
                _isRegister
                    ? (isAr ? 'إنشاء الحساب والدخول' : 'Create Account')
                    : (isAr ? 'دخول' : 'Sign In'),
              ),
            ),
            const SizedBox(height: 12),

            Row(
              children: <Widget>[
                const Expanded(child: Divider(color: AppTheme.border)),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  child: Text(
                    isAr ? 'أو' : 'OR',
                    style: const TextStyle(
                      fontSize: 11.5,
                      color: AppTheme.textMuted,
                    ),
                  ),
                ),
                const Expanded(child: Divider(color: AppTheme.border)),
              ],
            ),
            const SizedBox(height: 10),

            OutlinedButton.icon(
              onPressed: auth.isLoading ? null : () => _loginDemo(auth),
              icon: const Icon(
                Icons.flash_on_outlined,
                size: 17,
                color: AppTheme.primary,
              ),
              label: Text(
                isAr ? 'دخول تجريبي سريع' : 'Quick Demo Patient',
                style: const TextStyle(
                  color: AppTheme.primary,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSignedInCard(AuthController auth, bool isAr) {
    final user = auth.currentUser!;
    return ClinicalCard(
      padding: const EdgeInsets.all(16),
      elevated: !widget.isModal,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          Row(
            children: <Widget>[
              CircleAvatar(
                radius: 21,
                backgroundColor: AppTheme.primaryLight,
                child: const Icon(
                  Icons.verified_user_outlined,
                  color: AppTheme.primary,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      user.fullName,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textMain,
                      ),
                    ),
                    Text(
                      user.email,
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
              ClinicalBadge(
                label: user.isDemo
                    ? (isAr ? 'حساب تجريبي' : 'Demo')
                    : (isAr ? 'مسجل' : 'Registered'),
                backgroundColor: AppTheme.primaryLight,
                foregroundColor: AppTheme.primaryHover,
                borderColor: AppTheme.primaryBorder,
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            'API: ${context.read<ApiClient>().baseUrl}',
            style: AppTheme.monoStyle(
              fontSize: 10.5,
              color: AppTheme.textMuted,
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: auth.isLoading
                  ? null
                  : () async {
                      await auth.logout();
                      if (mounted && widget.isModal) {
                        widget.onAuthSuccess?.call();
                      }
                    },
              icon: const Icon(
                Icons.logout,
                size: 16,
                color: AppTheme.crimsonText,
              ),
              label: Text(
                isAr ? 'تسجيل الخروج' : 'Logout',
                style: const TextStyle(
                  color: AppTheme.crimsonText,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
