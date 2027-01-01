from pathlib import Path
import re

APP = Path("app")
CHANGED = []

def read(rel):
    p = APP / rel
    return p, p.read_text(encoding="utf-8") if p.exists() else None

def write_if_changed(p, before, after, label):
    if after != before:
        p.write_text(after, encoding="utf-8")
        CHANGED.append(label)

# Shared visual language: navy surfaces, electric-blue accents, clearer typography.
p, src = read("lib/main.dart")
if src is not None:
    updated = src
    marker = "theme: ThemeData("
    if marker in updated:
        start = updated.index(marker) + len(marker)
        # Only add properties that are not already declared in this ThemeData.
        depth = 1
        i = start
        while i < len(updated) and depth:
            if updated[i] == "(":
                depth += 1
            elif updated[i] == ")":
                depth -= 1
            i += 1
        theme_block = updated[start:i-1]
        additions = []
        if "useMaterial3:" not in theme_block:
            additions.append("useMaterial3: true")
        if "scaffoldBackgroundColor:" not in theme_block:
            additions.append("scaffoldBackgroundColor: const Color(0xFF071326)")
        if "colorScheme:" not in theme_block:
            additions.append("colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF247BFF), brightness: Brightness.dark)")
        if "appBarTheme:" not in theme_block:
            additions.append("appBarTheme: const AppBarTheme(backgroundColor: Color(0xFF0B1D3A), foregroundColor: Colors.white, elevation: 0, centerTitle: false)")
        if "dividerColor:" not in theme_block:
            additions.append("dividerColor: Color(0xFF263B5D)")
        if additions:
            updated = updated[:start] + "\n      " + ",\n      ".join(additions) + "," + updated[start:]
    write_if_changed(p, src, updated, "global Material 3 navy/blue theme")

# Give the bottom navigation a distinct premium surface while preserving existing tab actions.
p, src = read("lib/features/home/home_screen.dart")
if src is not None:
    old = """      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          color: const Color(0xFF0B0F1E),
          borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
          boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.35), blurRadius: 16, offset: const Offset(0, -4))],
        ),
        clipBehavior: Clip.antiAlias,
        child: SafeArea(
          child: SizedBox(
            height: 68,
            child: Row(children: [
              _item(0, Icons.live_tv, tr('المباشر', 'Live')),
              _item(1, Icons.schedule, tr('المجدول', 'Scheduled')),
              _item(2, Icons.video_library_rounded, tr('مكتبتي', 'Library'), center: true),
              _item(3, Icons.forum_outlined, tr('الدردشة', 'Chat')),
              _item(4, Icons.workspace_premium, 'Pro'),
            ]),
          ),
        ),
      ),"""
    new = """      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF10284D), Color(0xFF071326)],
          ),
          borderRadius: const BorderRadius.vertical(top: Radius.circular(26)),
          border: const Border(top: BorderSide(color: Color(0xFF244B82), width: 0.8)),
          boxShadow: [BoxShadow(color: Color(0x66000000), blurRadius: 22, offset: Offset(0, -7))],
        ),
        clipBehavior: Clip.antiAlias,
        child: SafeArea(
          top: false,
          child: SizedBox(
            height: 72,
            child: Row(children: [
              _item(0, Icons.live_tv_rounded, tr('المباشر', 'Live')),
              _item(1, Icons.calendar_month_rounded, tr('المجدول', 'Scheduled')),
              _item(2, Icons.video_library_rounded, tr('مكتبتي', 'Library'), center: true),
              _item(3, Icons.forum_rounded, tr('الدردشة', 'Chat')),
              _item(4, Icons.workspace_premium_rounded, 'Pro'),
            ]),
          ),
        ),
      ),"""
    if old in src:
        src = src.replace(old, new, 1)
    write_if_changed(p, read("lib/features/home/home_screen.dart")[1], src, "premium bottom navigation")

# Improve default card/list/input surfaces app-wide using supported Material theme fields when absent.
p, src = read("lib/main.dart")
if src is not None:
    updated = src
    # Add a consistent input style only when the app does not already define one.
    marker = "theme: ThemeData("
    if marker in updated:
        start = updated.index(marker) + len(marker)
        depth, i = 1, start
        while i < len(updated) and depth:
            if updated[i] == "(": depth += 1
            elif updated[i] == ")": depth -= 1
            i += 1
        block = updated[start:i-1]
        extra = []
        if "inputDecorationTheme:" not in block:
            extra.append("""inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Color(0xFF122747),
        contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: BorderSide(color: Color(0xFF29466F))),
        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: BorderSide(color: Color(0xFF29466F))),
        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: BorderSide(color: Color(0xFF398BFF), width: 1.5)),
      )""")
        if "chipTheme:" not in block:
            extra.append("""chipTheme: ChipThemeData(
        backgroundColor: Color(0xFF142B4D),
        selectedColor: Color(0xFF1557B8),
        side: BorderSide(color: Color(0xFF29466F), width: 0.7),
        labelStyle: TextStyle(color: Colors.white, fontSize: 12),
        padding: EdgeInsets.symmetric(horizontal: 9, vertical: 2),
        labelPadding: EdgeInsets.symmetric(horizontal: 3),
        visualDensity: VisualDensity.compact,
        materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
      )""")
        if "popupMenuTheme:" not in block:
            extra.append("""popupMenuTheme: PopupMenuThemeData(
        color: Color(0xE8172742),
        surfaceTintColor: Colors.transparent,
        elevation: 18,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: BorderSide(color: Color(0x554B83C5), width: 0.8),
        ),
        textStyle: TextStyle(color: Colors.white, fontSize: 14),
      )""")
        if "drawerTheme:" not in block:
            extra.append("""drawerTheme: DrawerThemeData(
        backgroundColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(28)),
      )""")
        if extra:
            updated = updated[:start] + "\n      " + ",\n      ".join(extra) + "," + updated[start:]
    write_if_changed(p, src, updated, "shared input and category chip styling")

print("UI refresh applied: " + (", ".join(CHANGED) if CHANGED else "no matching source blocks; no files changed"))
