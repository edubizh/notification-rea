export const meta = {
  name: 'apk-topic-sweep',
  description: 'P3: parallel static sweep of the Duolingo APK by notification topic with rea, then a skeptic pass per topic',
  whenToUse: 'Phase P3 (Q-030..Q-037) once base.apk is in workspace/. args: {apk: "<abs path to base.apk>", version: "<versionName (versionCode)>", topics?: [keys]}',
  phases: [
    { title: 'Sweep', detail: 'one opus apk-analyst per topic' },
    { title: 'Check', detail: 'one opus skeptic per topic' },
  ],
}

if (!args || !args.apk || !args.version) {
  throw new Error('apk-topic-sweep needs args {apk, version}. Pull the APK first (Q-002).')
}

const ALL = [
  { key: 'manifest', q: 'Q-030', brief: 'Use inspect_android_package and the manifest view. List FCM services (MESSAGING_EVENT), receivers (BOOT_COMPLETED, alarms, notification actions), WorkManager and JobService components, POST_NOTIFICATIONS / SCHEDULE_EXACT_ALARM / USE_EXACT_ALARM permissions, notification-related deep links, and Firebase meta-data such as the default channel id.' },
  { key: 'channels', q: 'Q-031', brief: 'Use trace_android_references on android.app.NotificationChannel <init> and NotificationManager.createNotificationChannel(s), and on NotificationChannelGroup. Recover the channel ids, name resource ids mapped to their strings, importance values, and where and when the channels are created.' },
  { key: 'fcm-pipeline', q: 'Q-032', brief: 'Start from the manifest service with the MESSAGING_EVENT filter, then its onMessageReceived. Trace the data-key reads and the dispatch on a type key, then the builder, then NotificationManager(Compat).notify. Recover the payload key schema, the notification types, the copy source (payload or resources), deep links, images, actions, and any suppression checks (for example, app in foreground, or already practiced today). Use the jadx tree and rg for key literals.' },
  { key: 'local-scheduling', q: 'Q-033', brief: 'Use trace_android_references on AlarmManager.set* and WorkManager enqueue / enqueueUniquePeriodicWork. Find what is scheduled locally, the timing math (reminder time, last practice, timezone), and which notifications are posted locally rather than by the server.' },
  { key: 'permission-flow', q: 'Q-034', brief: 'Trace ActivityCompat.requestPermissions, ActivityResultLauncher.launch with POST_NOTIFICATIONS, shouldShowRequestPermissionRationale, and areNotificationsEnabled. Find the primer screen(s) and their copy, the placement in onboarding, the re-ask conditions, and the settings deep link (ACTION_APP_NOTIFICATION_SETTINGS).' },
  { key: 'copy', q: 'Q-035', brief: 'Use decode_android_resources with the strings facet. Discover the prefixes first, then pull the notification, reminder, streak and push strings in English. Group them by type and tone. Record the resource names. Quote at most about 40 strings, chosen as representative examples.' },
  { key: 'flags-telemetry', q: 'Q-036,Q-037', brief: 'Search the jadx tree with rg for experiment or flag names and tracking event names that contain notif, reminder, push, streak or permission. Then use rea inspect_android_method on the 3-5 most informative ones. Report the names and what they gate or log.' },
]
const topics = args.topics ? ALL.filter(t => args.topics.includes(t.key)) : ALL

const FINDINGS = {
  type: 'object',
  required: ['summary', 'facts', 'evidence_ids', 'open_questions'],
  properties: {
    summary: { type: 'string' },
    facts: {
      type: 'array',
      items: {
        type: 'object',
        required: ['fact', 'confidence', 'evidence_ids'],
        properties: {
          fact: { type: 'string' },
          confidence: { enum: ['confirmed', 'inferred'] },
          evidence_ids: { type: 'array', items: { type: 'string' } },
        },
      },
    },
    catalog_yaml: { type: 'string', description: 'Proposed notifications.yaml / asks.yaml entries' },
    evidence_ids: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
}
const CHECK = {
  type: 'object',
  required: ['checks'],
  properties: {
    checks: {
      type: 'array',
      items: {
        type: 'object',
        required: ['fact', 'verdict', 'reason'],
        properties: {
          fact: { type: 'string' },
          verdict: { enum: ['upheld', 'downgrade', 'refuted', 'needs-evidence'] },
          reason: { type: 'string' },
        },
      },
    },
  },
}

log(`Sweeping ${topics.length} topic(s) over ${args.version}. rea runs one JADX worker, so calls queue. That is expected.`)

const out = await pipeline(
  topics,
  t => agent(
    `notification-rea P3, topic "${t.key}" (${t.q}). APK: ${args.apk} (version ${args.version}).\n${t.brief}\n\n` +
    `Follow your agent instructions. Export your rea bundle to workspace/rea-bundles/p3-${t.key}-<yyyymmdd>.bundle.json, ` +
    `then register evidence with nrea. Parallel topics are safe because the registry is file-locked. Budget: about 25 tool calls. Do not commit.`,
    { label: `sweep:${t.key}`, phase: 'Sweep', agentType: 'apk-analyst', model: 'opus', schema: FINDINGS },
  ),
  (res, t) => {
    if (!res || !res.facts.length) return { topic: t.key, res, checks: [] }
    return agent(
      `Skeptically check these Android static-analysis facts for topic "${t.key}" of notification-rea. For each ` +
      `fact, open the cited EV entries (evidence/index.yaml) and the artifact or bundle when it is present. Where ` +
      `cheap, re-inspect the method with rea inspect_android_method on ${args.apk}. Is the fact actually shown? Is ` +
      `"confirmed" justified?\n\n` + JSON.stringify(res.facts, null, 1),
      { label: `check:${t.key}`, phase: 'Check', agentType: 'claim-auditor', model: 'opus', schema: CHECK },
    ).then(c => ({ topic: t.key, res, checks: c ? c.checks : [] }))
  },
)

const missing = topics.filter((t, i) => !out[i] || !out[i].res).map(t => t.key)
if (missing.length) log(`No result for: ${missing.join(', ')}. Re-run them with args.topics.`)
return { version: args.version, topics: out.filter(Boolean), missing }
