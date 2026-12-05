# Localization and implementation plan

## 1. Baseline and source audit

- Track the upstream source repository and the exact upstream commit used as the baseline.
- Preserve upstream license notices and attribution.
- Confirm the Gradle, Android Gradle Plugin, Kotlin, Compose, JDK, SDK, and CI requirements before changing build configuration.
- Inventory user-visible strings in Kotlin/Compose, Android resources, dialogs, notifications, accessibility descriptions, and generated/system-facing UI.
- Classify strings that must remain untranslated, such as ROM filenames, system identifiers, protocol values, API fields, and user-provided game metadata.

## 2. Localization architecture

- Keep one shared UI implementation.
- Move user-visible hard-coded text into Android string resources.
- Add locale resources for Simplified Chinese (`values-zh-rCN`) and Traditional Chinese (`values-zh-rTW`).
- Keep English as the fallback and source language.
- Use formatted/plural resources where appropriate; do not concatenate translated fragments.
- Ensure language selection follows Android locale behavior and, if an in-app override is needed, persists reliably without breaking activity recreation.
- Review font fallback, CJK line wrapping, truncation, button sizing, and accessibility labels on narrow and dual-screen layouts.

## 3. Translation coverage

The audit and translation pass must include, at minimum:

- First-run/onboarding flow and setup guidance.
- Main screen, navigation, tabs, menus, tooltips, and empty states.
- Game metadata and media-related labels.
- Widget selection, layout editing, and widget configuration.
- App drawer, app dock, and launcher-related controls.
- Settings, advanced settings, and AYN Thor-specific settings.
- File/folder selection, storage access, and permission explanations.
- Backup, restore, import/export, and confirmation dialogs.
- Errors, warnings, logs presented to users, update checks, and installation prompts.
- Accessibility service descriptions and other Android manifest-facing strings.

## 4. Validation

- Run the upstream unit tests and static checks.
- Add tests for locale/resource completeness and formatting-sensitive strings where practical.
- Verify there are no missing-resource failures for English, zh-CN, and zh-TW.
- Build debug and release APK variants.
- Test on a conventional Android device/emulator and on the AYN Thor.
- On Thor, verify launching on either display, secondary-display behavior, media rendering, focus transitions after returning from a game, and all existing Thor-specific features.

## 5. Upstream synchronization

- Keep upstream changes identifiable and avoid unnecessary refactoring.
- Record the upstream commit used for each localization baseline.
- Re-audit newly added or changed user-visible strings whenever upstream is synchronized.
- Do not silently remove upstream features or alter app identity/signing behavior without a documented reason.

## Current source observations

The upstream project is a Kotlin Android application using Jetpack Compose. Its current Android string resource file contains only a small number of strings (including the app name and accessibility-service description); this is not sufficient for full application localization. A systematic source audit is therefore required before translation begins.

The upstream build currently declares namespace/application ID `com.esde.companion`, compile SDK 35, min SDK 29, Java/Kotlin target 17, and version 1.1.2 (version code 38). These are baseline observations, not a commitment to change or retain them; verify against the selected upstream commit before each build.
