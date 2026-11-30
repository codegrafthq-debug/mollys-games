# Molly's Games — Android app

Capacitor wrapper around the Molly's Games web hub (Flappy Molly + Molly's World).
App ID: `com.beyonddscience.mollygames`. The web content in `www/` works offline.

## Why this repo exists
The local build machine cannot run Gradle (its sandbox blocks TCP from Java
processes, which the Gradle daemon needs), so release builds run in the cloud
via GitHub Actions (`.github/workflows/android.yml`).

## Build the .aab (cloud)
1. Push this project to a GitHub repo (branch `main`).
2. In the repo, add these Actions secrets (Settings → Secrets → Actions):
   - `KEYSTORE_BASE64` — base64 of `molly-games-release.keystore`
     (`base64 -w0 molly-games-release.keystore`)
   - `KEYSTORE_PASSWORD`, `KEY_ALIAS` (`mollygames`), `KEY_PASSWORD`
     — from `.keystore-credentials` (kept OUT of the repo; back it up safely)
3. Run the workflow (Actions → Build Molly's Games → Run workflow).
4. Download the `mollys-games-release` artifact — it contains `app-release.aab`.

## Back up the keystore
`molly-games-release.keystore` + its passwords are the ONLY way to sign future
updates of this app. If they are lost, the app can never be updated on Google
Play — a new listing would be needed. Keep copies somewhere safe, separate
from this repo. The keystore is git-ignored on purpose.

## Local dev (no build)
- `npx cap sync android` copies `www/` into the native project.
- `npx cap open android` opens it in Android Studio (on a machine that has one).
