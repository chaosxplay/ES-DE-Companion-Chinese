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
- Add locale resources for Simplified Chinese (`values-zh-rCN`) and Taiwan Traditional Chinese (`values-zh-rTW`).
- Keep English as the fallback and source language.
- Use formatted/plural resources where appropriate; do not concatenate translated fragments.
- Ensure language selection follows Android locale behavior and, if an in-app override is needed, persists reliably without breaking activity recreation.
- Review font fallback, CJK line wrapping, truncation, button sizing, and accessibility labels on narrow and dual-screen layouts.

## 3. Translation coverage

The audit and translation pass includes:

- First-run/onboarding flow and setup guidance.
- Main screen, navigation, tabs, menus, tooltips, and empty states.
- Widget selection, layout editing, and widget configuration.
- Settings, advanced settings, and AYN Thor-specific settings.
- Backup, restore, and confirmation dialogs.
- Sound and background music settings.
- Game guides and RetroAchievements-related screens.
- Accessibility service descriptions and other Android manifest-facing strings.

Continue checking less frequently used dialogs, edge cases, and newly introduced upstream UI strings. Game titles, game descriptions, ROM filenames, paths, and user-provided metadata must remain untouched.

## 4. Validation

- Run the upstream build and localization resource checks.
- Verify there are no missing-resource failures for English, zh-CN, and zh-TW.
- Build the optimized release APK through GitHub Actions.
- Test on the AYN Thor, including language switching and the dual-display behavior that is relevant to this application.
- Record device-test findings before changing already validated strings or build settings.

## 5. Upstream synchronization

- Keep upstream changes identifiable and avoid unnecessary refactoring.
- Record the upstream commit used for each localization baseline.
- Re-audit newly added or changed user-visible strings whenever upstream is synchronized.
- Do not silently remove upstream features or alter app identity/signing behavior without a documented reason.

## Current implementation status (2026-12-05)

- English fallback, Simplified Chinese (`values-zh-rCN`), and Taiwan Traditional Chinese (`values-zh-rTW`) resources are present.
- In-app language selection supports Follow System, 简体中文, 繁體中文, and English.
- The tested UI coverage includes onboarding, main navigation, settings categories and options, Thor-specific settings, backup/restore, widgets, sound/background music, game guides, and RetroAchievements-related screens.
- The user has tested the preview APK on an AYN Thor dual-screen handheld and reported complete translations in the tested flows with no significant issues.
- The optimized APK size is approximately 7.5 MB according to the device test report.
- GitHub Actions run 47488166378 for commit 29322fbe5e26a5f45ed5f28b29fec60784302698 completed successfully and uploaded the `esde-companion-chinese-preview` artifact.
- Preview artifacts currently expire after one day.
- The Chinese edition version is `1.0.0-zh` (version code 39), based on upstream release 1.1.2 at commit `8789c5723e6aa553841f5f0f67840e1c03eff472`. Both preview and formal release workflows now use this pinned source. The formal release workflow requires a stable signing keystore supplied through GitHub Actions repository secrets.
- A formal version number, signed distribution process, and public stable release have not yet been established.

## Remaining release-readiness work

1. Keep the current tested localization and APK optimization as the stable baseline.
2. Continue a conservative review of low-frequency UI strings and resource consistency.
3. Pin the upstream source commit used by a release build.
4. Decide the first project version and document its relationship to the upstream version.
5. Prepare a tagged release only after the release artifact and installation/update expectations are confirmed.
