# Build the Android APK from GitHub (using your phone)

This repository now includes a native Android WebView wrapper and a GitHub Actions workflow. GitHub builds the APK in the cloud; you do not need Android Studio or a PC.

## Important: deploy the backend first

The APK is a mobile shell for the existing FastAPI web app. It does **not** contain the Python server. Deploy this repository's FastAPI backend to an HTTPS hosting provider first, and confirm that opening the backend URL in a phone browser displays the paper-trading dashboard.

The app is paper trading only. It does not place real orders. Configure Zerodha credentials only on the backend as environment secrets; never put API keys or access tokens in the Android app or GitHub source.

## Set the backend URL in GitHub

1. Open your repository on GitHub in your mobile browser.
2. Go to **Settings → Secrets and variables → Actions → Variables**.
3. Tap **New repository variable**.
4. Name: `PAPER_TRADING_SERVER_URL`
5. Value: your deployed HTTPS backend URL, for example `https://your-app.example.com`
6. Save the variable.

Do not use a URL ending in `/docs`; use the base URL where the dashboard opens.

## Build the APK

1. Open the repository → **Actions**.
2. Select **Build Android APK**.
3. Tap **Run workflow** → **Run workflow**.
4. Wait for the workflow to finish successfully (green check).
5. Open the completed workflow run.
6. Under **Artifacts**, tap `india-paper-trading-debug-apk` to download the ZIP.
7. Extract the ZIP on your Android phone and tap `app-debug.apk` to install it. If Android asks, allow installation from that browser/file manager.

A new APK is also built automatically when files under `android-app/` or the workflow are changed.

## Troubleshooting

- If the app shows “Backend URL is not configured yet”, set `PAPER_TRADING_SERVER_URL` and rebuild.
- If the app opens but cannot connect, check that the backend is deployed, publicly reachable, and uses HTTPS.
- The app loads the backend website inside a WebView. Market-data refresh and trading functions still depend on the backend and its configured provider.
- GitHub Actions stores the APK artifact for 30 days. Download it before it expires.

## Build locally (optional)

From the `android-app` folder with JDK 17 and Gradle 8.9 installed:

```bash
gradle assembleDebug -PSERVER_URL="https://your-backend.example.com"
```

APK output: `app/build/outputs/apk/debug/app-debug.apk`.
