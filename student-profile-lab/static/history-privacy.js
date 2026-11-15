"use strict";

// This protects a restored screen; authorization always remains on the server.
window.addEventListener("pagehide", () => {
  // Keep sensitive content hidden in a possible back/forward-cache snapshot.
  document.documentElement.style.visibility = "hidden";
});

window.addEventListener("pageshow", (event) => {
  if (event.persisted) {
    // Keep the restored document hidden until a fresh GET checks the DB session.
    document.documentElement.style.visibility = "hidden";
    window.location.reload();
    return;
  }
  document.documentElement.style.visibility = "";
});
