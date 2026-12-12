package uz.asalari.app;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

/**
 * AsalAri Pro on an Android phone: the CRM full screen, without a browser bar. By default the pages
 * come from the cloud server (BuildFlags.URL); a build with -Url http://localhost:5190/ uses the
 * computer over USB (adb reverse) instead. Links to other sites open in the phone's browser.
 */
public class MainActivity extends Activity {
    private static final String URL = BuildFlags.URL;
    private static final boolean LOCAL = URL.startsWith("http://localhost");
    private static final int BG = Color.rgb(28, 20, 8);
    private static final int PICK_FILE = 1;

    private WebView web;
    private ValueCallback<Uri[]> pendingFiles;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        // Debug builds can be inspected from the computer (chrome://inspect), which the tests use.
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0 || BuildFlags.INSPECTABLE) {
            WebView.setWebContentsDebuggingEnabled(true);
        }
        web = new WebView(this);
        web.setBackgroundColor(BG);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setSupportZoom(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (uri.toString().startsWith(URL)) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) showOffline();
            }
        });
        // File inputs (for example a photo) open the phone's picker.
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (pendingFiles != null) pendingFiles.onReceiveValue(null);
                pendingFiles = callback;
                try {
                    startActivityForResult(params.createIntent(), PICK_FILE);
                } catch (Exception e) {
                    pendingFiles = null;
                    return false;
                }
                return true;
            }
        });
        // Android 15+ draws apps under the status and navigation bars: keep the page between them.
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(BG);
        frame.addView(web, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        if (Build.VERSION.SDK_INT >= 30) {
            frame.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
                @Override
                public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
                    Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                    v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                    return WindowInsets.CONSUMED;
                }
            });
        }
        setContentView(frame);
        if (state != null) web.restoreState(state);
        else web.loadUrl(URL);
    }

    private void showOffline() {
        String html = "<!doctype html><meta name='viewport' content='width=device-width,initial-scale=1'>"
                + "<body style='margin:0;height:100vh;display:grid;place-content:center;gap:18px;padding:32px;"
                + "background:#1c1408;color:#fbf3e4;font-family:sans-serif;text-align:center'>"
                + (LOCAL
                        ? "<h2 style='margin:0'>Kompyuterga ulanmadi</h2>"
                        + "<p style='color:#c9b99c;line-height:1.5;margin:0'>Telefonni USB kabel bilan ulang va kompyuterda "
                        + "<b style='color:#fbf3e4'>npm run telefon</b> buyrug'ini ishga tushiring (AsalAri ilovasi ham ochiq bo'lsin).</p>"
                        : "<h2 style='margin:0'>Serverga ulanmadi</h2>"
                        + "<p style='color:#c9b99c;line-height:1.5;margin:0'>Internet borligini tekshiring. Server uzoq vaqt "
                        + "ishlatilmagan bo'lsa, uyg'onishi uchun bir daqiqa kerak bo'ladi.</p>")
                + "<button onclick=\"location.href='" + URL + "'\" style='margin:8px auto 0;padding:14px 32px;border:0;"
                + "border-radius:999px;background:#f0a020;color:#1c1408;font-size:17px;font-weight:700'>Qayta urinish</button></body>";
        web.loadDataWithBaseURL(URL, html, "text/html", "utf-8", null);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == PICK_FILE && pendingFiles != null) {
            pendingFiles.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
            pendingFiles = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // The back gesture first closes an open dialog, then goes back a page; on the first page it closes the app.
    @Override
    public void onBackPressed() {
        web.evaluateJavascript(
                "(function(){var d=document.querySelector('[role=dialog]');"
                        + "if(d){document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return 'ok';}"
                        + "return 'none';})()",
                new ValueCallback<String>() {
                    @Override
                    public void onReceiveValue(String value) {
                        if ("\"ok\"".equals(value)) return;
                        if (web.canGoBack()) web.goBack();
                        else finish();
                    }
                });
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }
}
