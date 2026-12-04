// Observe-only hooks for the Duolingo app on the rooted duo-root emulator.
// Logs notifications as they are posted, channels as they are created, FCM data payloads, alarm
// schedules, WorkManager enqueues and launcher-icon changes. It changes no behavior and bypasses nothing.
// A push usually wakes a new process, so run it through the runner, which hooks every process
// of the app before its first line of code:
//   scripts/frida/observe-spawn.py com.duolingo workspace/<dir>/frida-events.jsonl
// For a process that is already running, rea also works:
//   start_frida_session {mode:"attach", device_id, pid}
//   load_frida_script {source_kind:"file", path:"<abs>/scripts/frida/notify-observe.js"}
// Or the standalone CLI:  frida -U -p <pid> -l scripts/frida/notify-observe.js
// Frida 17 no longer ships the Java bridge to scripts loaded through its API; the runner
// bundles it. The CLI still has it built in.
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
    NM.createNotificationChannel.implementation = function (ch) {
      send({ hook: 'channel', id: safe(() => String(ch.getId())), name: safe(() => String(ch.getName())),
             importance: safe(() => ch.getImportance()), sound: safe(() => String(ch.getSound())),
             vibrates: safe(() => ch.shouldVibrate()), t: Date.now() });
      return this.createNotificationChannel(ch);
    };
  } catch (e) { send({ hook: 'channel', error: String(e) }); }

  // The build renames Firebase's own methods (handleIntent and onMessageReceived are `a`, `b`
  // and `c` in 6.106.7), so hook the two points whose names cannot change: the manifest's
  // receiver for the delivery broadcast, and the constructor of the message, which takes the
  // delivery's extras (the data keys and the google.* fields).
  try {
    const R = Java.use('com.google.firebase.iid.FirebaseInstanceIdReceiver');
    R.onReceive.overload('android.content.Context', 'android.content.Intent').implementation =
      function (ctx, intent) {
        send({ hook: 'fcm-broadcast', action: safe(() => String(intent.getAction())),
               extras: safe(() => bundleToObject(intent.getExtras())), t: Date.now() });
        return this.onReceive(ctx, intent);
      };
  } catch (e) { send({ hook: 'fcm-broadcast', error: String(e) }); }
  try {
    const RM = Java.use('com.google.firebase.messaging.RemoteMessage');
    RM.$init.overload('android.os.Bundle').implementation = function (bundle) {
      send({ hook: 'fcm-message', extras: safe(() => bundleToObject(bundle)), t: Date.now() });
      return this.$init(bundle);
    };
  } catch (e) { send({ hook: 'fcm-message', error: String(e) }); }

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

  // The build renames androidx.work.WorkManager, so watch the framework call beneath it:
  // WorkManager hands each delayed or constrained piece of work to JobScheduler.
  try {
    const JS = Java.use('android.app.JobSchedulerImpl');
    JS.schedule.overload('android.app.job.JobInfo').implementation = function (job) {
      send({ hook: 'job', id: safe(() => job.getId()),
             service: safe(() => String(job.getService().flattenToShortString())),
             minLatencyMs: safe(() => String(job.getMinLatencyMillis())),
             periodic: safe(() => job.isPeriodic()),
             extras: safe(() => String(job.getExtras())), t: Date.now() });
      return this.schedule(job);
    };
  } catch (e) { send({ hook: 'job', error: String(e) }); }

  // The home-screen icon changes when the app enables one launcher alias and disables the others.
  // Report the aliases it enables or resets (states 1 and 0), and only count the ones it disables.
  try {
    const PM = Java.use('android.app.ApplicationPackageManager');
    PM.setComponentEnabledSetting.overload('android.content.ComponentName', 'int', 'int')
      .implementation = function (name, state, flags) {
        if (state !== 2) {
          send({ hook: 'component', name: safe(() => String(name.getClassName())), state: state,
                 t: Date.now() });
        }
        return this.setComponentEnabledSetting(name, state, flags);
      };
    if (PM.setComponentEnabledSettings) {  // the batch call, Android 13 and later
      PM.setComponentEnabledSettings.overload('java.util.List').implementation = function (list) {
        const kept = []; let disabled = 0;
        safe(() => {
          const Setting = Java.use('android.content.pm.PackageManager$ComponentEnabledSetting');
          for (let i = 0; i < list.size(); i++) {
            const s = Java.cast(list.get(i), Setting); const state = s.getEnabledState();
            if (state === 2) disabled++;
            else kept.push({ name: String(s.getComponentName().getClassName()), state: state });
          }
        });
        send({ hook: 'component', batch: kept, disabled: disabled, t: Date.now() });
        return this.setComponentEnabledSettings(list);
      };
    }
  } catch (e) { send({ hook: 'component', error: String(e) }); }

  // What a tap would open: the intent inside each PendingIntent the app creates (a notification's
  // content intent and its buttons among them). The call itself is passed through untouched.
  try {
    const PI = Java.use('android.app.PendingIntent');
    const describe = (intent) => ({ uri: safe(() => String(intent.toUri(1))),
                                    extras: safe(() => bundleToObject(intent.getExtras())) });
    ['getActivity', 'getActivities', 'getBroadcast', 'getService', 'getForegroundService']
      .forEach(function (m) {
        if (!PI[m]) return;
        PI[m].overloads.forEach(function (ov) {
          ov.implementation = function () {
            try {
              const arg = arguments[2];
              const intents = m === 'getActivities'
                ? Array.prototype.map.call(arg, describe) : [describe(arg)];
              send({ hook: 'pending-intent', method: m, requestCode: arguments[1],
                     flags: arguments[3], intents: intents, t: Date.now() });
            } catch (e) { /* never let the log break the call */ }
            return ov.apply(this, arguments);
          };
        });
      });
    // Self-test of the pass-through, in a process whose application exists already: ask for a
    // PendingIntent that must not be created (FLAG_NO_CREATE), which changes nothing.
    const app = safe(() => Java.use('android.app.ActivityThread').currentApplication());
    if (app && typeof app !== 'string') {
      const probe = Java.use('android.content.Intent').$new('nrea.selftest.none');
      const got = PI.getBroadcast(app, 0, probe, 0x20000000 | 0x04000000);
      send({ hook: 'pending-intent', selftest: got === null ? 'ok' : 'unexpected', t: Date.now() });
    }
  } catch (e) { send({ hook: 'pending-intent', error: String(e) }); }

  send({ hook: 'ready', pid: Process.id, t: Date.now() });
});
