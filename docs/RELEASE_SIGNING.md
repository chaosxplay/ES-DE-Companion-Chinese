# Release Signing

## Official Release Signing

Official Android APK releases are signed using the repository's dedicated release keystore.

The signing configuration is stored in GitHub Actions Repository Secrets.

The following four secrets are required by the official release workflow:

- `ANDROID_KEYSTORE_BASE64`
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`

## Keystore Protection

The release keystore is the permanent signing identity for this application.

- Keep the original `.jks` keystore in secure offline storage.
- Maintain at least two independent backups.
- Keep the keystore credentials file in secure offline storage.
- Never commit the keystore, credentials, passwords, or exported secret values to this repository.
- Never print signing secrets in workflow logs.
- Do not regenerate or replace the keystore for routine releases.

## Future Releases

The official release workflow uses the four GitHub Actions secrets to sign release APKs.

Before publishing an update, ensure that all four secrets remain configured and that the original keystore is available in the offline backups.

**Important:** Replacing the signing keystore changes the application's signing identity and may prevent existing installations from accepting future APK updates.

If a secret needs to be restored, use the original backed-up keystore and credentials. Do not generate a new signing key as a routine recovery procedure.
