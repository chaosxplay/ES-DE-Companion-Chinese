# ES-DE Companion Chinese

Unofficial Chinese localization project for [ES-DE Companion](https://github.com/RobZombie9043/es-de-companion).

This project aims to provide complete **Simplified Chinese (简体中文, zh-CN)** and **Traditional Chinese (繁體中文, zh-TW)** support while preserving the upstream application's features and English language option.

## Project goals

- Localize the complete application UI, including onboarding, settings, dialogs, game information, widgets, app drawer/dock, backup and restore, permissions, errors, and update flows.
- Support English, Simplified Chinese, and Traditional Chinese.
- Use Android's resource-based localization wherever practical; avoid maintaining separate UI implementations for each language.
- Preserve the upstream ES-DE Companion behavior, especially secondary-display and AYN Thor-specific functionality.
- Keep changes traceable and make upstream synchronization manageable.
- Build and test installable APKs through GitHub Actions.

## Languages

| Locale | Display name | Translation convention |
| --- | --- | --- |
| `en` | English | Upstream English |
| `zh-rCN` | 简体中文 | Mainland China terminology |
| `zh-rTW` | 繁體中文 | Taiwan terminology |

Traditional Chinese is not intended to be a blind character conversion of Simplified Chinese; terminology and UI phrasing will be reviewed for Taiwan usage.

## Upstream

- Source: https://github.com/RobZombie9043/es-de-companion
- Upstream license: MIT (see the upstream repository's LICENSE file).
- This is an independent localization project and is not an official ES-DE or ES-DE Companion release.

## Development status

The repository has been created and the upstream project structure/build configuration are being audited. Localization implementation and APK builds have not yet been completed.

See [the localization plan](docs/LOCALIZATION_PLAN.md) for the implementation sequence.
