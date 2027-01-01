from pathlib import Path

root = Path("app/lib")
recorder = root / "core/live_ts_recorder.dart"
service = root / "core/background_recording_service.dart"

def replace_once(path, old, new):
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match in {path}, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

replace_once(recorder, """                sink.add(head);
                _initWritten = true;
""", """                sink.add(head);
                _bytesWritten += head.length;
                await sink.flush();
                _initWritten = true;
""")

replace_once(recorder, """              final bytes = await _download(s.value);
              if (bytes != null) {
                sink.add(bytes);
                _bytesWritten += bytes.length;
              }
              _lastSeq = s.key;
              _seen.add(s.value);
""", """              final bytes = await _download(s.value);
              // Do not advance the sequence until the segment is downloaded
              // and written. Otherwise a transient HTTP failure permanently
              // skips that segment and can leave an unplayable recording.
              if (bytes == null || bytes.isEmpty) break;
              sink.add(bytes);
              _bytesWritten += bytes.length;
              await sink.flush();
              _lastSeq = s.key;
              _seen.add(s.value);
""")

replace_once(service, """  LiveTsRecorder? _current;
  Timer? _ticker;
""", """  LiveTsRecorder? _current;
  Future<void>? _recordingRun;
  Timer? _ticker;
""")

replace_once(service, """    recorder.run().catchError((_) {
      _finishRecording();
    });
""", """    _recordingRun = recorder.run().catchError((_) {
      _finishRecording();
    });
""")

replace_once(service, """      rec.stop();
      // Wait for the recorder loop to flush and close its file before
      // checking its size or registering it as a saved recording.
      final run = _recordingRun;
      if (run != null) {
        try {
          await run.timeout(const Duration(seconds: 12));
        } catch (_) {}
      }
      _recordingRun = null;

      final durationSeconds = _startedAtMs == null
""", """      rec.stop();
      // Wait for the recorder loop to flush and close its file before
      // checking its size or registering it as a saved recording.
      final run = _recordingRun;
      if (run != null) {
        try {
          await run.timeout(const Duration(seconds: 12));
        } catch (_) {}
      }
      _recordingRun = null;

      final durationSeconds = _startedAtMs == null
""")

replace_once(service, """      _current = null;
      _finishing = false;
""", """      _current = null;
      _recordingRun = null;
      _finishing = false;
""")

print("Recording fixes applied.")
