import os
import re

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
        if 'intl:' not in c:
            c = c.replace(
                'dependencies:\n  flutter:\n    sdk: flutter',
                'dependencies:\n  flutter:\n    sdk: flutter\n  intl: ^0.19.0\n  flutter_foreground_task: ^9.1.0\n  package_info_plus: ^8.1.2\n  url_launcher: ^6.3.1'
            )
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

    # 4ب. خدمة Foreground الحقيقية
    foreground_service = """import 'dart:async';
import 'dart:io';
import 'package:flutter_foreground_task/flutter_foreground_task.dart';
import 'package:path_provider/path_provider.dart';
import 'scheduled_recording_service.dart';
import 'live_ts_recorder.dart';
import 'recordings_service.dart';

@pragma('vm:entry-point')
void startRecordingCallback() {
  FlutterForegroundTask.setTaskHandler(RecordingTaskHandler());
}

class RecordingTaskHandler extends TaskHandler {
  final Map<String, LiveTsRecorder> _active = {};
  final Map<String, int> _startedAtMs = {};

  @override
  Future<void> onStart(DateTime timestamp, TaskStarter starter) async {}

  @override
  Future<void> onRepeatEvent(DateTime timestamp) async {
    try {
      final schedules = await ScheduledRecordingService.instance.getAll();
      final now = DateTime.now();

      for (final s in schedules) {
        final shouldRecord = now.isAfter(s.startTime) && now.isBefore(s.endTime);
        final recording = _active.containsKey(s.id);

        if (shouldRecord && !recording) {
          if (s.streamUrl.isEmpty) continue;
          final dir = await getApplicationDocumentsDirectory();
          final safeName = s.channelName.replaceAll(RegExp(r'[^\\w\\u0600-\\u06FF]+'), '_');
          final outputPath = '\${dir.path}/recordings/\${safeName}_\${now.millisecondsSinceEpoch}.ts';
          final recorder = LiveTsRecorder(playlistUrl: s.streamUrl, outputPath: outputPath);
          _active[s.id] = recorder;
          _startedAtMs[s.id] = now.millisecondsSinceEpoch;
          recorder.run().catchError((_) => _finish(s));
        } else if (!shouldRecord && recording) {
          await _finish(s);
        } else if (now.isAfter(s.endTime) && !recording) {
          await ScheduledRecordingService.instance.delete(s.id);
        }
      }

      final activeCount = _active.length;
      await FlutterForegroundTask.updateService(
        notificationTitle: activeCount > 0 ? '🔴 جارٍ تسجيل \$activeCount قناة مجدولة' : 'جدولة التسجيل نشطة',
        notificationText: activeCount > 0 ? 'لا تغلق التطبيق من قائمة التطبيقات حتى ينتهي' : 'بانتظار موعد التسجيل التالي',
      );

      final remaining = await ScheduledRecordingService.instance.getAll();
      if (remaining.isEmpty && activeCount == 0) {
        FlutterForegroundTask.stopService();
      }
    } catch (_) {}
  }

  Future<void> _finish(ScheduledRecording s) async {
    final recorder = _active.remove(s.id);
    final startedAt = _startedAtMs.remove(s.id);
    if (recorder == null) return;
    try {
      recorder.stop();
      await Future.delayed(const Duration(milliseconds: 500));
      final file = File(recorder.outputPath);
      final sizeBytes = await file.exists() ? await file.length() : 0;
      if (sizeBytes >= 32 * 1024) {
        await RecordingsService.instance.add(RecordingItem(
          id: DateTime.now().millisecondsSinceEpoch.toString(),
          channelName: s.channelName,
          filePath: recorder.outputPath,
          createdAtMs: startedAt ?? DateTime.now().millisecondsSinceEpoch,
          durationSeconds: startedAt == null ? 0 : ((DateTime.now().millisecondsSinceEpoch - startedAt) / 1000).round(),
        ));
      } else if (await file.exists()) {
        try { await file.delete(); } catch (_) {}
      }
    } catch (_) {}
    await ScheduledRecordingService.instance.delete(s.id);
  }

  @override
  Future<void> onDestroy(DateTime timestamp, bool isTimeout) async {
    for (final r in _active.values) {
      try { r.stop(); } catch (_) {}
    }
  }
}

class RecordingForegroundService {
  RecordingForegroundService._();
  static final RecordingForegroundService instance = RecordingForegroundService._();

  void _init() {
    FlutterForegroundTask.init(
      androidNotificationOptions: AndroidNotificationOptions(
        channelId: 'clipmaster_recording',
        channelName: 'جدولة وتسجيل القنوات',
        channelDescription: 'إشعار دائم أثناء تفعيل جدولة تسجيل القنوات',
        onlyAlertOnce: true,
      ),
      iosNotificationOptions: const IOSNotificationOptions(),
      foregroundTaskOptions: ForegroundTaskOptions(
        eventAction: ForegroundTaskEventAction.repeat(15000),
        autoRunOnBoot: true,
        allowWakeLock: true,
        allowWifiLock: true,
      ),
    );
  }

  Future<void> requestPermissions() async {
    final notificationPermission = await FlutterForegroundTask.checkNotificationPermission();
    if (notificationPermission != NotificationPermission.granted) {
      await FlutterForegroundTask.requestNotificationPermission();
    }
    if (Platform.isAndroid && !await FlutterForegroundTask.isIgnoringBatteryOptimizations) {
      await FlutterForegroundTask.requestIgnoreBatteryOptimization();
    }
  }

  Future<void> ensureRunning() async {
    _init();
    await requestPermissions();
    final isRunning = await FlutterForegroundTask.isRunningService;
    if (!isRunning) {
      await FlutterForegroundTask.startService(
        notificationTitle: 'جدولة التسجيل نشطة',
        notificationText: 'بانتظار موعد التسجيل التالي',
        callback: startRecordingCallback,
      );
    }
  }

  Future<void> stop() async {
    await FlutterForegroundTask.stopService();
  }
}
"""
    with open(os.path.join(app_dir, 'lib/core/recording_foreground_service.dart'), 'w', encoding='utf-8') as f: f.write(foreground_service)

    # 4ج. فاحص التحديثات — الخطوة 1: فحص + تنبيه (بدون تنزيل تلقائي بعد)
    update_checker = """import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:package_info_plus/package_info_plus.dart';
import 'package:url_launcher/url_launcher.dart';

class UpdateInfo {
  final String latestVersion;
  final String releaseUrl;
  UpdateInfo({required this.latestVersion, required this.releaseUrl});
}

class UpdateChecker {
  UpdateChecker._();
  static const _owner = 'mamdmnar1-gif';
  static const _repo = 'ClipMaster';

  static Future<UpdateInfo?> checkForUpdate() async {
    try {
      final info = await PackageInfo.fromPlatform();
      final currentBuild = int.tryParse(info.buildNumber) ?? 0;

      final res = await http.get(
        Uri.parse('https://api.github.com/repos/\$_owner/\$_repo/releases/latest'),
        headers: {'Accept': 'application/vnd.github+json'},
      ).timeout(const Duration(seconds: 10));
      if (res.statusCode != 200) return null;

      final data = jsonDecode(res.body) as Map<String, dynamic>;
      final tag = (data['tag_name'] ?? '').toString();
      final remoteBuild = int.tryParse(tag.split('.').last) ?? 0;
      if (remoteBuild <= currentBuild) return null;

      return UpdateInfo(
        latestVersion: tag,
        releaseUrl: (data['html_url'] ?? 'https://github.com/\$_owner/\$_repo/releases').toString(),
      );
    } catch (_) {
      return null;
    }
  }

  static Future<void> maybeShowUpdateDialog(BuildContext context) async {
    final update = await checkForUpdate();
    if (update == null || !context.mounted) return;
    showDialog(
      context: context,
      barrierDismissible: true,
      builder: (ctx) => AlertDialog(
        backgroundColor: const Color(0xFF1E293B),
        title: const Text('🎉 يوجد تحديث جديد', style: TextStyle(color: Colors.white)),
        content: Text(
          'النسخة \${update.latestVersion} متوفرة الآن. اضغط "فتح صفحة التحديث" لتنزيلها وتثبيتها.',
          style: const TextStyle(color: Colors.white70),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('لاحقاً'),
          ),
          ElevatedButton(
            onPressed: () async {
              Navigator.of(ctx).pop();
              try {
                await launchUrl(Uri.parse(update.releaseUrl), mode: LaunchMode.externalApplication);
              } catch (_) {}
            },
            child: const Text('فتح صفحة التحديث'),
          ),
        ],
      ),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/core/update_checker.dart'), 'w', encoding='utf-8') as f: f.write(update_checker)

    # 5. إنشاء شاشة الجدولة (SchedulerScreen)
    os.makedirs(os.path.join(app_dir, 'lib/features/scheduler'), exist_ok=True)
    scheduler_screen = """import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/scheduled_recording_service.dart';
import '../../core/recording_foreground_service.dart';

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
    if (items.isNotEmpty) {
      RecordingForegroundService.instance.ensureRunning();
    }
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
      body: Column(
        children: [
          if (_schedules.isNotEmpty)
            Container(
              width: double.infinity,
              color: Colors.blueGrey.shade900,
              padding: const EdgeInsets.all(10),
              child: const Text(
                '🔔 إشعار دائم في الأعلى يُبقي التسجيل المجدوَل يعمل — لا تُطفئ هذا الإشعار ولا توقف التطبيق من إعدادات البطارية.',
                style: TextStyle(color: Colors.white70, fontSize: 12),
              ),
            ),
          Expanded(
            child: _loading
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
                              subtitle: Text('من \$startFmt إلى \$endFmt', style: const TextStyle(color: Colors.white70, fontSize: 12)),
                              trailing: IconButton(icon: const Icon(Icons.delete, color: Colors.red), onPressed: () => _delete(item.id)),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
"""
    with open(os.path.join(app_dir, 'lib/features/scheduler/scheduler_screen.dart'), 'w', encoding='utf-8') as f: f.write(scheduler_screen)

    # 6. تحديث Dashboard
    os.makedirs(os.path.join(app_dir, 'lib/features/dashboard'), exist_ok=True)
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

    # 7. تحديث شاشة القنوات
    channels_path = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(channels_path):
        with open(channels_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace("Text('شاهد+'", "Text('ClipMaster'")

        # إضافة فحص التحديث عند فتح شاشة القنوات
        if 'UpdateChecker' not in c:
            c = c.replace(
                "    super.initState();\n    _fetchChannels();\n  }",
                "    super.initState();\n    _fetchChannels();\n    WidgetsBinding.instance.addPostFrameCallback((_) {\n      if (mounted) UpdateChecker.maybeShowUpdateDialog(context);\n    });\n  }"
            )
            c = "import '../../core/update_checker.dart';\n" + c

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
                      final endTime = await showTimePicker(context: context, initialTime: TimeOfDay(hour: (startTime.hour + 1) % 24, minute: startTime.minute));
                      if (endTime == null) return;

                      final startDt = DateTime(date.year, date.month, date.day, startTime.hour, startTime.minute);
                      final endDt = DateTime(date.year, date.month, date.day, endTime.hour, endTime.minute);

                      if (endDt.isBefore(startDt)) {
                        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('وقت النهاية يجب أن يكون بعد وقت البداية')));
                        return;
                      }

                      String resolvedUrl = c.streamUrl;
                      if (resolvedUrl.isEmpty) {
                        try {
                          final data = await ApiClient.instance.get('tw_key', params: {'stream_name': c.id});
                          resolvedUrl = data['url'] ?? data['stream_url'] ?? '';
                        } catch (_) {}
                      }
                      if (resolvedUrl.isEmpty) {
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('تعذّر الحصول على رابط البث — لا يمكن جدولة هذه القناة الآن')));
                        }
                        return;
                      }

                      await ScheduledRecordingService.instance.add(ScheduledRecording(
                        id: DateTime.now().millisecondsSinceEpoch.toString(),
                        channelId: c.id,
                        channelName: c.name,
                        streamUrl: resolvedUrl,
                        startTime: startDt,
                        endTime: endDt,
                      ));
                      await RecordingForegroundService.instance.ensureRunning();
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('تمت الجدولة — سيظهر إشعار دائم ويبدأ التسجيل تلقائياً بالموعد')));
                      }
                    },
                  ),"""
            )
            c = "import '../../core/scheduled_recording_service.dart';\nimport '../../core/recording_foreground_service.dart';\n" + c

        with open(channels_path, 'w', encoding='utf-8') as f: f.write(c)

    # 8. تحديث المانيفست
    manifest_override_path = os.path.join(app_dir, 'overrides/AndroidManifest.xml')
    if os.path.exists(manifest_override_path):
        with open(manifest_override_path, 'r', encoding='utf-8') as f: c = f.read()
        c = c.replace('android:label="شاهد+"', 'android:label="ClipMaster"')
        c = c.replace('com.sudani.iptv', 'com.clipmaster.app')
        if 'REQUEST_INSTALL_PACKAGES' not in c:
             c = c.replace('</manifest>', '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n</manifest>')
        if 'FOREGROUND_SERVICE' not in c:
            c = c.replace(
                '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
                '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n\n    <!-- إشعار دائم لخدمة جدولة وتسجيل القنوات -->\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />\n    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />'
            )
            c = c.replace(
                '<!-- google-services.json يُضاف هنا تلقائياً من gradle -->',
                """<!-- google-services.json يُضاف هنا تلقائياً من gradle -->

        <!-- خدمة Foreground لجدولة وتسجيل القنوات -->
        <service
            android:name="com.pravera.flutter_foreground_task.service.ForegroundService"
            android:foregroundServiceType="dataSync"
            android:exported="false" />"""
            )
        with open(manifest_override_path, 'w', encoding='utf-8') as f: f.write(c)

    # 9. إصلاح Gradle (desugaring)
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

    # 12. رفع minSdk و NDK ليتوافقا مع Firebase والحزم الحديثة
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f: c = f.read()
        changed = False
        if is_kts:
            if 'ndkVersion = flutter.ndkVersion' in c:
                c = c.replace('ndkVersion = flutter.ndkVersion', 'ndkVersion = "27.0.12077973"')
                changed = True
            if 'minSdk = flutter.minSdkVersion' in c:
                c = c.replace('minSdk = flutter.minSdkVersion', 'minSdk = 23')
                changed = True
        else:
            if 'ndkVersion flutter.ndkVersion' in c:
                c = c.replace('ndkVersion flutter.ndkVersion', 'ndkVersion "27.0.12077973"')
                changed = True
            if 'minSdkVersion flutter.minSdkVersion' in c:
                c = c.replace('minSdkVersion flutter.minSdkVersion', 'minSdkVersion 23')
                changed = True
        if changed:
            with open(path, 'w', encoding='utf-8') as f: f.write(c)

    # 10. تهيئة main.dart لقناة اتصال خدمة Foreground
    main_path = os.path.join(app_dir, 'lib/main.dart')
    if os.path.exists(main_path):
        with open(main_path, 'r', encoding='utf-8') as f: c = f.read()
        if 'flutter_foreground_task' not in c:
            c = c.replace(
                "import 'core/notifications_service.dart';",
                "import 'core/notifications_service.dart';\nimport 'package:flutter_foreground_task/flutter_foreground_task.dart';"
            )
            c = c.replace(
                "  WidgetsFlutterBinding.ensureInitialized();\n",
                "  WidgetsFlutterBinding.ensureInitialized();\n  FlutterForegroundTask.initCommunicationPort();\n"
            )
            with open(main_path, 'w', encoding='utf-8') as f: f.write(c)

    # 11. رفع إصدار Kotlin
    settings_gradle_kts = os.path.join(app_dir, 'android/settings.gradle.kts')
    if os.path.exists(settings_gradle_kts):
        with open(settings_gradle_kts, 'r', encoding='utf-8') as f: c = f.read()
        c2 = re.sub(r'(id\("org\.jetbrains\.kotlin\.android"\) version ")[^"]+(")', r'\g<1>2.1.0\g<2>', c)
        if c2 != c:
            with open(settings_gradle_kts, 'w', encoding='utf-8') as f: f.write(c2)

if __name__ == '__main__':
    main()
