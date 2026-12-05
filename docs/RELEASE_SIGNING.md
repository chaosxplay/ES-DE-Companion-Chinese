# Release signing setup

The preview workflow is intended for testing. Its APK is signed with the temporary Android Debug certificate generated on the GitHub runner. A formal release must use one stable private keystore for every future version.

## 1. Create a release keystore on Windows

Run this in PowerShell on a computer where Java's `keytool` is available:

```powershell
keytool -genkeypair -v -keystore esde-companion-chinese-release.jks -alias esdecompanion -keyalg RSA -keysize 4096 -validity 10000
```

Choose strong passwords and keep the keystore file and passwords in a secure offline backup. The keystore is the signing identity for all future releases. If it is lost, Android will not allow an APK signed with a replacement key to update installations signed with the old key.

## 2. Add GitHub Actions repository secrets

Open the repository on GitHub:

**Settings → Secrets and variables → Actions → New repository secret**

Create these four secrets:

| Secret name | Value |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | Base64 encoding of the complete `.jks` file |
| `ANDROID_KEYSTORE_PASSWORD` | Keystore password |
| `ANDROID_KEY_ALIAS` | `esdecompanion` |
| `ANDROID_KEY_PASSWORD` | Key password |

To copy the Base64 value to the clipboard in PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\\esde-companion-chinese-release.jks")) | Set-Clipboard
```

Paste that value into the `ANDROID_KEYSTORE_BASE64` secret. Do not upload the keystore to the repository, commit it, or paste its contents or passwords into an issue or chat.

## 3. Publish the first formal release

After the secrets are configured and the release workflow is present on `main`, create the Git tag:

```text
v1.0.0-zh
```

Pushing this tag starts `.github/workflows/chinese-release.yml`. The workflow checks out the pinned upstream 1.1.2 source, applies the localization patches, builds and signs the APK, and publishes the APK as the GitHub Release asset.

## 4. Important installation and update behavior

- The app keeps the upstream package ID `com.esde.companion`.
- The release signing key must remain unchanged for every future release.
- Preview builds use a runner-generated Debug certificate, not the stable release key. Android may reject an update over a build signed by a different certificate. Back up app settings and be prepared to uninstall the preview before installing the formal release.
- An existing official upstream installation may also have a different signing certificate. Android does not permit replacing an app signed by a different key in place.
- The in-app update checker for this edition points to this repository's Releases, so future updates must be published here with the same signing key.
