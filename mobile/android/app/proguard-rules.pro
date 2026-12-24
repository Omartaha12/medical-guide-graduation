# Flutter engine & plugin classes
-keep class io.flutter.app.** { *; }
-keep class io.flutter.plugin.** { *; }
-keep class io.flutter.plugins.** { *; }
-keep class io.flutter.util.** { *; }
-keep class io.flutter.view.** { *; }
-keep class io.flutter.** { *; }
-keep class io.flutter.embedding.** { *; }
-dontwarn io.flutter.embedding.**

# Runtime annotations & generic signatures
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod

# flutter_secure_storage + Google Tink crypto
-keep class com.it_nomads.fluttersecurestorage.** { *; }
-keep class com.google.crypto.tink.** { *; }
-dontwarn com.google.crypto.tink.**
-dontwarn com.google.errorprone.annotations.**
-dontwarn com.google.j2objc.annotations.**
-dontwarn com.google.auto.value.**
-dontwarn org.checkerframework.**
-dontwarn org.jspecify.**
-dontwarn javax.annotation.**
-dontwarn org.codehaus.mojo.animal_sniffer.**
-dontwarn org.joda.time.**
-dontwarn java.lang.invoke.StringConcatFactory

# geolocator + Google Play Services Location
-keep class com.baseflow.geolocator.** { *; }
-dontwarn com.google.android.gms.**

# WebView / JS bridge safety
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}

# OkHttp / Conscrypt optional TLS refs
-dontwarn org.conscrypt.**
-dontwarn okhttp3.**

# Speech-to-Text, Share Plus & SharedPreferences plugins
-keep class com.csdcorp.speech_to_text.** { *; }
-dontwarn com.csdcorp.speech_to_text.**
-keep class dev.fluttercommunity.plus.share.** { *; }
-keep class io.flutter.plugins.sharedpreferences.** { *; }
