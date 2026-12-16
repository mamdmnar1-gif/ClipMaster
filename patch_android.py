import os, re

def main():
    app_dir = 'app'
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

    # 11. رفع إصدار Kotlin
    settings_gradle_kts = os.path.join(app_dir, 'android/settings.gradle.kts')
    if os.path.exists(settings_gradle_kts):
        with open(settings_gradle_kts, 'r', encoding='utf-8') as f: c = f.read()
        c2 = re.sub(r'(id\("org\.jetbrains\.kotlin\.android"\) version ")[^"]+(")', r'\g<1>2.1.0\g<2>', c)
        if c2 != c:
            with open(settings_gradle_kts, 'w', encoding='utf-8') as f: f.write(c2)

    # 12ب. رفع compileSdk أيضاً (شرطه الحزم الحديثة مثل media_kit وscreen_brightness)
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f: c = f.read()
        changed = False
        if is_kts and 'compileSdk = flutter.compileSdkVersion' in c:
            c = c.replace('compileSdk = flutter.compileSdkVersion', 'compileSdk = 36')
            changed = True
        elif not is_kts and 'compileSdkVersion flutter.compileSdkVersion' in c:
            c = c.replace('compileSdkVersion flutter.compileSdkVersion', 'compileSdkVersion 36')
            changed = True
        if changed:
            with open(path, 'w', encoding='utf-8') as f: f.write(c)
    # 14. إصلاح علامتي \$ غير المحميتين في نص سعر الاشتراك (حارس احتياطي: يتخطى بأمان إن كانت مُصلحة أصلاً)
    _p = os.path.join(app_dir, 'lib/features/pro/sheets.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = 'شهرياً 2$  •  سنوياً 15$'
        if _old in _c:
            _c = _c.replace(_old, 'شهرياً 2\\$  •  سنوياً 15\\$')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 15. إصلاح فشل التصدير (مثل رمز الخطأ 3003): إعادة محاولة بدون مسار
    # الصوت المنفصل أولاً، وإن فشلت أيضاً نحفظ التسجيل الأصلي كملف TS مباشرة
    # في Movies/ClipMaster بدل فشل كامل بلا أي حفظ على الهاتف.
    main_activity_path = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path):
        with open(main_activity_path, 'r', encoding='utf-8') as f: c = f.read()
        old_export = '    private fun exportVideo(source: File, mp4: File, name: String, start: Long, end: Long, mark: String, vertical: Boolean, result: MethodChannel.Result) {\n        val listener = object : Transformer.Listener {\n            override fun onCompleted(composition: Composition, exportResult: ExportResult) {\n                Thread {\n                    try {\n                        val uri = save(mp4, "$name.mp4", "video/mp4")\n                        runOnUiThread { share(uri, "video/mp4"); result.success(true) }\n                    } catch (e: Exception) {\n                        runOnUiThread { result.error("export", "فشل الحفظ: ${e.message}", null) }\n                    } finally {\n                        mp4.delete()\n                    }\n                }.start()\n            }\n\n            override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {\n                mp4.delete()\n                result.error("export", "تعذّر تحويل التسجيل، رمز الخطأ ${exportException.errorCode}", null)\n            }\n        }\n        val transformer = Transformer.Builder(this).setAudioMimeType(MimeTypes.AUDIO_AAC).addListener(listener).build()\n        val audio = File(source.path + ".audio")\n        fun clip(file: File) = MediaItem.Builder()\n            .setUri(Uri.fromFile(file))\n            .setClippingConfiguration(\n                MediaItem.ClippingConfiguration.Builder().setStartPositionMs(start).setEndPositionMs(end).build())\n            .build()\n        val video = clip(source)\n        val hasAudio = audio.exists() && audio.length() > 0\n        val edited = EditedMediaItem.Builder(video).setRemoveAudio(hasAudio)\n        edited.setEffects(effects(mark, vertical))\n        if (hasAudio) {\n            transformer.start(\n                Composition.Builder(\n                    EditedMediaItemSequence(edited.build()),\n                    EditedMediaItemSequence(EditedMediaItem.Builder(clip(audio)).build())\n                ).build(),\n                mp4.path\n            )\n        } else {\n            transformer.start(edited.build(), mp4.path)\n        }\n    }\n\n'
        new_export = '    private fun exportVideo(source: File, mp4: File, name: String, start: Long, end: Long, mark: String, vertical: Boolean, stickers: List<Map<String, Any?>>, result: MethodChannel.Result) {\n        val audio = File(source.path + ".audio")\n        val hasAudio = audio.exists() && audio.length() > 8 * 1024\n\n        fun clip(file: File) = MediaItem.Builder()\n            .setUri(Uri.fromFile(file))\n            .setClippingConfiguration(\n                MediaItem.ClippingConfiguration.Builder().setStartPositionMs(start).setEndPositionMs(end).build())\n            .build()\n\n        fun saveOriginalAsFallback(reason: String) {\n            Thread {\n                try {\n                    val uri = save(source, "$name.ts", "video/mp2t")\n                    runOnUiThread { share(uri, "video/mp2t"); result.success(false) }\n                } catch (e: Exception) {\n                    runOnUiThread { result.error("export", "$reason — وفشل حفظ الأصل أيضاً: ${e.message}", null) }\n                }\n            }.start()\n        }\n\n        fun runTransform(withAudio: Boolean) {\n            val listener = object : Transformer.Listener {\n                override fun onCompleted(composition: Composition, exportResult: ExportResult) {\n                    Thread {\n                        try {\n                            val uri = save(mp4, "$name.mp4", "video/mp4")\n                            runOnUiThread { share(uri, "video/mp4"); result.success(true) }\n                        } catch (e: Exception) {\n                            runOnUiThread { result.error("export", "فشل الحفظ: ${e.message}", null) }\n                        } finally {\n                            mp4.delete()\n                        }\n                    }.start()\n                }\n\n                override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {\n                    mp4.delete()\n                    if (withAudio) {\n                        runTransform(false)\n                    } else {\n                        saveOriginalAsFallback("تعذّر تحويل التسجيل، رمز الخطأ ${exportException.errorCode}")\n                    }\n                }\n            }\n            val transformer = Transformer.Builder(this).setAudioMimeType(MimeTypes.AUDIO_AAC).addListener(listener).build()\n            val video = clip(source)\n            val edited = EditedMediaItem.Builder(video).setRemoveAudio(withAudio)\n            edited.setEffects(effects(mark, vertical, stickers))\n            if (withAudio) {\n                transformer.start(\n                    Composition.Builder(\n                        EditedMediaItemSequence(edited.build()),\n                        EditedMediaItemSequence(EditedMediaItem.Builder(clip(audio)).build())\n                    ).build(),\n                    mp4.path\n                )\n            } else {\n                transformer.start(edited.build(), mp4.path)\n            }\n        }\n\n        runTransform(hasAudio)\n    }\n\n'
        if old_export in c:
            c = c.replace(old_export, new_export)
            with open(main_activity_path, 'w', encoding='utf-8') as f: f.write(c)
    # 16. حدّ تسجيل مجدول مجاني (الاستيراد)
    _p = os.path.join(app_dir, 'lib/core/scheduled_recording_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import 'api_client.dart';\nimport 'background_recording_service.dart';"
        if _old in _c and "import 'subscription_service.dart';" not in _c:
            _c = _c.replace(_old, "import 'api_client.dart';\nimport 'background_recording_service.dart';\nimport 'subscription_service.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 17. حدّ تسجيل مجدول مجاني (التفعيل: مجاني=2 / Pro=غير محدود)
    _p = os.path.join(app_dir, 'lib/core/scheduled_recording_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  Future<void> add(ScheduledRecording r) async => _save([...await getAll(), r]);'
        if _old in _c:
            _c = _c.replace(_old, '  static const int freeLimit = 2;\n\n  /// يرجع false إن تجاوز المستخدم المجاني الحد، بدون أي حفظ.\n  Future<bool> add(ScheduledRecording r) async {\n    final all = await getAll();\n    final isPro = await SubscriptionService.expiry() != null;\n    if (!isPro && all.length >= freeLimit) return false;\n    await _save([...all, r]);\n    return true;\n  }')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 18. ربط شاشة القنوات بحدّ التسجيل المجدول (الاستيراد)
    _p = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import '../alerts/follow_teams_screen.dart';\nimport '../alerts/reminders_screen.dart';"
        if _old in _c and "import '../pro/sheets.dart';" not in _c:
            _c = _c.replace(_old, "import '../alerts/follow_teams_screen.dart';\nimport '../alerts/reminders_screen.dart';\nimport '../pro/sheets.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 18. ربط شاشة القنوات بحدّ التسجيل المجدول (الاستخدام: يفتح شاشة Pro عند تجاوز الحد)
    _p = os.path.join(app_dir, 'lib/features/channels/channels_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "    final ok = end.isAfter(DateTime.now());\n    if (ok) {\n      await ScheduledRecordingService.instance\n          .add(ScheduledRecording(c.id, c.name, c.streamUrl, start, end));\n    }\n    if (!mounted) return;\n    ScaffoldMessenger.of(context).showSnackBar(SnackBar(\n        content: Text(ok ? 'تمت الجدولة. اترك التطبيق مفتوحاً في الخلفية' : 'هذا الموعد انتهى')));"
        if _old in _c:
            _c = _c.replace(_old, "    final ok = end.isAfter(DateTime.now());\n    var added = true;\n    if (ok) {\n      added = await ScheduledRecordingService.instance\n          .add(ScheduledRecording(c.id, c.name, c.streamUrl, start, end));\n    }\n    if (!mounted) return;\n    if (ok && !added) {\n      await showPaywall(context);\n      return;\n    }\n    ScaffoldMessenger.of(context).showSnackBar(SnackBar(\n        content: Text(ok ? 'تمت الجدولة. اترك التطبيق مفتوحاً في الخلفية' : 'هذا الموعد انتهى')));")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 19. حدّ متابعة الفرق مجاناً (الاستيراد)
    _p = os.path.join(app_dir, 'lib/core/followed_teams_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import 'dart:convert';\nimport 'package:shared_preferences/shared_preferences.dart';"
        if _old in _c and "import 'subscription_service.dart';" not in _c:
            _c = _c.replace(_old, "import 'dart:convert';\nimport 'package:shared_preferences/shared_preferences.dart';\nimport 'subscription_service.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 19. حدّ متابعة الفرق مجاناً (التفعيل: مجاني=3 / Pro=غير محدود)
    _p = os.path.join(app_dir, 'lib/core/followed_teams_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  Future<void> add(FollowedTeam team) async {\n    final all = await getAll();\n    if (all.any((t) => t.id == team.id)) return;\n    all.add(team);\n    await _saveAll(all);\n  }'
        if _old in _c:
            _c = _c.replace(_old, '  static const int freeLimit = 3;\n\n  /// يرجع false إن تجاوز المستخدم المجاني حد الفرق المتابَعة.\n  Future<bool> add(FollowedTeam team) async {\n    final all = await getAll();\n    if (all.any((t) => t.id == team.id)) return true;\n    final isPro = await SubscriptionService.expiry() != null;\n    if (!isPro && all.length >= freeLimit) return false;\n    all.add(team);\n    await _saveAll(all);\n    return true;\n  }')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 20. ربط شاشة متابعة الفرق بالحدّ المجاني (الاستيراد)
    _p = os.path.join(app_dir, 'lib/features/alerts/follow_teams_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import '../../core/followed_teams_service.dart';\nimport '../../core/background_recording_service.dart';"
        if _old in _c and "import '../pro/sheets.dart';" not in _c:
            _c = _c.replace(_old, "import '../../core/followed_teams_service.dart';\nimport '../../core/background_recording_service.dart';\nimport '../pro/sheets.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 20. ربط شاشة متابعة الفرق بالحدّ المجاني (الاستخدام)
    _p = os.path.join(app_dir, 'lib/features/alerts/follow_teams_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '    if (isFollowed) {\n      await FollowedTeamsService.instance.remove(team.id);\n    } else {\n      await FollowedTeamsService.instance.add(team);\n      // شغّل خدمة المراقبة في الخلفية الآن بعد أول متابعة فعلية\n      BackgroundRecordingService.instance.ensureServiceRunning().catchError((_) {});\n    }\n    await _loadFollowed();'
        if _old in _c:
            _c = _c.replace(_old, '    if (isFollowed) {\n      await FollowedTeamsService.instance.remove(team.id);\n    } else {\n      final added = await FollowedTeamsService.instance.add(team);\n      if (!added) {\n        if (mounted) await showPaywall(context);\n        return;\n      }\n      // شغّل خدمة المراقبة في الخلفية الآن بعد أول متابعة فعلية\n      BackgroundRecordingService.instance.ensureServiceRunning().catchError((_) {});\n    }\n    await _loadFollowed();')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 21. تصحيح اسم التطبيق بالإنجليزية في قاموس الترجمة (كان Shahid+ من قالب قديم)
    _p = os.path.join(app_dir, 'lib/core/locale_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "    'app_name': 'Shahid+',"
        if _old in _c:
            _c = _c.replace(_old, "    'app_name': 'ClipMaster',")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 22. تحسين الواجهة الرئيسية: حواف علوية دائرية ناعمة وظل خفيف لشريط التنقّل، وتصحيح أيقونة/تسمية تبويب المكتبة
    _p = os.path.join(app_dir, 'lib/features/home/home_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "      bottomNavigationBar: Container(\n        color: const Color(0xFF0B0F1E),\n        child: SafeArea(\n          child: SizedBox(\n            height: 68,\n            child: Row(children: [\n              _item(0, Icons.live_tv, tr('المباشر', 'Live')),\n              _item(1, Icons.schedule, tr('المجدول', 'Scheduled')),\n              _item(2, Icons.add, tr('تحرير', 'Edit'), center: true),\n              _item(3, Icons.forum_outlined, tr('الدردشة', 'Chat')),\n              _item(4, Icons.workspace_premium, 'Pro'),\n            ]),\n          ),\n        ),\n      ),"
        if _old in _c:
            _c = _c.replace(_old, "      bottomNavigationBar: Container(\n        decoration: BoxDecoration(\n          color: const Color(0xFF0B0F1E),\n          borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),\n          boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.35), blurRadius: 16, offset: const Offset(0, -4))],\n        ),\n        clipBehavior: Clip.antiAlias,\n        child: SafeArea(\n          child: SizedBox(\n            height: 68,\n            child: Row(children: [\n              _item(0, Icons.live_tv, tr('المباشر', 'Live')),\n              _item(1, Icons.schedule, tr('المجدول', 'Scheduled')),\n              _item(2, Icons.video_library_rounded, tr('مكتبتي', 'Library'), center: true),\n              _item(3, Icons.forum_outlined, tr('الدردشة', 'Chat')),\n              _item(4, Icons.workspace_premium, 'Pro'),\n            ]),\n          ),\n        ),\n      ),")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)

    # 23. قفل التطبيق على الوضع العمودي عند التشغيل
    _p = os.path.join(app_dir, 'lib/main.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import 'package:flutter/material.dart';\nimport 'package:firebase_core/firebase_core.dart';"
        if _old in _c:
            _c = _c.replace(_old, "import 'package:flutter/material.dart';\nimport 'package:flutter/services.dart';\nimport 'package:firebase_core/firebase_core.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 23. قفل التطبيق على الوضع العمودي عند التشغيل (التفعيل)
    _p = os.path.join(app_dir, 'lib/main.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  ScheduledRecordingService.instance.startWatching();\n\n  runApp(const ShahidPlusApp());'
        if _old in _c:
            _c = _c.replace(_old, '  ScheduledRecordingService.instance.startWatching();\n\n  await SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);\n\n  runApp(const ShahidPlusApp());')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 24. عدم فرض الوضع الأفقي تلقائياً عند فتح المشغّل
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '    SystemChrome.setPreferredOrientations([\n      DeviceOrientation.landscapeLeft,\n      DeviceOrientation.landscapeRight,\n    ]);\n    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);'
        if _old in _c:
            _c = _c.replace(_old, '    SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);\n    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 25. إضافة متغيّر حالة الاتجاه
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "  bool _isFavorite = false;\n  String _resolvedStreamUrl = '';"
        if _old in _c and '_isLandscape' not in _c:
            _c = _c.replace(_old, "  bool _isFavorite = false;\n  String _resolvedStreamUrl = '';\n  bool _isLandscape = false;")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 26. إضافة دالة التبديل اليدوي بين عمودي/أفقي
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  @override\n  void dispose() {\n    _stopSub?.cancel();\n    _recTicker?.cancel();\n    _player.dispose();\n    SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);\n    SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);\n    super.dispose();\n  }'
        if _old in _c and '_toggleOrientation' not in _c:
            _c = _c.replace(_old, '  void _toggleOrientation() {\n    setState(() => _isLandscape = !_isLandscape);\n    SystemChrome.setPreferredOrientations(_isLandscape\n        ? [DeviceOrientation.landscapeLeft, DeviceOrientation.landscapeRight]\n        : [DeviceOrientation.portraitUp]);\n  }\n\n  @override\n  void dispose() {\n    _stopSub?.cancel();\n    _recTicker?.cancel();\n    _player.dispose();\n    SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);\n    SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);\n    super.dispose();\n  }')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 27. تمرير حالة الاتجاه لشريط التحكم
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '            if (_controlsVisible) _ControlsOverlay(\n              channel: widget.channel,\n              player: _player,\n              isFavorite: _isFavorite,\n              isRecording: _isRecording,\n              onBack: () => Navigator.pop(context),\n              onRetry: _loadStream,\n              onToggleFavorite: _toggleFavorite,\n              onToggleRecording: _toggleRecording,\n            ),'
        if _old in _c:
            _c = _c.replace(_old, '            if (_controlsVisible) _ControlsOverlay(\n              channel: widget.channel,\n              player: _player,\n              isFavorite: _isFavorite,\n              isRecording: _isRecording,\n              isLandscape: _isLandscape,\n              onBack: () => Navigator.pop(context),\n              onRetry: _loadStream,\n              onToggleFavorite: _toggleFavorite,\n              onToggleRecording: _toggleRecording,\n              onToggleOrientation: _toggleOrientation,\n            ),')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 28. إضافة حقول الاتجاه لصنف شريط التحكم
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = 'class _ControlsOverlay extends StatelessWidget {\n  final Channel channel;\n  final Player player;\n  final bool isFavorite;\n  final bool isRecording;\n  final VoidCallback onBack;\n  final VoidCallback onRetry;\n  final VoidCallback onToggleFavorite;\n  final VoidCallback onToggleRecording;\n\n  const _ControlsOverlay({\n    required this.channel,\n    required this.player,\n    required this.isFavorite,\n    required this.isRecording,\n    required this.onBack,\n    required this.onRetry,\n    required this.onToggleFavorite,\n    required this.onToggleRecording,\n  });'
        if _old in _c:
            _c = _c.replace(_old, 'class _ControlsOverlay extends StatelessWidget {\n  final Channel channel;\n  final Player player;\n  final bool isFavorite;\n  final bool isRecording;\n  final bool isLandscape;\n  final VoidCallback onBack;\n  final VoidCallback onRetry;\n  final VoidCallback onToggleFavorite;\n  final VoidCallback onToggleRecording;\n  final VoidCallback onToggleOrientation;\n\n  const _ControlsOverlay({\n    required this.channel,\n    required this.player,\n    required this.isFavorite,\n    required this.isRecording,\n    required this.isLandscape,\n    required this.onBack,\n    required this.onRetry,\n    required this.onToggleFavorite,\n    required this.onToggleRecording,\n    required this.onToggleOrientation,\n  });')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 29. زر تبديل الاتجاه في شريط التحكم العلوي
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '                  IconButton(\n                    icon: Icon(\n                      isFavorite ? Icons.star : Icons.star_border,\n                      color: isFavorite ? Colors.amber : Colors.white,\n                    ),\n                    onPressed: onToggleFavorite,\n                  ),\n                  // Live indicator'
        if _old in _c:
            _c = _c.replace(_old, "                  IconButton(\n                    icon: Icon(\n                      isFavorite ? Icons.star : Icons.star_border,\n                      color: isFavorite ? Colors.amber : Colors.white,\n                    ),\n                    onPressed: onToggleFavorite,\n                  ),\n                  IconButton(\n                    icon: const Icon(Icons.screen_rotation, color: Colors.white),\n                    tooltip: isLandscape ? 'عمودي' : 'أفقي',\n                    onPressed: onToggleOrientation,\n                  ),\n                  // Live indicator")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 30. واجهة اختيار الملصقات النصية قبل التصدير (حصري لمشتركي Pro)
    _p = os.path.join(app_dir, 'lib/features/pro/sheets.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "Future<Map<String, Object>> exportOptions(BuildContext context) async {\n  if (await SubscriptionService.expiry() == null) return {'mark': 'ClipMaster', 'vertical': false};\n  final prefs = await SharedPreferences.getInstance();\n  var vertical = false;\n  if (context.mounted) {\n    vertical = await showDialog<bool>(\n          context: context,\n          builder: (d) => SimpleDialog(title: Text(tr('شكل الفيديو', 'Video shape')), children: [\n            SimpleDialogOption(onPressed: () => Navigator.pop(d, false), child: Text(tr('عادي', 'Original'))),\n            SimpleDialogOption(onPressed: () => Navigator.pop(d, true), child: Text(tr('عمودي 9:16', 'Vertical 9:16'))),\n          ]),\n        ) ??\n        false;\n  }\n  return {'mark': prefs.getString('wm_text') ?? '', 'vertical': vertical};\n}"
        if _old in _c:
            _c = _c.replace(_old, "Future<List<Map<String, String>>> _pickStickers(BuildContext context) async {\n  final stickers = <Map<String, String>>[];\n  final textCtrl = TextEditingController();\n  var anchor = 'tl';\n  if (!context.mounted) return stickers;\n  await showDialog<void>(\n    context: context,\n    builder: (d) => StatefulBuilder(\n      builder: (d, update) => AlertDialog(\n        title: Text(tr('ملصقات نصية (اختياري)', 'Text stickers (optional)')),\n        content: Column(mainAxisSize: MainAxisSize.min, children: [\n          TextField(\n            controller: textCtrl,\n            decoration: InputDecoration(labelText: tr('نص الملصق، مثال: \\u{1F525} هدف!', 'Sticker text, e.g. \\u{1F525} Goal!')),\n          ),\n          const SizedBox(height: 8),\n          Wrap(spacing: 8, children: [\n            for (final a in const ['tl', 'tr', 'center', 'bl', 'br'])\n              ChoiceChip(\n                label: Text({'tl': '\\u2196', 'tr': '\\u2197', 'center': '\\u2022', 'bl': '\\u2199', 'br': '\\u2198'}[a]!),\n                selected: anchor == a,\n                onSelected: (_) => update(() => anchor = a),\n              ),\n          ]),\n          const SizedBox(height: 8),\n          ...stickers.map((s) => ListTile(\n                dense: true,\n                title: Text(s['text'] ?? ''),\n                trailing: IconButton(\n                  icon: const Icon(Icons.close, size: 18),\n                  onPressed: () => update(() => stickers.remove(s)),\n                ),\n              )),\n          if (stickers.length < 3)\n            TextButton.icon(\n              icon: const Icon(Icons.add),\n              label: Text(tr('إضافة', 'Add')),\n              onPressed: () => update(() {\n                final t = textCtrl.text.trim();\n                if (t.isEmpty) return;\n                stickers.add({'text': t, 'anchor': anchor});\n                textCtrl.clear();\n              }),\n            ),\n        ]),\n        actions: [\n          TextButton(onPressed: () => Navigator.pop(d), child: Text(tr('تم', 'Done'))),\n        ],\n      ),\n    ),\n  );\n  return stickers;\n}\n\nFuture<Map<String, Object>> exportOptions(BuildContext context) async {\n  if (await SubscriptionService.expiry() == null) return {'mark': 'ClipMaster', 'vertical': false};\n  final prefs = await SharedPreferences.getInstance();\n  var vertical = false;\n  if (context.mounted) {\n    vertical = await showDialog<bool>(\n          context: context,\n          builder: (d) => SimpleDialog(title: Text(tr('شكل الفيديو', 'Video shape')), children: [\n            SimpleDialogOption(onPressed: () => Navigator.pop(d, false), child: Text(tr('عادي', 'Original'))),\n            SimpleDialogOption(onPressed: () => Navigator.pop(d, true), child: Text(tr('عمودي 9:16', 'Vertical 9:16'))),\n          ]),\n        ) ??\n        false;\n  }\n  var stickers = <Map<String, String>>[];\n  if (context.mounted) {\n    stickers = await _pickStickers(context);\n  }\n  return {'mark': prefs.getString('wm_text') ?? '', 'vertical': vertical, 'stickers': stickers};\n}")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 31. استقبال الملصقات النصية من Flutter وتمريرها لدالة التصدير
    main_activity_path2 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path2):
        with open(main_activity_path2, 'r', encoding='utf-8') as f: c = f.read()
        _old_arg = '                    val mark = call.argument<String>("mark") ?: "ClipMaster"\n                    val vertical = call.argument<Boolean>("vertical") == true\n                    exportVideo(source, File(cacheDir, "$name.mp4"), name, start, end, mark, vertical, result)'
        if _old_arg in c:
            c = c.replace(_old_arg, '                    val mark = call.argument<String>("mark") ?: "ClipMaster"\n                    val vertical = call.argument<Boolean>("vertical") == true\n                    @Suppress("UNCHECKED_CAST")\n                    val stickers = (call.argument<List<*>>("stickers") ?: emptyList<Any?>())\n                        .mapNotNull { it as? Map<String, Any?> }\n                    exportVideo(source, File(cacheDir, "$name.mp4"), name, start, end, mark, vertical, stickers, result)')
            with open(main_activity_path2, 'w', encoding='utf-8') as f: f.write(c)
    # 32. دعم عدة ملصقات نصية متموضعة في تأثيرات التصدير
    main_activity_path3 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path3):
        with open(main_activity_path3, 'r', encoding='utf-8') as f: c = f.read()
        _old_eff = '    private fun effects(mark: String, vertical: Boolean): Effects {\n        val video = mutableListOf<Effect>()\n        if (vertical) video.add(Presentation.createForAspectRatio(9f / 16f, Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP))\n        if (mark.isNotEmpty()) {\n            val text = SpannableString(mark)\n            text.setSpan(ForegroundColorSpan(Color.argb(140, 255, 255, 255)), 0, text.length, 0)\n            val settings = OverlaySettings.Builder()\n                .setScale(0.5f, 0.5f)\n                .setOverlayFrameAnchor(1f, 1f)\n                .setBackgroundFrameAnchor(0.94f, 0.92f)\n                .build()\n            val overlay: TextureOverlay = TextOverlay.createStaticTextOverlay(text, settings)\n            video.add(OverlayEffect(ImmutableList.of(overlay)))\n        }\n        return Effects(listOf(), video)\n    }\n\n'
        if _old_eff in c:
            c = c.replace(_old_eff, '    private fun effects(mark: String, vertical: Boolean, stickers: List<Map<String, Any?>>): Effects {\n        val video = mutableListOf<Effect>()\n        if (vertical) video.add(Presentation.createForAspectRatio(9f / 16f, Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP))\n\n        fun textOverlay(label: String, ox: Float, oy: Float, bx: Float, by: Float, scale: Float): TextureOverlay {\n            val styled = SpannableString(label)\n            styled.setSpan(ForegroundColorSpan(Color.argb(220, 255, 255, 255)), 0, styled.length, 0)\n            val settings = OverlaySettings.Builder()\n                .setScale(scale, scale)\n                .setOverlayFrameAnchor(ox, oy)\n                .setBackgroundFrameAnchor(bx, by)\n                .build()\n            return TextOverlay.createStaticTextOverlay(styled, settings)\n        }\n\n        fun anchorFor(a: String?): FloatArray = when (a) {\n            "tr" -> floatArrayOf(1f, -1f, 0.94f, -0.92f)\n            "bl" -> floatArrayOf(-1f, 1f, -0.94f, 0.92f)\n            "center" -> floatArrayOf(0f, 0f, 0f, 0f)\n            "br" -> floatArrayOf(1f, 1f, 0.6f, 0.92f)\n            else -> floatArrayOf(-1f, -1f, -0.94f, -0.92f)\n        }\n\n        val overlays = mutableListOf<TextureOverlay>()\n        if (mark.isNotEmpty()) overlays.add(textOverlay(mark, 1f, 1f, 0.94f, 0.92f, 0.5f))\n        for (sticker in stickers.take(3)) {\n            val label = (sticker["text"] as? String)?.trim()\n            if (label.isNullOrEmpty()) continue\n            val pos = anchorFor(sticker["anchor"] as? String)\n            overlays.add(textOverlay(label, pos[0], pos[1], pos[2], pos[3], 0.6f))\n        }\n        if (overlays.isNotEmpty()) video.add(OverlayEffect(ImmutableList.copyOf(overlays)))\n\n        return Effects(listOf(), video)\n    }\n\n')
            with open(main_activity_path3, 'w', encoding='utf-8') as f: f.write(c)

    # 48. إنشاء ملف خدمة المساعد الذكي
    _p = os.path.join(app_dir, 'lib/core/smart_assistant_service.dart')
    os.makedirs(os.path.dirname(_p), exist_ok=True)
    with open(_p, 'w', encoding='utf-8') as f: f.write("import 'dart:convert';\nimport 'package:http/http.dart' as http;\nimport 'followed_teams_service.dart';\nimport 'channel_repository.dart';\nimport 'models.dart';\nimport 'watch_stats_service.dart';\n\n/// ════════════════════════════════════════════════════════════\n///  SmartAssistantService\n///  اقتراحات مبنية على بياناتك المحلية فعلياً (فرقك المتابَعة\n///  وسجل مشاهدتك داخل الجهاز) — وليست نموذج ذكاء اصطناعي خارجي\n///  ولا تُرسل أي بيانات إلى أي خادم ذكاء اصطناعي مدفوع.\n/// ════════════════════════════════════════════════════════════\n\nclass UpcomingMatchSuggestion {\n  final String title;\n  final DateTime time;\n  final String? channelId;\n  final String? channelName;\n  UpcomingMatchSuggestion({\n    required this.title,\n    required this.time,\n    this.channelId,\n    this.channelName,\n  });\n}\n\nclass SmartAssistantService {\n  SmartAssistantService._();\n  static final SmartAssistantService instance = SmartAssistantService._();\n\n  /// أقرب مباراة قادمة (خلال 72 ساعة) لكل فريق متابَع، مرتّبة زمنياً.\n  Future<List<UpcomingMatchSuggestion>> upcomingMatches() async {\n    final teams = await FollowedTeamsService.instance.getAll();\n    final out = <UpcomingMatchSuggestion>[];\n    for (final team in teams) {\n      try {\n        final uri = Uri.parse(\n            'https://www.thesportsdb.com/api/v1/json/3/eventsnext.php?id=${team.id}');\n        final res = await http.get(uri).timeout(const Duration(seconds: 10));\n        if (res.statusCode != 200) continue;\n        final data = jsonDecode(res.body) as Map<String, dynamic>;\n        final events = data['events'] as List?;\n        if (events == null || events.isEmpty) continue;\n\n        final map = events.first as Map<String, dynamic>;\n        final dateStr = map['dateEvent']?.toString();\n        final timeStr = map['strTime']?.toString();\n        if (dateStr == null || timeStr == null) continue;\n\n        DateTime start;\n        try {\n          start = DateTime.parse('${dateStr}T$timeStr').toLocal();\n        } catch (_) {\n          continue;\n        }\n        if (start.isBefore(DateTime.now())) continue;\n        if (start.difference(DateTime.now()).inHours > 72) continue;\n\n        final home = map['strHomeTeam']?.toString() ?? team.name;\n        final away = map['strAwayTeam']?.toString() ?? '';\n        out.add(UpcomingMatchSuggestion(\n          title: away.isNotEmpty ? '$home ضد $away' : team.name,\n          time: start,\n          channelId: team.channelId,\n          channelName: team.channelName,\n        ));\n      } catch (_) {\n        continue;\n      }\n    }\n    out.sort((a, b) => a.time.compareTo(b.time));\n    return out;\n  }\n\n  /// أكثر القنوات مشاهدة محلياً على هذا الجهاز.\n  Future<List<MapEntry<Channel, int>>> topWatched({int limit = 3}) async {\n    final counts = await WatchStatsService.instance.getCounts();\n    if (counts.isEmpty) return [];\n    final channels = await ChannelRepository.instance.getChannels();\n    final byId = {for (final c in channels) c.id: c};\n    final entries = counts.entries\n        .where((e) => byId.containsKey(e.key))\n        .map((e) => MapEntry(byId[e.key]!, e.value))\n        .toList()\n      ..sort((a, b) => b.value.compareTo(a.value));\n    return entries.take(limit).toList();\n  }\n}\n")

    # 33. دعم ربط فريق متابَع بقناة (لإضافة التسجيل التلقائي)
    _p = os.path.join(app_dir, 'lib/core/followed_teams_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "class FollowedTeam {\n  final String id; // TheSportsDB idTeam\n  final String name;\n  final String? badgeUrl;\n\n  FollowedTeam({required this.id, required this.name, this.badgeUrl});\n\n  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'badgeUrl': badgeUrl};\n\n  factory FollowedTeam.fromJson(Map<String, dynamic> j) => FollowedTeam(\n        id: j['id'] as String,\n        name: j['name'] as String,\n        badgeUrl: j['badgeUrl'] as String?,\n      );\n}"
        if _old in _c:
            _c = _c.replace(_old, "class FollowedTeam {\n  final String id; // TheSportsDB idTeam\n  final String name;\n  final String? badgeUrl;\n  final String? channelId;\n  final String? channelName;\n\n  FollowedTeam({\n    required this.id,\n    required this.name,\n    this.badgeUrl,\n    this.channelId,\n    this.channelName,\n  });\n\n  Map<String, dynamic> toJson() => {\n        'id': id,\n        'name': name,\n        'badgeUrl': badgeUrl,\n        'channelId': channelId,\n        'channelName': channelName,\n      };\n\n  factory FollowedTeam.fromJson(Map<String, dynamic> j) => FollowedTeam(\n        id: j['id'] as String,\n        name: j['name'] as String,\n        badgeUrl: j['badgeUrl'] as String?,\n        channelId: j['channelId'] as String?,\n        channelName: j['channelName'] as String?,\n      );\n}")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 34. إضافة setChannel/alreadyScheduled/markScheduled
    _p = os.path.join(app_dir, 'lib/core/followed_teams_service.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  Future<void> markNotified(String eventId) async {\n    final prefs = await SharedPreferences.getInstance();\n    final set = prefs.getStringList(_notifiedKey) ?? [];\n    set.add(eventId);\n    // أبقِ آخر 200 فقط لتفادي تضخم التخزين\n    final trimmed = set.length > 200 ? set.sublist(set.length - 200) : set;\n    await prefs.setStringList(_notifiedKey, trimmed);\n  }\n}'
        if _old in _c:
            _c = _c.replace(_old, "  Future<void> markNotified(String eventId) async {\n    final prefs = await SharedPreferences.getInstance();\n    final set = prefs.getStringList(_notifiedKey) ?? [];\n    set.add(eventId);\n    // أبقِ آخر 200 فقط لتفادي تضخم التخزين\n    final trimmed = set.length > 200 ? set.sublist(set.length - 200) : set;\n    await prefs.setStringList(_notifiedKey, trimmed);\n  }\n\n  /// يربط فريقاً متابَعاً بقناة معيّنة ليُسجَّل تلقائياً عند اقتراب مبارياته (Pro).\n  Future<void> setChannel(String teamId, String? channelId, String? channelName) async {\n    final all = await getAll();\n    final idx = all.indexWhere((t) => t.id == teamId);\n    if (idx == -1) return;\n    final t = all[idx];\n    all[idx] = FollowedTeam(\n      id: t.id,\n      name: t.name,\n      badgeUrl: t.badgeUrl,\n      channelId: channelId,\n      channelName: channelName,\n    );\n    await _saveAll(all);\n  }\n\n  static const _scheduledKey = 'followed_teams_scheduled_events_v1';\n\n  /// يمنع جدولة نفس المباراة تلقائياً أكثر من مرة.\n  Future<bool> alreadyScheduled(String eventId) async {\n    final prefs = await SharedPreferences.getInstance();\n    final set = prefs.getStringList(_scheduledKey) ?? [];\n    return set.contains(eventId);\n  }\n\n  Future<void> markScheduled(String eventId) async {\n    final prefs = await SharedPreferences.getInstance();\n    final set = prefs.getStringList(_scheduledKey) ?? [];\n    set.add(eventId);\n    final trimmed = set.length > 200 ? set.sublist(set.length - 200) : set;\n    await prefs.setStringList(_scheduledKey, trimmed);\n  }\n}")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 35. استيرادات ربط القناة بالفريق
    _p = os.path.join(app_dir, 'lib/features/alerts/follow_teams_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import 'dart:convert';\nimport 'package:flutter/material.dart';\nimport 'package:http/http.dart' as http;\nimport '../../core/followed_teams_service.dart';\nimport '../../core/background_recording_service.dart';\nimport '../pro/sheets.dart';"
        if _old in _c:
            _c = _c.replace(_old, "import 'dart:convert';\nimport 'package:flutter/material.dart';\nimport 'package:http/http.dart' as http;\nimport '../../core/followed_teams_service.dart';\nimport '../../core/background_recording_service.dart';\nimport '../../core/channel_repository.dart';\nimport '../../core/models.dart';\nimport '../../core/subscription_service.dart';\nimport '../pro/sheets.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 36. واجهة ربط فريق بقناة
    _p = os.path.join(app_dir, 'lib/features/alerts/follow_teams_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  Future<void> _toggle(FollowedTeam team) async {'
        if _old in _c and '_assignChannel(FollowedTeam' not in _c:
            _c = _c.replace(_old, "  Future<void> _assignChannel(FollowedTeam team) async {\n    final isPro = await SubscriptionService.expiry() != null;\n    if (!isPro) {\n      if (mounted) await showPaywall(context);\n      return;\n    }\n    final channels = await ChannelRepository.instance.getChannels();\n    if (!mounted) return;\n    final searchCtrl = TextEditingController();\n    final picked = await showDialog<Channel>(\n      context: context,\n      builder: (d) => StatefulBuilder(\n        builder: (d, update) {\n          final q = searchCtrl.text.trim().toLowerCase();\n          final filtered = q.isEmpty\n              ? channels\n              : channels.where((c) => c.name.toLowerCase().contains(q)).toList();\n          return AlertDialog(\n            title: Text('قناة مباريات ${team.name}'),\n            content: SizedBox(\n              width: double.maxFinite,\n              height: 400,\n              child: Column(children: [\n                TextField(\n                  controller: searchCtrl,\n                  decoration: const InputDecoration(\n                    hintText: 'ابحث عن القناة…',\n                    prefixIcon: Icon(Icons.search),\n                  ),\n                  onChanged: (_) => update(() {}),\n                ),\n                Expanded(\n                  child: ListView.builder(\n                    itemCount: filtered.length,\n                    itemBuilder: (_, i) => ListTile(\n                      title: Text(filtered[i].name),\n                      onTap: () => Navigator.pop(d, filtered[i]),\n                    ),\n                  ),\n                ),\n              ]),\n            ),\n            actions: [\n              TextButton(onPressed: () => Navigator.pop(d), child: const Text('إلغاء')),\n            ],\n          );\n        },\n      ),\n    );\n    if (picked == null) return;\n    await FollowedTeamsService.instance.setChannel(team.id, picked.id, picked.name);\n    await _loadFollowed();\n  }\n\n  Future<void> _toggle(FollowedTeam team) async {")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 37. عرض حالة ربط القناة في قائمة الفرق المتابَعة
    _p = os.path.join(app_dir, 'lib/features/alerts/follow_teams_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '            ..._followed.map((t) => ListTile(\n                  leading: const Icon(Icons.sports_soccer, color: Colors.green),\n                  title: Text(t.name),\n                  trailing: IconButton(\n                    icon: const Icon(Icons.close),\n                    onPressed: () => _toggle(t),\n                  ),\n                )),'
        if _old in _c:
            _c = _c.replace(_old, "            ..._followed.map((t) => ListTile(\n                  leading: const Icon(Icons.sports_soccer, color: Colors.green),\n                  title: Text(t.name),\n                  subtitle: Text(\n                    t.channelId != null\n                        ? '🔴 تسجيل تلقائي: ${t.channelName ?? ''}'\n                        : 'اربط قناة لتسجيل مبارياته تلقائياً (Pro)',\n                    style: TextStyle(\n                      fontSize: 11,\n                      color: t.channelId != null ? Colors.green : Colors.grey,\n                    ),\n                  ),\n                  trailing: Row(mainAxisSize: MainAxisSize.min, children: [\n                    IconButton(\n                      icon: Icon(Icons.live_tv, color: t.channelId != null ? Colors.amber : Colors.grey),\n                      tooltip: 'ربط قناة (Pro)',\n                      onPressed: () => _assignChannel(t),\n                    ),\n                    IconButton(\n                      icon: const Icon(Icons.close),\n                      onPressed: () => _toggle(t),\n                    ),\n                  ]),\n                )),")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 38. استيرادات التسجيل التلقائي لمباريات الفرق
    _p = os.path.join(app_dir, 'lib/core/auto_alerts_checker.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import 'dart:convert';\nimport 'package:http/http.dart' as http;\nimport 'followed_teams_service.dart';\nimport 'series_reminders_service.dart';\nimport 'notifications_service.dart';"
        if _old in _c and "import 'scheduled_recording_service.dart';" not in _c:
            _c = _c.replace(_old, "import 'dart:convert';\nimport 'package:http/http.dart' as http;\nimport 'followed_teams_service.dart';\nimport 'series_reminders_service.dart';\nimport 'notifications_service.dart';\nimport 'subscription_service.dart';\nimport 'channel_repository.dart';\nimport 'models.dart';\nimport 'scheduled_recording_service.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 39. جدولة تسجيل تلقائي عند اقتراب مباراة فريق له قناة محدّدة
    _p = os.path.join(app_dir, 'lib/core/auto_alerts_checker.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "        for (final ev in events) {\n          final map = ev as Map<String, dynamic>;\n          final eventId = map['idEvent']?.toString();\n          final dateStr = map['dateEvent']?.toString();\n          final timeStr = map['strTime']?.toString();\n          if (eventId == null || dateStr == null || timeStr == null) continue;\n\n          DateTime start;\n          try {\n            start = DateTime.parse('${dateStr}T$timeStr').toLocal();\n          } catch (_) {\n            continue;\n          }\n\n          final diff = start.difference(DateTime.now()).inMinutes;\n          // بين 10 دقائق قبل الموعد وحتى 10 دقائق بعده\n          if (diff > 10 || diff < -10) continue;\n\n          if (await FollowedTeamsService.instance.alreadyNotified(eventId)) {\n            continue;\n          }\n\n          final home = map['strHomeTeam']?.toString() ?? team.name;\n          final away = map['strAwayTeam']?.toString() ?? '';\n          await NotificationsService.instance.show(\n            id: eventId.hashCode,\n            title: '⚽ مباراة ${team.name} الآن',\n            body: away.isNotEmpty ? '$home ضد $away' : 'المباراة على وشك البدء',\n          );\n          await FollowedTeamsService.instance.markNotified(eventId);\n        }"
        if _old in _c:
            _c = _c.replace(_old, "        for (final ev in events) {\n          final map = ev as Map<String, dynamic>;\n          final eventId = map['idEvent']?.toString();\n          final dateStr = map['dateEvent']?.toString();\n          final timeStr = map['strTime']?.toString();\n          if (eventId == null || dateStr == null || timeStr == null) continue;\n\n          DateTime start;\n          try {\n            start = DateTime.parse('${dateStr}T$timeStr').toLocal();\n          } catch (_) {\n            continue;\n          }\n\n          final diff = start.difference(DateTime.now()).inMinutes;\n          final home = map['strHomeTeam']?.toString() ?? team.name;\n          final away = map['strAwayTeam']?.toString() ?? '';\n\n          // بين 10 دقائق قبل الموعد وحتى 10 دقائق بعده: إشعار عادي\n          if (diff <= 10 &&\n              diff >= -10 &&\n              !(await FollowedTeamsService.instance.alreadyNotified(eventId))) {\n            await NotificationsService.instance.show(\n              id: eventId.hashCode,\n              title: '⚽ مباراة ${team.name} الآن',\n              body: away.isNotEmpty ? '$home ضد $away' : 'المباراة على وشك البدء',\n            );\n            await FollowedTeamsService.instance.markNotified(eventId);\n          }\n\n          // حتى ساعة قبل الموعد: تسجيل تلقائي إن حُدِّدت قناة المباراة (Pro)\n          if (diff >= 0 &&\n              diff <= 60 &&\n              team.channelId != null &&\n              !(await FollowedTeamsService.instance.alreadyScheduled(eventId))) {\n            await _autoScheduleRecording(team, eventId, start);\n          }\n        }")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 40. دالة الجدولة التلقائية
    _p = os.path.join(app_dir, 'lib/core/auto_alerts_checker.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '      } catch (_) {\n        // فشل فريق واحد لا يوقف فحص بقية الفرق\n        continue;\n      }\n    }\n  } catch (_) {}\n}'
        if _old in _c and '_autoScheduleRecording(FollowedTeam' not in _c:
            _c = _c.replace(_old, "      } catch (_) {\n        // فشل فريق واحد لا يوقف فحص بقية الفرق\n        continue;\n      }\n    }\n  } catch (_) {}\n}\n\n/// يجدول تسجيلاً تلقائياً لمباراة فريق متابَع على القناة التي حدّدها المستخدم (Pro فقط).\nFuture<void> _autoScheduleRecording(FollowedTeam team, String eventId, DateTime start) async {\n  try {\n    final isPro = await SubscriptionService.expiry() != null;\n    if (!isPro) return;\n\n    final channels = await ChannelRepository.instance.getChannels();\n    Channel? channel;\n    for (final c in channels) {\n      if (c.id == team.channelId) {\n        channel = c;\n        break;\n      }\n    }\n    if (channel == null || channel.streamUrl.isEmpty) return;\n\n    final added = await ScheduledRecordingService.instance.add(ScheduledRecording(\n      channel.id,\n      team.channelName ?? channel.name,\n      channel.streamUrl,\n      start.subtract(const Duration(minutes: 2)),\n      start.add(const Duration(hours: 3)),\n    ));\n\n    if (added) {\n      await FollowedTeamsService.instance.markScheduled(eventId);\n      await NotificationsService.instance.show(\n        id: eventId.hashCode + 1,\n        title: '🔴 جدولة تلقائية',\n        body: 'سيُسجَّل ${team.name} تلقائياً على ${channel.name}',\n      );\n    }\n  } catch (_) {}\n}")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 41. استيرادات المساعد الذكي
    _p = os.path.join(app_dir, 'lib/features/home/home_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import '../../core/scheduled_recording_service.dart';\nimport '../channels/channels_screen.dart';\nimport '../pro/sheets.dart';\nimport '../recordings/recordings_screen.dart';"
        if _old in _c:
            _c = _c.replace(_old, "import '../../core/scheduled_recording_service.dart';\nimport '../../core/smart_assistant_service.dart';\nimport '../../core/channel_repository.dart';\nimport '../../core/models.dart';\nimport '../channels/channels_screen.dart';\nimport '../player/player_screen.dart';\nimport '../pro/sheets.dart';\nimport '../recordings/recordings_screen.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 42. واجهة المساعد الذكي (مباريات قادمة + الأكثر مشاهدة) فوق قائمة المجدول
    _p = os.path.join(app_dir, 'lib/features/home/home_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "class _SchedulerScreenState extends State<SchedulerScreen> {\n  String _two(int n) => n.toString().padLeft(2, '0');\n  String _fmt(DateTime d) => '${d.month}/${d.day} ${_two(d.hour)}:${_two(d.minute)}';\n\n  @override\n  Widget build(BuildContext context) {\n    return Scaffold(\n      appBar: AppBar(title: Text(tr('التسجيلات المجدولة', 'Scheduled'))),\n      body: FutureBuilder<List<ScheduledRecording>>(\n        future: ScheduledRecordingService.instance.getAll(),\n        builder: (_, snap) {\n          final list = snap.data ?? [];\n          if (list.isEmpty) {\n            return const Center(child: Text('اضغط أيقونة الساعة على أي قناة لجدولة تسجيلها'));\n          }\n          return ListView(children: [\n            for (final s in list)\n              ListTile(\n                title: Text(s.channelName),\n                subtitle: Text('من ${_fmt(s.start)} إلى ${_fmt(s.end)}'),\n                trailing: IconButton(\n                  icon: const Icon(Icons.delete),\n                  onPressed: () async {\n                    await ScheduledRecordingService.instance.delete(s.id);\n                    if (mounted) setState(() {});\n                  },\n                ),\n              ),\n          ]);\n        },\n      ),\n    );\n  }\n}"
        if _old in _c:
            _c = _c.replace(_old, "class _SchedulerScreenState extends State<SchedulerScreen> {\n  String _two(int n) => n.toString().padLeft(2, '0');\n  String _fmt(DateTime d) => '${d.month}/${d.day} ${_two(d.hour)}:${_two(d.minute)}';\n\n  Future<void> _openChannelById(String? id) async {\n    if (id == null) return;\n    final channels = await ChannelRepository.instance.getChannels();\n    Channel? c;\n    for (final ch in channels) {\n      if (ch.id == id) {\n        c = ch;\n        break;\n      }\n    }\n    if (c == null || !mounted) return;\n    await Navigator.push(context, MaterialPageRoute(builder: (_) => PlayerScreen(channel: c!)));\n  }\n\n  @override\n  Widget build(BuildContext context) {\n    return Scaffold(\n      appBar: AppBar(title: Text(tr('التسجيلات المجدولة', 'Scheduled'))),\n      body: ListView(\n        children: [\n          FutureBuilder<List<UpcomingMatchSuggestion>>(\n            future: SmartAssistantService.instance.upcomingMatches(),\n            builder: (_, snap) {\n              final list = snap.data ?? [];\n              if (list.isEmpty) return const SizedBox.shrink();\n              return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [\n                const Padding(\n                  padding: EdgeInsets.fromLTRB(16, 12, 16, 4),\n                  child: Text('🧠 مباريات فرقك القادمة', style: TextStyle(fontWeight: FontWeight.bold)),\n                ),\n                for (final s in list.take(5))\n                  ListTile(\n                    dense: true,\n                    leading: const Icon(Icons.sports_soccer, color: Colors.green),\n                    title: Text(s.title),\n                    subtitle: Text(\n                      '${_fmt(s.time)}'\n                      '${s.channelName != null ? ' — ${s.channelName}' : ' — لم تُحدَّد القناة بعد'}',\n                    ),\n                    onTap: s.channelId != null ? () => _openChannelById(s.channelId) : null,\n                  ),\n                const Divider(),\n              ]);\n            },\n          ),\n          FutureBuilder<List<MapEntry<Channel, int>>>(\n            future: SmartAssistantService.instance.topWatched(),\n            builder: (_, snap) {\n              final list = snap.data ?? [];\n              if (list.isEmpty) return const SizedBox.shrink();\n              return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [\n                const Padding(\n                  padding: EdgeInsets.fromLTRB(16, 12, 16, 4),\n                  child: Text('🔥 الأكثر مشاهدة لديك', style: TextStyle(fontWeight: FontWeight.bold)),\n                ),\n                for (final e in list)\n                  ListTile(\n                    dense: true,\n                    leading: const Icon(Icons.whatshot, color: Colors.orange),\n                    title: Text(e.key.name),\n                    onTap: () => _openChannelById(e.key.id),\n                  ),\n                const Divider(),\n              ]);\n            },\n          ),\n          FutureBuilder<List<ScheduledRecording>>(\n            future: ScheduledRecordingService.instance.getAll(),\n            builder: (_, snap) {\n              final list = snap.data ?? [];\n              if (list.isEmpty) {\n                return const Padding(\n                  padding: EdgeInsets.all(24),\n                  child: Text(\n                    'اضغط أيقونة الساعة على أي قناة لجدولة تسجيلها، أو فعّل التسجيل التلقائي '\n                    'لفرقك المتابَعة من شاشة تنبيهات المباريات',\n                  ),\n                );\n              }\n              return Column(children: [\n                for (final s in list)\n                  ListTile(\n                    title: Text(s.channelName),\n                    subtitle: Text('من ${_fmt(s.start)} إلى ${_fmt(s.end)}'),\n                    trailing: IconButton(\n                      icon: const Icon(Icons.delete),\n                      onPressed: () async {\n                        await ScheduledRecordingService.instance.delete(s.id);\n                        if (mounted) setState(() {});\n                      },\n                    ),\n                  ),\n              ]);\n            },\n          ),\n        ],\n      ),\n    );\n  }\n}")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 43. استيرادات اللقطة السريعة
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import '../../core/models.dart';\nimport '../../core/api_client.dart';\nimport '../../core/favorites_service.dart';\nimport '../../core/watch_stats_service.dart';\nimport '../../core/background_recording_service.dart';\nimport '../../core/recording_duration_picker.dart';"
        if _old in _c and "import '../pro/sheets.dart';" not in _c:
            _c = _c.replace(_old, "import '../../core/models.dart';\nimport '../../core/api_client.dart';\nimport '../../core/favorites_service.dart';\nimport '../../core/watch_stats_service.dart';\nimport '../../core/background_recording_service.dart';\nimport '../../core/recording_duration_picker.dart';\nimport '../../core/subscription_service.dart';\nimport '../pro/sheets.dart';")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 44. دالة اللقطة السريعة (30 ثانية، Pro)
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "    } catch (e) {\n      if (mounted) {\n        ScaffoldMessenger.of(context).showSnackBar(\n          SnackBar(content: Text('تعذّر بدء التسجيل: $e')),\n        );\n      }\n    }\n  }\n\n  void _toggleControls() {"
        if _old in _c and '_quickHighlight()' not in _c:
            _c = _c.replace(_old, "    } catch (e) {\n      if (mounted) {\n        ScaffoldMessenger.of(context).showSnackBar(\n          SnackBar(content: Text('تعذّر بدء التسجيل: $e')),\n        );\n      }\n    }\n  }\n\n  /// لقطة سريعة بضغطة واحدة: تبدأ تسجيل الثواني الثلاثين القادمة فوراً وتحفظها\n  /// تلقائياً دون أي خطوة إضافية. ملاحظة: تبدأ من لحظة الضغط وما بعدها فقط،\n  /// ولا يمكنها استرجاع ما فات قبل الضغط (ذلك يتطلب تسجيل البث بالخلفية\n  /// بشكل دائم أثناء كل مشاهدة، وهو ما يضاعف استهلاك البيانات لكل مستخدم).\n  Future<void> _quickHighlight() async {\n    if (_isRecording) return;\n    final isPro = await SubscriptionService.expiry() != null;\n    if (!isPro) {\n      if (mounted) await showPaywall(context);\n      return;\n    }\n    if (_resolvedStreamUrl.isEmpty) {\n      if (mounted) {\n        ScaffoldMessenger.of(context).showSnackBar(\n          const SnackBar(content: Text('رابط البث غير جاهز بعد، انتظر قليلاً')),\n        );\n      }\n      return;\n    }\n    try {\n      final dir = await getApplicationDocumentsDirectory();\n      final safeName = widget.channel.id.replaceAll(RegExp(r'[^A-Za-z0-9_\\-]'), '_');\n      final ts = DateTime.now().millisecondsSinceEpoch;\n      final outputPath = '${dir.path}/recordings/${safeName}_highlight_$ts.ts';\n\n      await BackgroundRecordingService.instance.startRecording(\n        channelId: widget.channel.id,\n        channelName: '${widget.channel.name} (لقطة سريعة)',\n        playlistUrl: _resolvedStreamUrl,\n        outputPath: outputPath,\n        maxDurationSeconds: 30,\n      );\n\n      setState(() {\n        _isRecording = true;\n        _recElapsed = Duration.zero;\n      });\n      _recTicker = Timer.periodic(const Duration(seconds: 1), (_) {\n        if (mounted) setState(() => _recElapsed += const Duration(seconds: 1));\n      });\n      if (mounted) {\n        ScaffoldMessenger.of(context).showSnackBar(\n          const SnackBar(content: Text('⚡ جارٍ حفظ لقطة من 30 ثانية تلقائياً')),\n        );\n      }\n    } catch (_) {}\n  }\n\n  void _toggleControls() {")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 45. تمرير دالة اللقطة السريعة لشريط التحكم
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '              onToggleRecording: _toggleRecording,\n              onToggleOrientation: _toggleOrientation,\n            ),'
        if _old in _c:
            _c = _c.replace(_old, '              onToggleRecording: _toggleRecording,\n              onToggleOrientation: _toggleOrientation,\n              onQuickHighlight: _quickHighlight,\n            ),')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 46. حقل دالة اللقطة السريعة في شريط التحكم
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '  final VoidCallback onToggleRecording;\n  final VoidCallback onToggleOrientation;\n\n  const _ControlsOverlay({\n    required this.channel,\n    required this.player,\n    required this.isFavorite,\n    required this.isRecording,\n    required this.isLandscape,\n    required this.onBack,\n    required this.onRetry,\n    required this.onToggleFavorite,\n    required this.onToggleRecording,\n    required this.onToggleOrientation,\n  });'
        if _old in _c:
            _c = _c.replace(_old, '  final VoidCallback onToggleRecording;\n  final VoidCallback onToggleOrientation;\n  final VoidCallback onQuickHighlight;\n\n  const _ControlsOverlay({\n    required this.channel,\n    required this.player,\n    required this.isFavorite,\n    required this.isRecording,\n    required this.isLandscape,\n    required this.onBack,\n    required this.onRetry,\n    required this.onToggleFavorite,\n    required this.onToggleRecording,\n    required this.onToggleOrientation,\n    required this.onQuickHighlight,\n  });')
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 47. زر اللقطة السريعة في شريط التحكم السفلي
    _p = os.path.join(app_dir, 'lib/features/player/player_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = '                IconButton(\n                  iconSize: 36,\n                  icon: const Icon(Icons.refresh, color: Colors.white),\n                  onPressed: onRetry,\n                ),\n              ],\n            ),'
        if _old in _c:
            _c = _c.replace(_old, "                IconButton(\n                  iconSize: 36,\n                  icon: const Icon(Icons.refresh, color: Colors.white),\n                  onPressed: onRetry,\n                ),\n                const SizedBox(width: 20),\n                IconButton(\n                  iconSize: 36,\n                  icon: Icon(Icons.flash_on, color: isRecording ? Colors.grey : Colors.amber),\n                  tooltip: 'لقطة سريعة 30 ثانية (Pro)',\n                  onPressed: isRecording ? null : onQuickHighlight,\n                ),\n              ],\n            ),")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)
    # 48. تحسين العلامة المائية: استيراد BackgroundColorSpan
    main_activity_path4 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path4):
        with open(main_activity_path4, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "import android.text.style.ForegroundColorSpan"
        if _old in _c and "import android.text.style.BackgroundColorSpan" not in _c:
            _c = _c.replace(_old, "import android.text.style.ForegroundColorSpan\nimport android.text.style.BackgroundColorSpan")
            with open(main_activity_path4, 'w', encoding='utf-8') as f: f.write(_c)

    # 49. دالة علامة مائية مخصّصة: خلفية داكنة + نص أكبر + موضع آمن داخل الصورة
    main_activity_path5 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path5):
        with open(main_activity_path5, 'r', encoding='utf-8') as f: _c = f.read()
        _old = """        fun textOverlay(label: String, ox: Float, oy: Float, bx: Float, by: Float, scale: Float): TextureOverlay {
            val styled = SpannableString(label)
            styled.setSpan(ForegroundColorSpan(Color.argb(220, 255, 255, 255)), 0, styled.length, 0)
            val settings = OverlaySettings.Builder()
                .setScale(scale, scale)
                .setOverlayFrameAnchor(ox, oy)
                .setBackgroundFrameAnchor(bx, by)
                .build()
            return TextOverlay.createStaticTextOverlay(styled, settings)
        }"""
        if _old in _c and "fun watermarkOverlay" not in _c:
            _new = _old + """

        fun watermarkOverlay(label: String): TextureOverlay {
            val padded = "  $label  "
            val styled = SpannableString(padded)
            styled.setSpan(BackgroundColorSpan(Color.argb(140, 0, 0, 0)), 0, padded.length, 0)
            styled.setSpan(ForegroundColorSpan(Color.WHITE), 0, padded.length, 0)
            val settings = OverlaySettings.Builder()
                .setScale(0.65f, 0.65f)
                .setOverlayFrameAnchor(1f, 1f)
                .setBackgroundFrameAnchor(0.85f, 0.8f)
                .build()
            return TextOverlay.createStaticTextOverlay(styled, settings)
        }"""
            _c = _c.replace(_old, _new)
            with open(main_activity_path5, 'w', encoding='utf-8') as f: f.write(_c)

    # 50. استخدام العلامة المائية الجديدة بدل القديمة في موضع العلامة الأساسية
    main_activity_path6 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path6):
        with open(main_activity_path6, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "if (mark.isNotEmpty()) overlays.add(textOverlay(mark, 1f, 1f, 0.94f, 0.92f, 0.5f))"
        if _old in _c:
            _c = _c.replace(_old, "if (mark.isNotEmpty()) overlays.add(watermarkOverlay(mark))")
            with open(main_activity_path6, 'w', encoding='utf-8') as f: f.write(_c)

    # 51. تفعيل العلامة المائية تلقائياً في كل تصدير (حتى لمشتركي Pro ما لم يخصّصوا نصاً آخر)
    _p = os.path.join(app_dir, 'lib/features/pro/sheets.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = "  return {'mark': prefs.getString('wm_text') ?? '', 'vertical': vertical, 'stickers': stickers};"
        if _old in _c:
            _c = _c.replace(_old, "  return {'mark': prefs.getString('wm_text') ?? 'ClipMaster', 'vertical': vertical, 'stickers': stickers};")
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)

    # 52. تصحيح موضع علامة "ClipMaster" في معاينة التسجيلات المحلية: داخل إطار الفيديو
    #     نفسه (وليس نسبةً للشاشة كاملة، وهو سبب ظهورها باهتة في منطقة سوداء)،
    #     مع تكبيرها وإضافة خلفية داكنة لوضوح الاسم.
    _p = os.path.join(app_dir, 'lib/features/recordings/local_playback_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = """      body: SafeArea(
        child: Stack(
          children: [
            Center(child: Video(controller: _controller)),
            const Positioned(
              top: 12,
              right: 16,
              child: IgnorePointer(
                child: Text('ClipMaster', style: TextStyle(color: Colors.white38, fontSize: 18, fontWeight: FontWeight.bold)),
              ),
            ),
            Positioned(
              top: 8,
              right: 8,
              child: IconButton(
                icon: const Icon(Icons.arrow_back, color: Colors.white),
                onPressed: () => Navigator.pop(context),
              ),
            ),
          ],
        ),
      ),"""
        if _old in _c:
            _new = """      body: SafeArea(
        child: Stack(
          children: [
            Center(
              child: AspectRatio(
                aspectRatio: 16 / 9,
                child: Stack(
                  children: [
                    Positioned.fill(child: Video(controller: _controller)),
                    Positioned(
                      top: 8,
                      right: 8,
                      child: IgnorePointer(
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: Colors.black.withOpacity(0.55),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: const Row(mainAxisSize: MainAxisSize.min, children: [
                            Icon(Icons.videocam, color: Colors.white, size: 16),
                            SizedBox(width: 4),
                            Text('ClipMaster', style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold)),
                          ]),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            Positioned(
              top: 8,
              right: 8,
              child: IconButton(
                icon: const Icon(Icons.arrow_back, color: Colors.white),
                onPressed: () => Navigator.pop(context),
              ),
            ),
          ],
        ),
      ),"""
            _c = _c.replace(_old, _new)
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)

    # 53. علامة "ClipMaster" بلونين: Clip أسود على أبيض، Master أبيض على أسود
    main_activity_path7 = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path7):
        with open(main_activity_path7, 'r', encoding='utf-8') as f: _c = f.read()
        _old = """        fun watermarkOverlay(label: String): TextureOverlay {
            val padded = "  $label  "
            val styled = SpannableString(padded)
            styled.setSpan(BackgroundColorSpan(Color.argb(140, 0, 0, 0)), 0, padded.length, 0)
            styled.setSpan(ForegroundColorSpan(Color.WHITE), 0, padded.length, 0)
            val settings = OverlaySettings.Builder()
                .setScale(0.65f, 0.65f)
                .setOverlayFrameAnchor(1f, 1f)
                .setBackgroundFrameAnchor(0.85f, 0.8f)
                .build()
            return TextOverlay.createStaticTextOverlay(styled, settings)
        }"""
        if _old in _c:
            _new = """        fun watermarkOverlay(label: String): TextureOverlay {
            val padded = "  $label  "
            val styled = SpannableString(padded)
            if (label == "ClipMaster") {
                val clipEnd = 6 // "  Clip"
                styled.setSpan(BackgroundColorSpan(Color.WHITE), 0, clipEnd, 0)
                styled.setSpan(ForegroundColorSpan(Color.BLACK), 0, clipEnd, 0)
                styled.setSpan(BackgroundColorSpan(Color.BLACK), clipEnd, padded.length, 0)
                styled.setSpan(ForegroundColorSpan(Color.WHITE), clipEnd, padded.length, 0)
            } else {
                styled.setSpan(BackgroundColorSpan(Color.argb(140, 0, 0, 0)), 0, padded.length, 0)
                styled.setSpan(ForegroundColorSpan(Color.WHITE), 0, padded.length, 0)
            }
            val settings = OverlaySettings.Builder()
                .setScale(0.65f, 0.65f)
                .setOverlayFrameAnchor(1f, 1f)
                .setBackgroundFrameAnchor(0.85f, 0.9f)
                .build()
            return TextOverlay.createStaticTextOverlay(styled, settings)
        }"""
            _c = _c.replace(_old, _new)
            with open(main_activity_path7, 'w', encoding='utf-8') as f: f.write(_c)

    # 54. نفس شكل العلامة بلونين داخل معاينة التسجيلات المحلية بالتطبيق
    _p = os.path.join(app_dir, 'lib/features/recordings/local_playback_screen.dart')
    if os.path.exists(_p):
        with open(_p, 'r', encoding='utf-8') as f: _c = f.read()
        _old = """                      child: IgnorePointer(
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: Colors.black.withOpacity(0.55),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: const Row(mainAxisSize: MainAxisSize.min, children: [
                            Icon(Icons.videocam, color: Colors.white, size: 16),
                            SizedBox(width: 4),
                            Text('ClipMaster', style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold)),
                          ]),
                        ),
                      ),"""
        if _old in _c:
            _new = """                      child: IgnorePointer(
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(4),
                          child: Row(mainAxisSize: MainAxisSize.min, children: [
                            Container(
                              color: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                              child: const Text('Clip', style: TextStyle(color: Colors.black, fontSize: 20, fontWeight: FontWeight.bold)),
                            ),
                            Container(
                              color: Colors.black,
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                              child: const Text('Master', style: TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.bold)),
                            ),
                          ]),
                        ),
                      ),"""
            _c = _c.replace(_old, _new)
            with open(_p, 'w', encoding='utf-8') as f: f.write(_c)

main()

import shutil
shutil.copy('app/overrides/MainActivity.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/MainActivity.kt')

import glob
gradle = glob.glob('app/android/app/build.gradle*')[0]
with open(gradle, 'r', encoding='utf-8') as f: _gc = f.read()
if 'media3-transformer' not in _gc:
    with open(gradle, 'a') as f:
        f.write('\ndependencies {\n' + ''.join(f'    implementation("androidx.media3:media3-{m}:1.4.1")\n' for m in ('common', 'effect', 'transformer')) + '}\n')

shutil.copy('app/overrides/BubbleService.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/')
