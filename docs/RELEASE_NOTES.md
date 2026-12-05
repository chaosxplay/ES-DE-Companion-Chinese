# Release notes

## Preview baseline — 2026-12-05

This is the first user-tested localization preview baseline. It is not a tagged stable release.

### Included

- English fallback, Simplified Chinese, and Taiwan Traditional Chinese.
- In-app language selection: Follow System, 简体中文, 繁體中文, and English.
- Localized onboarding, main navigation, settings, Thor-specific options, backup/restore, widgets, sound/background music, game guides, and RetroAchievements-related screens.
- Source patch tooling and a GitHub Actions workflow for optimized release APK previews.

### Validation

- GitHub Actions run: [47488166378](https://github.com/chaosxplay/ES-DE-Companion-Chinese/actions/runs/47488166378)
- Commit: [29322fbe5e26a5f45ed5f28b29fec60784302698](https://github.com/chaosxplay/ES-DE-Companion-Chinese/commit/29322fbe5e26a5f45ed5f28b29fec60784302698)
- Device validation: AYN Thor dual-screen handheld; the user reported complete translations in tested flows and no significant issues.
- Reported optimized APK size: approximately 7.5 MB.

### Notes

- Preview artifacts are retained for one day.
- The build workflow currently checks out upstream master by branch name; this preview is not yet a reproducible, pinned-source release.
- No formal project version or public stable release tag has been assigned.
