/* After a change of Jinn's own design the new page has to say that it runs. If it does not, the
   server brings the old one back (redesign.py), and this loads it. */
(() => {
  "use strict";
  let fresh = "", said = false;
  try { fresh = sessionStorage.getItem("jinn.changed") || ""; } catch { /* then nothing is reported */ }
  if (!fresh) return;
  const tell = (error) => {
    if (said) return;
    said = true;
    try { sessionStorage.removeItem("jinn.changed"), error && sessionStorage.setItem("jinn.reverted", "1"); } catch { /* it stays a report */ }
    fetch("/api/look", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ error }) }).catch(() => {});
    if (error) setTimeout(() => location.reload(), 2500);
  };
  addEventListener("error", (event) => event.message && tell(`${event.message} (${(event.filename || "").split("/").pop()}:${event.lineno})`));
  setTimeout(() => tell(window.jinn?.stage && window.jinn?.city && document.querySelector("#clock") ? "" : "a part of the page is missing"), 6000);
})();
