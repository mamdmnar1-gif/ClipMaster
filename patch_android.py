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

    # 12. رفع minSdk و NDK و compileSdk ليتوافقوا مع Firebase والحزم الحديثة (media_kit / screen_brightness)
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
            if 'compileSdk = flutter.compileSdkVersion' in c:
                c = c.replace('compileSdk = flutter.compileSdkVersion', 'compileSdk = 36')
                changed = True
        else:
            if 'ndkVersion flutter.ndkVersion' in c:
                c = c.replace('ndkVersion flutter.ndkVersion', 'ndkVersion "27.0.12077973"')
                changed = True
            if 'minSdkVersion flutter.minSdkVersion' in c:
                c = c.replace('minSdkVersion flutter.minSdkVersion', 'minSdkVersion 23')
                changed = True
            if 'compileSdkVersion flutter.compileSdkVersion' in c:
                c = c.replace('compileSdkVersion flutter.compileSdkVersion', 'compileSdkVersion 36')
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

    # 14. إصلاح علامتي $ غير المحميتين في نص سعر الاشتراك (خطأ Dart syntax يمنع البناء)
    sheets_path = os.path.join(app_dir, 'lib/features/pro/sheets.dart')
    if os.path.exists(sheets_path):
        with open(sheets_path, 'r', encoding='utf-8') as f: c = f.read()
        c2 = c.replace('شهرياً 2$  •  سنوياً 15$', 'شهرياً 2\\$  •  سنوياً 15\\$')
        if c2 != c:
            with open(sheets_path, 'w', encoding='utf-8') as f: f.write(c2)

    # 15. إصلاح فشل التصدير (رمز الخطأ 3003 وما شابه): إعادة محاولة بدون
    # مسار الصوت المنفصل، وإن فشل أيضاً حفظ الأصل كـ TS بدل الفشل الكامل.
    main_activity_path = os.path.join(app_dir, 'overrides/MainActivity.kt')
    if os.path.exists(main_activity_path):
        with open(main_activity_path, 'r', encoding='utf-8') as f: c = f.read()
        old_export = r'''    private fun exportVideo(source: File, mp4: File, name: String, start: Long, end: Long, watermark: Boolean, result: MethodChannel.Result) {
        val listener = object : Transformer.Listener {
            override fun onCompleted(composition: Composition, exportResult: ExportResult) {
                Thread {
                    try {
                        val uri = save(mp4, "$name.mp4", "video/mp4")
                        runOnUiThread { share(uri, "video/mp4"); result.success(true) }
                    } catch (e: Exception) {
                        runOnUiThread { result.error("export", "فشل الحفظ: ${e.message}", null) }
                    } finally {
                        mp4.delete()
                    }
                }.start()
            }

            override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {
                mp4.delete()
                result.error("export", "تعذّر تحويل التسجيل، رمز الخطأ ${exportException.errorCode}", null)
            }
        }
        val transformer = Transformer.Builder(this).setAudioMimeType(MimeTypes.AUDIO_AAC).addListener(listener).build()
        val audio = File(source.path + ".audio")
        fun clip(file: File) = MediaItem.Builder()
            .setUri(Uri.fromFile(file))
            .setClippingConfiguration(
                MediaItem.ClippingConfiguration.Builder().setStartPositionMs(start).setEndPositionMs(end).build())
            .build()
        val video = clip(source)
        val hasAudio = audio.exists() && audio.length() > 0
        val edited = EditedMediaItem.Builder(video).setRemoveAudio(hasAudio)
        if (watermark) edited.setEffects(watermarkEffects())
        if (hasAudio) {
            transformer.start(
                Composition.Builder(
                    EditedMediaItemSequence(edited.build()),
                    EditedMediaItemSequence(EditedMediaItem.Builder(clip(audio)).build())
                ).build(),
                mp4.path
            )
        } else {
            transformer.start(edited.build(), mp4.path)
        }
    }
'''
        new_export = r'''    private fun exportVideo(source: File, mp4: File, name: String, start: Long, end: Long, watermark: Boolean, result: MethodChannel.Result) {
        val audio = File(source.path + ".audio")
        val hasAudio = audio.exists() && audio.length() > 8 * 1024

        fun clip(file: File) = MediaItem.Builder()
            .setUri(Uri.fromFile(file))
            .setClippingConfiguration(
                MediaItem.ClippingConfiguration.Builder().setStartPositionMs(start).setEndPositionMs(end).build())
            .build()

        fun saveOriginalAsFallback(reason: String) {
            Thread {
                try {
                    val uri = save(source, "$name.ts", "video/mp2t")
                    runOnUiThread { share(uri, "video/mp2t"); result.success(false) }
                } catch (e: Exception) {
                    runOnUiThread { result.error("export", "$reason — وفشل حفظ الأصل أيضاً: ${e.message}", null) }
                }
            }.start()
        }

        fun runTransform(withAudio: Boolean) {
            val listener = object : Transformer.Listener {
                override fun onCompleted(composition: Composition, exportResult: ExportResult) {
                    Thread {
                        try {
                            val uri = save(mp4, "$name.mp4", "video/mp4")
                            runOnUiThread { share(uri, "video/mp4"); result.success(true) }
                        } catch (e: Exception) {
                            runOnUiThread { result.error("export", "فشل الحفظ: ${e.message}", null) }
                        } finally {
                            mp4.delete()
                        }
                    }.start()
                }

                override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {
                    mp4.delete()
                    if (withAudio) {
                        runTransform(false)
                    } else {
                        saveOriginalAsFallback("تعذّر تحويل التسجيل، رمز الخطأ ${exportException.errorCode}")
                    }
                }
            }
            val transformer = Transformer.Builder(this).setAudioMimeType(MimeTypes.AUDIO_AAC).addListener(listener).build()
            val video = clip(source)
            val edited = EditedMediaItem.Builder(video).setRemoveAudio(withAudio)
            if (watermark) edited.setEffects(watermarkEffects())
            if (withAudio) {
                transformer.start(
                    Composition.Builder(
                        EditedMediaItemSequence(edited.build()),
                        EditedMediaItemSequence(EditedMediaItem.Builder(clip(audio)).build())
                    ).build(),
                    mp4.path
                )
            } else {
                transformer.start(edited.build(), mp4.path)
            }
        }

        runTransform(hasAudio)
    }
'''
        if old_export in c:
            c = c.replace(old_export, new_export)
            with open(main_activity_path, 'w', encoding='utf-8') as f: f.write(c)

main()

import shutil
shutil.copy('app/overrides/MainActivity.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/MainActivity.kt')

import glob
gradle = glob.glob('app/android/app/build.gradle*')[0]
with open(gradle, 'a') as f:
    f.write('\ndependencies {\n' + ''.join(f'    implementation("androidx.media3:media3-{m}:1.4.1")\n' for m in ('common', 'effect', 'transformer')) + '}\n')

shutil.copy('app/overrides/BubbleService.kt', 'app/android/app/src/main/kotlin/com/clipmaster/clipmaster/')
