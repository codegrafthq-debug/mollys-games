package com.beyonddscience.mollygames;

import android.os.Bundle;
import android.webkit.WebView;
import androidx.activity.OnBackPressedCallback;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // Android back button / back gesture:
        // - inside a game (Flappy Molly or Molly's World) -> go to the
        //   Molly's Games home screen so the player can switch games
        // - on the home screen -> exit the app as normal
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                WebView webView = (getBridge() != null) ? getBridge().getWebView() : null;
                String url = (webView != null) ? webView.getUrl() : null;
                if (webView != null && url != null
                        && (url.contains("flappy-molly.html") || url.contains("mollys-world.html"))) {
                    webView.loadUrl("https://localhost/index.html");
                } else {
                    // Home screen (or unknown page): let the system handle
                    // it, which exits the app.
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });
    }
}
