export const meta = {
  name: 'prior-art-sweep',
  description: 'P1: research Duolingo notification prior art in parallel lanes, then adversarially verify the strongest claims',
  whenToUse: 'Phase P1 (Q-010..Q-012), or when a new public-source lead list needs checking. args: optional {lanes: [{key, brief}]} to override the default lanes.',
  phases: [
    { title: 'Research', detail: '3 opus researchers, one per source lane' },
    { title: 'Verify', detail: 'one opus skeptic per lane re-checks the top claims' },
  ],
}

const DEFAULT_LANES = [
  { key: 'primary-research', brief: 'Seeds 1, 6: the KDD 2020 recovering/sleeping bandit paper (and any dataset or follow-up), plus Duolingo patents about notifications, reminders, engagement or streaks. Extract the algorithm, the arms or templates, the constraints and the reported effect sizes.' },
  { key: 'duolingo-voice', brief: 'Seeds 2, 3, 4, 5: the Duolingo blog, the Lenny\'s Newsletter growth post by Jorge Mazal and related talks or podcasts, and shareholder letters or earnings calls. Extract statements about notifications, streaks, reminder timing, the widget, the Duo persona and its tone, and retention metrics (CURR).' },
  { key: 'user-facing-and-secondary', brief: 'Seeds 7-12: the Help Center (notification settings, practice reminders, email), the privacy policy (push/email vendors), store listings (permissions, privacy labels, widgets, Live Activities), credible UX teardowns of onboarding and permission priming, and coverage of the "we\'ll stop sending these" reminder message.' },
]

const CLAIMS = {
  type: 'object',
  required: ['evidence_ids', 'claims', 'unverified_leads'],
  properties: {
    evidence_ids: { type: 'array', items: { type: 'string' } },
    claims: {
      type: 'array',
      items: {
        type: 'object',
        required: ['claim', 'evidence_id', 'hypothesis', 'importance'],
        properties: {
          claim: { type: 'string' },
          evidence_id: { type: 'string' },
          hypothesis: { type: 'string', description: 'H-xx it bears on, or NEW: <proposed hypothesis>' },
          importance: { enum: ['high', 'medium', 'low'] },
        },
      },
    },
    unverified_leads: { type: 'array', items: { type: 'string' } },
  },
}
const VERDICTS = {
  type: 'object',
  required: ['verdicts'],
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        required: ['claim', 'verdict', 'reason'],
        properties: {
          claim: { type: 'string' },
          verdict: { enum: ['upheld', 'overstated', 'refuted', 'unverifiable'] },
          reason: { type: 'string' },
        },
      },
    },
  },
}

const lanes = (args && args.lanes) || DEFAULT_LANES

const results = await pipeline(
  lanes,
  lane => agent(
    `You are working on notification-rea (P1 prior art). Your lane: ${lane.key}.\n${lane.brief}\n\n` +
    `Read docs/06-prior-art-seeds.md and docs/04-evidence-standard.md. Register every source you actually read with ` +
    `\`uv run nrea evidence add --kind publication ... --by osint-researcher\`. Evidence ids are assigned sequentially ` +
    `(the registry is file-locked, so parallel lanes are safe). Never invent citations. Report leads you couldn't verify. Budget: about 30 tool calls. Do not commit.`,
    { label: `research:${lane.key}`, phase: 'Research', agentType: 'osint-researcher', model: 'opus', schema: CLAIMS },
  ),
  (found, lane) => {
    if (!found) return null
    const top = found.claims.filter(c => c.importance !== 'low').slice(0, 8)
    if (!top.length) return { lane: lane.key, found, verdicts: [] }
    return agent(
      `Adversarially verify these claims from the "${lane.key}" lane of notification-rea P1. For each one, open the ` +
      `cited evidence entry in evidence/index.yaml and re-fetch its source URL. Decide whether the source really says ` +
      `this. Default to "overstated" or "unverifiable" if unsure.\n\n` +
      JSON.stringify(top, null, 1),
      { label: `verify:${lane.key}`, phase: 'Verify', agentType: 'claim-auditor', model: 'opus', schema: VERDICTS },
    ).then(v => ({ lane: lane.key, found, verdicts: v ? v.verdicts : [] }))
  },
)

const done = results.filter(Boolean)
const dropped = lanes.length - done.length
if (dropped) log(`${dropped} lane(s) returned nothing. Re-run them, or note the gap in STATUS.md.`)
return {
  lanes: done,
  note: 'The chief engineer writes findings/prior-art.md from these results, applies the verdicts, and commits.',
}
