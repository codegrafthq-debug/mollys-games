/* Molly Pass — Android variant of the shared paywall.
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
