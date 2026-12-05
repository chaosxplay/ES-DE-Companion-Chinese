#!/usr/bin/env python3
"""Apply small, verified source substitutions to the upstream checkout.

Every expected source fragment must occur exactly once. This deliberately fails
closed when upstream changes, so a localization patch cannot silently drift.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "upstream"
TARGET = ROOT / "app/src/main/java/com/esde/companion/ui/main/MainScreen.kt"

replacements = {
    'contentDescription = "Main Menu"': 'contentDescription = stringResource(R.string.main_menu)',
    'contentDescription = "App Drawer"': 'contentDescription = stringResource(R.string.app_drawer)',
}

source = TARGET.read_text(encoding="utf-8")
for old, new in replacements.items():
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one occurrence of {old!r} in {TARGET}, found {count}")
    source = source.replace(old, new)

import_line = "import androidx.compose.ui.res.stringResource"
if import_line not in source:
    anchor = "import androidx.compose.ui.platform.LocalHapticFeedback"
    if source.count(anchor) != 1:
        raise SystemExit("Could not safely locate Compose import section in MainScreen.kt")
    source = source.replace(anchor, anchor + "\n" + import_line + "\n" + "import com.esde.companion.R")

TARGET.write_text(source, encoding="utf-8")
print(f"Applied {len(replacements)} verified localization replacements to {TARGET}")
