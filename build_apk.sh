#!/bin/bash
set -e

echo "🤖 Building AI Agent APK..."

# ---- Clean previous build ----
rm -rf obj classes.dex build.apk *.class

# ---- 1. Create AndroidManifest.xml ----
cat > AndroidManifest.xml << 'MANIFEST'
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.aiagent.assistant"
    android:versionCode="1"
    android:versionName="1.0">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />

    <application
        android:allowBackup="true"
        android:label="AI Agent"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.DarkActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:configChanges="orientation|screenSize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
MANIFEST

# ---- 2. Create MainActivity.java (WebView that loads local Flask) ----
cat > MainActivity.java << 'JAVA'
package com.aiagent.assistant;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebSettings;
import android.view.WindowManager;

public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        WebView webView = new WebView(this);
        webView.setWebViewClient(new WebViewClient());
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);

        // Start Flask server in background (Termux will handle this)
        // We'll load the web UI directly from the Python agent
        webView.loadUrl("http://localhost:5000");

        setContentView(webView);
    }
}
JAVA

# ---- 3. Compile Java ----
echo "📦 Compiling Java..."
ecj -d . MainActivity.java

# ---- 4. Convert to DEX ----
echo "🧱 Creating DEX..."
dx --dex --output=classes.dex .

# ---- 5. Create APK with aapt ----
echo "📁 Packaging APK..."
aapt package -f -M AndroidManifest.xml -S res -I $PREFIX/share/java/android.jar -F build.apk
aapt add build.apk classes.dex

# ---- 6. Generate debug keystore (once) ----
if [ ! -f debug.keystore ]; then
    echo "🔑 Creating debug keystore..."
    keytool -genkey -v -keystore debug.keystore -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US" 2>/dev/null
fi

# ---- 7. Sign APK ----
echo "✍️ Signing APK..."
jarsigner -keystore debug.keystore -storepass android -keypass android build.apk androiddebugkey

echo "✅ APK built: $(pwd)/build.apk"
echo "Install it with: cp build.apk /sdcard/ && termux-open /sdcard/build.apk"
