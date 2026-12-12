import os
import shutil

def main():
    app_dir = 'app'
    if not os.path.exists(app_dir):
        print("Project directory not found!")
        return

    # 1. تحديث pubspec.yaml
    pubspec_path = os.path.join(app_dir, 'pubspec.yaml')
    if os.path.exists(pubspec_path):
        with open(pubspec_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('name: shahid_plus', 'name: clip_master')
        c = c.replace('description: شاهد+', 'description: ClipMaster')
        if 'ffmpeg_kit_flutter_new' not in c:
            c = c.replace('dependencies:\n  flutter:\n    sdk: flutter', 'dependencies:\n  flutter:\n    sdk: flutter\n  ffmpeg_kit_flutter_new: ^4.6.3')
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

    # 4. تحديث main.dart ليدخل على شاشة الاستوديو
    main_code = """import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:media_kit/media_kit.dart';
import 'package:flutter/services.dart';
import 'features/dashboard/dashboard_screen.dart';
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
      home: const DashboardScreen(),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/main.dart'), 'w', encoding='utf-8') as f: f.write(main_code)

    # 5. إنشاء شاشة الاستوديو الرئيسية (Dashboard)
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

    # 6. تعديل شاشة القنوات
    channels_path = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(channels_path):
        with open(channels_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace("Text('شاهد+'", "Text('ClipMaster'")
        c = c.replace("title: Text('السجل المحفوظ')", "title: Text('مكتبة الفيديوهات')")
        c = c.replace("'recordings': 'السجل المحفوظ',", "'recordings': 'مكتبة الفيديوهات',")
        with open(channels_path, 'w', encoding='utf-8') as f: f.write(c)

    # 7. تحديث المانيفست
    manifest_path = os.path.join(app_dir, 'overrides/AndroidManifest.xml')
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('android:label="شاهد+"', 'android:label="ClipMaster"')
        c = c.replace('com.sudani.iptv', 'com.clipmaster.app')
        with open(manifest_path, 'w', encoding='utf-8') as f: f.write(c)

    # 8. إصلاح Gradle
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
