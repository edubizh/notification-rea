export const meta = {
  name: 'claim-audit',
  description: 'Adversarial audit of findings: split claims by file, three independent opus skeptics per batch, majority verdict',
  whenToUse: 'Phase gates and P8 (Q-080). args: {files: ["findings/...", ...], focus?: {<file>: "the parts to take claims from first"}} (files default to the catalogs plus the main findings docs). At most two files.',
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
    `does not exist or is empty, return {claims: []}.` +
    (args && args.focus && args.focus[f] ? `\nTake the claims from these parts first, then fill up with the rest: ${args.focus[f]}` : ''),
    { label: `extract:${f}`, phase: 'Extract', model: 'opus', effort: 'medium', schema: CLAIMS },
  ),
  (ex, f) => {
    if (!ex || !ex.claims.length) return { file: f, claims: [], votes: [] }
    // Extractors reuse a catalog id or a section anchor for several claims. A verdict can only be
    // matched to its claim if every claim has an id of its own, so number them here.
    const claims = ex.claims.map((c, i) => ({ ...c, ref: c.id, id: `c${String(i + 1).padStart(2, '0')}` }))
    return parallel(LENSES.map((lens, i) => () => agent(
      `Audit these claims from ${f} through ONE lens: ${lens}\nTry to refute each one. Default to "downgrade" or ` +
      `"needs-evidence" when the evidence doesn't clearly carry the claim.\nReturn exactly one verdict per claim, ` +
      `in the same order, and copy each claim's "id" (c01, c02, ...) unchanged into the verdict's "id".\n\n` +
      JSON.stringify(claims, null, 1),
      { label: `audit:${f}:${i}`, phase: 'Audit', agentType: 'claim-auditor', model: 'opus', schema: VERDICTS },
    ))).then(votes => ({ file: f, claims, votes: votes.filter(Boolean).map(v => v.verdicts) }))
  },
)

// A skeptic's verdict for one claim: by id, or by position when it answered every claim in order.
const verdictFor = (verdicts, claims, index) =>
  verdicts.find(x => x.id === claims[index].id) || (verdicts.length === claims.length ? verdicts[index] : undefined)

const report = []
for (const r of results.filter(Boolean)) {
  r.claims.forEach((c, index) => {
    const found = r.votes.map(v => verdictFor(v, r.claims, index)).filter(Boolean)
    const vs = found.map(x => x.verdict)
    const bad = vs.filter(v => v !== 'upheld').length
    // No vote is not an acquittal: a claim nobody judged must not be reported as upheld.
    const action = vs.length < 2 ? 'NO-VOTES' : bad >= 2 ? 'FIX' : bad === 1 ? 'REVIEW' : 'OK'
    report.push({ file: r.file, id: c.id, ref: c.ref, claim: c.claim, votes: vs, action, reasons: found.map(x => x.reason) })
  })
}
const count = action => report.filter(x => x.action === action).length
log(`${count('FIX')} to fix, ${count('REVIEW')} to review, ${count('OK')} upheld, ${count('NO-VOTES')} not judged`)
return { report }
