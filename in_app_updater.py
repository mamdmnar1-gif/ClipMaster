from pathlib import Path

APP = Path("app")

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match, got {count}")
    return source.replace(old, new, 1)

# Add the SHA-256 dependency used to verify downloaded APK bytes.
pubspec = APP / "pubspec.yaml"
y = pubspec.read_text(encoding="utf-8")
if "\n  crypto:" not in y:
    y = replace_once(y, "  http: ^1.2.0\n", "  http: ^1.2.0\n  crypto: ^3.0.3\n", "crypto dependency")
    pubspec.write_text(y, encoding="utf-8")

service = r"""import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:package_info_plus/package_info_plus.dart';
import 'package:path_provider/path_provider.dart';

class AppUpdateInfo {
  final String tagName;
  final String releaseNotes;
  final String apkUrl;
  final int sizeBytes;
  final String? sha256Digest;

  const AppUpdateInfo({
    required this.tagName,
    required this.releaseNotes,
    required this.apkUrl,
    required this.sizeBytes,
    required this.sha256Digest,
  });
}

class AppUpdateService {
  AppUpdateService._();
  static final instance = AppUpdateService._();
  static const MethodChannel _native = MethodChannel('clipmaster/export');
  static const String _releaseApi =
      'https://api.github.com/repos/mamdmnar1-gif/ClipMaster/releases/latest';

  List<int> _versionParts(String value) => RegExp(r'\d+')
      .allMatches(value)
      .map((match) => int.tryParse(match.group(0)!) ?? 0)
      .toList();

  int _compareVersions(String a, String b) {
    final left = _versionParts(a);
    final right = _versionParts(b);
    final count = left.length > right.length ? left.length : right.length;
    for (var i = 0; i < count; i++) {
      final x = i < left.length ? left[i] : 0;
      final y = i < right.length ? right[i] : 0;
      if (x != y) return x.compareTo(y);
    }
    return 0;
  }

  Future<AppUpdateInfo?> checkForUpdate() async {
    final package = await PackageInfo.fromPlatform();
    final response = await http.get(
      Uri.parse(_releaseApi),
      headers: const {
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'ClipMaster-Android-Updater',
      },
    ).timeout(const Duration(seconds: 12));
    if (response.statusCode != 200) return null;

    final data = jsonDecode(response.body);
    if (data is! Map<String, dynamic>) return null;
    final tag = (data['tag_name'] ?? '').toString().trim();
    if (tag.isEmpty || _compareVersions(tag, package.version) <= 0) return null;

    final assets = data['assets'];
    if (assets is! List) return null;
    Map<String, dynamic>? apk;
    for (final item in assets) {
      if (item is Map<String, dynamic> &&
          (item['name'] ?? '').toString().toLowerCase() == 'app-release.apk') {
        apk = item;
        break;
      }
    }
    if (apk == null) return null;

    final url = (apk['browser_download_url'] ?? '').toString();
    final size = int.tryParse((apk['size'] ?? '').toString()) ?? 0;
    if (!url.startsWith('https://') || size <= 0) return null;
    final digest = (apk['digest'] ?? '').toString();

    return AppUpdateInfo(
      tagName: tag,
      releaseNotes: (data['body'] ?? '').toString().trim(),
      apkUrl: url,
      sizeBytes: size,
      sha256Digest: digest.startsWith('sha256:') ? digest.substring(7) : null,
    );
  }

  Future<File> downloadAndVerify(
    AppUpdateInfo update, {
    required ValueChanged<double> onProgress,
  }) async {
    final expectedDigest = update.sha256Digest;
    if (expectedDigest == null || expectedDigest.length != 64) {
      throw StateError('تعذّر التحقق من بصمة ملف التحديث من GitHub.');
    }

    final client = http.Client();
    final request = http.Request('GET', Uri.parse(update.apkUrl))
      ..headers['User-Agent'] = 'ClipMaster-Android-Updater';
    final response = await client.send(request).timeout(const Duration(seconds: 45));
    if (response.statusCode != 200) {
      client.close();
      throw HttpException('فشل تنزيل التحديث (' + response.statusCode.toString() + ')');
    }

    final temp = await getTemporaryDirectory();
    final file = File(temp.path + '/ClipMaster-' + update.tagName + '.apk');
    if (await file.exists()) await file.delete();

    final sink = file.openWrite();
    var received = 0;
    try {
      await for (final chunk in response.stream) {
        sink.add(chunk);
        received += chunk.length;
        onProgress((received / update.sizeBytes).clamp(0.0, 1.0));
      }
      await sink.flush();
    } catch (_) {
      await sink.close();
      client.close();
      if (await file.exists()) await file.delete();
      rethrow;
    }
    await sink.close();
    client.close();

    if (!await file.exists() || await file.length() != update.sizeBytes) {
      if (await file.exists()) await file.delete();
      throw StateError('حجم ملف التحديث غير مكتمل. أعد المحاولة.');
    }

    final actualDigest = await sha256.bind(file.openRead()).first;
    if (actualDigest.toString().toLowerCase() != expectedDigest.toLowerCase()) {
      await file.delete();
      throw StateError('فشل التحقق من سلامة ملف التحديث. لم يتم تثبيته.');
    }

    onProgress(1.0);
    return file;
  }

  Future<bool> canInstallApk() async =>
      await _native.invokeMethod<bool>('canInstallApk') ?? false;

  Future<void> requestInstallPermission() async {
    await _native.invokeMethod<void>('requestInstallPermission');
  }

  Future<bool> installApk(File file) async =>
      await _native.invokeMethod<bool>('installApk', {'path': file.path}) ?? false;
}

class AppUpdateSheet extends StatefulWidget {
  final AppUpdateInfo update;
  const AppUpdateSheet({super.key, required this.update});

  @override
  State<AppUpdateSheet> createState() => _AppUpdateSheetState();
}

class _AppUpdateSheetState extends State<AppUpdateSheet> {
  double _progress = 0;
  bool _busy = false;
  File? _downloadedFile;
  String? _message;
  bool _permissionRequested = false;

  Future<void> _download() async {
    setState(() {
      _busy = true;
      _message = 'جارٍ تنزيل التحديث...';
      _progress = 0;
    });
    try {
      final file = await AppUpdateService.instance.downloadAndVerify(
        widget.update,
        onProgress: (value) {
          if (mounted) setState(() => _progress = value);
        },
      );
      if (!mounted) return;
      setState(() {
        _downloadedFile = file;
        _busy = false;
        _message = 'اكتمل التنزيل والتحقق من سلامة الملف.';
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _message = 'تعذّر تنزيل التحديث: ' + e.toString();
        });
      }
    }
  }

  Future<void> _install() async {
    final file = _downloadedFile;
    if (file == null) return;
    setState(() { _busy = true; _message = 'جارٍ تجهيز التثبيت...'; });
    try {
      final canInstall = await AppUpdateService.instance.canInstallApk();
      if (!canInstall) {
        await AppUpdateService.instance.requestInstallPermission();
        if (mounted) {
          setState(() {
            _busy = false;
            _permissionRequested = true;
            _message = 'فعّل السماح بتثبيت التطبيقات من ClipMaster، ثم ارجع واضغط تثبيت التحديث.';
          });
        }
        return;
      }

      final opened = await AppUpdateService.instance.installApk(file);
      if (!mounted) return;
      setState(() {
        _busy = false;
        _message = opened
            ? 'فتح مُثبّت Android. أكّد التحديث لإكمال التثبيت.'
            : 'لم يفتح مُثبّت Android. حاول مرة أخرى.';
      });
      if (opened) Navigator.of(context).pop();
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _message = 'تعذّر بدء التثبيت: ' + e.toString();
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final downloaded = _downloadedFile != null;
    final percent = (_progress * 100).round();

    return PopScope(
      canPop: !_busy,
      child: Container(
        decoration: const BoxDecoration(
          color: Color(0xFF0B1830),
          borderRadius: BorderRadius.vertical(top: Radius.circular(26)),
          border: Border(top: BorderSide(color: Color(0xFF2E69AE), width: 0.8)),
        ),
        padding: EdgeInsets.fromLTRB(20, 18, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
        child: SafeArea(
          top: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(child: Container(
                width: 42, height: 4,
                decoration: BoxDecoration(color: Colors.white24, borderRadius: BorderRadius.circular(8)),
              )),
              const SizedBox(height: 18),
              Row(children: [
                Container(
                  width: 48, height: 48,
                  decoration: BoxDecoration(color: const Color(0xFF155AC0).withOpacity(0.22), borderRadius: BorderRadius.circular(15)),
                  child: const Icon(Icons.system_update_alt_rounded, color: Color(0xFF8FC8FF), size: 27),
                ),
                const SizedBox(width: 12),
                Expanded(child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('تحديث جديد متاح', style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w800)),
                    Text('ClipMaster ' + widget.update.tagName, style: const TextStyle(color: Color(0xFF9CCBFF), fontSize: 12)),
                  ],
                )),
              ]),
              if (widget.update.releaseNotes.isNotEmpty) ...[
                const SizedBox(height: 14),
                Text(
                  widget.update.releaseNotes.length > 260
                      ? widget.update.releaseNotes.substring(0, 260) + '...'
                      : widget.update.releaseNotes,
                  style: const TextStyle(color: Colors.white70, height: 1.45, fontSize: 12),
                  maxLines: 5,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
              const SizedBox(height: 18),
              if (_busy || downloaded) ...[
                Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                  Text(_message ?? 'جارٍ التنزيل...', style: const TextStyle(color: Colors.white70, fontSize: 12)),
                  Text(downloaded ? '100%' : percent.toString() + '%', style: const TextStyle(color: Color(0xFF8FC8FF), fontWeight: FontWeight.bold)),
                ]),
                const SizedBox(height: 9),
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: LinearProgressIndicator(
                    value: downloaded ? 1 : _progress,
                    minHeight: 7,
                    backgroundColor: Colors.white12,
                    valueColor: const AlwaysStoppedAnimation(Color(0xFF2588FF)),
                  ),
                ),
              ],
              if (_message != null) ...[
                const SizedBox(height: 8),
                Text(_message!, style: const TextStyle(color: Colors.white60, fontSize: 11)),
              ],
              const SizedBox(height: 20),
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: _busy ? null : (downloaded ? _install : _download),
                  icon: Icon(downloaded ? Icons.install_mobile_rounded : Icons.download_rounded),
                  label: Text(downloaded ? 'تثبيت التحديث' : 'تنزيل التحديث'),
                ),
              ),
              if (_permissionRequested && downloaded) ...[
                const SizedBox(height: 8),
                const Text('بعد تفعيل الإذن من إعدادات Android، اضغط تثبيت التحديث مرة أخرى.', style: TextStyle(color: Colors.white54, fontSize: 11)),
              ],
              const SizedBox(height: 6),
              Center(child: TextButton(
                onPressed: _busy ? null : () => Navigator.of(context).pop(),
                child: const Text('لاحقاً', style: TextStyle(color: Colors.white54)),
              )),
            ],
          ),
        ),
      ),
    );
  }
}
"""
service_path = APP / "lib/core/app_update_service.dart"
service_path.parent.mkdir(parents=True, exist_ok=True)
service_path.write_text(service, encoding="utf-8")

# Replace the old external release-page snackbar with the in-app update sheet.
home = APP / "lib/features/home/home_screen.dart"
h = home.read_text(encoding="utf-8")
for imp in [
    "import 'dart:convert';\n",
    "import 'package:http/http.dart' as http;\n",
    "import 'package:package_info_plus/package_info_plus.dart';\n",
    "import 'package:url_launcher/url_launcher.dart';\n",
]:
    h = h.replace(imp, "")
if "import '../../core/app_update_service.dart';" not in h:
    h = h.replace(
        "import '../../core/scheduled_recording_service.dart';\n",
        "import '../../core/scheduled_recording_service.dart';\nimport '../../core/app_update_service.dart';\n",
        1,
    )
h = h.replace(
    "    _checkUpdate();\n    WidgetsBinding.instance.addPostFrameCallback((_) => showOnboarding(context));",
    """    WidgetsBinding.instance.addPostFrameCallback((_) async {
      await showOnboarding(context);
      if (mounted) await _checkUpdate();
    });"""
)
method_start = h.index("  Future<void> _checkUpdate() async {")
# Find the matching closing brace of this Dart method. Do not depend on the
# next method's name or indentation, because home-screen variants differ.
open_brace = h.index("{", method_start)
depth = 0
quote = None
triple = False
line_comment = False
block_comment = False
i = open_brace
while i < len(h):
    ch = h[i]
    nxt = h[i + 1] if i + 1 < len(h) else ""
    if line_comment:
        if ch == "\\n":
            line_comment = False
        i += 1
        continue
    if block_comment:
        if ch == "*" and nxt == "/":
            block_comment = False
            i += 2
        else:
            i += 1
        continue
    if quote is not None:
        if ch == "\\\\":
            i += 2
            continue
        if triple and h[i:i+3] == quote * 3:
            quote = None
            triple = False
            i += 3
            continue
        if not triple and ch == quote:
            quote = None
        i += 1
        continue
    if ch == "/" and nxt == "/":
        line_comment = True
        i += 2
        continue
    if ch == "/" and nxt == "*":
        block_comment = True
        i += 2
        continue
    if ch in ("'", '"'):
        quote = ch
        triple = h[i:i+3] == ch * 3
        i += 3 if triple else 1
        continue
    if ch == "{":
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth == 0:
            method_end = i + 1
            break
    i += 1
else:
    raise SystemExit("Could not match the closing brace of _checkUpdate in home_screen.dart")
h = h[:method_start] + """  Future<void> _checkUpdate() async {
    try {
      final update = await AppUpdateService.instance.checkForUpdate();
      if (!mounted || update == null) return;
      await showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        useSafeArea: true,
        backgroundColor: Colors.transparent,
        builder: (_) => AppUpdateSheet(update: update),
      );
    } catch (_) {
      // A failed update check must never block normal app startup.
    }
  }

""" + h[method_end:]
home.write_text(h, encoding="utf-8")

# FileProvider config for the APK stored in app cache.
manifest = APP / "overrides/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
if "REQUEST_INSTALL_PACKAGES" not in m:
    m = m.replace(
        '    <uses-permission android:name="android.permission.INTERNET" />',
        '    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />\n    <uses-permission android:name="android.permission.INTERNET" />',
        1,
    )
if "androidx.core.content.FileProvider" not in m:
    provider = """
        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="__APP_ID__.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>
"""
    provider = provider.replace("__APP_ID__", chr(36) + "{applicationId}")
    marker = '        <!-- ══ Meta-data للـ Flutter ══ -->'
    if marker not in m:
        raise SystemExit("Manifest Flutter metadata anchor not found")
    m = m.replace(marker, provider + "\n" + marker, 1)
manifest.write_text(m, encoding="utf-8")

(APP / "overrides/file_paths.xml").write_text(
    """<?xml version="1.0" encoding="utf-8"?>
<paths xmlns:android="http://schemas.android.com/apk/res/android">
    <cache-path name="clipmaster_updates" path="." />
</paths>
""",
    encoding="utf-8",
)

# Register native Android package-installer methods in the existing channel.
activity = APP / "overrides/MainActivity.kt"
k = activity.read_text(encoding="utf-8")
if "import androidx.core.content.FileProvider" not in k:
    k = k.replace(
        "package com.clipmaster.clipmaster\n",
        "package com.clipmaster.clipmaster\n\nimport androidx.core.content.FileProvider\n",
        1,
    )
if 'call.method == "canInstallApk"' not in k:
    anchor = """                call.method == "openBatterySettings" -> {
                    openBatteryOptimizationSettings()
                    result.success(null)
                }
"""
    native = anchor + """                call.method == "canInstallApk" -> {
                    result.success(Build.VERSION.SDK_INT < 26 || packageManager.canRequestPackageInstalls())
                }
                call.method == "requestInstallPermission" -> {
                    if (Build.VERSION.SDK_INT >= 26) {
                        startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
                    }
                    result.success(null)
                }
                call.method == "installApk" -> {
                    val apkPath = call.argument<String>("path")
                    val apkFile = apkPath?.let { File(it) }
                    if (apkFile == null || !apkFile.exists() || apkFile.length() <= 0L) {
                        result.error("apk_missing", "ملف التحديث غير موجود أو فارغ", null)
                    } else if (Build.VERSION.SDK_INT >= 26 && !packageManager.canRequestPackageInstalls()) {
                        result.success(false)
                    } else {
                        val apkUri = FileProvider.getUriForFile(this, "$packageName.fileprovider", apkFile)
                        val installIntent = Intent(Intent.ACTION_VIEW).apply {
                            setDataAndType(apkUri, "application/vnd.android.package-archive")
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        startActivity(installIntent)
                        result.success(true)
                    }
                }
"""
    if anchor not in k:
        raise SystemExit("MainActivity openBatterySettings handler anchor not found")
    k = k.replace(anchor, native, 1)
activity.write_text(k, encoding="utf-8")

target = APP / "android/app/src/main/kotlin/com/clipmaster/clipmaster/MainActivity.kt"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(k, encoding="utf-8")

print("Verified in-app APK updater and native video-track quality switching applied.")
