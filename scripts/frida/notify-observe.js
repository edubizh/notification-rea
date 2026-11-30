// Observe-only hooks for the Duolingo app on the rooted duo-root emulator.
// Logs notifications as they are posted, FCM data payloads, alarm schedules and WorkManager
// enqueues. It changes no behavior and bypasses nothing. Load it through rea:
//   start_frida_session {mode:"attach", device_id, pid}
//   load_frida_script {source_kind:"file", path:"<abs>/scripts/frida/notify-observe.js"}
// Or with the standalone CLI:  frida -U -p <pid> -l scripts/frida/notify-observe.js
'use strict';

function safe(fn) { try { return fn(); } catch (e) { return '<' + e + '>'; } }

function bundleToObject(bundle) {
  const out = {};
  if (bundle === null) return out;
  const keys = bundle.keySet().toArray();
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i].toString();
    out[k] = safe(() => String(bundle.get(k)));
  }
  return out;
}

Java.perform(function () {
  const NM = Java.use('android.app.NotificationManager');
  NM.notify.overload('java.lang.String', 'int', 'android.app.Notification').implementation =
    function (tag, id, n) {
      send({ hook: 'notify', tag: tag, id: id, channel: safe(() => n.getChannelId()),
             category: safe(() => String(n.category.value)),
             extras: safe(() => bundleToObject(n.extras.value)), t: Date.now() });
      return this.notify(tag, id, n);
    };

  try {
    const FMS = Java.use('com.google.firebase.messaging.FirebaseMessagingService');
    // Hook the dispatcher, not the obfuscated override: handleIntent sees every message.
    FMS.handleIntent.implementation = function (intent) {
      send({ hook: 'fcm', action: safe(() => String(intent.getAction())),
             extras: safe(() => bundleToObject(intent.getExtras())), t: Date.now() });
      return this.handleIntent(intent);
    };
  } catch (e) { send({ hook: 'fcm', error: String(e) }); }

  const AM = Java.use('android.app.AlarmManager');
  ['set', 'setExact', 'setExactAndAllowWhileIdle', 'setAndAllowWhileIdle', 'setWindow']
    .forEach(function (m) {
      if (!AM[m]) return;
      AM[m].overloads.forEach(function (ov) {
        ov.implementation = function () {
          send({ hook: 'alarm', method: m, type: arguments[0],
                 triggerAtMs: safe(() => String(arguments[1])), t: Date.now(),
                 stack: Java.use('android.util.Log').getStackTraceString(
                   Java.use('java.lang.Exception').$new()).split('\n').slice(1, 8) });
          return ov.apply(this, arguments);
        };
      });
    });

  try {
    const WM = Java.use('androidx.work.WorkManager');
    WM.enqueue.overloads.forEach(function (ov) {
      ov.implementation = function (req) {
        send({ hook: 'work', request: safe(() => String(req)), t: Date.now() });
        return ov.call(this, req);
      };
    });
  } catch (e) { send({ hook: 'work', error: String(e) }); }
});
