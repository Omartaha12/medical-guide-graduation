import 'package:google_fonts/google_fonts.dart';
import 'package:material_ui/material_ui.dart';

/// Adaptive Nile Blue & Medical Teal color tokens for Light and Dark modes.
@immutable
class NilePalette extends ThemeExtension<NilePalette> {
  const NilePalette({
    required this.isDark,
    required this.bgPage,
    required this.bgFrame,
    required this.bgCreamAccent,
    required this.bgCard,
    required this.bgSubtle,
    required this.bgSubtleHover,
    required this.nileBlue,
    required this.primary,
    required this.primaryHover,
    required this.primaryLight,
    required this.primaryBorder,
    required this.aquaAccent,
    required this.amber,
    required this.amberText,
    required this.amberBg,
    required this.amberBorder,
    required this.crimson,
    required this.crimsonText,
    required this.crimsonBg,
    required this.crimsonBorder,
    required this.emerald,
    required this.emeraldText,
    required this.emeraldBg,
    required this.emeraldBorder,
    required this.textMain,
    required this.textSecondary,
    required this.textMuted,
    required this.border,
    required this.borderStrong,
    required this.shadowColor,
  });

  final bool isDark;
  final Color bgPage;
  final Color bgFrame;
  final Color bgCreamAccent;
  final Color bgCard;
  final Color bgSubtle;
  final Color bgSubtleHover;
  final Color nileBlue;
  final Color primary;
  final Color primaryHover;
  final Color primaryLight;
  final Color primaryBorder;
  final Color aquaAccent;
  final Color amber;
  final Color amberText;
  final Color amberBg;
  final Color amberBorder;
  final Color crimson;
  final Color crimsonText;
  final Color crimsonBg;
  final Color crimsonBorder;
  final Color emerald;
  final Color emeraldText;
  final Color emeraldBg;
  final Color emeraldBorder;
  final Color textMain;
  final Color textSecondary;
  final Color textMuted;
  final Color border;
  final Color borderStrong;
  final Color shadowColor;

  static const NilePalette light = NilePalette(
    isDark: false,
    bgPage: Color(0xFFF6FAFB),
    bgFrame: Color(0xFFE9F2F5),
    bgCreamAccent: Color(0xFFFDFBF7),
    bgCard: Color(0xFFFFFFFF),
    bgSubtle: Color(0xFFECF4F6),
    bgSubtleHover: Color(0xFFDAE9EE),
    nileBlue: Color(0xFF0D4F6B),
    primary: Color(0xFF0F766E),
    primaryHover: Color(0xFF0D5C56),
    primaryLight: Color(0xFFECFEFC),
    primaryBorder: Color(0xFF99F6E4),
    aquaAccent: Color(0xFF2DD4BF),
    amber: Color(0xFFD97706),
    amberText: Color(0xFFB45309),
    amberBg: Color(0xFFFFFBEB),
    amberBorder: Color(0xFFFDE68A),
    crimson: Color(0xFFDC2626),
    crimsonText: Color(0xFFB91C1C),
    crimsonBg: Color(0xFFFEF2F2),
    crimsonBorder: Color(0xFFFECACA),
    emerald: Color(0xFF059669),
    emeraldText: Color(0xFF047857),
    emeraldBg: Color(0xFFECFDF5),
    emeraldBorder: Color(0xFFA7F3D0),
    textMain: Color(0xFF0A2535),
    textSecondary: Color(0xFF476475),
    textMuted: Color(0xFF7B95A6),
    border: Color(0xFFD7E6EC),
    borderStrong: Color(0xFFB8D0DA),
    shadowColor: Color(0x0A0D4F6B),
  );

  static const NilePalette dark = NilePalette(
    isDark: true,
    bgPage: Color(0xFF0A1622),
    bgFrame: Color(0xFF060E16),
    bgCreamAccent: Color(0xFF0F2030),
    bgCard: Color(0xFF112233),
    bgSubtle: Color(0xFF162B3F),
    bgSubtleHover: Color(0xFF1E3750),
    nileBlue: Color(0xFF38BDF8),
    primary: Color(0xFF14B8A6),
    primaryHover: Color(0xFF2DD4BF),
    primaryLight: Color(0xFF10303C),
    primaryBorder: Color(0xFF1E5666),
    aquaAccent: Color(0xFF22D3EE),
    amber: Color(0xFFF59E0B),
    amberText: Color(0xFFFCD34D),
    amberBg: Color(0xFF271D0E),
    amberBorder: Color(0xFF78350F),
    crimson: Color(0xFFEF4444),
    crimsonText: Color(0xFFFCA5A5),
    crimsonBg: Color(0xFF2A1216),
    crimsonBorder: Color(0xFF7F1D1D),
    emerald: Color(0xFF10B981),
    emeraldText: Color(0xFF6EE7B7),
    emeraldBg: Color(0xFF0D2820),
    emeraldBorder: Color(0xFF065F46),
    textMain: Color(0xFFECF6FA),
    textSecondary: Color(0xFFA0BAC9),
    textMuted: Color(0xFF6D8B9D),
    border: Color(0xFF1D3549),
    borderStrong: Color(0xFF2B4B66),
    shadowColor: Color(0x33000000),
  );

  @override
  NilePalette copyWith({bool? isDark}) {
    if (isDark == null) return this;
    return isDark ? dark : light;
  }

  @override
  NilePalette lerp(ThemeExtension<NilePalette>? other, double t) {
    if (other is! NilePalette) return this;
    return NilePalette(
      isDark: t < 0.5 ? isDark : other.isDark,
      bgPage: Color.lerp(bgPage, other.bgPage, t)!,
      bgFrame: Color.lerp(bgFrame, other.bgFrame, t)!,
      bgCreamAccent: Color.lerp(bgCreamAccent, other.bgCreamAccent, t)!,
      bgCard: Color.lerp(bgCard, other.bgCard, t)!,
      bgSubtle: Color.lerp(bgSubtle, other.bgSubtle, t)!,
      bgSubtleHover: Color.lerp(bgSubtleHover, other.bgSubtleHover, t)!,
      nileBlue: Color.lerp(nileBlue, other.nileBlue, t)!,
      primary: Color.lerp(primary, other.primary, t)!,
      primaryHover: Color.lerp(primaryHover, other.primaryHover, t)!,
      primaryLight: Color.lerp(primaryLight, other.primaryLight, t)!,
      primaryBorder: Color.lerp(primaryBorder, other.primaryBorder, t)!,
      aquaAccent: Color.lerp(aquaAccent, other.aquaAccent, t)!,
      amber: Color.lerp(amber, other.amber, t)!,
      amberText: Color.lerp(amberText, other.amberText, t)!,
      amberBg: Color.lerp(amberBg, other.amberBg, t)!,
      amberBorder: Color.lerp(amberBorder, other.amberBorder, t)!,
      crimson: Color.lerp(crimson, other.crimson, t)!,
      crimsonText: Color.lerp(crimsonText, other.crimsonText, t)!,
      crimsonBg: Color.lerp(crimsonBg, other.crimsonBg, t)!,
      crimsonBorder: Color.lerp(crimsonBorder, other.crimsonBorder, t)!,
      emerald: Color.lerp(emerald, other.emerald, t)!,
      emeraldText: Color.lerp(emeraldText, other.emeraldText, t)!,
      emeraldBg: Color.lerp(emeraldBg, other.emeraldBg, t)!,
      emeraldBorder: Color.lerp(emeraldBorder, other.emeraldBorder, t)!,
      textMain: Color.lerp(textMain, other.textMain, t)!,
      textSecondary: Color.lerp(textSecondary, other.textSecondary, t)!,
      textMuted: Color.lerp(textMuted, other.textMuted, t)!,
      border: Color.lerp(border, other.border, t)!,
      borderStrong: Color.lerp(borderStrong, other.borderStrong, t)!,
      shadowColor: Color.lerp(shadowColor, other.shadowColor, t)!,
    );
  }
}

/// Editorial Nile Blue & Medical Teal clinical design system.
abstract final class AppTheme {
  // Light baseline constants preserved for const / static callers.
  static const Color bgPage = Color(0xFFF6FAFB);
  static const Color bgCreamAccent = Color(0xFFFDFBF7);
  static const Color bgCard = Color(0xFFFFFFFF);
  static const Color bgSubtle = Color(0xFFECF4F6);
  static const Color bgSubtleHover = Color(0xFFDAE9EE);

  static const Color nileBlue = Color(0xFF0D4F6B);
  static const Color primary = Color(0xFF0F766E);
  static const Color primaryHover = Color(0xFF0D5C56);
  static const Color primaryLight = Color(0xFFECFEFC);
  static const Color primaryBorder = Color(0xFF99F6E4);
  static const Color aquaAccent = Color(0xFF2DD4BF);

  static const Color amber = Color(0xFFD97706);
  static const Color amberText = Color(0xFFB45309);
  static const Color amberBg = Color(0xFFFFFBEB);
  static const Color amberBorder = Color(0xFFFDE68A);

  static const Color crimson = Color(0xFFDC2626);
  static const Color crimsonText = Color(0xFFB91C1C);
  static const Color crimsonBg = Color(0xFFFEF2F2);
  static const Color crimsonBorder = Color(0xFFFECACA);

  static const Color emerald = Color(0xFF059669);
  static const Color emeraldText = Color(0xFF047857);
  static const Color emeraldBg = Color(0xFFECFDF5);
  static const Color emeraldBorder = Color(0xFFA7F3D0);

  static const Color textMain = Color(0xFF0A2535);
  static const Color textSecondary = Color(0xFF476475);
  static const Color textMuted = Color(0xFF7B95A6);
  static const Color border = Color(0xFFD7E6EC);
  static const Color borderStrong = Color(0xFFB8D0DA);

  static const double maxPhoneWidth = 480.0;
  static const double radiusSm = 8.0;
  static const double radiusMd = 12.0;
  static const double radiusLg = 16.0;

  static NilePalette of(BuildContext context) {
    return Theme.of(context).extension<NilePalette>() ?? NilePalette.light;
  }

  static BoxDecoration cardDecoration({
    Color color = bgCard,
    Color borderColor = border,
    Color shadowColor = const Color(0x0A0D4F6B),
    double radius = radiusMd,
    bool elevated = true,
  }) {
    return BoxDecoration(
      color: color,
      borderRadius: BorderRadius.circular(radius),
      border: Border.all(color: borderColor),
      boxShadow: elevated
          ? <BoxShadow>[
              BoxShadow(
                color: shadowColor,
                blurRadius: 8,
                offset: const Offset(0, 2),
              ),
            ]
          : null,
    );
  }

  static TextStyle monoStyle({
    double fontSize = 12,
    FontWeight fontWeight = FontWeight.w600,
    Color color = textMain,
  }) {
    return GoogleFonts.jetBrainsMono(
      fontSize: fontSize,
      fontWeight: fontWeight,
      color: color,
      fontFeatures: const <FontFeature>[FontFeature.tabularFigures()],
    );
  }

  static ThemeData buildTheme({
    required bool isArabic,
    bool isDark = false,
  }) {
    return isDark
        ? buildDarkTheme(isArabic: isArabic)
        : buildLightTheme(isArabic: isArabic);
  }

  static ThemeData buildLightTheme({required bool isArabic}) {
    return _composeTheme(
      palette: NilePalette.light,
      brightness: Brightness.light,
      isArabic: isArabic,
    );
  }

  static ThemeData buildDarkTheme({required bool isArabic}) {
    return _composeTheme(
      palette: NilePalette.dark,
      brightness: Brightness.dark,
      isArabic: isArabic,
    );
  }

  static ThemeData _composeTheme({
    required NilePalette palette,
    required Brightness brightness,
    required bool isArabic,
  }) {
    final baseTheme = ThemeData(
      useMaterial3: true,
      brightness: brightness,
      scaffoldBackgroundColor: palette.bgPage,
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xFF0D4F6B),
        brightness: brightness,
        primary: palette.primary,
        secondary: palette.nileBlue,
        surface: palette.bgCard,
      ),
      dividerColor: palette.border,
      extensions: <ThemeExtension<dynamic>>[palette],
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: palette.bgPage,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: BorderSide(color: palette.borderStrong),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: BorderSide(color: palette.borderStrong),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          borderSide: BorderSide(color: palette.primary, width: 1.5),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: palette.primary,
          foregroundColor: palette.isDark ? const Color(0xFF04221F) : Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusSm),
          ),
          textStyle: const TextStyle(
            fontSize: 13.5,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: palette.textMain,
          side: BorderSide(color: palette.borderStrong),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(radiusSm),
          ),
          textStyle: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: palette.bgSubtle,
        selectedColor: palette.primaryLight,
        labelStyle: TextStyle(fontSize: 11.5, color: palette.textMain),
        side: BorderSide(color: palette.border),
      ),
    );

    final textTheme = isArabic
        ? GoogleFonts.ibmPlexSansArabicTextTheme(baseTheme.textTheme)
        : GoogleFonts.plusJakartaSansTextTheme(baseTheme.textTheme);

    return baseTheme.copyWith(
      textTheme: textTheme.apply(
        bodyColor: palette.textMain,
        displayColor: palette.textMain,
      ),
    );
  }
}
