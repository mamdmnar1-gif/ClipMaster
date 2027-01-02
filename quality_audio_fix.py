from pathlib import Path

APP = Path("app")

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match, got {count}")
    return source.replace(old, new, 1)

# Keep the master playlist open and switch only media_kit's video rendition.
player_path = APP / "lib/features/player/player_screen.dart"
s = player_path.read_text(encoding="utf-8")
s = s.replace("import 'package:http/http.dart' as http;\n", "")

s = replace_once(s,
"""  String _selectedQuality = 'تلقائي';
  List<_QualityOption> _qualityOptions = const [];
""",
"""  List<VideoTrack> _qualityTracks = const <VideoTrack>[];
  VideoTrack? _selectedVideoTrack;
  StreamSubscription? _tracksSub;
""", "quality state")

s = replace_once(s,
"""    _player = Player();
    _videoController = VideoController(_player);

    _isFavorite = FavoritesService.instance.isFavoriteSync(widget.channel.id);
""",
"""    _player = Player();
    _videoController = VideoController(_player);
    _tracksSub = _player.stream.tracks.listen(_applyVideoTracks);

    _isFavorite = FavoritesService.instance.isFavoriteSync(widget.channel.id);
""", "subscribe to video tracks")

s = replace_once(s,
"""      _selectedQuality = 'تلقائي';
      _resolvedStreamUrl = streamUrl;
      await _player.open(Media(streamUrl));
      if (mounted) setState(() => _loading = false);
      _discoverQualities(streamUrl).then((options) {
        if (mounted) setState(() => _qualityOptions = options);
      });
""",
"""      _resolvedStreamUrl = streamUrl;
      await _player.open(Media(streamUrl));
      _applyVideoTracks(_player.state.tracks);
      if (mounted) setState(() => _loading = false);
""", "keep HLS master stream open")

start = s.index("  Future<List<_QualityOption>> _discoverQualities(String url) async {")
end = s.index("  Future<void> _toggleFavorite() async {", start)
methods = r"""  void _applyVideoTracks(Tracks tracks) {
    final available = tracks.video.where((track) => track.id != 'no').toList();
    if (!available.any((track) => track.id == 'auto')) {
      available.insert(0, VideoTrack.auto());
    }
    available.sort((a, b) {
      if (a.id == 'auto') return -1;
      if (b.id == 'auto') return 1;
      return (b.h ?? 0).compareTo(a.h ?? 0);
    });
    if (!mounted) return;
    setState(() {
      _qualityTracks = available;
      _selectedVideoTrack = _player.state.track.video;
    });
  }

  String _qualityTrackLabel(VideoTrack track) {
    if (track.id == 'auto') return 'تلقائي';
    final height = track.h;
    if (height != null && height > 0) return height.toString() + 'p';
    final title = track.title?.trim();
    if (title != null && title.isNotEmpty) return title;
    final bitrate = track.bitrate;
    if (bitrate != null && bitrate > 0) return ((bitrate / 1000).round()).toString() + ' kbps';
    return 'جودة الفيديو';
  }

  Future<void> _selectQuality(VideoTrack track) async {
    try {
      // Select only the video rendition; do not reopen a separate variant URL.
      await _player.setVideoTrack(track);
      if (mounted) setState(() => _selectedVideoTrack = track);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('تعذّر تغيير جودة الفيديو: ' + e.toString())),
        );
      }
    }
  }

"""
s = s[:start] + methods + s[end:]

s = replace_once(s,
"""  void dispose() {
    _stopSub?.cancel();
    _recTicker?.cancel();
""",
"""  void dispose() {
    _stopSub?.cancel();
    _tracksSub?.cancel();
    _recTicker?.cancel();
""", "cancel quality listener")

s = replace_once(s,
"""              qualityOptions: _qualityOptions,
              selectedQuality: _selectedQuality,
              onQualityChanged: _selectQuality,
""",
"""              qualityTracks: _qualityTracks,
              selectedVideoTrack: _selectedVideoTrack,
              qualityLabel: _qualityTrackLabel,
              onQualityChanged: _selectQuality,
""", "pass native quality tracks")

model_start = s.index("class _QualityOption {")
model_end = s.index("class _RecordingBadge extends StatelessWidget {", model_start)
s = s[:model_start] + s[model_end:]

s = replace_once(s,
"""  final List<_QualityOption> qualityOptions;
  final String selectedQuality;
  final ValueChanged<_QualityOption> onQualityChanged;
""",
"""  final List<VideoTrack> qualityTracks;
  final VideoTrack? selectedVideoTrack;
  final String Function(VideoTrack) qualityLabel;
  final ValueChanged<VideoTrack> onQualityChanged;
""", "controls quality fields")

s = replace_once(s,
"""    required this.qualityOptions,
    required this.selectedQuality,
    required this.onQualityChanged,
""",
"""    required this.qualityTracks,
    required this.selectedVideoTrack,
    required this.qualityLabel,
    required this.onQualityChanged,
""", "controls quality constructor")

popup_start = s.index("                  PopupMenuButton<_QualityOption>(")
popup_end = s.index("                  // Live indicator", popup_start)
popup = """                  PopupMenuButton<VideoTrack>(
                    tooltip: 'جودة التشغيل',
                    enabled: qualityTracks.isNotEmpty,
                    onSelected: onQualityChanged,
                    itemBuilder: (context) => qualityTracks.map((track) =>
                      PopupMenuItem<VideoTrack>(
                        value: track,
                        child: Row(children: [
                          const Icon(Icons.hd_outlined, size: 18),
                          const SizedBox(width: 10),
                          Text(qualityLabel(track)),
                          if (track.id == selectedVideoTrack?.id) ...[
                            const Spacer(),
                            const Icon(Icons.check, size: 18, color: Colors.green),
                          ],
                        ]),
                      ),
                    ).toList(),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.12),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Row(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.hd_outlined, color: Colors.white, size: 18),
                        const SizedBox(width: 4),
                        Text(
                          selectedVideoTrack == null ? 'تلقائي' : qualityLabel(selectedVideoTrack!),
                          style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold),
                        ),
                      ]),
                    ),
                  ),
                  const SizedBox(width: 8),
"""
s = s[:popup_start] + popup + s[popup_end:]
player_path.write_text(s, encoding="utf-8")

# Make Continue Watching compact so the channel grid starts higher.
channels_path = APP / "lib/features/channels/channels_screen.dart"
c = channels_path.read_text(encoding="utf-8")
start_marker = "// ── متابعة المشاهدة"
end_marker = "// ── فلتر الفئات"
if start_marker not in c or end_marker not in c:
    raise SystemExit("Continue-watching block markers not found")
a, b = c.index(start_marker), c.index(end_marker)
block = c[a:b]
for old, new in [
    ("EdgeInsets.fromLTRB(14, 8, 14, 0)", "EdgeInsets.fromLTRB(14, 4, 14, 0)"),
    ("horizontal: 14, vertical: 12", "horizontal: 10, vertical: 6"),
    ("BorderRadius.circular(14)", "BorderRadius.circular(12)"),
    ("size: 30", "size: 22"),
    ("SizedBox(width: 12)", "SizedBox(width: 8)"),
    ("fontSize: 11", "fontSize: 10"),
    ("fontSize: 14", "fontSize: 12"),
]:
    block = block.replace(old, new)
channels_path.write_text(c[:a] + block + c[b:], encoding="utf-8")

print("Native video-track quality switching and compact Continue Watching card applied.")
