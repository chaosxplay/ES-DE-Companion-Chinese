# Release notes

## ES-DE Companion Chinese Edition v1.0.0

- Chinese edition version: `1.0.0-zh` (Android version code 39)
- Upstream baseline: ES-DE Companion 1.1.2
- Upstream commit: `8789c5723e6aa553841f5f0f67840e1c03eff472`
- Maintainer: `chaosxplay`

### Languages
- English fallback
- Simplified Chinese (`zh-CN`)
- Taiwan Traditional Chinese (`zh-TW`)

### Included
- In-app language selection: Follow System, 简体中文, 繁體中文, and English.
- Localized onboarding, main navigation, settings, Thor-specific options, backup/restore, widgets, sound/background music, game guides, and RetroAchievements-related screens.
- Chinese edition/version attribution in the settings menu.
- In-app update checks point to the Chinese edition repository.

### Validation
- Preview build tested on an AYN Thor dual-screen handheld.
- The user reported complete translations in tested flows with no significant issues.
- Optimized preview APK size reported at approximately 7.5 MB.

### Maintainer\n\n- Localization and maintenance: [chaosxplay](https://github.com/chaosxplay).\n\n### Installation and update notes
- This edition retains the upstream application ID `com.esde.companion`.
- The formal release APK must be signed with the project's stable release keystore.
- Preview APKs use the GitHub Actions runner's debug signing identity and are not suitable as the long-term update signing identity. Installing the signed formal release over a preview build may require uninstalling the preview first; back up app settings before switching.
- Keep the release keystore and its passwords private. Never commit them to this repository.
