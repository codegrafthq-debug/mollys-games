/* Molly Nav — visible Home button on game pages so players can get back
   to the Molly's Games home screen and switch games. The Android hardware
   back button is handled natively in MainActivity. */
(function () {
  if (document.getElementById("mollyHomeBtn")) return;
  var btn = document.createElement("a");
  btn.id = "mollyHomeBtn";
  btn.href = "index.html";
  btn.textContent = "\u2190 Home";
  btn.setAttribute("aria-label", "Back to Molly's Games home");
  btn.style.cssText = [
    "position:fixed",
    "left:calc(12px + env(safe-area-inset-left, 0px))",
    "bottom:calc(12px + env(safe-area-inset-bottom, 0px))",
    "z-index:99990",
    "display:inline-flex",
    "align-items:center",
    "min-height:48px",
    "padding:10px 18px",
    "border-radius:999px",
    "border:3px solid #000",
    "background:#FFDD46",
    "color:#000",
    "font-family:system-ui,-apple-system,'Segoe UI',sans-serif",
    "font-size:16px",
    "font-weight:800",
    "line-height:1",
    "text-decoration:none",
    "box-shadow:0 4px 0 #000",
    "-webkit-tap-highlight-color:transparent"
  ].join(";");
  /* Keep taps on the button from also triggering game input handlers. */
  ["pointerdown", "touchstart", "mousedown"].forEach(function (type) {
    btn.addEventListener(type, function (e) { e.stopPropagation(); }, { passive: true });
  });
  btn.addEventListener("click", function (e) {
    e.preventDefault();
    e.stopPropagation();
    window.location.href = "index.html";
  });
  document.body.appendChild(btn);
})();
