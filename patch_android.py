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
        if _old in _c:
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
        if _old in _c:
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
        if _old in _c:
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
        if _old in _c:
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
main()

import shutil
shutil.copy('app/overrides/MainActivity.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/MainActivity.kt')

import glob
gradle = glob.glob('app/android/app/build.gradle*')[0]
with open(gradle, 'a') as f:
    f.write('\ndependencies {\n' + ''.join(f'    implementation("androidx.media3:media3-{m}:1.4.1")\n' for m in ('common', 'effect', 'transformer')) + '}\n')

shutil.copy('app/overrides/BubbleService.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/')
