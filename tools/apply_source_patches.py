#!/usr/bin/env python3
"""Apply small, verified source substitutions to the upstream checkout.

Every expected source fragment must occur exactly once. This deliberately fails
closed when upstream changes, so a localization patch cannot silently drift.
"""
from pathlib import Path
import re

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


# Translate the most visible UI Settings labels.
ui_path = ROOT / "app/src/main/java/com/esde/companion/ui/settings/UISettingsContent.kt"
ui_source = ui_path.read_text(encoding="utf-8")
ui_import = "import androidx.compose.ui.res.stringResource"
if ui_import not in ui_source:
    anchor = "import androidx.compose.ui.platform.LocalLifecycleOwner"
    if ui_source.count(anchor) != 1:
        raise SystemExit("Could not safely locate UI settings Compose import section")
    ui_source = ui_source.replace(anchor, anchor + "\n" + ui_import, 1)
ui_replacements = {
    '"Screensaver Screen Behavior"': 'stringResource(R.string.screensaver_screen_behavior)',
    '"Game Playing Screen Behavior"': 'stringResource(R.string.game_playing_screen_behavior)',
    '"Manage Systems & Games"': 'stringResource(R.string.manage_systems_games)',
    '"Close App on Game End"': 'stringResource(R.string.close_app_on_game_end)',
    '"Force-stop the launched app once the game ends (Thor devices only)"': 'stringResource(R.string.force_stop_app_on_game_end)',
    '"Launch App on Game Start"': 'stringResource(R.string.launch_app_on_game_start)',
    '"Launch an app automatically when a game starts"': 'stringResource(R.string.launch_app_automatically)',
    '"Launch App On"': 'stringResource(R.string.launch_app_on)',
    '"Overlay Opacity"': 'stringResource(R.string.overlay_opacity)',
    '"Floating Action Buttons"': 'stringResource(R.string.floating_action_buttons)',
    '"Top Left"': 'stringResource(R.string.top_left)',
    '"Top Right"': 'stringResource(R.string.top_right)',
    '"Bottom Left"': 'stringResource(R.string.bottom_left)',
    '"Bottom Right"': 'stringResource(R.string.bottom_right)',
    '"Select App"': 'stringResource(R.string.select_app)',
    '"Bluetooth permission needed to show Bluetooth status."': 'stringResource(R.string.bluetooth_permission_needed)',
    '"Grant Permission"': 'stringResource(R.string.grant_permission)',
}
for old, new in ui_replacements.items():
    count = ui_source.count(old)
    if count == 0:
        raise SystemExit(f"Expected UI settings text {old!r} was not found")
    ui_source = ui_source.replace(old, new)
ui_path.write_text(ui_source, encoding="utf-8")
print(f"Localized {len(ui_replacements)} UI Settings labels")

# Translate onboarding headings, actions and validation/status messages.
onboarding_path = ROOT / "app/src/main/java/com/esde/companion/ui/onboarding/OnboardingScreen.kt"
onboarding_source = onboarding_path.read_text(encoding="utf-8")
onboarding_import = "import androidx.compose.ui.res.stringResource"
if onboarding_import not in onboarding_source:
    anchor = "import androidx.compose.ui.platform.LocalLifecycleOwner"
    if onboarding_source.count(anchor) != 1:
        raise SystemExit("Could not safely locate onboarding Compose import section")
    onboarding_source = onboarding_source.replace(anchor, anchor + "\n" + onboarding_import, 1)
onboarding_import_r = "import com.esde.companion.R"
if onboarding_import_r not in onboarding_source:
    anchor = "import com.esde.companion.domain.model.MediaFolderValidation"
    if onboarding_source.count(anchor) != 1:
        raise SystemExit("Could not safely locate onboarding app import section")
    onboarding_source = onboarding_source.replace(anchor, anchor + "\n" + onboarding_import_r, 1)
onboarding_replacements = {
    '"ES-DE Companion Setup"': 'stringResource(R.string.onboarding_title)',
    '"Access granted."': 'stringResource(R.string.access_granted)',
    '"Grant access"': 'stringResource(R.string.grant_access)',
    '"Found settings/es_settings.xml - this looks right."': 'stringResource(R.string.esde_settings_file_found)',
    '"This folder doesn\'t exist. Choose the correct folder."': 'stringResource(R.string.folder_not_found_choose_correct)',
    '"Checking ES-DE\'s installation..."': 'stringResource(R.string.checking_esde_installation)',
    '"Choose different folder"': 'stringResource(R.string.choose_different_folder)',
    '"Folder found."': 'stringResource(R.string.folder_found)',
    '"Delete these files"': 'stringResource(R.string.delete_these_files)',
    '"Deleted."': 'stringResource(R.string.deleted)',
    '"Confirmed - these settings are enabled correctly."': 'stringResource(R.string.settings_confirmed_enabled)',
    '"es_log.txt not found - check the folder you selected, then go back and fix it."': 'stringResource(R.string.es_log_not_found)',
    '"Working! ES-DE activity detected."': 'stringResource(R.string.esde_activity_detected)',
    '"Waiting for activity - browse a system or game in ES-DE now."': 'stringResource(R.string.waiting_for_esde_activity)',
    '"Back"': 'stringResource(R.string.back)',
}
for old, new in onboarding_replacements.items():
    count = onboarding_source.count(old)
    if count == 0:
        raise SystemExit(f"Expected onboarding text {old!r} was not found")
    onboarding_source = onboarding_source.replace(old, new)
onboarding_path.write_text(onboarding_source, encoding="utf-8")
print(f"Localized {len(onboarding_replacements)} onboarding labels")

print("All verified locale patches applied")


# Extend localization across the remaining high-traffic settings categories.
# These substitutions are limited to visible Compose labels and descriptions.
settings_patches = {
    "ui/settings/OtherSettingsContent.kt": {
        "Check for Updates": "other_check_for_updates",
        "Update available": "other_update_available",
        "Up to date": "other_up_to_date",
        "Check failed": "other_check_failed",
        "Close Companion App on ES-DE Quit": "other_close_companion_on_quit",
        "Close ES-DE Companion when ES-DE quits": "other_close_companion_description",
        "Launch ES-DE on Companion App Start": "other_launch_esde_on_start",
        "Launch ES-DE on the other display when Companion App starts": "other_launch_esde_description",
        "Debug Logging": "other_debug_logging",
        "Write a debug log to help diagnose reported issues": "other_debug_logging_description",
    },
    "ui/settings/ThorSettingsContent.kt": {
        "Lid Wake Guard": "thor_lid_wake_guard",
        "Re-lock the screen if a stray button press wakes it while the lid is closed": "thor_lid_wake_guard_description",
        "Accessibility service not granted - required to lock the screen": "thor_accessibility_lock_required",
        "Checking sensor…": "thor_checking_sensor",
        "No Hall sensor found on this device": "thor_no_hall_sensor",
        "Auto FPS Mode": "thor_auto_fps",
        "Boost the top screen to 120Hz automatically for selected apps": "thor_auto_fps_description",
        "Accessibility service not granted - required to detect the foreground app": "thor_accessibility_foreground_required",
        "Privileged settings service not found on this firmware - Auto FPS Mode is unavailable": "thor_auto_fps_unavailable",
        "Task Killer": "thor_task_killer",
        "Hold BACK to force-quit": "thor_hold_back_force_quit",
        "Accessibility service not granted - required to detect the BACK button": "thor_accessibility_back_required",
        "Privileged settings service not found on this firmware - Task Killer is unavailable": "thor_task_killer_unavailable",
        "Force-Quit Target": "thor_force_quit_target",
        "Volume Control": "thor_volume_control",
        "Customize the volume button behavior": "thor_volume_control_description",
        "Accessibility service not granted - required to intercept the volume buttons": "thor_accessibility_volume_required",
        "Privileged settings service not found on this firmware - Volume Control is unavailable": "thor_volume_unavailable",
        "This firmware doesn't expose a bottom-screen volume setting": "thor_bottom_volume_unavailable",
        "Volume buttons use standard system behavior.": "thor_volume_standard",
        "Volume buttons control both screens together.": "thor_volume_linked",
        "Volume buttons control the screen currently in focus.": "thor_volume_follow_focus",
        "Choose Trigger Apps": "thor_choose_trigger_apps",
        "Choose Excluded Apps": "thor_choose_excluded_apps",
        "Grant": "grant_permission_short",
    },
    "ui/settings/BackupRestoreSettingContent.kt": {
        "Backup & Restore": "backup_restore_title",
        "Export every setting on this device to a file, or restore from a previously exported file.": "backup_restore_description",
        "Export Backup": "backup_export",
        "Restore Backup": "backup_restore",
        "Restore Backup?": "backup_restore_confirm_title",
        "This overwrites every current setting with the contents of the selected file.": "backup_restore_warning",
        "Restore": "restore",
        "Cancel": "cancel",
    },
    "ui/settings/WidgetsSettingsContent.kt": {
        "Edit Widgets": "widgets_edit_title",
        "Add, move, and resize widgets on the main screen": "widgets_edit_description",
    },
    "ui/settings/SoundSettingsContent.kt": {
        "Play while browsing systems": "sound_play_browsing_systems",
        "Play while browsing games": "sound_play_browsing_games",
        "Play during screensaver": "sound_play_screensaver",
        "Background Music": "sound_background_music",
        "Enable background music": "sound_enable_background_music",
        "Volume During Video Playback": "sound_volume_video",
    },
}

for relative, translations in settings_patches.items():
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    if relative == "ui/settings/ThorSettingsContent.kt":
        source = source.replace("private fun calibrationStatusText(", "@Composable\nprivate fun calibrationStatusText(")
        dynamic_old = '"Sensor calibrated (${calibration.sensorName})"'
        if dynamic_old in source:
            source = source.replace(dynamic_old, "stringResource(R.string.thor_sensor_calibrated, calibration.sensorName)")
    if relative == "ui/settings/OtherSettingsContent.kt":
        source = source.replace("private fun UpdateCheckResult.statusText(): String =", "@Composable\nprivate fun UpdateCheckResult.statusText(): String =")
    for literal, resource_name in translations.items():
        old = '"' + literal + '"'
        count = source.count(old)
        if count == 0:
            # Dynamic strings and values not rendered as literals are intentionally
            # excluded from this first safe pass.
            continue
        source = source.replace(old, f"stringResource(R.string.{resource_name})")
    path.write_text(source, encoding="utf-8")
    print(f"Localized settings file: {relative}")



# App Drawer, folder management, dock menus, and launcher preferences.
# Keep these patches scoped to visible Compose strings; app labels and metadata
# supplied by Android remain untouched and are not translated.
drawer_patches = {
    "ui/drawer/AppDrawer.kt": {
        "New folder": "drawer_new_folder",
        "Rename folder": "drawer_rename_folder",
        "Launch on this screen": "drawer_launch_this_screen",
        "Launch on other screen": "drawer_launch_other_screen",
        "App Info": "drawer_app_info",
        "Remove from Folder": "drawer_remove_from_folder",
        "Add to Folder": "drawer_add_to_folder",
        "Unhide App": "drawer_unhide_app",
        "Hide App": "drawer_hide_app",
        "Add to folder": "drawer_add_to_folder_title",
        "Cancel": "cancel",
        "New Folder": "drawer_new_folder_title",
        "Folder name": "drawer_folder_name",
    },
    "ui/drawer/AppDrawerHeader.kt": {
        "Search apps...": "drawer_search_apps",
        "Clear Search": "drawer_clear_search",
        "Android Settings": "drawer_android_settings",
        "App Settings": "drawer_app_settings",
    },
    "ui/dock/AppDock.kt": {
        "Add app to dock": "dock_add_app_accessibility",
        "Launch on this screen": "drawer_launch_this_screen",
        "Launch on other screen": "drawer_launch_other_screen",
        "App Info": "drawer_app_info",
        "Move Left": "dock_move_left",
        "Move Right": "dock_move_right",
        "Remove from Dock": "dock_remove_app",
        "Add app to dock": "dock_add_app_title",
        "Cancel": "cancel",
    },
    "ui/settings/AppDrawerSettingsContent.kt": {
        "Show Search Bar": "drawer_show_search_bar",
        "Search bar and settings shortcuts at the top of the app drawer": "drawer_search_bar_description",
        "Sort folders on top of apps": "drawer_sort_folders_top",
        "Group folders ahead of ungrouped apps instead of sorting them in alphabetically": "drawer_sort_folders_description",
        "Enable Dock": "dock_enable",
        "A row of pinned apps at the bottom of the main screen": "dock_description",
        "Maximum dock apps": "dock_max_apps",
        "Dock size": "dock_size",
        "Manage Apps": "drawer_manage_apps",
        "Choose which apps appear in the App Drawer": "drawer_manage_apps_description",
        "Grid columns": "drawer_grid_columns",
    },
}

for relative, translations in drawer_patches.items():
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    for literal, resource_name in translations.items():
        old = '"' + literal + '"'
        if old not in source:
            continue
        source = source.replace(old, f"stringResource(R.string.{resource_name})")
    if relative == "ui/settings/AppDrawerSettingsContent.kt":
        source = source.replace(
            'Text(text = "$maxApps apps", style = MaterialTheme.typography.bodyMedium)',
            'Text(text = stringResource(R.string.dock_app_count, maxApps), style = MaterialTheme.typography.bodyMedium)',
        )
        source = source.replace(
            'Text(text = "$columns columns", style = MaterialTheme.typography.bodyMedium)',
            'Text(text = stringResource(R.string.drawer_column_count, columns), style = MaterialTheme.typography.bodyMedium)',
        )
        source = source.replace(
            'label = { SegmentedButtonLabel(entry.label) },',
            '''label = {
                            SegmentedButtonLabel(stringResource(when (entry) {
                                DockSize.Small -> R.string.size_small
                                DockSize.Medium -> R.string.size_medium
                                DockSize.Large -> R.string.size_large
                            }))
                        },''',
        )
        old_label = '''// Presentation-only label, same reasoning as ThemePreference.label above.
private val DockSize.label: String
    get() =
        when (this) {
            DockSize.Small -> "Small"
            DockSize.Medium -> "Medium"
            DockSize.Large -> "Large"
        }

'''
        source = source.replace(old_label, "")
    path.write_text(source, encoding="utf-8")
    print(f"Localized drawer/dock file: {relative}")


# Secondary settings, RetroAchievements, guide management, and app-level dialogs.
secondary_patches = {
    "ui/settings/GameGuidesSettingsContent.kt": {
        "Add Guide": "guides_add_guide",
        "Load game manual on game start when no guide is available": "guides_load_manual_on_start",
        "Update on Screensaver": "guides_update_screensaver",
        "Downloaded Guides": "guides_downloaded",
        "Clear Storage": "guides_clear_storage",
        "Clear all downloaded guides?": "guides_clear_confirm_title",
        "This removes every guide saved for offline reading, across all games. This can't be undone.": "guides_clear_confirm_message",
        "Clear All": "guides_clear_all",
        "Cancel": "cancel",
    },
    "ui/settings/RetroAchievementsSettingsContent.kt": {
        "Update on Screensaver": "ra_update_screensaver",
        "Sign Out": "ra_sign_out",
        "Username": "ra_username",
        "Web API Key": "ra_web_api_key",
        "Connect": "ra_connect",
        "Get API Key": "ra_get_api_key",
        "Hide Web API Key": "ra_hide_api_key",
        "Show Web API Key": "ra_show_api_key",
    },
    "ui/settings/SetupSettingsContent.kt": {
        "ES-DE folder": "setup_esde_folder",
        "Media folder": "setup_media_folder",
        "Custom System Images Folder": "setup_custom_system_images_folder",
        "Custom Logos Folder": "setup_custom_logos_folder",
        "Custom Music Folder": "setup_custom_music_folder",
        "Change folder": "setup_change_folder",
        "Clear folder": "setup_clear_folder",
        "Choose folder": "setup_choose_folder",
    },
    "ui/main/LongPressSettingsMenu.kt": {
        "Back": "back",
        "Really Quit?": "quit_confirm_title",
        "Yes": "yes",
        "No": "no",
    },
    "ui/SystemStatusFabContent.kt": {
        "Allow": "bluetooth_allow",
        "Not Now": "bluetooth_not_now",
        "Allow Bluetooth access?": "bluetooth_permission_title",
        "Bluetooth access is required to check whether Bluetooth is enabled and show its current status.": "bluetooth_permission_explanation",
    },
}
for relative, translations in secondary_patches.items():
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    for literal, resource_name in translations.items():
        old = '"' + literal + '"'
        if old in source:
            source = source.replace(old, f"stringResource(R.string.{resource_name})")
    path.write_text(source, encoding="utf-8")
    print(f"Localized secondary UI file: {relative}")


# Widget editor, game-guide browsing/reading, and RetroAchievements screens.
content_patches = {
    "ui/widgets/edit/WidgetTypeDialogs.kt": {
        "Add Widget": "widget_add",
        "Cancel": "cancel",
        "Configure Widget": "widget_configure",
        "Done": "done",
    },
    "ui/widgets/edit/EditWidgetsOverlay.kt": {
        "No widgets yet - open options to add one": "widget_empty_state",
        "Widget options": "widget_options",
        "Add Widget": "widget_add",
        "Configure Widget": "widget_configure",
        "Move Forwards": "widget_move_forward",
        "Move Backwards": "widget_move_backward",
        "Remove Widget": "widget_remove",
        "Done": "done",
    },
    "ui/widgets/edit/WidgetImageConfigControls.kt": {
        "Image": "widget_image",
        "Image Scaling": "widget_image_scaling",
        "Pan & Zoom": "widget_pan_zoom",
        "Fallback Artwork": "widget_fallback_artwork",
    },
    "ui/gameguides/GameGuideLibraryScreen.kt": {
        "Add a guide": "guides_add_accessibility",
        "Import": "guides_import",
        "Close": "close",
        "Guides": "guides_title",
        "Game Manual": "guides_game_manual",
        "Delete": "delete",
        "Delete this guide?": "guides_delete_confirm_title",
        "Cancel": "cancel",
    },
    "ui/gameguides/GameGuideViewerHeader.kt": {
        "Previous page": "guide_previous_page",
        "Next page": "guide_next_page",
        "Find in guide": "guide_find",
        "Table of contents": "guide_table_of_contents",
        "Smaller text": "guide_smaller_text",
        "Larger text": "guide_larger_text",
        "Close": "close",
        "More options": "more_options",
        "Reflow text": "guide_reflow_text",
        "Monospace font": "guide_monospace_font",
        "Next match": "guide_next_match",
    },
    "ui/gameguides/GameGuidesBrowserScreen.kt": {
        "Back": "back",
        "Reload": "reload",
        "Close": "close",
        "Download": "download",
        "Cancel": "cancel",
        "Downloading guide": "guides_downloading",
    },
    "ui/retroachievements/RetroAchievementsScreen.kt": {
        "Achievements": "ra_achievements",
        "Close": "close",
        "Achievement options": "ra_achievement_options",
        "Change Game": "ra_change_game",
        "Supported Hashes": "ra_supported_hashes",
        "Refresh": "refresh",
    },
    "ui/retroachievements/RetroAchievementsGameCorrectionDialog.kt": {
        "Select the correct game": "ra_select_correct_game",
        "Search": "search",
        "Cancel": "cancel",
    },
}
for relative, translations in content_patches.items():
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    for literal, resource_name in translations.items():
        old = '"' + literal + '"'
        if old in source:
            source = source.replace(old, f"stringResource(R.string.{resource_name})")
    if relative == "ui/widgets/edit/WidgetImageConfigControls.kt":
        source = source.replace(
            'Text(if (current.path.isNotBlank()) "Change Image" else "Choose Image")',
            'Text(stringResource(if (current.path.isNotBlank()) R.string.widget_change_image else R.string.widget_choose_image))',
        )
    path.write_text(source, encoding="utf-8")
    print(f"Localized content screen: {relative}")


# Fine-grained widget configuration controls and remaining achievement dialogs.
widget_control_patches = {
    "ui/widgets/edit/WidgetTextConfigControls.kt": {
        "Text Color": "widget_text_color",
        "Background Color": "widget_background_color",
        "Mode": "widget_mode",
        "No Rating Behavior": "widget_no_rating_behavior",
        "Star Fill Color": "widget_star_fill_color",
        "Star Outline Color": "widget_star_outline_color",
    },
    "ui/widgets/edit/WidgetVideoConfigControls.kt": {
        "Audio": "widget_audio",
        "Loop": "widget_loop",
        "Letterbox Bars": "widget_letterbox_bars",
        "Render Above UI": "widget_render_above_ui",
    },
    "ui/widgets/edit/WidgetTransitionConfigControls.kt": {
        "Image Transitions": "widget_image_transitions",
        "Logo Transitions": "widget_logo_transitions",
        "Logo Glint": "widget_logo_glint",
    },
    "ui/widgets/edit/WidgetColorConfig.kt": {
        "Color": "widget_color",
        "Hex code": "widget_hex_code",
        "Enter a 6-digit hex code, e.g. 3A7BD5": "widget_invalid_hex",
    },
    "ui/widgets/edit/WidgetCornerRadiusConfig.kt": {
        "Rounded Corners": "widget_rounded_corners",
    },
    "ui/gameguides/GameGuideImageViewerScreen.kt": {
        "Exit": "exit",
    },
    "ui/retroachievements/RetroAchievementsSystemGamesScreen.kt": {
        "Close": "close",
        "Search games": "ra_search_games",
        "Clear Search": "drawer_clear_search",
        "Achievements": "ra_achievements",
        "Refresh": "refresh",
        "Back": "back",
    },
    "ui/retroachievements/RetroAchievementsHashSupportDialog.kt": {
        "Supported Game Hashes": "ra_supported_game_hashes",
        "Close": "close",
        "None on file.": "ra_none_on_file",
        "Matches this game's hash": "ra_matches_game_hash",
    },
    "ui/retroachievements/RetroAchievementsLeaderboardContent.kt": {
        "Matched by ROM hash - tap to view supported hashes": "ra_matched_rom_hash",
        "Matched by title, not verified by ROM hash - tap to view supported hashes": "ra_matched_title_unverified",
    },
}
for relative, translations in widget_control_patches.items():
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    for literal, resource_name in translations.items():
        old = '"' + literal + '"'
        if old in source:
            source = source.replace(old, f"stringResource(R.string.{resource_name})")
    if relative == "ui/widgets/edit/WidgetTextConfigControls.kt":
        dynamic_old = '"Text Size: $' + '{current.fontSizeSp.roundToInt()}sp"'
        if dynamic_old in source:
            source = source.replace(dynamic_old, "stringResource(R.string.widget_text_size, current.fontSizeSp.roundToInt())")
    path.write_text(source, encoding="utf-8")
    print(f"Localized widget/achievement control: {relative}")


# Localize enum-backed settings category names/descriptions and widget catalog labels.
category_path = ROOT / "app/src/main/java/com/esde/companion/ui/settings/SettingsCategory.kt"
source = category_path.read_text(encoding="utf-8")
for anchor, addition in [
    ("import androidx.compose.ui.graphics.vector.ImageVector",
     "import androidx.compose.runtime.Composable\nimport androidx.compose.ui.res.stringResource\nimport com.esde.companion.R\nimport androidx.compose.ui.graphics.vector.ImageVector"),
]:
    if "import androidx.compose.ui.res.stringResource" not in source:
        if source.count(anchor) != 1:
            raise SystemExit("Could not locate SettingsCategory import anchor")
        source = source.replace(anchor, addition, 1)
source += """

@Composable
internal fun SettingsCategory.localizedTitle(): String = stringResource(
    when (this) {
        SettingsCategory.Widgets -> R.string.widgets_edit_title
        SettingsCategory.UI -> R.string.category_ui_title
        SettingsCategory.AppDrawer -> R.string.category_drawer_title
        SettingsCategory.GameGuides -> R.string.category_guides_title
        SettingsCategory.RetroAchievements -> R.string.category_ra_title
        SettingsCategory.Sound -> R.string.sound_background_music
        SettingsCategory.Other -> R.string.category_other_title
        SettingsCategory.Setup -> R.string.category_setup_title
        SettingsCategory.Thor -> R.string.category_thor_title
    }
)

@Composable
internal fun SettingsCategory.localizedDescription(): String = stringResource(
    when (this) {
        SettingsCategory.Widgets -> R.string.widgets_edit_description
        SettingsCategory.UI -> R.string.category_ui_description
        SettingsCategory.AppDrawer -> R.string.category_drawer_description
        SettingsCategory.GameGuides -> R.string.category_guides_description
        SettingsCategory.RetroAchievements -> R.string.category_ra_description
        SettingsCategory.Sound -> R.string.category_sound_description
        SettingsCategory.Other -> R.string.category_other_description
        SettingsCategory.Setup -> R.string.category_setup_description
        SettingsCategory.Thor -> R.string.category_thor_description
    }
)
"""
category_path.write_text(source, encoding="utf-8")

shared_path = ROOT / "app/src/main/java/com/esde/companion/ui/settings/SettingsShared.kt"
source = shared_path.read_text(encoding="utf-8")
source = source.replace("text = category.title", "text = category.localizedTitle()")
source = source.replace("text = category.description", "text = category.localizedDescription()")
shared_path.write_text(source, encoding="utf-8")

menu_path = ROOT / "app/src/main/java/com/esde/companion/ui/main/LongPressSettingsMenu.kt"
source = menu_path.read_text(encoding="utf-8")
import_line = "import androidx.compose.ui.res.stringResource"
if import_line not in source:
    package_match = re.search(r"(?m)^package [^\n]+\n", source)
    if package_match is None:
        raise SystemExit("Could not locate LongPressSettingsMenu package declaration")
    insert_at = package_match.end()
    source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
menu_labels = {
    '"Main Menu"': "stringResource(R.string.main_menu)",
    "current.category.localizedTitle()": "current.category.title",
    '"Manage Apps"': "stringResource(R.string.drawer_manage_apps)",
    '"Trigger Apps"': "stringResource(R.string.thor_choose_trigger_apps)",
    '"Excluded Apps"': "stringResource(R.string.thor_choose_excluded_apps)",
    '"Launch App on Game Start"': "stringResource(R.string.launch_app_on_game_start)",
    '"Downloaded Guides"': "stringResource(R.string.guides_downloaded)",
    '"Add Guide"': "stringResource(R.string.guides_add_guide)",
    '"Edit Widgets"': "stringResource(R.string.widgets_edit_title)",
}
for old, new in menu_labels.items():
    source = source.replace(old, new)
menu_path.write_text(source, encoding="utf-8")

widget_type_path = ROOT / "app/src/main/java/com/esde/companion/ui/widgets/edit/WidgetTypeDialogs.kt"
source = widget_type_path.read_text(encoding="utf-8")
import_line = "import androidx.compose.ui.res.stringResource"
if import_line not in source:
    package_match = re.search(r"(?m)^package [^\n]+\n", source)
    if package_match is None:
        raise SystemExit("Could not locate WidgetTypeDialogs package declaration")
    insert_at = package_match.end()
    extra_import = "" if "import androidx.compose.runtime.Composable" in source else "import androidx.compose.runtime.Composable\n"
    source = source[:insert_at] + "\n" + extra_import + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
start = source.index("internal fun WidgetType.label(): String =")
end = source.index("/**\n * Simple list picker", start)
localized = """@Composable
internal fun WidgetType.localizedLabel(): String =
    when (this) {
        is WidgetType.SystemLogo -> stringResource(R.string.widget_system_logo)
        is WidgetType.SystemImage -> stringResource(R.string.widget_system_image)
        is WidgetType.SystemMedia -> when (mediaType) {
            MediaType.FanArt -> stringResource(R.string.widget_random_game_fanart)
            MediaType.Screenshots -> stringResource(R.string.widget_random_game_screenshot)
            else -> stringResource(R.string.widget_system_media, mediaType.name)
        }
        is WidgetType.GameMedia -> when (mediaType) {
            MediaType.Marquees -> stringResource(R.string.widget_marquee)
            MediaType.Covers -> stringResource(R.string.widget_box_cover)
            MediaType.ThreeDBoxes -> stringResource(R.string.widget_3d_box)
            MediaType.MixImages -> stringResource(R.string.widget_mix_image)
            MediaType.Screenshots -> stringResource(R.string.widget_screenshot)
            MediaType.FanArt -> stringResource(R.string.widget_fan_art)
            MediaType.TitleScreens -> stringResource(R.string.widget_title_screen)
            MediaType.BackCovers -> stringResource(R.string.widget_back_cover)
            MediaType.PhysicalMedia -> stringResource(R.string.widget_physical_media)
            else -> stringResource(R.string.widget_game_media, mediaType.name)
        }
        is WidgetType.CustomImage -> stringResource(R.string.widget_custom_image)
        is WidgetType.ColorBackground -> stringResource(R.string.widget_color_background)
        is WidgetType.GameDescription -> stringResource(R.string.widget_description)
        is WidgetType.Rating -> stringResource(R.string.widget_rating)
        is WidgetType.Video -> stringResource(R.string.widget_video)
        is WidgetType.AchievementSummary -> stringResource(R.string.ra_achievements)
        is WidgetType.PlaytimeStats -> stringResource(R.string.widget_time_to_beat)
    }

"""
source = source[:start] + localized + source[end:]
source = source.replace("widgetType.label()", "widgetType.localizedLabel()")
widget_type_path.write_text(source, encoding="utf-8")

overlay_path = ROOT / "app/src/main/java/com/esde/companion/ui/widgets/edit/EditWidgetsOverlay.kt"
source = overlay_path.read_text(encoding="utf-8").replace("widget.widgetType.label()", "widget.widgetType.localizedLabel()")
overlay_path.write_text(source, encoding="utf-8")
print("Localized settings category titles and widget catalog labels")


# Setup folder permission and validation feedback. These status helpers are
# Compose-localized because they are rendered directly by the settings screen.
setup_path = ROOT / "app/src/main/java/com/esde/companion/ui/settings/SetupSettingsContent.kt"
source = setup_path.read_text(encoding="utf-8")
source = source.replace(
    '''Text(
                "All files access isn't currently granted - folder changes below " +
                    "may not take effect until it's re-enabled in system Settings.",
            )''',
    'Text(stringResource(R.string.setup_storage_permission_warning))',
)
source = source.replace('text = path ?: "Not set"', 'text = path ?: stringResource(R.string.not_set)')
source = source.replace(
    "private fun LogFolderValidation?.toStatusText(): String =",
    "@Composable\nprivate fun LogFolderValidation?.toStatusText(): String =",
)
source = source.replace(
    "private fun MediaFolderValidation?.toStatusText(): String =",
    "@Composable\nprivate fun MediaFolderValidation?.toStatusText(): String =",
)
source = source.replace('is LogFolderValidation.FolderNotFound -> "Folder not found"', 'is LogFolderValidation.FolderNotFound -> stringResource(R.string.setup_folder_not_found)')
source = source.replace('"settings/es_settings.xml found"', 'stringResource(R.string.setup_es_settings_found)')
source = source.replace('"Folder found, but appears to be the incorrect folder"', 'stringResource(R.string.setup_incorrect_folder)')
source = source.replace('is MediaFolderValidation.FolderNotFound -> "Folder not found"', 'is MediaFolderValidation.FolderNotFound -> stringResource(R.string.setup_folder_not_found)')
source = source.replace('is MediaFolderValidation.FolderFound -> "Folder found"', 'is MediaFolderValidation.FolderFound -> stringResource(R.string.setup_folder_found)')
setup_path.write_text(source, encoding="utf-8")
print("Localized setup permission and folder validation feedback")


# Remaining onboarding instructions and dynamic setup descriptions.
onboarding_path = ROOT / "app/src/main/java/com/esde/companion/ui/onboarding/OnboardingScreen.kt"
source = onboarding_path.read_text(encoding="utf-8")
simple_onboarding = {
    'title = "Storage access"': 'title = stringResource(R.string.onboarding_storage_access)',
    'title = "ES-DE folder"': 'title = stringResource(R.string.onboarding_esde_folder)',
    'title = "Media folder"': 'title = stringResource(R.string.setup_media_folder)',
    'title = "Leftover script files"': 'title = stringResource(R.string.onboarding_leftover_scripts)',
    'title = "ES-DE settings"': 'title = stringResource(R.string.onboarding_esde_settings)',
    'title = "Confirm it\'s working"': 'title = stringResource(R.string.onboarding_confirm_working)',
    'Text("Access granted.")': 'Text(stringResource(R.string.access_granted))',
    'Text("Grant access")': 'Text(stringResource(R.string.grant_access))',
    'Text("Found settings/es_settings.xml - this looks right.")': 'Text(stringResource(R.string.esde_settings_file_found))',
    'Text("Checking ES-DE\'s installation...")': 'Text(stringResource(R.string.checking_esde_installation))',
    'Text("Choose different folder")': 'Text(stringResource(R.string.choose_different_folder))',
    'Text("Folder found.")': 'Text(stringResource(R.string.folder_found))',
    'Text("Delete these files")': 'Text(stringResource(R.string.delete_these_files))',
    'Text("Deleted.")': 'Text(stringResource(R.string.deleted))',
    'Text("Confirmed - these settings are enabled correctly.")': 'Text(stringResource(R.string.settings_confirmed_enabled))',
    'Text("Back")': 'Text(stringResource(R.string.back))',
}
for old, new in simple_onboarding.items():
    source = source.replace(old, new)

source = source.replace(
    '''description =
            "ES-DE Companion reads ES-DE's log file and media folder directly " +
                "from storage. Grant \\"All files access\\" to continue.",''',
    'description = stringResource(R.string.onboarding_storage_description),',
)
source = source.replace(
    'description = "Select the ES-DE folder ES-DE itself is configured to use.\\nCurrently: $path",',
    'description = stringResource(R.string.onboarding_esde_folder_description, path),',
)
source = source.replace(
    '''"This folder exists, but settings/es_settings.xml wasn't found inside it - " +
                        "it appears to be the incorrect folder. Choose the correct one to continue."''',
    'stringResource(R.string.onboarding_incorrect_esde_folder)',
)
source = source.replace(
    '"This folder doesn\'t exist. Choose the correct folder."',
    'stringResource(R.string.folder_not_found_choose_correct)',
)
source = source.replace(
    'description = "ES-DE\'s downloaded_media folder, used to show game artwork.\\nCurrently: $path",',
    'description = stringResource(R.string.onboarding_media_folder_description, path),',
)
source = source.replace(
    '"ES-DE\'s settings point at this path, but it doesn\'t exist - choose the correct folder."',
    'stringResource(R.string.onboarding_media_folder_missing)',
)
dynamic_count = '"Found $' + '{scriptFiles.size} leftover script file(s) from an older " +'
source = source.replace(
    '''description =
            ''' + dynamic_count + '''
                "version of ES-DE Companion. These are no longer required - removing them " +
                "will lead to improved performance.",''',
    'description = stringResource(R.string.onboarding_legacy_scripts_description, scriptFiles.size),',
)
source = source.replace(
    '''description =
            "ES-DE Companion needs a few settings enabled in ES-DE itself: " +
                "Main Menu > Other Settings >",''',
    'description = stringResource(R.string.onboarding_event_settings_description),',
)
for old, new in {
    'Text("- \\\\"Enable Custom Event Scripts\\\\"")': 'Text(stringResource(R.string.onboarding_enable_custom_scripts))',
    'Text("- \\\\"Browsing Custom Event Scripts\\\\"")': 'Text(stringResource(R.string.onboarding_enable_browsing_scripts))',
    'Text("- \\\\"Debug Mode\\\\"")': 'Text(stringResource(R.string.onboarding_enable_debug_mode))',
}.items():
    source = source.replace(old, new)
source = source.replace(
    '''"Make these changes in ES-DE, then navigate back out of the settings menu - " +
                    "this will be detected automatically."''',
    'stringResource(R.string.onboarding_event_settings_followup)',
)
source = source.replace(
    '''"Warning: \\\\"DebugSkipInputLogging\\\\" is enabled in es_settings.xml. ES-DE " +
                    "Companion won't be able to detect which direction you're navigating, so " +
                    "slide animations won't work correctly. This isn't required to fix - if " +
                    "you'd like to, this option isn't in ES-DE's settings menu, so edit " +
                    "es_settings.xml directly and set it back to false."''',
    'stringResource(R.string.onboarding_debug_skip_warning)',
)
source = source.replace(
    '''"Browse to a system or game in ES-DE now, to confirm the log is " +
                "found and generating activity."''',
    'stringResource(R.string.onboarding_live_log_description)',
)
source = source.replace(
    'nextLabel = if (isCompleting) "Finishing..." else "Finish setup",',
    'nextLabel = stringResource(if (isCompleting) R.string.finishing else R.string.finish_setup),',
)
source = source.replace(
    'nextLabel: String = "Next",',
    'nextLabel: String? = null,',
)
source = source.replace('Text(nextLabel)', 'Text(nextLabel ?: stringResource(R.string.next))')
onboarding_path.write_text(source, encoding="utf-8")
print("Localized extended onboarding flow")


# Additional guide management, folder dialogs, and RetroAchievements filter localization.
def patch_compose_file(relative: str, replacements: dict[str, str], composable_helpers: tuple[str, ...] = ()) -> None:
    path = ROOT / "app/src/main/java/com/esde/companion" / relative
    source = path.read_text(encoding="utf-8")
    import_line = "import androidx.compose.ui.res.stringResource"
    if import_line not in source:
        package_match = re.search(r"(?m)^package [^\n]+\n", source)
        if package_match is None:
            raise SystemExit(f"Could not locate package declaration in {path}")
        insert_at = package_match.end()
        source = source[:insert_at] + "\n" + import_line + "\nimport com.esde.companion.R\n" + source[insert_at:]
    for signature in composable_helpers:
        if source.count(signature) != 1:
            raise SystemExit(f"Expected exactly one helper signature {signature!r} in {path}")
        source = source.replace(signature, "@Composable\n" + signature, 1)
    for old, new in replacements.items():
        if old not in source:
            raise SystemExit(f"Expected UI text {old!r} was not found in {path}")
        source = source.replace(old, new)
    path.write_text(source, encoding="utf-8")
    print(f"Localized additional UI strings: {relative}")

patch_compose_file("ui/settings/AddGuideMethodScreen.kt", {
    'title = "Import a File"': 'title = stringResource(R.string.guide_import_file_title)',
    'subtitle = "Pick a .txt, single-page .html, .pdf, or image file already on this device."': 'subtitle = stringResource(R.string.guide_import_file_subtitle)',
    'title = "Search GameFAQs"': 'title = stringResource(R.string.guide_search_gamefaqs_title)',
    'subtitle = "Browse GameFAQs to find and download a guide for this game."': 'subtitle = stringResource(R.string.guide_search_gamefaqs_subtitle)',
})
patch_compose_file("ui/settings/DownloadedGuidesScreens.kt", {
    '"No guides downloaded yet."': 'stringResource(R.string.guides_empty_downloaded)',
    '"No guides downloaded for this system."': 'stringResource(R.string.guides_empty_system)',
    '"No guides remain for this game."': 'stringResource(R.string.guides_empty_game)',
    'contentDescription = "Delete"': 'contentDescription = stringResource(R.string.delete)',
    'Text("Delete this guide?")': 'Text(stringResource(R.string.guides_delete_confirm_title))',
        "Text(\"\\\"$guideTitle\\\" will be removed from offline storage. This can't be undone.\")": 'Text(stringResource(R.string.guides_delete_confirm_message, guideTitle))',
    'Text("Delete")': 'Text(stringResource(R.string.delete))',
    'Text("Cancel")': 'Text(stringResource(R.string.cancel))',
})
patch_compose_file("ui/drawer/FolderContentsPopup.kt", {
    'contentDescription = "Close folder"': 'contentDescription = stringResource(R.string.close_folder)',
    'title = "Rename folder"': 'title = stringResource(R.string.drawer_rename_folder)',
    'confirmLabel = "Rename"': 'confirmLabel = stringResource(R.string.rename)',
})
patch_compose_file("ui/retroachievements/RetroAchievementsSortFilterRow.kt", {
    'title = "Sort Order"': 'title = stringResource(R.string.ra_sort_order)',
    'title = "Filter"': 'title = stringResource(R.string.ra_filter)',
    'title = "Display"': 'title = stringResource(R.string.ra_display)',
    '"Unlocked First"': 'stringResource(R.string.ra_sort_unlocked_first)',
    '"Display Order (First)"': 'stringResource(R.string.ra_sort_display_order_first)',
    '"Display Order (Last)"': 'stringResource(R.string.ra_sort_display_order_last)',
    '"Won By (Most)"': 'stringResource(R.string.ra_sort_won_by_most)',
    '"Won By (Least)"': 'stringResource(R.string.ra_sort_won_by_least)',
    '"Points (Most)"': 'stringResource(R.string.ra_sort_points_most)',
    '"Points (Least)"': 'stringResource(R.string.ra_sort_points_least)',
    '"Title (A - Z)"': 'stringResource(R.string.ra_sort_title_az)',
    '"Title (Z - A)"': 'stringResource(R.string.ra_sort_title_za)',
    '"Type (Asc)"': 'stringResource(R.string.ra_sort_type_asc)',
    '"Type (Desc)"': 'stringResource(R.string.ra_sort_type_desc)',
    '"Missable Only"': 'stringResource(R.string.ra_filter_missable_only)',
    '"Locked Only"': 'stringResource(R.string.ra_filter_locked_only)',
    '"Unlock Rate"': 'stringResource(R.string.ra_display_unlock_rate)',
    '"Points"': 'stringResource(R.string.ra_points)',
    '"Total Unlocks"': 'stringResource(R.string.ra_display_total_unlocks)',
    '"Hardcore Unlocks"': 'stringResource(R.string.ra_display_hardcore_unlocks)',
}, (
    "private fun AchievementSortOrder.displayLabel(): String =",
    "private fun AchievementFilterOption.displayLabel(): String =",
    "private fun AchievementDisplayField.displayLabel(): String =",
))
patch_compose_file("ui/retroachievements/SystemGamesSortFilterRow.kt", {
    'title = "Sort Order"': 'title = stringResource(R.string.ra_sort_order)',
    'title = "Game Type"': 'title = stringResource(R.string.ra_game_type)',
    'title = "Has Achievements"': 'title = stringResource(R.string.ra_has_achievements)',
    'title = "Progress"': 'title = stringResource(R.string.ra_progress)',
    '"Achievements (Most)"': 'stringResource(R.string.ra_system_sort_achievements_most)',
    '"Achievements (Least)"': 'stringResource(R.string.ra_system_sort_achievements_least)',
    '"Points (Most)"': 'stringResource(R.string.ra_sort_points_most)',
    '"Points (Least)"': 'stringResource(R.string.ra_sort_points_least)',
    '"Progress (Most)"': 'stringResource(R.string.ra_system_sort_progress_most)',
    '"Progress (Least)"': 'stringResource(R.string.ra_system_sort_progress_least)',
    '"Title (A - Z)"': 'stringResource(R.string.ra_sort_title_az)',
    '"Title (Z - A)"': 'stringResource(R.string.ra_sort_title_za)',
    '"Retail"': 'stringResource(R.string.ra_game_type_retail)',
    '"Hack"': 'stringResource(R.string.ra_game_type_hack)',
    '"Homebrew"': 'stringResource(R.string.ra_game_type_homebrew)',
    '"Prototype"': 'stringResource(R.string.ra_game_type_prototype)',
    '"Unlicensed"': 'stringResource(R.string.ra_game_type_unlicensed)',
    '"Demo"': 'stringResource(R.string.ra_game_type_demo)',
    '"Yes"': 'stringResource(R.string.yes)',
    '"No"': 'stringResource(R.string.no)',
    '"Both"': 'stringResource(R.string.ra_both)',
    '"All Games"': 'stringResource(R.string.ra_progress_all_games)',
    '"None"': 'stringResource(R.string.ra_progress_none)',
    '"Some"': 'stringResource(R.string.ra_progress_some)',
    '"Completed"': 'stringResource(R.string.ra_progress_completed)',
    '"Mastered"': 'stringResource(R.string.ra_progress_mastered)',
}, (
    "private fun SystemGameSortOrder.displayLabel(): String =",
    "private fun RetroGameType.displayLabel(): String =",
    "private fun HasAchievementsFilter.displayLabel(): String =",
    "private fun ProgressFilter.displayLabel(): String =",
))


# Produce a compact, optimized preview APK. The upstream release variant already
# enables R8 minification and resource shrinking; use the CI debug key when no
# private release keystore is available so the preview remains installable.
gradle_file = ROOT / "app/build.gradle.kts"
gradle_source = gradle_file.read_text(encoding="utf-8")
release_signing = '''            if (keystorePropertiesFile.exists()) {
                signingConfig = signingConfigs.getByName("release")
            }'''
release_signing_preview = '''            if (keystorePropertiesFile.exists()) {
                signingConfig = signingConfigs.getByName("release")
            } else {
                signingConfig = signingConfigs.getByName("debug")
            }'''
if gradle_source.count(release_signing) != 1:
    raise SystemExit("Could not safely configure preview signing in app/build.gradle.kts")
gradle_file.write_text(gradle_source.replace(release_signing, release_signing_preview), encoding="utf-8")
print("Configured optimized release preview signing")


# Second-pass UI localization requested from device testing: category headers, settings
# selectors/descriptions, audio options, Thor pickers, and widget editor menus.
category_path = ROOT / "app/src/main/java/com/esde/companion/ui/settings/SettingsCategory.kt"
category_source = category_path.read_text(encoding="utf-8")
category_imports = [
    "import androidx.compose.runtime.Composable",
    "import androidx.compose.ui.res.stringResource",
    "import com.esde.companion.R",
]
for import_line in category_imports:
    if import_line not in category_source:
        package_match = re.search(r"(?m)^package [^\n]+\n", category_source)
        if package_match is None:
            raise SystemExit("Could not locate SettingsCategory package declaration")
        category_source = category_source[:package_match.end()] + "\n" + import_line + "\n" + category_source[package_match.end():]
category_extensions = '''
@Composable
internal fun SettingsCategory.localizedTitle(): String =
    when (this) {
        SettingsCategory.Widgets -> stringResource(R.string.category_widgets_title)
        SettingsCategory.UI -> stringResource(R.string.category_ui_title)
        SettingsCategory.AppDrawer -> stringResource(R.string.category_drawer_title)
        SettingsCategory.GameGuides -> stringResource(R.string.category_guides_title)
        SettingsCategory.RetroAchievements -> stringResource(R.string.category_ra_title)
        SettingsCategory.Sound -> stringResource(R.string.category_sound_title)
        SettingsCategory.Other -> stringResource(R.string.category_other_title)
        SettingsCategory.Setup -> stringResource(R.string.category_setup_title)
        SettingsCategory.Thor -> stringResource(R.string.category_thor_title)
    }

@Composable
internal fun SettingsCategory.localizedDescription(): String =
    when (this) {
        SettingsCategory.Widgets -> stringResource(R.string.category_widgets_description)
        SettingsCategory.UI -> stringResource(R.string.category_ui_description)
        SettingsCategory.AppDrawer -> stringResource(R.string.category_drawer_description)
        SettingsCategory.GameGuides -> stringResource(R.string.category_guides_description)
        SettingsCategory.RetroAchievements -> stringResource(R.string.category_ra_description)
        SettingsCategory.Sound -> stringResource(R.string.category_sound_description)
        SettingsCategory.Other -> stringResource(R.string.category_other_description)
        SettingsCategory.Setup -> stringResource(R.string.category_setup_description)
        SettingsCategory.Thor -> stringResource(R.string.category_thor_description)
    }
'''
if "SettingsCategory.localizedTitle()" not in category_source:
    category_source += "\n" + category_extensions
category_path.write_text(category_source, encoding="utf-8")
print("Added localized settings category titles and descriptions")

patch_compose_file("ui/main/LongPressSettingsMenu.kt", {
    "is MenuPage.Category -> current.category.title": "is MenuPage.Category -> current.category.localizedTitle()",
})
patch_compose_file("ui/settings/SettingsShared.kt", {
    "SettingsLabel(icon = category.icon, text = category.title)": "SettingsLabel(icon = category.icon, text = category.localizedTitle())",
    "Text(text = category.description, style = MaterialTheme.typography.bodySmall)": "Text(text = category.localizedDescription(), style = MaterialTheme.typography.bodySmall)",
    'text = "Quit Companion App",': "text = stringResource(R.string.quit_companion_app),",
})
patch_compose_file("ui/settings/GameGuidesSettingsContent.kt", {
    'title = "Add Guide",': "title = stringResource(R.string.guides_add_guide),",
    'description = "Pick a system and game, then import a file or browse GameFAQs to find one.",': "description = stringResource(R.string.guides_add_guide_description),",
    'buttonLabel = "Add Guide",': "buttonLabel = stringResource(R.string.guides_add_guide),",
    '''"When Game Playing Behavior is set to Guide and the current game has no downloaded " +
                "guide, show its manual instead."''': "stringResource(R.string.guides_manual_fallback_description)",
    'title = "Load game manual on game start when no guide is available",': "title = stringResource(R.string.guides_manual_fallback_title),",
    "description = manualFallbackDescription,": "description = manualFallbackDescription,",
    'title = "Update on Screensaver",': "title = stringResource(R.string.guides_update_screensaver),",
    """description = "Switch the open Library to the screensaver's game while it's active.",""": "description = stringResource(R.string.guides_update_screensaver_description)",
    'title = "Downloaded Guides",': "title = stringResource(R.string.guides_downloaded),",
    'description = "Browse every guide saved for offline reading, organized by system and game.",': "description = stringResource(R.string.guides_downloaded_description),",
    'buttonLabel = "Browse Downloaded Guides",': "buttonLabel = stringResource(R.string.guides_browse_downloaded),",
    'title = "Clear Storage",': "title = stringResource(R.string.guides_clear_storage),",
    'description = "Removes every guide saved for offline reading, across all games.",': "description = stringResource(R.string.guides_clear_storage_description),",
    'buttonLabel = "Clear All Downloaded Guides",': "buttonLabel = stringResource(R.string.guides_clear_all_downloaded),",
    'title = { Text("Clear all downloaded guides?") },': "title = { Text(stringResource(R.string.guides_clear_confirm_title)) },",
    """Text("This removes every guide saved for offline reading, across all games. This can't be undone.")""": "Text(stringResource(R.string.guides_clear_confirm_message))",
    'Text("Clear All")': "Text(stringResource(R.string.guides_clear_all))",
    'Text("Cancel")': "Text(stringResource(R.string.cancel))",
})
patch_compose_file("ui/settings/SoundSettingsContent.kt", {
    'SettingsLabel(icon = Icons.Filled.Movie, text = "Volume During Video Playback")': "SettingsLabel(icon = Icons.Filled.Movie, text = stringResource(R.string.sound_volume_video))",
    "SegmentedButtonLabel(mode.label)": "SegmentedButtonLabel(mode.localizedLabel())",
    '''private val MusicDuckingMode.label: String
    get() =
        when (this) {
            MusicDuckingMode.Unchanged -> "Unchanged"
            MusicDuckingMode.LowerVolume -> "Lower"
            MusicDuckingMode.Pause -> "Pause"
        }''': '''@Composable
private fun MusicDuckingMode.localizedLabel(): String =
    when (this) {
        MusicDuckingMode.Unchanged -> stringResource(R.string.sound_unchanged)
        MusicDuckingMode.LowerVolume -> stringResource(R.string.sound_lower)
        MusicDuckingMode.Pause -> stringResource(R.string.sound_pause)
    }''',
})
patch_compose_file("ui/settings/ThorSettingsContent.kt", {
    'ThorAppPickerNavigationRow(label = "Choose Trigger Apps",': "ThorAppPickerNavigationRow(label = stringResource(R.string.thor_choose_trigger_apps),",
    'ThorAppPickerNavigationRow(label = "Choose Excluded Apps",': "ThorAppPickerNavigationRow(label = stringResource(R.string.thor_choose_excluded_apps),",
    'Text(text = "Force-Quit Target", style = MaterialTheme.typography.labelLarge)': "Text(text = stringResource(R.string.thor_force_quit_target), style = MaterialTheme.typography.labelLarge)",
    "Text(text = selected.label, style = MaterialTheme.typography.bodyMedium)": "Text(text = selected.localizedLabel(), style = MaterialTheme.typography.bodyMedium)",
    "text = { Text(option.label) },": "text = { Text(option.localizedLabel()) },",
    "SegmentedButtonLabel(option.label)": "SegmentedButtonLabel(option.localizedLabel())",
    '''private val TaskKillerTarget.label: String
    get() =
        when (this) {
            TaskKillerTarget.FocusApp -> "Focus App"
            TaskKillerTarget.ThisScreen -> "This Screen"
            TaskKillerTarget.OtherScreen -> "Other Screen"
            TaskKillerTarget.Both -> "Both Screens"
        }''': '''@Composable
private fun TaskKillerTarget.localizedLabel(): String =
    when (this) {
        TaskKillerTarget.FocusApp -> stringResource(R.string.thor_focus_app)
        TaskKillerTarget.ThisScreen -> stringResource(R.string.this_screen)
        TaskKillerTarget.OtherScreen -> stringResource(R.string.other_screen)
        TaskKillerTarget.Both -> stringResource(R.string.thor_both_screens)
    }''',
    '''private val VolumeSyncMode?.label: String
    get() =
        when (this) {
            null -> "Default"
            VolumeSyncMode.Linked -> "Synced"
            VolumeSyncMode.FollowFocus -> "Focus"
        }''': '''@Composable
private fun VolumeSyncMode?.localizedLabel(): String =
    when (this) {
        null -> stringResource(R.string.thor_default)
        VolumeSyncMode.Linked -> stringResource(R.string.thor_synced)
        VolumeSyncMode.FollowFocus -> stringResource(R.string.thor_focus)
    }''',
    "SegmentedButtonLabel(option.label)": "SegmentedButtonLabel(option.localizedLabel())",
    'null -> "Volume buttons use standard system behavior."': "null -> stringResource(R.string.thor_volume_standard)",
    'VolumeSyncMode.Linked -> "Volume buttons control both screens together."': "VolumeSyncMode.Linked -> stringResource(R.string.thor_volume_linked)",
    'VolumeSyncMode.FollowFocus -> "Volume buttons control the screen currently in focus."': "VolumeSyncMode.FollowFocus -> stringResource(R.string.thor_volume_follow_focus)",
})
patch_compose_file("ui/settings/UISettingsContent.kt", {
    'Text(text = "Launch App On", style = MaterialTheme.typography.labelLarge)': "Text(text = stringResource(R.string.launch_app_on), style = MaterialTheme.typography.labelLarge)",
    "SegmentedButtonLabel(target.label)": "SegmentedButtonLabel(target.localizedLabel())",
    "Text(text = selected.label, style = MaterialTheme.typography.bodyMedium)": "Text(text = selected.localizedLabel(), style = MaterialTheme.typography.bodyMedium)",
    "Text(option.label)": "Text(option.localizedLabel())",
    "SegmentedButtonLabel(behavior.label)": "SegmentedButtonLabel(behavior.localizedLabel())",
    "SegmentedButtonLabel(theme.label)": "SegmentedButtonLabel(theme.localizedLabel())",
    'SettingsLabel(icon = Icons.Filled.Palette, text = "Theme")': "SettingsLabel(icon = Icons.Filled.Palette, text = stringResource(R.string.ui_theme))",
    'title = "Top Left",': "title = stringResource(R.string.top_left),",
    'title = "Top Right",': "title = stringResource(R.string.top_right),",
    'title = "Bottom Left",': "title = stringResource(R.string.bottom_left),",
    'title = "Bottom Right",': "title = stringResource(R.string.bottom_right),",
    '''private val GameLaunchDisplayTarget.label: String
    get() =
        when (this) {
            GameLaunchDisplayTarget.ThisScreen -> "This Screen"
            GameLaunchDisplayTarget.OtherScreen -> "Other Screen"
        }''': '''@Composable
private fun GameLaunchDisplayTarget.localizedLabel(): String =
    when (this) {
        GameLaunchDisplayTarget.ThisScreen -> stringResource(R.string.this_screen)
        GameLaunchDisplayTarget.OtherScreen -> stringResource(R.string.other_screen)
    }''',
    '''private val ScreenBehavior.label: String
    get() =
        when (this) {
            ScreenBehavior.Nothing -> "On"
            ScreenBehavior.Dim -> "Dim"
            ScreenBehavior.Black -> "Off"
            ScreenBehavior.GameManual -> "Manual"
            ScreenBehavior.GameGuide -> "Guide"
        }''': '''@Composable
private fun ScreenBehavior.localizedLabel(): String =
    when (this) {
        ScreenBehavior.Nothing -> stringResource(R.string.ui_screen_on)
        ScreenBehavior.Dim -> stringResource(R.string.ui_screen_dim)
        ScreenBehavior.Black -> stringResource(R.string.ui_screen_off)
        ScreenBehavior.GameManual -> stringResource(R.string.ui_screen_manual)
        ScreenBehavior.GameGuide -> stringResource(R.string.ui_screen_guide)
    }''',
    '''private val FabType.label: String
    get() =
        when (this) {
            FabType.Music -> "Music"
            FabType.Settings -> "Main Menu"
            FabType.GameManual -> "Manual"
            FabType.AppDrawer -> "App Drawer"
            FabType.CustomApp -> "App"
            FabType.RetroAchievements -> "Achievements"
            FabType.Clock -> "Clock"
            FabType.SystemStatus -> "System Status"
            FabType.ClockAndSystemStatus -> "Clock & Status"
            FabType.GameGuides -> "Game Guides"
            FabType.None -> "None"
        }''': '''@Composable
private fun FabType.localizedLabel(): String =
    when (this) {
        FabType.Music -> stringResource(R.string.fab_music)
        FabType.Settings -> stringResource(R.string.fab_main_menu)
        FabType.GameManual -> stringResource(R.string.fab_manual)
        FabType.AppDrawer -> stringResource(R.string.fab_app_drawer)
        FabType.CustomApp -> stringResource(R.string.fab_app)
        FabType.RetroAchievements -> stringResource(R.string.fab_achievements)
        FabType.Clock -> stringResource(R.string.fab_clock)
        FabType.SystemStatus -> stringResource(R.string.fab_system_status)
        FabType.ClockAndSystemStatus -> stringResource(R.string.fab_clock_status)
        FabType.GameGuides -> stringResource(R.string.fab_game_guides)
        FabType.None -> stringResource(R.string.none)
    }''',
    '''private val ThemePreference.label: String
    get() =
        when (this) {
            ThemePreference.Auto -> "Auto"
            ThemePreference.Light -> "Light"
            ThemePreference.Dark -> "Dark"
        }''': '''@Composable
private fun ThemePreference.localizedLabel(): String =
    when (this) {
        ThemePreference.Auto -> stringResource(R.string.theme_auto)
        ThemePreference.Light -> stringResource(R.string.theme_light)
        ThemePreference.Dark -> stringResource(R.string.theme_dark)
    }''',
})
patch_compose_file("ui/widgets/edit/EditWidgetsOverlay.kt", {
    'StateGroup.System -> "System Canvas"': "StateGroup.System -> stringResource(R.string.widget_system_canvas)",
    'StateGroup.Playing -> "Game Canvas"': "StateGroup.Playing -> stringResource(R.string.widget_game_canvas)",
    "private fun StateGroup.displayLabel(): String =": "@Composable\nprivate fun StateGroup.displayLabel(): String =",
    'Text(text = "No widgets yet - open options to add one",': "Text(text = stringResource(R.string.widget_empty_state),",
    'contentDescription = "Widget options"': "contentDescription = stringResource(R.string.widget_options)",
    'Text("Add Widget")': "Text(stringResource(R.string.widget_add))",
    'Text("Configure Widget")': "Text(stringResource(R.string.widget_configure))",
    'Text("Move Forwards")': "Text(stringResource(R.string.widget_move_forward))",
    'Text("Move Backwards")': "Text(stringResource(R.string.widget_move_backward))",
    'Text("Remove Widget")': "Text(stringResource(R.string.widget_remove))",
    'Text("Done")': "Text(stringResource(R.string.done))",
})
patch_compose_file("ui/widgets/edit/WidgetTypeDialogs.kt", {
    'is WidgetType.SystemLogo -> "System Logo"': "is WidgetType.SystemLogo -> stringResource(R.string.widget_system_logo)",
    'is WidgetType.SystemImage -> "System Image"': "is WidgetType.SystemImage -> stringResource(R.string.widget_system_image)",
    'is WidgetType.CustomImage -> "Custom Image"': "is WidgetType.CustomImage -> stringResource(R.string.widget_custom_image)",
    'is WidgetType.ColorBackground -> "Color Background"': "is WidgetType.ColorBackground -> stringResource(R.string.widget_color_background)",
    'is WidgetType.GameDescription -> "Description"': "is WidgetType.GameDescription -> stringResource(R.string.widget_description)",
    'is WidgetType.Rating -> "Rating"': "is WidgetType.Rating -> stringResource(R.string.widget_rating)",
    'is WidgetType.Video -> "Video"': "is WidgetType.Video -> stringResource(R.string.widget_video)",
    'is WidgetType.AchievementSummary -> "Achievements"': "is WidgetType.AchievementSummary -> stringResource(R.string.ra_achievements)",
    'is WidgetType.PlaytimeStats -> "Time To Beat"': "is WidgetType.PlaytimeStats -> stringResource(R.string.widget_time_to_beat)",
    'MediaType.FanArt -> "Random Game Fanart"': "MediaType.FanArt -> stringResource(R.string.widget_random_game_fanart)",
    'MediaType.Screenshots -> "Random Game Screenshot"': "MediaType.Screenshots -> stringResource(R.string.widget_random_game_screenshot)",
    'MediaType.Marquees -> "Marquee"': "MediaType.Marquees -> stringResource(R.string.widget_marquee)",
    'MediaType.Covers -> "Box Cover"': "MediaType.Covers -> stringResource(R.string.widget_box_cover)",
    'MediaType.ThreeDBoxes -> "3D Box"': "MediaType.ThreeDBoxes -> stringResource(R.string.widget_3d_box)",
    'MediaType.MixImages -> "Mix Image"': "MediaType.MixImages -> stringResource(R.string.widget_mix_image)",
    'MediaType.Screenshots -> "Screenshot"': "MediaType.Screenshots -> stringResource(R.string.widget_screenshot)",
    'MediaType.FanArt -> "Fan Art"': "MediaType.FanArt -> stringResource(R.string.widget_fan_art)",
    'MediaType.TitleScreens -> "Title Screen"': "MediaType.TitleScreens -> stringResource(R.string.widget_title_screen)",
    'MediaType.BackCovers -> "Box Back Cover"': "MediaType.BackCovers -> stringResource(R.string.widget_back_cover)",
    'MediaType.PhysicalMedia -> "Physical Media"': "MediaType.PhysicalMedia -> stringResource(R.string.widget_physical_media)",
    "internal fun WidgetType.label(): String =": "@Composable\ninternal fun WidgetType.localizedLabel(): String =",
    "private fun MediaType.systemWidgetLabel(): String =": "@Composable\nprivate fun MediaType.systemWidgetLabel(): String =",
    "private fun MediaType.gameWidgetLabel(): String =": "@Composable\nprivate fun MediaType.gameWidgetLabel(): String =",
    "mediaType.systemWidgetLabel()": "mediaType.systemWidgetLabel()",
    "mediaType.gameWidgetLabel()": "mediaType.gameWidgetLabel()",
    "text = widgetType.label(),": "text = widgetType.localizedLabel(),",
    'Text("Add Widget")': "Text(stringResource(R.string.widget_add))",
    'Text("Cancel")': "Text(stringResource(R.string.cancel))",
    'Text("Configure Widget")': "Text(stringResource(R.string.widget_configure))",
    'Text("Done")': "Text(stringResource(R.string.done))",
})
patch_compose_file("ui/widgets/edit/WidgetImageConfigControls.kt", {
    'Text(text = "Image",': "Text(text = stringResource(R.string.widget_image),",
    'else "No image chosen"': "else stringResource(R.string.widget_no_image_chosen)",
    '"Change Image" else "Choose Image"': 'stringResource(R.string.widget_change_image) else stringResource(R.string.widget_choose_image)',
    'ScaleMode.Fit -> "Contain"': "ScaleMode.Fit -> stringResource(R.string.widget_contain)",
    'ScaleMode.Fill -> "Cover"': "ScaleMode.Fill -> stringResource(R.string.widget_cover)",
    'Text(text = "Image Scaling",': "Text(text = stringResource(R.string.widget_image_scaling),",
    'Text(text = "Pan & Zoom",': "Text(text = stringResource(R.string.widget_pan_zoom),",
    'Text(text = "Fallback Artwork",': "Text(text = stringResource(R.string.widget_fallback_artwork),",
    "private fun ScaleMode.displayLabel(): String =": "@Composable\nprivate fun ScaleMode.displayLabel(): String =",
})
patch_compose_file("ui/widgets/edit/WidgetVideoConfigControls.kt", {
    'Text(text = "Audio",': "Text(text = stringResource(R.string.widget_audio),",
    'Text(text = "Loop",': "Text(text = stringResource(R.string.widget_loop),",
    'Text(text = "Letterbox Bars",': "Text(text = stringResource(R.string.widget_letterbox_bars),",
    'PillarboxMode.Black -> "Black"': "PillarboxMode.Black -> stringResource(R.string.widget_black)",
    'PillarboxMode.Transparent -> "Transparent"': "PillarboxMode.Transparent -> stringResource(R.string.widget_transparent)",
    "private fun PillarboxMode.displayLabel(): String =": "@Composable\nprivate fun PillarboxMode.displayLabel(): String =",
    'Text(text = "Render Above UI",': "Text(text = stringResource(R.string.widget_render_above_ui),",
    'text = "Draws over FABs, the App Dock, and App Drawer instead of behind them",': "text = stringResource(R.string.widget_render_above_ui_description),",
})
patch_compose_file("ui/widgets/edit/WidgetTextConfigControls.kt", {
    'Text(text = "Text Color",': "Text(text = stringResource(R.string.widget_text_color),",
    'Text(text = "Background Color",': "Text(text = stringResource(R.string.widget_background_color),",
    'ColorSwatchPicker(\n            label = "Text Color",': "ColorSwatchPicker(\n            label = stringResource(R.string.widget_text_color),",
    'ColorSwatchPicker(\n            label = "Background Color",': "ColorSwatchPicker(\n            label = stringResource(R.string.widget_background_color),",
    'Text(text = "Mode",': "Text(text = stringResource(R.string.widget_mode),",
    'PlaytimeStatsMode.Casual -> "Casual"': "PlaytimeStatsMode.Casual -> stringResource(R.string.widget_casual)",
    'PlaytimeStatsMode.Hardcore -> "Hardcore"': "PlaytimeStatsMode.Hardcore -> stringResource(R.string.widget_hardcore)",
    "private fun PlaytimeStatsMode.displayLabel(): String =": "@Composable\nprivate fun PlaytimeStatsMode.displayLabel(): String =",
    'NoRatingBehavior.Hide -> "Hide Widget"': "NoRatingBehavior.Hide -> stringResource(R.string.widget_hide_widget)",
    'NoRatingBehavior.ShowEmptyStars -> "Show Empty"': "NoRatingBehavior.ShowEmptyStars -> stringResource(R.string.widget_show_empty)",
    "private fun NoRatingBehavior.displayLabel(): String =": "@Composable\nprivate fun NoRatingBehavior.displayLabel(): String =",
    'Text(text = "No Rating Behavior",': "Text(text = stringResource(R.string.widget_no_rating_behavior),",
    'label = "Star Fill Color",': "label = stringResource(R.string.widget_star_fill_color),",
    'label = "Star Outline Color",': "label = stringResource(R.string.widget_star_outline_color),",
})
patch_compose_file("ui/widgets/edit/WidgetTransitionConfigControls.kt", {
    'Text(text = "Image Transitions",': "Text(text = stringResource(R.string.widget_image_transitions),",
    'ImageTransitionMode.None -> "None"': "ImageTransitionMode.None -> stringResource(R.string.none)",
    'ImageTransitionMode.Fade -> "Fade"': "ImageTransitionMode.Fade -> stringResource(R.string.widget_fade)",
    "private fun ImageTransitionMode.displayLabel(): String =": "@Composable\nprivate fun ImageTransitionMode.displayLabel(): String =",
    'Text(text = "Logo Transitions",': "Text(text = stringResource(R.string.widget_logo_transitions),",
    'LogoTransitionMode.None -> "None"': "LogoTransitionMode.None -> stringResource(R.string.none)",
    'LogoTransitionMode.Slide -> "Slide"': "LogoTransitionMode.Slide -> stringResource(R.string.widget_slide)",
    'LogoTransitionMode.Scale -> "Scale"': "LogoTransitionMode.Scale -> stringResource(R.string.widget_scale)",
    "private fun LogoTransitionMode.displayLabel(): String =": "@Composable\nprivate fun LogoTransitionMode.displayLabel(): String =",
    'Text(text = "Logo Glint",': "Text(text = stringResource(R.string.widget_logo_glint),",
    'text = "A periodic light sweep across this widget",': "text = stringResource(R.string.widget_logo_glint_description),",
})
