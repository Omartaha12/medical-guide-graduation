import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:speech_to_text/speech_to_text.dart';

/// Abstraction for device speech recognition (supports Egyptian Arabic `ar_EG`
/// with fallback and easy fake injection in automated tests).
abstract class BaseVoiceInputService {
  bool get isListening;

  Future<bool> initialize({
    void Function(String status)? onStatus,
    void Function(String error)? onError,
  });

  Future<void> startListening({
    required bool isArabic,
    required void Function(String recognizedText, bool isFinal) onResult,
  });

  Future<void> stopListening();
}

class DeviceSpeechToTextService implements BaseVoiceInputService {
  DeviceSpeechToTextService([SpeechToText? speech])
      : _speech = speech ?? SpeechToText();

  final SpeechToText _speech;
  bool _initialized = false;
  String? _cachedArLocale;
  String? _cachedEnLocale;

  @override
  bool get isListening => _speech.isListening;

  @override
  Future<bool> initialize({
    void Function(String status)? onStatus,
    void Function(String error)? onError,
  }) async {
    if (_initialized && _speech.isAvailable) {
      return true;
    }
    try {
      final ok = await _speech.initialize(
        onStatus: (status) => onStatus?.call(status),
        onError: (err) => onError?.call(err.errorMsg),
        debugLogging: false,
      );
      _initialized = ok;
      if (ok && !kIsWeb) {
        await _resolveLocales();
      }
      return ok;
    } catch (_) {
      _initialized = false;
      return false;
    }
  }

  Future<void> _resolveLocales() async {
    try {
      final locales = await _speech.locales();
      for (final loc in locales) {
        final norm = loc.localeId.toLowerCase().replaceAll('-', '_');
        if (norm == 'ar_eg') {
          _cachedArLocale = loc.localeId;
          break;
        }
        if (_cachedArLocale == null && norm.startsWith('ar')) {
          _cachedArLocale = loc.localeId;
        }
      }
      for (final loc in locales) {
        final norm = loc.localeId.toLowerCase().replaceAll('-', '_');
        if (norm == 'en_us' || norm == 'en_gb') {
          _cachedEnLocale = loc.localeId;
          break;
        }
        if (_cachedEnLocale == null && norm.startsWith('en')) {
          _cachedEnLocale = loc.localeId;
        }
      }
    } catch (_) {
      // Fallback safely to explicit locale ids below.
    }
  }

  @override
  Future<void> startListening({
    required bool isArabic,
    required void Function(String recognizedText, bool isFinal) onResult,
  }) async {
    final localeId = isArabic
        ? (_cachedArLocale ?? 'ar_EG')
        : (_cachedEnLocale ?? 'en_US');

    await _speech.listen(
      onResult: (res) => onResult(res.recognizedWords, res.finalResult),
      listenOptions: SpeechListenOptions(
        localeId: localeId,
        listenMode: ListenMode.dictation,
        partialResults: true,
        cancelOnError: true,
        listenFor: const Duration(seconds: 30),
        pauseFor: const Duration(seconds: 4),
      ),
    );
  }

  @override
  Future<void> stopListening() async {
    try {
      if (_speech.isListening) {
        await _speech.stop();
      }
    } catch (_) {
      // Ignore cleanup errors when platform engine already stopped.
    }
  }
}
