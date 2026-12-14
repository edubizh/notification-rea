// A read of real web pushes in one of the project's own Chrome profiles (Q-084). Observe only:
// nothing is injected into the site's page or its service worker, and this tool makes no request
// to any site. It talks to Chrome's debugging port on 127.0.0.1 and reads Chrome's own records.
//
//   node scripts/webpush-watch.mjs watch <port> <outdir> [--record]
//       Attach to the browser, switch on Chrome's log of push and notification events
//       (--record keeps the log on after this tool has gone), follow the service worker's
//       requests and console, and write everything to <outdir>/raw.jsonl (PRIVATE: payloads
//       hold the test user's id). A masked line per event goes to stdout.
//   node scripts/webpush-watch.mjs record <port>
//       Only switch that log on, and leave (for a start with the network held).
//   node scripts/webpush-watch.mjs allow <port> <origin>
//       Set the site's notification permission to Allow through Chrome's own settings page.
//   node scripts/webpush-watch.mjs setting <port> <origin>
//       Print what Chrome's settings page reports for the site's notification permission.
//   node scripts/webpush-watch.mjs banners <port>
//       Say whether this Chrome hands its notifications to macOS, which shows them as banners
//       on the screen (exit 1), or keeps them in its own message center (exit 0).
//   node scripts/webpush-watch.mjs gcm <port>
//       Print the state of Chrome's push connection (connected or not, the sites registered).
//   node scripts/webpush-watch.mjs targets <port>
//   node scripts/webpush-watch.mjs close <port>     (asks Chrome to quit, so it saves its files)
//
// Read raw.jsonl only with scripts/webpush-events.py, which masks ids.
//
// Nothing here may take the screen's focus: every tab is opened in the background, and no
// window is raised or activated (the Mac is its owner's, and he is working on it).
import { appendFileSync, mkdirSync } from "node:fs";

const [cmd, portArg, ...rest] = process.argv.slice(2);
const port = Number(portArg);
if (!cmd || !port) {
  console.error("usage: webpush-watch.mjs watch|record|allow|setting|banners|gcm|targets|close <port> ...");
  process.exit(2);
}
const BASE = `http://127.0.0.1:${port}`;
const now = () => new Date().toISOString();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const mask = (s) =>
  String(s)
    .replace(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi, "<uuid>")
    .replace(/[A-Za-z0-9_-]{40,}/g, "<long>")
    .replace(/\d{6,}/g, "<id>");

async function browserWs(waitMs = 0) {
  const end = Date.now() + waitMs;
  for (;;) {
    try {
      return (await (await fetch(`${BASE}/json/version`)).json()).webSocketDebuggerUrl;
    } catch (e) {
      if (Date.now() >= end) throw new Error(`no Chrome on port ${port}`);
      await sleep(200);
    }
  }
}

function client(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let id = 0;
  const pending = new Map();
  const handlers = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) {
      pending.get(d.id)(d);
      pending.delete(d.id);
    } else if (d.method) handlers.forEach((h) => h(d));
  };
  const ready = new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = () => rej(new Error("websocket error"));
  });
  const closed = new Promise((res) => (ws.onclose = res));
  const send = (method, params = {}, sessionId) =>
    new Promise((res) => {
      const i = ++id;
      pending.set(i, res);
      ws.send(JSON.stringify({ id: i, method, params, ...(sessionId ? { sessionId } : {}) }));
    });
  return { ws, send, on: (h) => handlers.push(h), ready, closed };
}

// A settings page of Chrome's own, opened in a new tab and closed again.
async function withSettingsPage(fn) {
  const c = client(await browserWs());
  await c.ready;
  // background: the tab must never come to the front of a screen somebody is working on.
  const { result: created } = await c.send("Target.createTarget", { url: "chrome://settings/content/notifications", background: true });
  const { result: att } = await c.send("Target.attachToTarget", { targetId: created.targetId, flatten: true });
  const sid = att.sessionId;
  const evalv = async (expression) => {
    const r = await c.send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }, sid);
    if (r.result?.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 600));
    return r.result?.result?.value;
  };
  try {
    for (let i = 0; i < 50; i++) {
      if ((await evalv("document.readyState === 'complete' && typeof chrome !== 'undefined' && typeof chrome.send === 'function'")) === true) break;
      await sleep(200);
    }
    return await fn(evalv);
  } finally {
    await c.send("Target.closeTarget", { targetId: created.targetId });
    c.ws.close();
  }
}

// The settings page asks the browser with cr.sendWithPromise; this is the same message, by hand.
const ASK = (origin) => `new Promise((resolve, reject) => {
  const id = 'q084_' + Math.random().toString(36).slice(2);
  const prev = window.cr && window.cr.webUIResponse;
  const timer = setTimeout(() => reject(new Error('no answer from the settings page')), 5000);
  window.cr = window.cr || {};
  const old = window.cr.webUIResponse;
  window.cr.webUIResponse = (cb, ok, value) => {
    if (cb === id) { clearTimeout(timer); window.cr.webUIResponse = old; resolve({ ok, value }); }
    else if (old) old(cb, ok, value);
  };
  chrome.send('getOriginPermissions', [id, ${JSON.stringify(origin)}, ['notifications']]);
})`;

if (cmd === "targets") {
  const list = await (await fetch(`${BASE}/json/list`)).json();
  for (const t of list) console.log(t.type, mask(t.url).slice(0, 120));
} else if (cmd === "close") {
  const c = client(await browserWs());
  await c.ready;
  c.send("Browser.close");
  await Promise.race([c.closed, sleep(8000)]);
  console.log(now(), "asked Chrome to quit");
} else if (cmd === "banners") {
  // Would a push put a banner on the Mac's screen? Chrome records once, when it sets up its
  // notification bridge, whether it hands notifications to macOS (mean 1.0) or keeps them in
  // its own message center (mean 0.0). Exit 0 only for the second; no sample counts as unsafe.
  const c = client(await browserWs());
  await c.ready;
  const url = "chrome://histograms/#Notifications.UsingSystemNotificationCenter";
  let m = null;
  // Chrome sets the bridge up some seconds after its start: ask up to six times.
  for (let i = 0; i < 6 && !m; i++) {
    const { result: created } = await c.send("Target.createTarget", { url, background: true });
    const { result: att } = await c.send("Target.attachToTarget", { targetId: created.targetId, flatten: true });
    try {
      await sleep(2500);
      const r = await c.send("Runtime.evaluate", { expression: "document.body ? document.body.innerText : ''", returnByValue: true }, att.sessionId);
      m = String(r.result?.result?.value || "").match(/UsingSystemNotificationCenter recorded (\d+) samples?, mean = ([0-9.]+)/);
    } finally {
      await c.send("Target.closeTarget", { targetId: created.targetId });
    }
  }
  c.ws.close();
  if (!m) {
    console.log(now(), "no sample: Chrome has not said where its notifications go. Treat as unsafe.");
    process.exit(1);
  }
  const system = Number(m[2]) > 0;
  console.log(now(), system
    ? `macOS shows this Chrome's notifications: a push WOULD put a banner on the screen (mean ${m[2]})`
    : `Chrome keeps its notifications in its own message center: no banner (mean ${m[2]})`);
  process.exit(system ? 1 : 0);
} else if (cmd === "gcm") {
  // The state of Chrome's push connection, from its own page chrome://gcm-internals. Printed:
  // the client's and the connection's state, the check-in times, and the sites registered for
  // push (their origins only). The device's ids on that page are never printed. Exit 1 if the
  // page gave no connection state.
  const c = client(await browserWs());
  await c.ready;
  const { result: created } = await c.send("Target.createTarget", { url: "chrome://gcm-internals", background: true });
  const { result: att } = await c.send("Target.attachToTarget", { targetId: created.targetId, flatten: true });
  const WANT = /^(GCM Client State|Connection State|Last Checkin|Next Checkin|Registered App Ids)\s*(.*)$/;
  let rows = null;
  try {
    for (let i = 0; i < 16 && !rows; i++) {
      await sleep(500);
      const r = await c.send("Runtime.evaluate", { expression: "document.body ? document.body.innerText : ''", returnByValue: true }, att.sessionId);
      const found = String(r.result?.result?.value || "")
        .split("\n")
        .map((s) => s.replace(/\s+/g, " ").trim().match(WANT))
        .filter(Boolean);
      if (found.some((m) => m[1] === "Connection State" && m[2])) rows = found;
    }
  } finally {
    await c.send("Target.closeTarget", { targetId: created.targetId });
    c.ws.close();
  }
  if (!rows) {
    console.log(now(), "gcm: chrome://gcm-internals gave no connection state");
    process.exit(1);
  }
  const parts = rows.map((m) => {
    if (m[1] !== "Registered App Ids") return `${m[1]}: ${mask(m[2])}`;
    const sites = [...m[2].matchAll(/wp:(https?:\/\/[^#,\s]+)/g)].map((x) => x[1].replace(/\/$/, ""));
    return `registered for push: ${sites.length ? sites.join(" ") : "none"}`;
  });
  console.log(now(), "gcm", parts.join(" | "));
} else if (cmd === "record") {
  // Switch Chrome's log of push and notification events on and leave. Chrome keeps logging for
  // three days, with no debugging client attached and across restarts.
  const c = client(await browserWs());
  await c.ready;
  const { result: created } = await c.send("Target.createTarget", { url: "about:blank", background: true });
  const { result: att } = await c.send("Target.attachToTarget", { targetId: created.targetId, flatten: true });
  c.on((d) => {
    if (d.method === "BackgroundService.recordingStateChanged") console.log(now(), "recording", d.params.service, d.params.isRecording);
  });
  for (const service of ["pushMessaging", "notifications"]) {
    const r = await c.send("BackgroundService.setRecording", { shouldRecord: true, service }, att.sessionId);
    const o = await c.send("BackgroundService.startObserving", { service }, att.sessionId);
    console.log(now(), service, "set", r.error ? JSON.stringify(r.error) : "ok", "observe", o.error ? JSON.stringify(o.error) : "ok");
  }
  await sleep(1000);
  await c.send("Target.closeTarget", { targetId: created.targetId });
  c.ws.close();
} else if (cmd === "setting") {
  const [origin] = rest;
  console.log(now(), JSON.stringify(await withSettingsPage((evalv) => evalv(ASK(origin)))));
} else if (cmd === "allow") {
  const [origin] = rest;
  await withSettingsPage(async (evalv) => {
    console.log(now(), "before", JSON.stringify(await evalv(ASK(origin))));
    // The message the settings page sends when a person adds a site under "Allowed to send notifications".
    await evalv(`chrome.send('setCategoryPermissionForPattern', [${JSON.stringify(origin)}, '', 'notifications', 'allow', false])`);
    await sleep(500);
    console.log(now(), "after", JSON.stringify(await evalv(ASK(origin))));
  });
} else if (cmd === "watch") {
  const [outdir, ...flags] = rest;
  const record = flags.includes("--record");
  mkdirSync(outdir, { recursive: true });
  const raw = (o) => appendFileSync(`${outdir}/raw.jsonl`, JSON.stringify({ ts: now(), ...o }) + "\n");
  const say = (...a) => console.log(now(), ...a);
  const c = client(await browserWs(60000));
  await c.ready;
  say("attached to the browser on port", port);
  raw({ kind: "watch-start", port, record });
  const sessions = new Map(); // sessionId -> targetInfo
  let bgSession = null;

  const startBackgroundLog = async (sid) => {
    bgSession = sid;
    for (const service of ["pushMessaging", "notifications"]) {
      const a = await c.send("BackgroundService.startObserving", { service }, sid);
      const b = record ? await c.send("BackgroundService.setRecording", { shouldRecord: true, service }, sid) : null;
      say("background log", service, "observing", a.error ? JSON.stringify(a.error) : "ok", record ? `recording ${b.error ? JSON.stringify(b.error) : "ok"}` : "");
      raw({ kind: "background-log", service, observing: a.error || "ok", recording: b ? b.error || "ok" : null });
    }
  };

  c.on(async (d) => {
    const p = d.params || {};
    if (d.method === "Target.attachedToTarget") {
      const ti = p.targetInfo;
      sessions.set(p.sessionId, ti);
      raw({ kind: "attached", type: ti.type, url: ti.url, waiting: p.waitingForDebugger });
      say("attached", ti.type, mask(ti.url).slice(0, 100), p.waitingForDebugger ? "(held at start)" : "");
      if (/worker/.test(ti.type)) {
        await c.send("Network.enable", { maxPostDataSize: 65536 }, p.sessionId);
        await c.send("Runtime.enable", {}, p.sessionId);
      }
      await c.send("Runtime.runIfWaitingForDebugger", {}, p.sessionId);
      if (ti.type === "page" && !bgSession && !/^devtools:/.test(ti.url)) await startBackgroundLog(p.sessionId);
    } else if (d.method === "Target.detachedFromTarget") {
      const ti = sessions.get(p.sessionId);
      raw({ kind: "detached", type: ti?.type, url: ti?.url });
      say("detached", ti?.type, mask(ti?.url || "").slice(0, 100));
      sessions.delete(p.sessionId);
      if (bgSession === p.sessionId) bgSession = null;
    } else if (d.method === "BackgroundService.backgroundServiceEventReceived") {
      const e = p.backgroundServiceEvent;
      raw({ kind: "background-event", event: e });
      const keys = (e.eventMetadata || []).map((m) => m.key);
      say("LOG", e.service, JSON.stringify(e.eventName), "logged at", new Date(e.timestamp * 1000).toISOString(), "keys", JSON.stringify(keys));
    } else if (d.method === "BackgroundService.recordingStateChanged") {
      raw({ kind: "recording-state", ...p });
      say("recording", p.service, p.isRecording);
    } else if (d.method === "Network.requestWillBeSent") {
      const ti = sessions.get(d.sessionId);
      raw({ kind: "request", target: ti?.type, requestId: p.requestId, method: p.request.method, url: p.request.url, postData: p.request.postData, headers: Object.keys(p.request.headers || {}) });
      let u;
      try { u = new URL(p.request.url); } catch { return; }
      say("REQUEST by", ti?.type, p.request.method, u.host + mask(u.pathname), p.request.postData ? `body ${p.request.postData.length} chars` : "");
    } else if (d.method === "Network.responseReceived") {
      raw({ kind: "response", requestId: p.requestId, status: p.response.status, url: p.response.url });
      say("RESPONSE", p.response.status);
    } else if (d.method === "Network.loadingFailed") {
      raw({ kind: "request-failed", requestId: p.requestId, error: p.errorText });
      say("REQUEST FAILED", p.errorText);
    } else if (d.method === "Runtime.consoleAPICalled") {
      raw({ kind: "console", type: p.type, args: (p.args || []).map((a) => a.value ?? a.description) });
      say("console", p.type);
    } else if (d.method === "Runtime.exceptionThrown") {
      raw({ kind: "exception", text: p.exceptionDetails?.text, description: p.exceptionDetails?.exception?.description });
      say("EXCEPTION in", sessions.get(d.sessionId)?.type);
    } else if (d.method === "Target.targetCreated" || d.method === "Target.targetDestroyed") {
      raw({ kind: d.method, type: p.targetInfo?.type, url: p.targetInfo?.url, targetId: p.targetId || p.targetInfo?.targetId });
    }
  });

  await c.send("Target.setDiscoverTargets", { discover: true });
  // Held at start, so that a worker woken by a push runs nothing before its requests are followed.
  await c.send("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: true, flatten: true });
  say("watching; stop with a signal");
  const stop = async () => {
    raw({ kind: "watch-stop" });
    say("watch stopped");
    process.exit(0);
  };
  process.on("SIGINT", stop);
  process.on("SIGTERM", stop);
  await c.closed;
  raw({ kind: "browser-gone" });
  say("the browser closed the connection");
}
if (cmd !== "watch") process.exit(0);
