#!/usr/bin/env python3
"""Apply Google Play Billing to the Android (Capacitor) copies of the games.

Turns the Lovable web files in www/ into the Android variants:
- molly-pass.js  -> Android variant of the shared paywall: same design/API,
  but plan buttons call Play Billing instead of Stripe links, Restore calls
  the billing plugin, and api() is a no-op (no server in the offline app).
- molly-billing.js (new) -> Capacitor bootstrap for capacitor-plugin-cdv-purchase:
  registers molly_pass_monthly / molly_pass_yearly, restores ownership on
  launch, sets localStorage.mollyPass on approved/owned.
- cdv-store.js (new) -> copy of the plugin's www/store.js.
- flappy-molly.html -> relative script paths, Stripe fallback buttons replaced
  with billing buttons + Restore, Google Play note, mollypass-changed listener.
- mollys-world.html -> fresh file from Lovable (the .new download), relative
  script paths.
- index.html -> billing scripts + Molly Pass status line.

Fails loudly if any expected marker is gone, so a changed upstream file never
gets a silent half-patch. Safe to re-run: refuses if already patched.
Usage: python3 apply-play-billing.py   (run from workspace/molly-android/app)
"""
import re, shutil, sys, os

APP = os.path.dirname(os.path.abspath(__file__))
WWW = os.path.join(APP, "www")

def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)

def need(s, marker, where):
    assert marker in s, f"marker missing in {where}: {marker!r} — upstream file changed, inspect first"

# ---------------------------------------------------------------- molly-billing.js
MOLLY_BILLING_JS = """/* Molly Billing — Google Play Billing for the Android app (Capacitor).
   Only runs inside the app (window.Capacitor present). The web build uses
   its own checkout and never loads this file. Products are created in Play Console:
   molly_pass_monthly ($1.99/mo) and molly_pass_yearly ($17.99/yr), each with
   a 3-day free trial on its base plan. Ownership is stored in
   localStorage.mollyPass, the same key the web hub uses. */
(function () {
  if (!window.Capacitor) return;
  var MONTHLY = 'molly_pass_monthly';
  var YEARLY = 'molly_pass_yearly';
  function setPass() { try { localStorage.setItem('mollyPass', '1'); } catch (e) {} }
  function hasPass() { try { return localStorage.getItem('mollyPass') === '1'; } catch (e) { return false; } }
  function announce() { try { document.dispatchEvent(new CustomEvent('mollypass-changed')); } catch (e) {} }

  function initStore() {
    var store = window.CdvPurchase && window.CdvPurchase.store;
    if (!store) return;
    store.register([
      { id: MONTHLY, type: CdvPurchase.ProductType.PAID_SUBSCRIPTION, platform: CdvPurchase.Platform.GOOGLE_PLAY },
      { id: YEARLY, type: CdvPurchase.ProductType.PAID_SUBSCRIPTION, platform: CdvPurchase.Platform.GOOGLE_PLAY }
    ]);
    store.when()
      .approved(function (tx) {
        if (tx.isAcknowledged) { tx.finish(); return; } // already delivered
        setPass();
        tx.finish();
        if (window.MollyPass && window.MollyPass.hide) window.MollyPass.hide();
        announce();
      })
      .verified(function (receipt) { receipt.finish(); });
    store.initialize().then(function () {
      if (store.owned(MONTHLY) || store.owned(YEARLY)) { setPass(); announce(); }
    }).catch(function () {});
    window.MollyBilling = {
      buyPass: function (id) {
        var p = store.get(id);
        var offer = p && p.getOffer();
        if (offer) offer.order();
      },
      restorePass: function () { store.restorePurchases(); },
      isActive: hasPass
    };
  }

  function bootstrap() {
    window.CdvPurchaseCapacitor = { installed: true };
    try { window.Capacitor.registerPlugin('PurchasePlugin'); } catch (e) {}
    var s = document.createElement('script');
    s.src = 'cdv-store.js';
    s.onload = initStore;
    document.head.appendChild(s);
  }

  // Capacitor injects window.Capacitor before page scripts run; retry briefly
  // in case this file loads first.
  var tries = 0;
  (function wait() {
    if (window.Capacitor) { bootstrap(); return; }
    if (++tries < 25) setTimeout(wait, 200);
  })();
})();
"""

# ------------------------------------------------------- molly-pass.js (Android)
MOLLY_PASS_ANDROID_JS = """/* Molly Pass — Android variant of the shared paywall.
   Same window.MollyPass API and same design as the web hub's molly-pass.js,
   but purchases go through Google Play Billing (window.MollyBilling) instead
   of web checkout links, Restore uses the Play Billing restore flow, and api() is
   a no-op: the Android app is offline, so there is no cloud save in v1
   (the pet save stays in localStorage, exactly as before). */
(function () {
  if (window.MollyPass) return;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function uuid() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
      var r = (Math.random() * 16) | 0; return (c === "x" ? r : (r & 3) | 8).toString(16);
    });
  }
  var M = {
    MONTHLY: 'molly_pass_monthly',
    YEARLY: 'molly_pass_yearly',
    isActive: function () {
      try { if (new URLSearchParams(location.search).get("pass") === "1") return true; } catch (e) {}
      return get("mollyPass") === "1";
    },
    deviceId: function () {
      var id = get("mollyDeviceId");
      if (!id) { id = uuid(); set("mollyDeviceId", id); }
      return id;
    },
    api: function () { return Promise.resolve({}); }, // no server in the app
    hide: function () { var o = document.getElementById("mollyPassOverlay"); if (o) o.remove(); },
    show: function (opts) {
      opts = opts || {};
      M.hide();
      if (!document.getElementById("mollyPassStyle")) {
        var st = document.createElement("style"); st.id = "mollyPassStyle";
        st.textContent =
          "#mollyPassOverlay{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;background:rgba(10,40,20,.6);padding:16px;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}" +
          "#mollyPassOverlay .mp-card{background:#f3fbe9;color:#1f3d1a;border:4px solid #2f8f2f;border-radius:22px;max-width:360px;width:100%;padding:22px 20px;text-align:center;box-shadow:0 10px 0 #1f6b1f}" +
          "#mollyPassOverlay .mp-parrot{font-size:46px;line-height:1}" +
          "#mollyPassOverlay h2{margin:8px 0 4px;font-size:24px;font-weight:900;color:#2f8f2f}" +
          "#mollyPassOverlay p{margin:6px 0 12px;font-size:14px;line-height:1.4}" +
          "#mollyPassOverlay .mp-plan{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:10px 0;padding:14px 16px;border-radius:14px;background:#4caf50;color:#fff;font-weight:800;border:3px solid #2f8f2f;width:100%;font:inherit;cursor:pointer;text-align:left}" +
          "#mollyPassOverlay .mp-plan.year{background:#ffcc33;color:#4a3500;border-color:#d99e00}" +
          "#mollyPassOverlay .mp-save{background:#e8452c;color:#fff;font-size:11px;padding:3px 7px;border-radius:999px}" +
          "#mollyPassOverlay .mp-links{display:flex;justify-content:center;gap:14px;flex-wrap:wrap;margin-top:10px;font-size:13px}" +
          "#mollyPassOverlay .mp-links a,#mollyPassOverlay .mp-links button{color:#2f6f2f;background:none;border:0;text-decoration:underline;cursor:pointer;font:inherit}";
        document.head.appendChild(st);
      }
      var o = document.createElement("div");
      o.id = "mollyPassOverlay"; o.setAttribute("role", "dialog"); o.setAttribute("aria-label", "Molly Pass");
      o.innerHTML =
        '<div class="mp-card"><div class="mp-parrot">🦜</div>' +
        "<h2>Unlock with Molly Pass</h2>" +
        "<p>" + (opts.reason ? opts.reason + " " : "") + "One pass for both games: unlimited Flappy plays, every shop item in Molly's World, and 2× coins &amp; XP.</p>" +
        '<button type="button" class="mp-plan" data-mp-buy="molly_pass_monthly"><span>MONTHLY</span><span>$1.99 / month</span></button>' +
        '<button type="button" class="mp-plan year" data-mp-buy="molly_pass_yearly"><span>YEARLY</span><span>$17.99 / year</span><span class="mp-save">SAVE 25%</span></button>' +
        '<div class="mp-links"><button type="button" data-mp-restore>Already subscribed? Restore</button>' +
        '<button type="button" data-mp-close>Not now</button></div></div>';
      o.querySelectorAll("[data-mp-buy]").forEach(function (b) {
        b.addEventListener("click", function () {
          if (window.MollyBilling) window.MollyBilling.buyPass(b.getAttribute("data-mp-buy"));
        });
      });
      o.querySelector("[data-mp-restore]").addEventListener("click", function () {
        if (window.MollyBilling) window.MollyBilling.restorePass();
      });
      o.querySelector("[data-mp-close]").addEventListener("click", function () { M.hide(); if (opts.onClose) opts.onClose(); });
      document.body.appendChild(o);
    }
  };
  window.MollyPass = M;
})();
"""

def main():
    flappy_p = os.path.join(WWW, "flappy-molly.html")
    world_p = os.path.join(WWW, "mollys-world.html")
    world_new = os.path.join(WWW, "mollys-world.html.new")
    index_p = os.path.join(WWW, "index.html")
    pass_p = os.path.join(WWW, "molly-pass.js")
    billing_p = os.path.join(WWW, "molly-billing.js")
    store_p = os.path.join(WWW, "cdv-store.js")
    plugin_store = os.path.join(APP, "node_modules", "capacitor-plugin-cdv-purchase", "www", "store.js")

    # Refuse to run twice on the same files.
    for p in (flappy_p, world_p, index_p):
        if "PLAY_BILLING_ANDROID" in read(p):
            sys.exit("already patched for Play Billing — refusing to run twice")

    # 1. Molly's World: fresh file from Lovable, relative script paths.
    need(read(world_new), '<script src="/molly-pass.js">', "mollys-world.html.new")
    shutil.copy(world_new, world_p)
    w = read(world_p)
    w = w.replace('<script src="/molly-pass.js"></script>',
                  '<script src="molly-billing.js"></script>\n<script src="molly-pass.js"></script>\n<!-- PLAY_BILLING_ANDROID -->')
    write(world_p, w)
    print("mollys-world.html: refreshed from Lovable + billing scripts")

    # 2. Shared paywall: Android variant (Play Billing, no Stripe, no server).
    write(pass_p, MOLLY_PASS_ANDROID_JS)
    assert "buy.stripe.com" not in read(pass_p)
    print("molly-pass.js: Android variant written (no Stripe links)")

    # 3. Billing bootstrap + store runtime.
    write(billing_p, MOLLY_BILLING_JS)
    need(read(plugin_store), "CdvPurchase", "plugin store.js")
    shutil.copy(plugin_store, store_p)
    print("molly-billing.js + cdv-store.js written")

    # 4. Flappy Molly.
    f = read(flappy_p)
    need(f, '<script src="/molly-pass.js">', "flappy-molly.html")
    need(f, "buy.stripe.com/14AbJ1bIr9WY3BI7JCfMA02", "flappy-molly.html")
    need(f, 'wireBtn("paywallCloseBtn", closePaywall);', "flappy-molly.html")
    f = f.replace('<script src="/molly-pass.js"></script>',
                  '<script src="molly-billing.js"></script>\n<script src="molly-pass.js"></script>\n<!-- PLAY_BILLING_ANDROID -->')
    f = f.replace(
        '<a class="plan-btn" href="https://buy.stripe.com/14AbJ1bIr9WY3BI7JCfMA02" target="_blank" rel="noopener noreferrer"><span class="plan-name">MONTHLY</span><span class="plan-price">$1.99 / month</span></a>',
        '<button type="button" class="plan-btn" data-mp-buy="molly_pass_monthly"><span class="plan-name">MONTHLY</span><span class="plan-price">$1.99 / month</span></button>')
    f = f.replace(
        '<a class="plan-btn year" href="https://buy.stripe.com/3cIaEX9Aj7OQ0pw2pifMA03" target="_blank" rel="noopener noreferrer"><span class="plan-name">YEARLY</span><span class="plan-price">$17.99 / year</span><span class="save-tag">SAVE 25%</span></a>',
        '<button type="button" class="plan-btn year" data-mp-buy="molly_pass_yearly"><span class="plan-name">YEARLY</span><span class="plan-price">$17.99 / year</span><span class="save-tag">SAVE 25%</span></button>')
    f = f.replace(
        "Pay securely with Stripe. After paying, you'll come straight back here and unlimited plays unlock automatically.",
        "Pay securely with Google Play. Your subscription unlocks unlimited plays on this device.")
    f = f.replace(
        '<button class="ghost-btn" id="paywallCloseBtn" type="button">NOT NOW</button>',
        '<button class="ghost-btn" id="paywallCloseBtn" type="button">NOT NOW</button>\n        <button class="ghost-btn" id="paywallRestoreBtn" type="button">RESTORE PURCHASES</button>')
    f = f.replace(
        'wireBtn("paywallCloseBtn", closePaywall);',
        'wireBtn("paywallCloseBtn", closePaywall);\n'
        '  document.querySelectorAll("[data-mp-buy]").forEach(function (b) {\n'
        '    b.addEventListener("click", function () {\n'
        '      if (window.MollyBilling) window.MollyBilling.buyPass(b.getAttribute("data-mp-buy"));\n'
        '    });\n'
        '  });\n'
        '  wireBtn("paywallRestoreBtn", function () { if (window.MollyBilling) window.MollyBilling.restorePass(); });\n'
        '  document.addEventListener("mollypass-changed", function () {\n'
        '    try { subscribed = !!localStorage.getItem(SUB_KEY) || localStorage.getItem("mollyPass") === "1"; } catch (e) {}\n'
        '    if (subscribed) { paywallOverlay.hidden = true; updatePlayStatus(); }\n'
        '  });')
    # Buttons need pointer + font reset on top of the .plan-btn rules.
    f = f.replace(
        "  .plan-btn:active{ transform:translateY(4px); box-shadow:0 2px 0 #000; }",
        "  .plan-btn:active{ transform:translateY(4px); box-shadow:0 2px 0 #000; }\n"
        "  button.plan-btn{ cursor:pointer; text-align:left; }")
    assert "buy.stripe.com" not in f, "Stripe links remain in flappy-molly.html"
    write(flappy_p, f)
    print("flappy-molly.html: Stripe buttons -> Play Billing, Restore added")

    # 5. Hub chooser: billing scripts + Pass status.
    h = read(index_p)
    need(h, '<footer>Starring Molly, the green parrot</footer>', "index.html")
    h = h.replace(
        "  footer { margin-top: auto; padding-top: 22px; font-size: 13px; color: #6b8f5e; text-align: center; }",
        "  footer { margin-top: auto; padding-top: 22px; font-size: 13px; color: #6b8f5e; text-align: center; }\n"
        "  .pass-status { margin-top: 14px; font-size: 14px; font-weight: 700; color: #2f7d32; }\n"
        "  .pass-status a { color: #2f7d32; }")
    h = h.replace(
        '    <p class="tagline">Two games. One very cheeky parrot.</p>',
        '    <p class="tagline">Two games. One very cheeky parrot.</p>\n    <p class="pass-status" id="passStatus"></p>')
    h = h.replace(
        "  <footer>Starring Molly, the green parrot</footer>",
        "  <footer>Starring Molly, the green parrot</footer>\n"
        "  <!-- PLAY_BILLING_ANDROID -->\n"
        "  <script src=\"molly-billing.js\"></script>\n"
        "  <script src=\"molly-pass.js\"></script>\n"
        "  <script>\n"
        "    function renderPass() {\n"
        "      var el = document.getElementById('passStatus');\n"
        "      var active = false;\n"
        "      try { active = localStorage.getItem('mollyPass') === '1'; } catch (e) {}\n"
        "      if (active) { el.textContent = '\\u2605 Molly Pass active — unlimited plays'; }\n"
        "      else { el.innerHTML = '<a href=\"#\" id=\"getPassLink\">Get Molly Pass — $1.99/month</a>';\n"
        "        document.getElementById('getPassLink').addEventListener('click', function (ev) {\n"
        "          ev.preventDefault();\n"
        "          if (window.MollyPass) window.MollyPass.show({});\n"
        "        }); }\n"
        "    }\n"
        "    document.addEventListener('mollypass-changed', renderPass);\n"
        "    renderPass();\n"
        "  </script>")
    write(index_p, h)
    print("index.html: Pass status + billing scripts")

    # Final sweep: no Stripe payment links anywhere in www/, and no Stripe
    # mentions in our own files (cdv-store.js is the plugin's generic
    # cross-platform runtime — its Stripe code paths are inert on Android).
    for name in os.listdir(WWW):
        if name.endswith((".html", ".js")):
            s = read(os.path.join(WWW, name))
            assert "buy.stripe.com" not in s, f"Stripe link remains in {name}"
            if name != "cdv-store.js":
                assert "Stripe" not in s, f"Stripe mention remains in {name}"
    print("OK: no Stripe payment links remain in www/")

if __name__ == "__main__":
    main()
