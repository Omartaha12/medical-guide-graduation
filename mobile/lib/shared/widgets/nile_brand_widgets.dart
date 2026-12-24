import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

/// Displays the official attached "دلتا الشفاء / ابن النيل" square app icon asset.
class NileCrossLogo extends StatelessWidget {
  const NileCrossLogo({
    super.key,
    this.size = 38,
  });

  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(size * 0.24),
        boxShadow: <BoxShadow>[
          BoxShadow(
            color: const Color(0xFF0D4F6B).withValues(alpha: 0.28),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: Image.asset(
        'assets/images/ebn_el_nil_icon.png',
        fit: BoxFit.cover,
        errorBuilder: (_, _, _) => const ColoredBox(
          color: Color(0xFF071E26),
          child: Icon(Icons.local_hospital, color: Color(0xFF5EEAD4)),
        ),
      ),
    );
  }
}

/// Sleek glassmorphic Sun / Moon capsule toggle matching the approved mockup.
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
        isDark ? const Color(0xFF0B2232) : const Color(0xFFE3F4F7);
    final borderColor = isDark
        ? const Color(0xFF286079)
        : const Color(0xFF9ADAD4);
    final thumbColor =
        isDark ? const Color(0xFF14384E) : const Color(0xFFFFFFFF);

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
          width: 52,
          height: 28,
          padding: const EdgeInsets.all(3),
          decoration: BoxDecoration(
            color: trackColor,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: borderColor),
          ),
          child: Stack(
            alignment: Alignment.center,
            children: <Widget>[
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: <Widget>[
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: Icon(
                      Icons.wb_sunny_rounded,
                      size: 11,
                      color: isDark
                          ? const Color(0xFF47697B)
                          : const Color(0xFFF59E0B),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: Icon(
                      Icons.nights_stay_rounded,
                      size: 11,
                      color: isDark
                          ? const Color(0xFF38BDF8)
                          : const Color(0xFF7B9DAA),
                    ),
                  ),
                ],
              ),
              AnimatedAlign(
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
                                ? const Color(0xFF22D3EE)
                                : const Color(0xFFF59E0B))
                            .withValues(alpha: 0.45),
                        blurRadius: 7,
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
                          : const Color(0xFFF59E0B),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Unified curved Nile Wave Header wrapping the top branding & controls
/// directly, matching both Light Mode and Dark Mode mockup headers.
class NileWaveHeader extends StatefulWidget {
  const NileWaveHeader({
    super.key,
    required this.isDark,
    required this.child,
  });

  final bool isDark;
  final Widget child;

  @override
  State<NileWaveHeader> createState() => _NileWaveHeaderState();
}

class _NileWaveHeaderState extends State<NileWaveHeader>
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
  void didUpdateWidget(covariant NileWaveHeader oldWidget) {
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
    final darkTarget = widget.isDark ? 1.0 : 0.0;

    return TweenAnimationBuilder<double>(
      tween: Tween<double>(begin: darkTarget, end: darkTarget),
      duration: const Duration(milliseconds: 450),
      curve: Curves.easeInOutCubic,
      builder: (context, nightFactor, _) {
        final topBg = Color.lerp(
          const Color(0xFFF3F9FB),
          const Color(0xFF061520),
          nightFactor,
        )!;
        final bottomBg = Color.lerp(
          const Color(0xFFE3F3F6),
          const Color(0xFF0C2A3B),
          nightFactor,
        )!;

        return ClipRect(
          child: Container(
            key: const ValueKey<String>('nile_wave_banner'),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: <Color>[topBg, bottomBg],
              ),
            ),
            child: Stack(
              children: <Widget>[
                Positioned.fill(
                  child: AnimatedBuilder(
                    animation: _rippleController,
                    builder: (context, _) {
                      return CustomPaint(
                        painter: _MockupNileWavePainter(
                          phase: _rippleController.value * math.pi * 1.25,
                          nightFactor: nightFactor,
                        ),
                      );
                    },
                  ),
                ),
                widget.child,
              ],
            ),
          ),
        );
      },
    );
  }
}

class _MockupNileWavePainter extends CustomPainter {
  _MockupNileWavePainter({
    required this.phase,
    required this.nightFactor,
  });

  final double phase;
  final double nightFactor;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    final primaryWave = Path();
    final secondaryWave = Path();
    final fillTail = Path()..moveTo(0, h);

    const steps = 60;
    for (var i = 0; i <= steps; i++) {
      final u = i / steps;
      final x = w * u;
      // Graceful asymmetrical sweeping curve matching the mockup banner
      final y1 = h * 0.72 -
          math.sin(u * math.pi * 1.65 + phase * 0.35) * (h * 0.16) +
          math.cos(u * math.pi * 2.4) * (h * 0.04);
      final y2 = h * 0.80 +
          math.sin(u * math.pi * 1.85 + 0.9 + phase * 0.25) * (h * 0.12);

      if (i == 0) {
        primaryWave.moveTo(x, y1);
        secondaryWave.moveTo(x, y2);
      } else {
        primaryWave.lineTo(x, y1);
        secondaryWave.lineTo(x, y2);
      }
      fillTail.lineTo(x, y1);
    }

    fillTail
      ..lineTo(w, h)
      ..close();

    final ribbonFill = Color.lerp(
      const Color(0xFF99E6E0).withValues(alpha: 0.28),
      const Color(0xFF14B8A6).withValues(alpha: 0.14),
      nightFactor,
    )!;
    canvas.drawPath(fillTail, Paint()..color = ribbonFill);

    final glowColor = Color.lerp(
      const Color(0xFF2DD4BF).withValues(alpha: 0.25),
      const Color(0xFF22D3EE).withValues(alpha: 0.50),
      nightFactor,
    )!;
    canvas.drawPath(
      primaryWave,
      Paint()
        ..color = glowColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 6.5
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
    );

    canvas.drawPath(
      primaryWave,
      Paint()
        ..color = Color.lerp(
          const Color(0xFF14B8A6).withValues(alpha: 0.55),
          const Color(0xFF67E8F9).withValues(alpha: 0.78),
          nightFactor,
        )!
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0,
    );

    canvas.drawPath(
      secondaryWave,
      Paint()
        ..color = Color.lerp(
          const Color(0xFF0EA5A4).withValues(alpha: 0.28),
          const Color(0xFF38BDF8).withValues(alpha: 0.36),
          nightFactor,
        )!
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5,
    );
  }

  @override
  bool shouldRepaint(covariant _MockupNileWavePainter oldDelegate) {
    return oldDelegate.phase != phase || oldDelegate.nightFactor != nightFactor;
  }
}
