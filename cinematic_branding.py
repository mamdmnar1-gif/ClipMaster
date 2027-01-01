from pathlib import Path

APP = Path("app")
main = APP / "lib/main.dart"
if not main.exists():
    raise SystemExit("lib/main.dart was not found")

src = main.read_text(encoding="utf-8")
gate = """
class ClipMasterCinematicGate extends StatefulWidget {
  final Widget child;
  const ClipMasterCinematicGate({super.key, required this.child});

  @override
  State<ClipMasterCinematicGate> createState() => _ClipMasterCinematicGateState();
}

class _ClipMasterCinematicGateState extends State<ClipMasterCinematicGate>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1900),
  )..forward();
  bool _visible = true;
  bool _mountedOverlay = true;

  @override
  void initState() {
    super.initState();
    Future<void>.delayed(const Duration(milliseconds: 2450), () {
      if (mounted) setState(() => _visible = false);
    });
    Future<void>.delayed(const Duration(milliseconds: 2900), () {
      if (mounted) setState(() => _mountedOverlay = false);
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        widget.child,
        if (_mountedOverlay)
          Positioned.fill(
            child: IgnorePointer(
              child: AnimatedOpacity(
                opacity: _visible ? 1 : 0,
                duration: const Duration(milliseconds: 420),
                child: _ClipMasterStadiumSplash(controller: _controller),
              ),
            ),
          ),
      ],
    );
  }
}

class _ClipMasterStadiumSplash extends StatelessWidget {
  final AnimationController controller;
  const _ClipMasterStadiumSplash({required this.controller});

  @override
  Widget build(BuildContext context) {
    final ease = CurvedAnimation(parent: controller, curve: Curves.easeOutCubic);
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final scale = 0.72 + (0.28 * ease.value);
        final glow = 0.35 + (0.65 * ease.value);
        return DecoratedBox(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [Color(0xFF06152F), Color(0xFF073B83), Color(0xFF06142B)],
            ),
          ),
          child: Stack(
            fit: StackFit.expand,
            children: [
              CustomPaint(painter: _ClipMasterPitchPainter(progress: controller.value)),
              Positioned(
                top: -100,
                right: -70,
                child: Container(
                  width: 280,
                  height: 280,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: const Color(0xFF1687FF).withOpacity(0.10 * glow),
                    boxShadow: [BoxShadow(color: const Color(0xFF1687FF).withOpacity(0.24 * glow), blurRadius: 100, spreadRadius: 28)],
                  ),
                ),
              ),
              Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Transform.scale(
                      scale: scale,
                      child: Container(
                        width: 112,
                        height: 112,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: Colors.white,
                          boxShadow: [
                            BoxShadow(color: const Color(0xFF62B8FF).withOpacity(0.55 * glow), blurRadius: 42, spreadRadius: 8),
                            BoxShadow(color: Colors.black.withOpacity(0.22), blurRadius: 24, offset: const Offset(0, 12)),
                          ],
                        ),
                        child: const Icon(Icons.play_arrow_rounded, color: Color(0xFF0754C7), size: 76),
                      ),
                    ),
                    const SizedBox(height: 28),
                    Opacity(
                      opacity: ease.value,
                      child: const Text.rich(
                        TextSpan(children: [
                          TextSpan(text: 'Clip', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900)),
                          TextSpan(text: 'Master', style: TextStyle(color: Color(0xFF8ED0FF), fontWeight: FontWeight.w900)),
                        ]),
                        style: TextStyle(fontSize: 38, letterSpacing: -1.2),
                      ),
                    ),
                    const SizedBox(height: 10),
                    Opacity(
                      opacity: 0.55 + (0.45 * ease.value),
                      child: const Text(
                        'LIVE • WATCH • RECORD',
                        style: TextStyle(color: Color(0xFFD5E8FF), fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 2.2),
                      ),
                    ),
                    const SizedBox(height: 34),
                    SizedBox(
                      width: 88,
                      child: LinearProgressIndicator(
                        value: controller.value,
                        minHeight: 3,
                        backgroundColor: Colors.white.withOpacity(0.16),
                        valueColor: const AlwaysStoppedAnimation(Color(0xFF83C8FF)),
                        borderRadius: BorderRadius.circular(20),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _ClipMasterPitchPainter extends CustomPainter {
  final double progress;
  const _ClipMasterPitchPainter({required this.progress});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = const Color(0xFFB8D9FF).withOpacity(0.055)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.2;
    final rect = Rect.fromLTWH(size.width * 0.08, size.height * 0.18, size.width * 0.84, size.height * 0.64);
    canvas.drawRRect(RRect.fromRectAndRadius(rect, const Radius.circular(34)), paint);
    canvas.drawLine(Offset(size.width / 2, rect.top), Offset(size.width / 2, rect.bottom), paint);
    canvas.drawCircle(Offset(size.width / 2, size.height / 2), size.width * 0.19, paint);
    final sweep = Paint()
      ..shader = LinearGradient(
        colors: [Colors.transparent, const Color(0xFF8BCBFF).withOpacity(0.18), Colors.transparent],
      ).createShader(Rect.fromLTWH(0, size.height * (0.2 + progress * 0.6), size.width, 90));
    canvas.drawRect(Rect.fromLTWH(0, size.height * (0.2 + progress * 0.6), size.width, 90), sweep);
  }

  @override
  bool shouldRepaint(covariant _ClipMasterPitchPainter oldDelegate) => oldDelegate.progress != progress;
}
"""
# Add MaterialApp builder exactly once. This keeps all existing routes/screens and overlays the intro on top.
if "ClipMasterCinematicGate" not in src:
    marker = "MaterialApp("
    if marker not in src:
        raise SystemExit("Could not locate MaterialApp constructor safely")
    src = src.replace(marker, "MaterialApp(\n      builder: (context, child) => ClipMasterCinematicGate(child: child ?? const SizedBox.shrink()),", 1)
    src = src.rstrip() + "\n\n" + gate + "\n"
    main.write_text(src, encoding="utf-8")

# Apply shared stadium visual language to the existing Material 3 theme without replacing screen logic.
if "theme: ThemeData(" in src:
    start = src.index("theme: ThemeData(") + len("theme: ThemeData(")
    depth, i = 1, start
    while i < len(src) and depth:
        if src[i] == "(":
            depth += 1
        elif src[i] == ")":
            depth -= 1
        i += 1
    block = src[start:i-1]
    additions = []
    if "textTheme:" not in block:
        additions.append("""textTheme: const TextTheme(
        titleLarge: TextStyle(color: Colors.white, fontWeight: FontWeight.w800, letterSpacing: -0.3),
        titleMedium: TextStyle(color: Colors.white, fontWeight: FontWeight.w700),
        bodyLarge: TextStyle(color: Color(0xFFE5EEFF)),
        bodyMedium: TextStyle(color: Color(0xFFB8C9E3)),
      )""")
    if "listTileTheme:" not in block:
        additions.append("""listTileTheme: ListTileThemeData(
        iconColor: Color(0xFF9CCBFF),
        textColor: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
        contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      )""")
    if "elevatedButtonTheme:" not in block:
        additions.append("""elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: Color(0xFF1265D8),
          foregroundColor: Colors.white,
          elevation: 4,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          padding: EdgeInsets.symmetric(horizontal: 18, vertical: 13),
        ),
      )""")
    if additions:
        src = src[:start] + "\n      " + ",\n      ".join(additions) + "," + src[start:]
        main.write_text(src, encoding="utf-8")

print("Cinematic Stadium identity applied: animated play-logo intro, pitch-light background, shared typography and controls.")
