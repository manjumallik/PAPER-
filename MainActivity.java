package com.india.papertrading;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.widget.TextView;
import android.view.Gravity;
import android.graphics.Typeface;

public class MainActivity extends Activity {
    private WebView webView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String url = BuildConfig.SERVER_URL;
        if (url.contains("replace-with-your-backend")) {
            TextView message = new TextView(this);
            message.setText("India Paper Trading\n\nBackend URL is not configured yet.\n\nSet the GitHub Actions variable PAPER_TRADING_SERVER_URL to your deployed HTTPS backend URL, then rebuild the APK.");
            message.setGravity(Gravity.CENTER);
            message.setPadding(32, 32, 32, 32);
            message.setTextSize(18);
            message.setTypeface(null, Typeface.BOLD);
            setContentView(message);
            return;
        }

        webView = new WebView(this);
        setContentView(webView);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(false);
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return false;
            }
        });
        webView.loadUrl(url);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
