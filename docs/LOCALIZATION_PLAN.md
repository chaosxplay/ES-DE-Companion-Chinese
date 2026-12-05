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
- Build the optimized, signed APK through the official GitHub Actions release workflow.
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
- The Chinese edition v1.0.0-zh has been formally released as a signed GitHub Release.
- The official release is based on upstream ES-DE Companion 1.1.2 at commit `8789c5723e6aa553841f5f0f67840e1c03eff472`.
- The official release workflow signs APKs using the project's permanent release keystore supplied through GitHub Actions repository secrets.
- The user has tested the official release on an AYN Thor dual-screen handheld and reported complete translations in the tested flows with no significant issues.

## Ongoing maintenance

1. Review low-frequency UI strings and resource consistency.
2. Re-audit newly introduced upstream Compose UI strings when synchronizing upstream changes.
3. Verify language resources and build output before each official release.
4. Preserve the established application ID and permanent signing identity for all future updates.
