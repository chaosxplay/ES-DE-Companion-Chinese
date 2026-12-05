#!/usr/bin/env python3
"""Apply small, verified source substitutions to the upstream checkout.

Every expected source fragment must occur exactly once. This deliberately fails
closed when upstream changes, so a localization patch cannot silently drift.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "upstream"


def replace_once(path: Path, old: str, new: str) -> str:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one occurrence of {old!r} in {path}, found {count}")
    path.write_text(source.replace(old, new), encoding="utf-8")
    return source.replace(old, new)


# Main screen accessibility descriptions.
target = ROOT / "app/src/main/java/com/esde/companion/ui/main/MainScreen.kt"
source = target.read_text(encoding="utf-8")
replacements = {
    'contentDescription = "Main Menu"': 'contentDescription = stringResource(R.string.main_menu)',
    'contentDescription = "App Drawer"': 'contentDescription = stringResource(R.string.app_drawer)',
}
for old, new in replacements.items():
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one occurrence of {old!r} in {target}, found {count}")
    source = source.replace(old, new)
import_line = "import androidx.compose.ui.res.stringResource"
if import_line not in source:
    anchor = "import androidx.compose.ui.platform.LocalHapticFeedback"
    if source.count(anchor) != 1:
        raise SystemExit("Could not safely locate Compose import section in MainScreen.kt")
    source = source.replace(anchor, anchor + "\n" + import_line + "\n" + "import com.esde.companion.R")
target.write_text(source, encoding="utf-8")
print(f"Applied {len(replacements)} verified accessibility replacements")

# Add persistent app-local language override. An empty preference means follow Android.
locale_dir = ROOT / "app/src/main/java/com/esde/companion/ui/locale"
locale_dir.mkdir(parents=True, exist_ok=True)
(locale_dir / "AppLocaleManager.kt").write_text("""package com.esde.companion.ui.locale

import android.content.Context
import android.content.res.Configuration
import java.util.Locale

/**
 * App-local language override. No saved value means use the Android system/app locale.
 * The preference is read synchronously in attachBaseContext so the first frame is correct.
 */
object AppLocaleManager {
    private const val PREFERENCES = "app_language_preferences"
    private const val LANGUAGE_TAG = "language_tag"

    fun selectedLanguageTag(context: Context): String? =
        context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE)
            .getString(LANGUAGE_TAG, null)
            ?.takeIf { it.isNotBlank() }

    fun setLanguageTag(context: Context, languageTag: String?) {
        context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE)
            .edit()
            .putString(LANGUAGE_TAG, languageTag.orEmpty())
            .apply()
    }

    fun wrap(context: Context): Context {
        val languageTag = selectedLanguageTag(context) ?: return context
        val locale = Locale.forLanguageTag(languageTag)
        val configuration = Configuration(context.resources.configuration)
        configuration.setLocale(locale)
        configuration.setLayoutDirection(locale)
        return context.createConfigurationContext(configuration)
    }
}
""", encoding="utf-8")
print("Created AppLocaleManager.kt")

# Apply the saved locale before Activity views and Compose are created.
activity = ROOT / "app/src/main/java/com/esde/companion/ui/MainActivity.kt"
source = activity.read_text(encoding="utf-8")
import_anchor = "import com.esde.companion.ui.theme.LocalIsDarkTheme"
if source.count(import_anchor) != 1:
    raise SystemExit("Could not safely locate MainActivity import anchor")
source = source.replace(import_anchor, import_anchor + "\nimport com.esde.companion.ui.locale.AppLocaleManager")
class_anchor = "class MainActivity : ComponentActivity() {\n    override fun onCreate(savedInstanceState: Bundle?) {"
class_replacement = """class MainActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: android.content.Context) {
        super.attachBaseContext(AppLocaleManager.wrap(newBase))
    }

    override fun onCreate(savedInstanceState: Bundle?) {"""
if source.count(class_anchor) != 1:
    raise SystemExit("Could not safely locate MainActivity class declaration")
activity.write_text(source.replace(class_anchor, class_replacement), encoding="utf-8")
print("Patched MainActivity locale initialization")

# Add the language selector to UI Settings. It stores the override and recreates
# the activity; selecting Follow System clears the override.
ui = ROOT / "app/src/main/java/com/esde/companion/ui/settings/UISettingsContent.kt"
source = ui.read_text(encoding="utf-8")
imports = [
    ("import androidx.activity.compose.rememberLauncherForActivityResult",
     "import android.app.Activity\nimport androidx.activity.compose.rememberLauncherForActivityResult"),
    ("import com.esde.companion.data.retroachievements.retroAchievementsEnabled",
     "import com.esde.companion.R\nimport com.esde.companion.data.retroachievements.retroAchievementsEnabled"),
    ("import com.esde.companion.ui.SegmentedButtonLabel",
     "import com.esde.companion.ui.SegmentedButtonLabel\nimport com.esde.companion.ui.locale.AppLocaleManager"),
]
for old, new in imports:
    if old not in source:
        raise SystemExit(f"Could not safely locate UI settings import anchor: {old}")
    source = source.replace(old, new, 1)
call_anchor = "        ThemePicker(selected = themePreference, onSelected = onThemePreferenceChanged)"
if source.count(call_anchor) != 1:
    raise SystemExit("Could not safely locate ThemePicker in UISettingsContent")
source = source.replace(call_anchor, "        AppLanguagePicker()\n" + call_anchor, 1)
picker = """

@Composable
private fun AppLanguagePicker() {
    val context = LocalContext.current
    val activity = context as? Activity
    var expanded by remember { mutableStateOf(false) }
    val selectedTag = AppLocaleManager.selectedLanguageTag(context)
    val selectedLabel = when (selectedTag) {
        "zh-CN" -> context.getString(R.string.language_simplified_chinese)
        "zh-TW" -> context.getString(R.string.language_traditional_chinese)
        "en" -> context.getString(R.string.language_english)
        else -> context.getString(R.string.language_follow_system)
    }

    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = MaterialTheme.colorScheme.surfaceContainerHigh,
    ) {
        Column {
            Row(
                modifier = Modifier.fillMaxWidth().clickable { expanded = true }.padding(16.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(text = context.getString(R.string.app_language), style = MaterialTheme.typography.bodyLarge)
                    Text(
                        text = context.getString(R.string.app_language_description),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Text(text = selectedLabel, style = MaterialTheme.typography.bodyMedium)
            }
            DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                DropdownMenuItem(
                    text = { Text(context.getString(R.string.language_follow_system)) },
                    onClick = {
                        AppLocaleManager.setLanguageTag(context, null)
                        expanded = false
                        activity?.recreate()
                    },
                )
                DropdownMenuItem(
                    text = { Text(context.getString(R.string.language_simplified_chinese)) },
                    onClick = {
                        AppLocaleManager.setLanguageTag(context, "zh-CN")
                        expanded = false
                        activity?.recreate()
                    },
                )
                DropdownMenuItem(
                    text = { Text(context.getString(R.string.language_traditional_chinese)) },
                    onClick = {
                        AppLocaleManager.setLanguageTag(context, "zh-TW")
                        expanded = false
                        activity?.recreate()
                    },
                )
                DropdownMenuItem(
                    text = { Text(context.getString(R.string.language_english)) },
                    onClick = {
                        AppLocaleManager.setLanguageTag(context, "en")
                        expanded = false
                        activity?.recreate()
                    },
                )
            }
        }
    }
}
"""
# Place immediately before the first top-level helper comment following UISettingsContent.
marker = "\n/** Bundles [GameLaunchOverrideSetting]"
if source.count(marker) != 1:
    raise SystemExit("Could not safely locate insertion point for AppLanguagePicker")
source = source.replace(marker, picker + marker, 1)
ui.write_text(source, encoding="utf-8")
print("Added in-app language picker to UI Settings")

# Declare supported locales for Android 13+ language settings integration.
manifest = ROOT / "app/src/main/AndroidManifest.xml"
source = manifest.read_text(encoding="utf-8")
app_anchor = '    <application\n        android:name=".CompanionApplication"'
if source.count(app_anchor) != 1:
    raise SystemExit("Could not safely locate application tag in AndroidManifest.xml")
source = source.replace(
    app_anchor,
    '    <application\n        android:localeConfig="@xml/locales_config"\n        android:name=".CompanionApplication"',
    1,
)
manifest.write_text(source, encoding="utf-8")
locale_config = ROOT / "app/src/main/res/xml/locales_config.xml"
locale_config.write_text("""<?xml version="1.0" encoding="utf-8"?>
<locale-config xmlns:android="http://schemas.android.com/apk/res/android">
    <locale android:name="en" />
    <locale android:name="zh-CN" />
    <locale android:name="zh-TW" />
</locale-config>
""", encoding="utf-8")
print("Registered supported app locales in AndroidManifest")

print("All verified locale patches applied")
