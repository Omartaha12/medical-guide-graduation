import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../../core/theme/app_theme.dart';

/// Minimalist Nile Delta medical cross emblem rendered natively in vector graphics.
class NileCrossLogo extends StatelessWidget {
  const NileCrossLogo({
    super.key,
    this.size = 34,
  });

  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: <Color>[Color(0xFF0D4F6B), Color(0xFF0F766E)],
        ),
        borderRadius: BorderRadius.circular(size * 0.26),
        border: Border.all(
          color: const Color(0xFF5EEAD4).withValues(alpha: 0.4),
          width: 1,
        ),
      ),
      child: CustomPaint(
        painter: _NileCrossPainter(),
      ),
    );
  }
}

class _NileCrossPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final cx = s * 0.5;
    final cy = s * 0.44;
    final armLen = s * 0.24;
    final halfW = s * 0.088;
    final cr = Radius.circular(s * 0.045);

    final crossPaint = Paint()..color = const Color(0xFFF6FAFB);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTRB(cx - halfW, cy - armLen, cx + halfW, cy + armLen),
        cr,
      ),
      crossPaint,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTRB(cx - armLen, cy - halfW, cx + armLen, cy + halfW),
        cr,
      ),
      crossPaint,
    );

    final wave1 = Path();
    final wave2 = Path();
    const steps = 20;
    final x0 = s * 0.16;
    final x1 = s * 0.84;
    for (var i = 0; i <= steps; i++) {
      final u = i / steps;
      final x = x0 + (x1 - x0) * u;
      final y1 = s * 0.69 + math.sin(u * math.pi * 2) * s * 0.045;
      final y2 = s * 0.79 + math.sin(u * math.pi * 2 + 0.7) * s * 0.038;
      if (i == 0) {
        wave1.moveTo(x, y1);
        wave2.moveTo(x, y2);
      } else {
        wave1.lineTo(x, y1);
        wave2.lineTo(x, y2);
      }
    }

    canvas.drawPath(
      wave1,
      Paint()
        ..color = const Color(0xFF5EEAD4)
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeWidth = s * 0.055,
    );
    canvas.drawPath(
      wave2,
      Paint()
        ..color = const Color(0xFF38BDF8)
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeWidth = s * 0.042,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Sleek animated Sun / Moon theme toggle pill for the top clinical header.
class NileThemeToggle extends StatelessWidget {
  const NileThemeToggle({
    super.key,
    required this.isDark,
    required this.isArabic,
    required this.onToggle,
  });

  final bool isDark;
  final bool isArabic;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    final trackColor =
        isDark ? const Color(0xFF102A40) : const Color(0xFFE0F2F7);
    final borderColor =
        isDark ? const Color(0xFF285774) : const Color(0xFF99E2E8);
    final thumbColor =
        isDark ? const Color(0xFF193C5A) : const Color(0xFFFFFFFF);

    return Tooltip(
      message: isDark
          ? (isArabic ? 'التبديل للوضع النهاري' : 'Switch to Light Mode')
          : (isArabic ? 'التبديل للوضع الليلي' : 'Switch to Dark Mode'),
      child: InkWell(
        key: const ValueKey<String>('theme_toggle_button'),
        onTap: onToggle,
        borderRadius: BorderRadius.circular(20),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 280),
          curve: Curves.easeOutCubic,
          width: 48,
          height: 28,
          padding: const EdgeInsets.all(3),
          decoration: BoxDecoration(
            color: trackColor,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: borderColor),
          ),
          child: AnimatedAlign(
            duration: const Duration(milliseconds: 280),
            curve: Curves.easeOutCubic,
            alignment: isDark ? Alignment.centerRight : Alignment.centerLeft,
            child: Container(
              width: 20,
              height: 20,
              decoration: BoxDecoration(
                color: thumbColor,
                shape: BoxShape.circle,
                boxShadow: <BoxShadow>[
                  BoxShadow(
                    color: (isDark
                            ? const Color(0xFF38BDF8)
                            : const Color(0xFFF59E0B))
                        .withValues(alpha: 0.35),
                    blurRadius: 6,
                  ),
                ],
              ),
              child: AnimatedSwitcher(
                duration: const Duration(milliseconds: 220),
                child: Icon(
                  isDark ? Icons.nights_stay_rounded : Icons.wb_sunny_rounded,
                  key: ValueKey<bool>(isDark),
                  size: 13,
                  color: isDark
                      ? const Color(0xFF38BDF8)
                      : const Color(0xFFD97706),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Decorative compact Nile River wave banner that smoothly ripples and morphs
/// between sunlit Nile cyan/teal (Light) and calm midnight-blue glow (Dark).
class NileWaveBanner extends StatefulWidget {
  const NileWaveBanner({
    super.key,
    required this.isArabic,
    required this.isDark,
  });

  final bool isArabic;
  final bool isDark;

  @override
  State<NileWaveBanner> createState() => _NileWaveBannerState();
}

class _NileWaveBannerState extends State<NileWaveBanner>
    with SingleTickerProviderStateMixin {
  late final AnimationController _rippleController;

  @override
  void initState() {
    super.initState();
    _rippleController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 700),
    )..forward();
  }

  @override
  void didUpdateWidget(covariant NileWaveBanner oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.isDark != widget.isDark) {
      _rippleController.forward(from: 0.0);
    }
  }

  @override
  void dispose() {
    _rippleController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final darkTarget = widget.isDark ? 1.0 : 0.0;

    return TweenAnimationBuilder<double>(
      tween: Tween<double>(begin: darkTarget, end: darkTarget),
      duration: const Duration(milliseconds: 450),
      curve: Curves.easeInOutCubic,
      builder: (context, nightFactor, child) {
        final topColor = Color.lerp(
          const Color(0xFF0D4F6B),
          const Color(0xFF07131E),
          nightFactor,
        )!;
        final bottomColor = Color.lerp(
          const Color(0xFF0F766E),
          const Color(0xFF0E2A3D),
          nightFactor,
        )!;
        final borderColor = Color.lerp(
          const Color(0xFF2DD4BF).withValues(alpha: 0.35),
          const Color(0xFF38BDF8).withValues(alpha: 0.35),
          nightFactor,
        )!;

        return Container(
          key: const ValueKey<String>('nile_wave_banner'),
          height: 74,
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: <Color>[topColor, bottomColor],
            ),
            borderRadius: BorderRadius.circular(AppTheme.radiusMd),
            border: Border.all(color: borderColor),
          ),
          clipBehavior: Clip.antiAlias,
          child: Stack(
            fit: StackFit.expand,
            children: <Widget>[
              AnimatedBuilder(
                animation: _rippleController,
                builder: (context, _) {
                  return CustomPaint(
                    painter: _NileWaveHeaderPainter(
                      phase: _rippleController.value * math.pi * 1.4,
                      nightFactor: nightFactor,
                    ),
                  );
                },
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                child: Row(
                  children: <Widget>[
                    const NileCrossLogo(size: 36),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text(
                            isAr
                                ? 'ابن النيل • رعاية طبية ذكية'
                                : 'Ebn El Nil • Smart Clinical Guide',
                            style: const TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: Colors.white,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                          const SizedBox(height: 2),
                          Text(
                            isAr
                                ? 'فرز سريري فوري بالصوت والنص لأقرب رعاية في مصر'
                                : 'Instant voice & text triage routed to nearby Egyptian care',
                            style: TextStyle(
                              fontSize: 11,
                              color: Colors.white.withValues(alpha: 0.86),
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _NileWaveHeaderPainter extends CustomPainter {
  _NileWaveHeaderPainter({
    required this.phase,
    required this.nightFactor,
  });

  final double phase;
  final double nightFactor;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    final fillWave1 = Path()..moveTo(0, h);
    final fillWave2 = Path()..moveTo(0, h);
    final glowStroke = Path();

    const samples = 48;
    for (var i = 0; i <= samples; i++) {
      final u = i / samples;
      final x = w * u;
      final y1 = h * 0.68 +
          math.sin(u * math.pi * 2.5 + phase) * 5.0 +
          math.cos(u * math.pi * 1.2 - phase * 0.5) * 2.0;
      final y2 = h * 0.80 +
          math.sin(u * math.pi * 3.0 + phase + 1.1) * 4.0;
      fillWave1.lineTo(x, y1);
      fillWave2.lineTo(x, y2);
      if (i == 0) {
        glowStroke.moveTo(x, y1);
      } else {
        glowStroke.lineTo(x, y1);
      }
    }

    fillWave1
      ..lineTo(w, h)
      ..close();
    fillWave2
      ..lineTo(w, h)
      ..close();

    final dayAqua = const Color(0xFF5EEAD4);
    final nightCyan = const Color(0xFF22D3EE);
    final waveColor1 = Color.lerp(
      dayAqua.withValues(alpha: 0.16),
      nightCyan.withValues(alpha: 0.14),
      nightFactor,
    )!;
    final waveColor2 = Color.lerp(
      const Color(0xFF99F6E4).withValues(alpha: 0.22),
      const Color(0xFF38BDF8).withValues(alpha: 0.18),
      nightFactor,
    )!;

    canvas.drawPath(fillWave1, Paint()..color = waveColor1);
    canvas.drawPath(fillWave2, Paint()..color = waveColor2);

    if (nightFactor > 0.05) {
      canvas.drawPath(
        glowStroke,
        Paint()
          ..color = nightCyan.withValues(alpha: 0.45 * nightFactor)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.0
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4),
      );
    }
    canvas.drawPath(
      glowStroke,
      Paint()
        ..color = Color.lerp(
          dayAqua.withValues(alpha: 0.45),
          const Color(0xFF67E8F9).withValues(alpha: 0.65),
          nightFactor,
        )!
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.2,
    );
  }

  @override
  bool shouldRepaint(covariant _NileWaveHeaderPainter oldDelegate) {
    return oldDelegate.phase != phase || oldDelegate.nightFactor != nightFactor;
  }
}
