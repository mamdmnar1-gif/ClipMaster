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
        new_export = '    private fun exportVideo(source: File, mp4: File, name: String, start: Long, end: Long, mark: String, vertical: Boolean, result: MethodChannel.Result) {\n        val audio = File(source.path + ".audio")\n        val hasAudio = audio.exists() && audio.length() > 8 * 1024\n\n        fun clip(file: File) = MediaItem.Builder()\n            .setUri(Uri.fromFile(file))\n            .setClippingConfiguration(\n                MediaItem.ClippingConfiguration.Builder().setStartPositionMs(start).setEndPositionMs(end).build())\n            .build()\n\n        fun saveOriginalAsFallback(reason: String) {\n            Thread {\n                try {\n                    val uri = save(source, "$name.ts", "video/mp2t")\n                    runOnUiThread { share(uri, "video/mp2t"); result.success(false) }\n                } catch (e: Exception) {\n                    runOnUiThread { result.error("export", "$reason — وفشل حفظ الأصل أيضاً: ${e.message}", null) }\n                }\n            }.start()\n        }\n\n        fun runTransform(withAudio: Boolean) {\n            val listener = object : Transformer.Listener {\n                override fun onCompleted(composition: Composition, exportResult: ExportResult) {\n                    Thread {\n                        try {\n                            val uri = save(mp4, "$name.mp4", "video/mp4")\n                            runOnUiThread { share(uri, "video/mp4"); result.success(true) }\n                        } catch (e: Exception) {\n                            runOnUiThread { result.error("export", "فشل الحفظ: ${e.message}", null) }\n                        } finally {\n                            mp4.delete()\n                        }\n                    }.start()\n                }\n\n                override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {\n                    mp4.delete()\n                    if (withAudio) {\n                        runTransform(false)\n                    } else {\n                        saveOriginalAsFallback("تعذّر تحويل التسجيل، رمز الخطأ ${exportException.errorCode}")\n                    }\n                }\n            }\n            val transformer = Transformer.Builder(this).setAudioMimeType(MimeTypes.AUDIO_AAC).addListener(listener).build()\n            val video = clip(source)\n            val edited = EditedMediaItem.Builder(video).setRemoveAudio(withAudio)\n            edited.setEffects(effects(mark, vertical))\n            if (withAudio) {\n                transformer.start(\n                    Composition.Builder(\n                        EditedMediaItemSequence(edited.build()),\n                        EditedMediaItemSequence(EditedMediaItem.Builder(clip(audio)).build())\n                    ).build(),\n                    mp4.path\n                )\n            } else {\n                transformer.start(edited.build(), mp4.path)\n            }\n        }\n\n        runTransform(hasAudio)\n    }\n\n'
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
main()

import shutil
shutil.copy('app/overrides/MainActivity.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/MainActivity.kt')

import glob
gradle = glob.glob('app/android/app/build.gradle*')[0]
with open(gradle, 'a') as f:
    f.write('\ndependencies {\n' + ''.join(f'    implementation("androidx.media3:media3-{m}:1.4.1")\n' for m in ('common', 'effect', 'transformer')) + '}\n')

shutil.copy('app/overrides/BubbleService.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/')
