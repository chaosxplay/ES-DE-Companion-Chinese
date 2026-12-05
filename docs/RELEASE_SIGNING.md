# Release signing setup (GitHub-only workflow)

No local Git clone or Android development environment is required. The repository includes a manual GitHub Actions workflow that creates the Android signing keystore on a temporary GitHub-hosted runner and uploads only an encrypted archive.

## 1. Set an export-encryption password

Open [Repository Settings → Secrets and variables → Actions](https://github.com/chaosxplay/ES-DE-Companion-Chinese/settings/secrets/actions) and add a repository secret:

- Name: `KEYSTORE_EXPORT_PASSWORD`
- Value: a unique, strong password of at least 20 characters

This password encrypts the one-time download bundle. Keep it until you have decrypted the artifact. Do not reuse your GitHub account password.

## 2. Run the key-generation workflow

1. Open [Actions → Generate encrypted Android release keystore](https://github.com/chaosxplay/ES-DE-Companion-Chinese/actions/workflows/generate-release-keystore.yml).
2. Click **Run workflow**.
3. Select branch `main` and run it.
4. Wait for the workflow to complete successfully.
5. Open that run and download the artifact named `encrypted-esde-companion-release-keystore`.

The artifact contains only an AES-256 encrypted ZIP. The temporary runner removes the plaintext keystore and credentials before the artifact is uploaded. The artifact expires after one day.

## 3. Verify the keystore on GitHub (optional, recommended)

You do not need to install Java or run `keytool` on Windows. The repository has a cloud verification workflow that uses JDK 17 on a temporary GitHub-hosted runner.

1. Open [Actions → Verify Android release keystore](https://github.com/chaosxplay/ES-DE-Companion-Chinese/actions/workflows/verify-release-keystore.yml).
2. Click **Run workflow**.
3. Enter the numeric run ID of the successful **Generate encrypted Android release keystore** run. You can find it in that run's URL, for example the number after `/actions/runs/`.
4. Click **Run workflow** and wait for the verification to finish.

The workflow downloads the encrypted artifact from that run, decrypts it using `KEYSTORE_EXPORT_PASSWORD`, and checks the JKS, the `esdecompanion` alias, the certificate, and the private-key password. It does not upload the keystore, credentials, or private key as an artifact. A successful result means the signing bundle is internally consistent.


## 4. Decrypt the bundle on Windows

The following commands use OpenSSL. Git for Windows commonly includes OpenSSL in Git Bash; if the `openssl` command is unavailable, install an OpenSSL build from a trusted source.

Open Git Bash in the folder containing `signing-bundle.zip.enc`, then run:

```bash
read -s -p "Export encryption password: " KEYSTORE_EXPORT_PASSWORD
echo
export KEYSTORE_EXPORT_PASSWORD
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
  -in signing-bundle.zip.enc -out signing-bundle.zip \
  -pass env:KEYSTORE_EXPORT_PASSWORD
unset KEYSTORE_EXPORT_PASSWORD
```

Extract `signing-bundle.zip`. Keep both files:
- `esde-companion-chinese-release.jks`
- `signing-credentials.txt`

The credentials file contains the keystore password, key alias, and key password. Store it securely with a separate backup of the JKS file. Do not upload either file to GitHub or send them in chat.

## 5. Add the four release-signing secrets

Open [Repository Settings → Secrets and variables → Actions](https://github.com/chaosxplay/ES-DE-Companion-Chinese/settings/secrets/actions).

Use the values from `signing-credentials.txt` and add:

| Secret name | Value |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | Base64 of the complete JKS file |
| `ANDROID_KEYSTORE_PASSWORD` | `ANDROID_KEYSTORE_PASSWORD` value from the credentials file |
| `ANDROID_KEY_ALIAS` | `ANDROID_KEY_ALIAS` value from the credentials file |
| `ANDROID_KEY_PASSWORD` | `ANDROID_KEY_PASSWORD` value from the credentials file |

To copy the JKS Base64 value in PowerShell (run from the folder containing the JKS file):

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\\esde-companion-chinese-release.jks")) | Set-Clipboard
```

Paste the clipboard value into the `ANDROID_KEYSTORE_BASE64` secret. The other three values are copied from `signing-credentials.txt`.

After all four release secrets are saved and the encrypted artifact has been decrypted and backed up, delete the temporary `KEYSTORE_EXPORT_PASSWORD` secret from GitHub Settings.

## 6. Create the formal Release from the GitHub website

No terminal or local repository is needed:

1. Open [Releases → Draft a new release](https://github.com/chaosxplay/ES-DE-Companion-Chinese/releases/new).
2. In **Choose a tag**, enter `v1.0.0-zh`.
3. Choose **Create new tag: v1.0.0-zh on publish**.
4. Set the target to `main`.
5. Use release title `ES-DE Companion 中文版 v1.0.0`.
6. Publish the release.

Publishing the tag starts `.github/workflows/chinese-release.yml`, which builds the pinned upstream 1.1.2 source, signs the APK with the four release secrets, and attaches the APK to the GitHub Release.

## 7. Important signing and installation notes

- The Android application ID remains `com.esde.companion`.
- The generated keystore is the permanent signing identity for this Chinese edition. Keep multiple offline backups. If it is lost, future APKs signed with a replacement key cannot update installations signed with this key.
- Preview APKs use a temporary GitHub runner Debug certificate. Android may reject an update over a preview build signed with a different certificate. Back up Companion settings and be prepared to uninstall the preview before installing the formal APK.
- An official upstream installation may also use a different signing key and may not be replaceable in place.
- Future releases must use the same keystore and update the version/tag deliberately.
