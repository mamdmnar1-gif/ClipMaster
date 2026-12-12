import os
import shutil

def main():
    app_dir = 'app'
    if not os.path.exists(app_dir):
        print("Project directory not found!")
        return

    # 1. تحديث pubspec.yaml (إضافة مكتبة التحديث و FFmpeg)
    pubspec_path = os.path.join(app_dir, 'pubspec.yaml')
    if os.path.exists(pubspec_path):
        with open(pubspec_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('name: shahid_plus', 'name: clip_master')
        if 'github_release_apk_updater' not in c:
            c = c.replace('dependencies:\n  flutter:\n    sdk: flutter', 'dependencies:\n  flutter:\n    sdk: flutter\n  ffmpeg_kit_flutter_new: ^4.6.3\n  github_release_apk_updater: ^1.0.12')
            with open(pubspec_path, 'w', encoding='utf-8') as f: f.write(c)

    # 2. تغيير اسم الحزمة (Package Name) في إعدادات Gradle و Manifest
    gradle_path_kts = os.path.join(app_dir, 'android/app/build.gradle.kts')
    gradle_path_groovy = os.path.join(app_dir, 'android/app/build.gradle')
    gradle_path = gradle_path_kts if os.path.exists(gradle_path_kts) else gradle_path_groovy

    if os.path.exists(gradle_path):
        with open(gradle_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('com.sudani.iptv', 'com.clipmaster.app')
        with open(gradle_path, 'w', encoding='utf-8') as f: f.write(c)

    manifest_path = os.path.join(app_dir, 'android/app/src/main/AndroidManifest.xml')
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('com.sudani.iptv', 'com.clipmaster.app')
        if 'REQUEST_INSTALL_PACKAGES' not in c:
            c = c.replace('</manifest>', '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n</manifest>')
        with open(manifest_path, 'w', encoding='utf-8') as f: f.write(c)

    # 3. نقل ملف MainActivity.kt إلى المجلد الجديد
    old_pkg_dir = os.path.join(app_dir, 'android/app/src/main/kotlin/com/sudani/iptv')
    new_pkg_dir = os.path.join(app_dir, 'android/app/src/main/kotlin/com/clipmaster/app')
    
    if os.path.exists(old_pkg_dir):
        os.makedirs(new_pkg_dir, exist_ok=True)
        old_activity = os.path.join(old_pkg_dir, 'MainActivity.kt')
        new_activity = os.path.join(new_pkg_dir, 'MainActivity.kt')
        
        if os.path.exists(old_activity):
            with open(old_activity, 'r', encoding='utf-8') as f: c = f.read()
            c = c.replace('package com.sudani.iptv', 'package com.clipmaster.app')
            with open(new_activity, 'w', encoding='utf-8') as f: f.write(c)
            os.remove(old_activity)

    # 4. تحديث main.dart ليدخل على شاشة البداية (Splash)
    main_code = """import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:media_kit/media_kit.dart';
import 'package:flutter/services.dart';
import 'features/splash/splash_screen.dart';
import 'firebase_options.dart';
import 'core/remote_config.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  try { await Firebase.initializeApp(options: firebaseOptions); } catch (_) {}
  try { await RemoteConfigService.instance.init(); } catch (_) {}
  try { MediaKit.ensureInitialized(); } catch (_) {}
  runApp(const ClipMasterApp());
}

class ClipMasterApp extends StatelessWidget {
  const ClipMasterApp({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ClipMaster',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0xFF0F172A),
        primaryColor: const Color(0xFF00E676),
        appBarTheme: const AppBarTheme(backgroundColor: Color(0xFF1E293B), elevation: 0),
      ),
      home: const SplashScreen(),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/main.dart'), 'w', encoding='utf-8') as f: f.write(main_code)

    # 5. إنشاء شاشة البداية (Splash) مع ميزة التحديث
    os.makedirs(os.path.join(app_dir, 'lib/features/splash'), exist_ok=True)
    splash_code = """import 'dart:async';
import 'package:flutter/material.dart';
import '../dashboard/dashboard_screen.dart';
import 'package:github_release_apk_updater/github_release_apk_updater.dart';
import 'package:github_release_apk_updater/src/github_api_service.dart';
import 'package:github_release_apk_updater/src/apk_downloader_service.dart';
import 'package:github_release_apk_updater/src/version_comparator.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});
  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    Timer(const Duration(seconds: 2), () {
      if (mounted) {
        Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const DashboardScreen()));
      }
    });
    _checkForUpdates();
  }

  Future<void> _checkForUpdates() async {
    final updater = GithubReleaseApkUpdater();
    final apiService = GithubApiService();
    final downloader = ApkDownloaderService();
    final comparator = VersionComparator();
    try {
      final supportedAbis = await updater.getSupportedAbis();
      final release = await apiService.getLatestGithubAPKRelease(
        ownerGithub: 'mamdmarnar1-gif', 
        repositoryGithub: 'ClipMaster', // اسم المستودع الجديد
        apkKeyName: 'app-release.apk',
        supportedAbis: supportedAbis
      );
      if (release != null) {
        final currentVersion = await updater.getCurrentAppVersion();
        if (comparator.isNewerVersion(release.version, currentVersion) && mounted) {
          showDialog(
            context: context, barrierDismissible: false,
            builder: (context) => AlertDialog(
              title: const Text('تحديث متوفر!'),
              content: Text('الإصدار الجديد ${release.version} متاح الآن. هل تريد التحديث؟'),
              actions: [
                TextButton(onPressed: () => Navigator.pop(context), child: const Text('لاحقاً')),
                ElevatedButton(
                  onPressed: () async {
                    Navigator.pop(context);
                    final filePath = await downloader.downloadAPK(release.apkUrl, null, (received, total) {});
                    if (filePath != null) await updater.installApk(filePath);
                  },
                  child: const Text('تحديث الآن'),
                ),
              ],
            ),
          );
        }
      }
    } catch (e) { print('Update check failed: $e'); }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'ClipMaster',
              style: TextStyle(fontSize: 40, fontWeight: FontWeight.bold, color: Colors.white, letterSpacing: 1.5),
            ),
            const SizedBox(height: 20),
            const CircularProgressIndicator(color: Color(0xFF00E676)),
          ],
        ),
      ),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/features/splash/splash_screen.dart'), 'w', encoding='utf-8') as f: f.write(splash_code)

    # 6. إنشاء شاشة الاستوديو الرئيسية (Dashboard)
    os.makedirs(os.path.join(app_dir, 'lib/features/dashboard'), exist_ok=True)
    dashboard_code = """import 'package:flutter/material.dart';
import '../channels/channels_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});
  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _currentIndex = 0;

  final List<Widget> _screens = [
    const ChannelsScreen(),
    const Center(child: Text('التسجيلات المجدولة (قريباً)', style: TextStyle(color: Colors.white))),
    const Center(child: Text('مكتبة الفيديوهات (قريباً)', style: TextStyle(color: Colors.white))),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _screens[_currentIndex],
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (index) => setState(() => _currentIndex = index),
        backgroundColor: const Color(0xFF1E293B),
        selectedItemColor: const Color(0xFF00E676),
        unselectedItemColor: Colors.grey,
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.live_tv), label: 'البث المباشر'),
          BottomNavigationBarItem(icon: Icon(Icons.schedule), label: 'المجدول'),
          BottomNavigationBarItem(icon: Icon(Icons.video_library), label: 'مكتبتي'),
        ],
      ),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/features/dashboard/dashboard_screen.dart'), 'w', encoding='utf-8') as f: f.write(dashboard_code)

    # 7. تعديل شاشة القنوات
    channels_path = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(channels_path):
        with open(channels_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace("Text('شاهد+'", "Text('ClipMaster'")
        c = c.replace("title: Text('السجل المحفوظ')", "title: Text('مكتبة الفيديوهات')")
        c = c.replace("'recordings': 'السجل المحفوظ',", "'recordings': 'مكتبة الفيديوهات',")
        with open(channels_path, 'w', encoding='utf-8') as f: f.write(c)

    # 8. تحديث المانيفست
    manifest_override_path = os.path.join(app_dir, 'overrides/AndroidManifest.xml')
    if os.path.exists(manifest_override_path):
        with open(manifest_override_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('android:label="شاهد+"', 'android:label="ClipMaster"')
        c = c.replace('com.sudani.iptv', 'com.clipmaster.app')
        if 'REQUEST_INSTALL_PACKAGES' not in c:
             c = c.replace('</manifest>', '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n</manifest>')
        with open(manifest_override_path, 'w', encoding='utf-8') as f: f.write(c)

    # 9. إصلاح Gradle
    kts_path = os.path.join(app_dir, 'android/app/build.gradle.kts')
    groovy_path = os.path.join(app_dir, 'android/app/build.gradle')
    path = kts_path if os.path.exists(kts_path) else groovy_path
    is_kts = path == kts_path
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f: c = f.read()
        if 'coreLibraryDesugaring' not in c:
            if is_kts:
                c = c.replace('android {', 'android {\n    compileOptions {\n        isCoreLibraryDesugaringEnabled = true\n    }')
                c += '\ndependencies {\n    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")\n}\n'
            else:
                c = c.replace('android {', 'android {\n    compileOptions {\n        coreLibraryDesugaringEnabled true\n    }')
                c += "\ndependencies {\n    coreLibraryDesugaring 'com.android.tools:desugar_jdk_libs:2.1.4'\n}\n"
            with open(path, 'w', encoding='utf-8') as f: f.write(c)

if __name__ == '__main__':
    main()
