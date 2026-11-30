# ADR 0003: Evidence registry and public-repo constraints

- Status: accepted (2026-11-30)

## Decision
- Raw artifacts live in the gitignored `workspace/`.
- The public repo holds only our analysis, plus `evidence/index.yaml`: metadata, hashes and short sanitized excerpts.
- Catalogs are YAML files validated against JSON Schemas, with cross-reference checks: ids exist, confidence matches evidence kind, and question budgets.
- `nrea guard` blocks binaries, captures, secrets, emails and bulk code blocks. It runs in the pre-commit hook and in CI.
- Commits are authored by Eli Dubizh only. The commit-msg hook and CI reject co-author or AI attribution.

## Why
The repo is public. Decompiled code and captures are someone else's property or contain session secrets. Machine-checked structure keeps the claims of many agents across many sessions consistent and auditable.
