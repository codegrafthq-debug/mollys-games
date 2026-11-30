/* Molly Billing — Google Play Billing for the Android app (Capacitor).
   Only runs inside the app (window.Capacitor present). The web build keeps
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
