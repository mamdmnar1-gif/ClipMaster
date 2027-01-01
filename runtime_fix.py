from pathlib import Path
APP = Path('app')
def edit(rel, changes):
    p=APP/rel; s=p.read_text(encoding='utf-8')
    for old,new,label in changes:
        n=s.count(old)
        if n!=1: raise SystemExit(f'{rel}: {label}: expected 1 match, got {n}')
        s=s.replace(old,new,1)
    p.write_text(s,encoding='utf-8')

edit('lib/core/live_ts_recorder.dart',[
("""  void stop() {
    _stopped = true;
    _audio?.stop();
  }
""","""  void stop() {
    _stopped = true;
    _client.close();
    _audio?.stop();
  }
""",'abort active HTTP request'),
("""              if (init != null && !_initWritten) {
                final head = await _download(init);
                if (head == null) break;
                sink.add(head);
                _initWritten = true;
              }
              final bytes = await _download(s.value);
              if (bytes != null) {
                sink.add(bytes);
                _bytesWritten += bytes.length;
              }
              _lastSeq = s.key;
              _seen.add(s.value);
""","""              if (init != null && !_initWritten) {
                final head = await _download(init);
                if (head == null || head.isEmpty) break;
                sink.add(head);
                _bytesWritten += head.length;
                await sink.flush();
                _initWritten = true;
              }
              final bytes = await _download(s.value);
              if (bytes == null || bytes.isEmpty) break;
              sink.add(bytes);
              _bytesWritten += bytes.length;
              await sink.flush();
              _lastSeq = s.key;
              _seen.add(s.value);
""",'retry undownloaded HLS segments'),
])

edit('lib/core/background_recording_service.dart',[
("""  LiveTsRecorder? _current;
  Timer? _ticker;
""","""  LiveTsRecorder? _current;
  Future<void>? _recordingRun;
  Timer? _ticker;
""",'track writer future'),
("""    recorder.run().catchError((_) {
      _finishRecording();
    });
""","""    final run = recorder.run();
    _recordingRun = run;
    run.then((_) {
      if (identical(_current, recorder) && !_finishing) _finishRecording();
    }, onError: (Object _) {
      if (identical(_current, recorder) && !_finishing) _finishRecording();
    });
""",'observe recorder completion'),
("""  void stopRecording() {
    _finishRecording();
  }

  Future<void> _finishRecording() async {
    if (_finishing) return;
    _finishing = true;
""","""  Future<bool> stopRecording() => _finishRecording();

  Future<bool> _finishRecording() async {
    if (_finishing) return false;
    _finishing = true;
    var saved = false;
""",'return actual save result'),
("""      final rec = _current;
      if (rec == null) return;
      rec.stop();
      // أعطِ الحلقة فرصة لإغلاق الملف بأمان
      await Future.delayed(const Duration(milliseconds: 500));

      final durationSeconds = _startedAtMs == null
""","""      final rec = _current;
      if (rec == null) return false;
      rec.stop();
      // Wait for run() to flush and close the file; a fixed delay races downloads.
      final run = _recordingRun;
      if (run != null) {
        try { await run; } catch (_) {}
      }
      _recordingRun = null;

      final durationSeconds = _startedAtMs == null
""",'wait for output file close'),
("""      _stoppedController.add({
        'channelId': _channelId,
        'channelName': _channelName,
        'outputPath': _outputPath,
        'durationSeconds': durationSeconds,
      });

""","",'remove premature completion event'),
("""            await RecordingsService.instance.add(RecordingItem(
              id: DateTime.now().millisecondsSinceEpoch.toString(),
              channelName: _channelName!,
              channelId: _channelId,
              logoUrl: logoUrl,
              filePath: _outputPath!,
              createdAtMs: _startedAtMs ?? DateTime.now().millisecondsSinceEpoch,
              durationSeconds: durationSeconds,
            ));
""","""            await RecordingsService.instance.add(RecordingItem(
              id: DateTime.now().millisecondsSinceEpoch.toString(),
              channelName: _channelName!,
              filePath: _outputPath!,
              createdAtMs: _startedAtMs ?? DateTime.now().millisecondsSinceEpoch,
              durationSeconds: durationSeconds,
            ));
            saved = true;
""",'mark saved after index write'),
("""      _current = null;
      _finishing = false;
      const MethodChannel('clipmaster/export').invokeMethod('hideBubble').catchError((_) {});
    }
  }
""","""      _current = null;
      _recordingRun = null;
      _finishing = false;
      _stoppedController.add({
        'channelId': _channelId,
        'channelName': _channelName,
        'outputPath': _outputPath,
        'saved': saved,
      });
      const MethodChannel('clipmaster/export').invokeMethod('hideBubble').catchError((_) {});
    }
    return saved;
  }
""",'publish final save status'),
])

edit('lib/features/recordings/recordings_screen.dart',[
("""import 'package:flutter/material.dart';
""","""import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import '../../core/background_recording_service.dart';
""",'recording lifecycle imports'),
("""  String? _lastFailure;

  @override
  void initState() {
    super.initState();
    _load();
  }
""","""  String? _lastFailure;
  StreamSubscription<Map<String, dynamic>?>? _stoppedSub;

  @override
  void initState() {
    super.initState();
    _load();
    _stoppedSub = BackgroundRecordingService.instance.stoppedStream.listen((_) => _load());
  }

  @override
  void dispose() {
    _stoppedSub?.cancel();
    super.dispose();
  }
""",'refresh library after recording'),
("""    final items = await RecordingsService.instance.getAll();
""","""    final stored = await RecordingsService.instance.getAll();
    final items = <RecordingItem>[];
    for (final item in stored) {
      try {
        final file = File(item.filePath);
        if (await file.exists() && await file.length() >= 1024) items.add(item);
      } catch (_) {}
    }
""",'filter empty or missing files'),
])

edit('lib/features/player/player_screen.dart',[
("""import 'package:flutter/services.dart';
""","""import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
""",'HTTP import'),
("""  bool _isFavorite = false;
  String _resolvedStreamUrl = '';
""","""  bool _isFavorite = false;
  String _resolvedStreamUrl = '';
  String _selectedQuality = 'تلقائي';
  List<_QualityOption> _qualityOptions = const [];
""",'quality state'),
("""      _resolvedStreamUrl = streamUrl;
      await _player.open(Media(streamUrl));
      setState(() => _loading = false);
""","""      _selectedQuality = 'تلقائي';
      _resolvedStreamUrl = streamUrl;
      await _player.open(Media(streamUrl));
      if (mounted) setState(() => _loading = false);
      _discoverQualities(streamUrl).then((options) {
        if (mounted) setState(() => _qualityOptions = options);
      });
""",'discover variants without delaying playback'),
("""  Future<void> _toggleFavorite() async {
""","""  Future<List<_QualityOption>> _discoverQualities(String url) async {
    final options = <_QualityOption>[_QualityOption('تلقائي', url)];
    try {
      final response = await http.get(Uri.parse(url), headers: const {
        'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36',
        'Accept': '*/*',
      }).timeout(const Duration(seconds: 7));
      if (response.statusCode < 200 || response.statusCode >= 300 || !response.body.contains('#EXTM3U')) return options;
      final lines = response.body.split(String.fromCharCode(10)).map((line) => line.trim()).toList();
      for (var i = 0; i + 1 < lines.length; i++) {
        if (!lines[i].startsWith('#EXT-X-STREAM-INF')) continue;
        final resolution = RegExp(r'RESOLUTION=\d+x(\d+)', caseSensitive: false).firstMatch(lines[i]);
        final bandwidth = RegExp(r'BANDWIDTH=(\d+)', caseSensitive: false).firstMatch(lines[i]);
        final height = resolution == null ? null : int.tryParse(resolution.group(1)!);
        final kbps = bandwidth == null ? null : (int.tryParse(bandwidth.group(1)!) ?? 0) ~/ 1000;
        final label = height != null ? '${height}p' : (kbps != null && kbps > 0 ? '${kbps}K' : 'جودة ${options.length}');
        final relative = lines[i + 1];
        if (relative.isEmpty || relative.startsWith('#')) continue;
        final variantUrl = Uri.parse(url).resolve(relative).toString();
        if (!options.any((option) => option.label == label)) options.add(_QualityOption(label, variantUrl));
      }
      options.sort((a, b) {
        if (a.label == 'تلقائي') return -1;
        if (b.label == 'تلقائي') return 1;
        int rank(String label) => int.tryParse(RegExp(r'\d+').firstMatch(label)?.group(0) ?? '') ?? 0;
        return rank(b.label).compareTo(rank(a.label));
      });
    } catch (_) {}
    return options;
  }

  Future<void> _selectQuality(_QualityOption option) async {
    if (_selectedQuality == option.label) return;
    setState(() { _selectedQuality = option.label; _resolvedStreamUrl = option.url; _loading = true; _error = null; });
    try {
      await _player.open(Media(option.url));
      if (mounted) setState(() => _loading = false);
    } catch (e) {
      if (mounted) setState(() { _loading = false; _error = 'تعذّر تشغيل جودة ${option.label}: $e'; });
    }
  }

  Future<void> _toggleFavorite() async {
""",'parse and switch HLS quality'),
("""    if (_isRecording) {
      BackgroundRecordingService.instance.stopRecording();
      _recTicker?.cancel();
      setState(() { _isRecording = false; _recElapsed = Duration.zero; });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('تم حفظ التسجيل — راجعه في "السجل المحفوظ"'),
            backgroundColor: Color(0xFF003CA5),
          ),
        );
      }
      return;
    }
""","""    if (_isRecording) {
      final messenger = ScaffoldMessenger.of(context);
      messenger.showSnackBar(const SnackBar(content: Text('جاري إنهاء التسجيل والتحقق من الملف...')));
      final saved = await BackgroundRecordingService.instance.stopRecording();
      _recTicker?.cancel();
      if (mounted) setState(() { _isRecording = false; _recElapsed = Duration.zero; });
      if (mounted) {
        messenger.hideCurrentSnackBar();
        messenger.showSnackBar(SnackBar(
          content: Text(saved ? 'تم حفظ التسجيل بنجاح في المكتبة' : 'لم يُحفظ التسجيل: لم تصل بيانات فيديو صالحة من هذه القناة'),
          backgroundColor: saved ? const Color(0xFF003CA5) : Colors.red.shade800,
          duration: const Duration(seconds: 5),
        ));
      }
      return;
    }
""",'wait for actual save result'),
("""              player: _player,
""","""              player: _player,
              qualityOptions: _qualityOptions,
              selectedQuality: _selectedQuality,
              onQualityChanged: _selectQuality,
""",'pass quality choices'),
("""class _RecordingBadge extends StatelessWidget {
""","""class _QualityOption {
  final String label;
  final String url;
  const _QualityOption(this.label, this.url);
}

class _RecordingBadge extends StatelessWidget {
""",'quality option model'),
("""  final bool isLandscape;
""","""  final bool isLandscape;
  final List<_QualityOption> qualityOptions;
  final String selectedQuality;
  final ValueChanged<_QualityOption> onQualityChanged;
""",'quality selector fields'),
("""    required this.isLandscape,
""","""    required this.isLandscape,
    required this.qualityOptions,
    required this.selectedQuality,
    required this.onQualityChanged,
""",'quality selector constructor'),
("""                  // Live indicator
""","""                  PopupMenuButton<_QualityOption>(
                    tooltip: 'جودة التشغيل',
                    onSelected: onQualityChanged,
                    itemBuilder: (context) => qualityOptions.map((option) => PopupMenuItem<_QualityOption>(
                      value: option,
                      child: Row(children: [
                        const Icon(Icons.high_quality_outlined, size: 18),
                        const SizedBox(width: 10),
                        Text(option.label),
                        if (option.label == selectedQuality) ...[const Spacer(), const Icon(Icons.check, size: 18, color: Colors.green)],
                      ]),
                    )).toList(),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
                      decoration: BoxDecoration(color: Colors.white.withOpacity(0.12), borderRadius: BorderRadius.circular(10)),
                      child: Row(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.hd_outlined, color: Colors.white, size: 18),
                        const SizedBox(width: 4),
                        Text(selectedQuality, style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold)),
                      ]),
                    ),
                  ),
                  const SizedBox(width: 8),
                  // Live indicator
""",'quality menu'),
])

edit('lib/features/channels/channels_screen.dart',[
("""              _buildHeader(context, accent),

              // ── شريط البحث ───────────────────────────────────
""","""              _buildHeader(context, accent),
              if (!_loading && _error == null && _query.isEmpty) _buildSpotlight(accent),

              // ── شريط البحث ───────────────────────────────────
""",'insert home spotlight'),
("""  Widget _buildHeader(BuildContext context, Color accent) {
""","""  Widget _buildSpotlight(Color accent) {
    return Container(
      margin: const EdgeInsets.fromLTRB(14, 10, 14, 2),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        gradient: const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight,
          colors: [Color(0xFF164A91), Color(0xFF0B1B38), Color(0xFF10172D)]),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: accent.withOpacity(0.42)),
      ),
      child: Row(children: [
        Container(width: 46, height: 46,
          decoration: BoxDecoration(color: Colors.white.withOpacity(0.10), borderRadius: BorderRadius.circular(14)),
          child: const Icon(Icons.sports_soccer_rounded, color: Color(0xFF9AD8FF), size: 28)),
        const SizedBox(width: 12),
        const Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('مركز المشاهدة المباشرة', style: TextStyle(color: Colors.white, fontSize: 15, fontWeight: FontWeight.w800)),
          SizedBox(height: 4),
          Text('قنواتك المفضلة ومتابعة البث في مكان واحد', style: TextStyle(color: Colors.white70, fontSize: 11)),
        ])),
        Container(padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
          decoration: BoxDecoration(color: Colors.green.withOpacity(0.16), borderRadius: BorderRadius.circular(20)),
          child: const Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.circle, color: Colors.greenAccent, size: 7), SizedBox(width: 5),
            Text('LIVE', style: TextStyle(color: Colors.greenAccent, fontSize: 10, fontWeight: FontWeight.bold)),
          ])),
      ]),
    );
  }

  Widget _buildHeader(BuildContext context, Color accent) {
""",'build home spotlight'),
])
print('ClipMaster recording, quality and home UI patches applied.')
