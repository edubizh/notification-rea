export const meta = {
  name: 'claim-audit',
  description: 'Adversarial audit of findings: split claims by file, three independent opus skeptics per batch, majority verdict',
  whenToUse: 'Phase gates and P8 (Q-080). args: {files: ["findings/...", ...]} (defaults to the catalogs plus the main findings docs).',
  phases: [
    { title: 'Extract', detail: 'pull atomic claims out of each file' },
    { title: 'Audit', detail: '3 skeptics per file, each with a different lens' },
  ],
}

const files = (args && args.files) || [
  'findings/catalog/notifications.yaml',
  'findings/catalog/asks.yaml',
  'findings/flows/lifecycle.md',
  'findings/flows/decision-logic.md',
  'findings/psychology.md',
]

const CLAIMS = {
  type: 'object',
  required: ['claims'],
  properties: {
    claims: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'claim', 'confidence', 'cites'],
        properties: {
          id: { type: 'string', description: 'catalog id, or file#section' },
          claim: { type: 'string' },
          confidence: { type: 'string' },
          cites: { type: 'array', items: { type: 'string' } },
        },
      },
    },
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
        required: ['id', 'verdict', 'reason'],
        properties: {
          id: { type: 'string' },
          verdict: { enum: ['upheld', 'downgrade', 'refuted', 'needs-evidence'] },
          reason: { type: 'string' },
        },
      },
    },
  },
}
const LENSES = [
  'evidence-fidelity: does each cited EV entry (and its artifact or URL) actually show the claim?',
  'label-and-scope: is the confidence label right per docs/04-evidence-standard.md, and is the claim scoped to the right platform and app version, or overgeneralized?',
  'alternative-explanations: what else could explain the evidence? Is correlation being presented as mechanism? Is the inference chain written down?',
]

const results = await pipeline(
  files,
  f => agent(
    `Extract the atomic factual claims from ${f} in the notification-rea repo, keeping what each one cites. Skip ` +
    `claims that are explicitly marked TBD. At most 25 claims; prefer the most consequential ones. If the file ` +
    `does not exist or is empty, return {claims: []}.`,
    { label: `extract:${f}`, phase: 'Extract', model: 'opus', effort: 'medium', schema: CLAIMS },
  ),
  (ex, f) => {
    if (!ex || !ex.claims.length) return { file: f, claims: [], votes: [] }
    return parallel(LENSES.map((lens, i) => () => agent(
      `Audit these claims from ${f} through ONE lens: ${lens}\nTry to refute each one. Default to "downgrade" or ` +
      `"needs-evidence" when the evidence doesn't clearly carry the claim.\n\n` + JSON.stringify(ex.claims, null, 1),
      { label: `audit:${f}:${i}`, phase: 'Audit', agentType: 'claim-auditor', model: 'opus', schema: VERDICTS },
    ))).then(votes => ({ file: f, claims: ex.claims, votes: votes.filter(Boolean).map(v => v.verdicts) }))
  },
)

const report = []
for (const r of results.filter(Boolean)) {
  for (const c of r.claims) {
    const vs = r.votes.map(v => (v.find(x => x.id === c.id) || {}).verdict).filter(Boolean)
    const bad = vs.filter(v => v !== 'upheld').length
    const reasons = r.votes.map(v => (v.find(x => x.id === c.id) || {}).reason).filter(Boolean)
    report.push({ file: r.file, id: c.id, claim: c.claim, votes: vs, action: bad >= 2 ? 'FIX' : bad === 1 ? 'REVIEW' : 'OK', reasons })
  }
}
log(`${report.filter(x => x.action === 'FIX').length} to fix, ${report.filter(x => x.action === 'REVIEW').length} to review, ${report.filter(x => x.action === 'OK').length} upheld`)
return { report }
