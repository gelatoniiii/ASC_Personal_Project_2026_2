// Event-handler checks with a simulated DOM, not a real browser/bfcache test.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function page() {
  const events = new Map();
  const style = { visibility: "" };
  let reloads = 0;
  vm.runInNewContext(
    fs.readFileSync(path.join(__dirname, "../static/history-privacy.js"), "utf8"),
    {
      document: { documentElement: { style } },
      window: {
        addEventListener: (type, handler) => events.set(type, handler),
        location: { reload: () => { reloads++; } },
      },
    },
  );
  return { events, style, reloads: () => reloads };
}

test("leaving the page conceals sensitive content", () => {
  const p = page();
  p.events.get("pagehide")({ persisted: true });
  assert.equal(p.style.visibility, "hidden");
  assert.equal(p.reloads(), 0);
});

test("a restored document stays hidden and requests a server reload", () => {
  const p = page();
  p.events.get("pagehide")({ persisted: true });
  p.events.get("pageshow")({ persisted: true });
  assert.equal(p.style.visibility, "hidden");
  assert.equal(p.reloads(), 1);
});

test("restoration reloads even if pagehide was not observed", () => {
  const p = page();
  p.events.get("pageshow")({ persisted: true });
  assert.equal(p.style.visibility, "hidden");
  assert.equal(p.reloads(), 1);
});

test("a fresh response is visible and does not enter a reload loop", () => {
  const p = page();
  p.style.visibility = "hidden";
  p.events.get("pageshow")({ persisted: false });
  assert.equal(p.style.visibility, "");
  assert.equal(p.reloads(), 0);
});
