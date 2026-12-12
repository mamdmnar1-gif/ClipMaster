import os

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
        if 'github_release_apk_updater' not in c:
            c = c.replace('dependencies:\n  flutter:\n    sdk: flutter', 'dependencies:\n  flutter:\n    sdk: flutter\n  ffmpeg_kit_flutter_new: ^4.6.3\n  github_release_apk_updater: ^1.0.12\n  intl: ^0.19.0')
            with open(pubspec_path, 'w', encoding='utf-8') as f: f.write(c)

    # 2. تغيير اسم الحزمة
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

    # 3. نقل MainActivity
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

    # 4. إنشاء خدمة الجدولة (ScheduledRecordingService)
    os.makedirs(os.path.join(app_dir, 'lib/core'), exist_ok=True)
    scheduled_service = """import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';

class ScheduledRecording {
  final String id;
  final String channelId;
  final String channelName;
  final String streamUrl;
  final DateTime startTime;
  final DateTime endTime;

  ScheduledRecording({required this.id, required this.channelId, required this.channelName, required this.streamUrl, required this.startTime, required this.endTime});

  Map<String, dynamic> toJson() => {
    'id': id, 'channelId': channelId, 'channelName': channelName, 'streamUrl': streamUrl,
    'startTime': startTime.toIso8601String(), 'endTime': endTime.toIso8601String(),
  };

  factory ScheduledRecording.fromJson(Map<String, dynamic> j) => ScheduledRecording(
    id: j['id'], channelId: j['channelId'], channelName: j['channelName'], streamUrl: j['streamUrl'],
    startTime: DateTime.parse(j['startTime']), endTime: DateTime.parse(j['endTime']),
  );
}

class ScheduledRecordingService {
  ScheduledRecordingService._();
  static final ScheduledRecordingService instance = ScheduledRecordingService._();
  static const _key = 'scheduled_recordings_v1';

  Future<List<ScheduledRecording>> getAll() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_key);
    if (raw == null) return [];
    final list = jsonDecode(raw) as List;
    return list.map((e) => ScheduledRecording.fromJson(e)).toList();
  }

  Future<void> add(ScheduledRecording rec) async {
    final prefs = await SharedPreferences.getInstance();
    final all = await getAll();
    all.add(rec);
    await prefs.setString(_key, jsonEncode(all.map((e) => e.toJson()).toList()));
  }

  Future<void> delete(String id) async {
    final prefs = await SharedPreferences.getInstance();
    final all = await getAll();
    all.removeWhere((e) => e.id == id);
    await prefs.setString(_key, jsonEncode(all.map((e) => e.toJson()).toList()));
  }
}
"""
    with open(os.path.join(app_dir, 'lib/core/scheduled_recording_service.dart'), 'w', encoding='utf-8') as f: f.write(scheduled_service)

    # 5. إنشاء شاشة الجدولة (SchedulerScreen)
    os.makedirs(os.path.join(app_dir, 'lib/features/scheduler'), exist_ok=True)
    scheduler_screen = """import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/scheduled_recording_service.dart';

class SchedulerScreen extends StatefulWidget {
  const SchedulerScreen({super.key});
  @override
  State<SchedulerScreen> createState() => _SchedulerScreenState();
}

class _SchedulerScreenState extends State<SchedulerScreen> {
  List<ScheduledRecording> _schedules = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final items = await ScheduledRecordingService.instance.getAll();
    if (mounted) setState(() { _schedules = items; _loading = false; });
  }

  Future<void> _delete(String id) async {
    await ScheduledRecordingService.instance.delete(id);
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A),
      appBar: AppBar(title: const Text('التسجيلات المجدولة'), backgroundColor: const Color(0xFF1E293B)),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _schedules.isEmpty
              ? const Center(child: Text('لا توجد تسجيلات مجدولة بعد.\\nاذهب إلى القنوات واضغط على أيقونة الساعة لجدولة تسجيل.', textAlign: TextAlign.center, style: TextStyle(color: Colors.white70)))
              : ListView.builder(
                  itemCount: _schedules.length,
                  itemBuilder: (context, index) {
                    final item = _schedules[index];
                    final startFmt = DateFormat('yyyy/MM/dd hh:mm a').format(item.startTime);
                    final endFmt = DateFormat('hh:mm a').format(item.endTime);
                    return Card(
                      color: const Color(0xFF1E293B),
                      margin: const EdgeInsets.all(8),
                      child: ListTile(
                        leading: const Icon(Icons.schedule, color: Color(0xFF00E676)),
                        title: Text(item.channelName, style: const TextStyle(color: Colors.white)),
                        subtitle: Text('من $startFmt إلى $endFmt', style: const TextStyle(color: Colors.white70, fontSize: 12)),
                        trailing: IconButton(icon: const Icon(Icons.delete, color: Colors.red), onPressed: () => _delete(item.id)),
                      ),
                    );
                  },
                ),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/features/scheduler/scheduler_screen.dart'), 'w', encoding='utf-8') as f: f.write(scheduler_screen)

    # 6. تحديث Dashboard ليدخل على شاشة الجدولة
    dashboard_code = """import 'package:flutter/material.dart';
import '../channels/channels_screen.dart';
import '../scheduler/scheduler_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});
  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _currentIndex = 0;

  final List<Widget> _screens = [
    const ChannelsScreen(),
    const SchedulerScreen(),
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

    # 7. تحديث شاشة القنوات (تغيير الاسم + إضافة زر الساعة)
    channels_path = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(channels_path):
        with open(channels_path, 'r', encoding='utf-8') as f: c = f.read()
        
        # تغيير الشريط العلوي
        c = c.replace("Text('شاهد+'", "Text('ClipMaster'")
        
        # إضافة زر الساعة بجانب زر المفضلة في بطاقة القناة
        if 'Icons.schedule' not in c:
            c = c.replace(
                "IconButton(icon: Icon(isFav ? Icons.star : Icons.star_border), onPressed: () => _toggleFavorite(c)),",
                """IconButton(icon: Icon(isFav ? Icons.star : Icons.star_border), onPressed: () => _toggleFavorite(c)),
                  IconButton(
                    icon: const Icon(Icons.schedule, color: Colors.blueAccent),
                    onPressed: () async {
                      final now = DateTime.now();
                      final date = await showDatePicker(context: context, initialDate: now, firstDate: now, lastDate: now.add(const Duration(days: 30)));
                      if (date == null) return;
                      final startTime = await showTimePicker(context: context, initialTime: TimeOfDay.now());
                      if (startTime == null) return;
                      final endTime = await showTimePicker(context: context, initialTime: TimeOfDay(hour: startTime.hour + 1, minute: startTime.minute));
                      if (endTime == null) return;

                      final startDt = DateTime(date.year, date.month, date.day, startTime.hour, startTime.minute);
                      final endDt = DateTime(date.year, date.month, date.day, endTime.hour, endTime.minute);

                      if (endDt.isBefore(startDt)) {
                        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('وقت النهاية يجب أن يكون بعد وقت البداية')));
                        return;
                      }

                      await ScheduledRecordingService.instance.add(ScheduledRecording(
                        id: DateTime.now().millisecondsSinceEpoch.toString(),
                        channelId: c.id,
                        channelName: c.name,
                        streamUrl: c.streamUrl,
                        startTime: startDt,
                        endTime: endDt,
                      ));
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('تمت إضافة التسجيل إلى المجدول!')));
                      }
                    },
                  ),"""
            )
            # إضافة الاستيراد
            c = "import '../../core/scheduled_recording_service.dart';\n" + c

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
