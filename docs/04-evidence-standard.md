# Evidence standard

This project is useful only if its claims are trustworthy. **Every factual sentence in `findings/` cites at least one evidence id, catalog id or question id.** Reasoning that goes beyond the evidence is labeled `inferred`.

## Claim format

In prose, write:
> Duolingo posts practice reminders on channel `practice_reminder` [confirmed: EV-0042, EV-0043].
> The send hour appears to follow the user's usual practice time [inferred from EV-0101..EV-0130; see Q-050].

In YAML catalogs, use the `confidence` and `evidence` fields. `make check` checks three things:
- each id exists
- each id is unique
- the cited evidence **kinds** can support the confidence label. For example, a `confirmed` claim cannot rest on a blog post alone.

| Confidence | Needs at least one evidence kind from |
|---|---|
| confirmed | apk-static, apk-resource, web-static, web-runtime, traffic, notification-log, rea-output |
| observed | device-observation, screenshot, notification-log, email, traffic, web-runtime, rea-output |
| published | publication |
| inferred | any (and the reasoning must be written in the notes or the prose) |

Two rules for the simulation track (ADR 0004):
- **Simulator output is never evidence.** A transcript event carries the confidence label and the evidence ids of the rule that produced it.
- **A clock run is evidence, with a caveat.** Observations made under an advanced emulator clock are registered as `notification-log` or `device-observation`. The summary must state the clock offset and that the network was off.

## Recording evidence

```bash
uv run nrea evidence add --kind apk-static \
  --title "FCM service dispatches on data key 'type'" \
  --source "com.duolingo 6.x.y (vc 1234) base.apk :: <class>.<method> via rea inspect_android_method ev_ab12…" \
  --platform android --app-version "6.x.y (1234)" \
  --artifact workspace/rea-bundles/p3-fcm-20261201.bundle.json \
  --excerpt-file /tmp/excerpt.txt \
  --summary "Payload 'type' selects the builder; 'title'/'body' come from the payload, not resources" \
  --by apk-analyst
```

- **`source`** must let someone else find the evidence again. Include the app build, the class or method or resource name, the URL or endpoint, and the rea `ev_` id.
- **`artifact`** must be under `workspace/`. Its sha256 is recorded, and `nrea validate` warns if the file is missing on this machine. CI skips that check.
- **`excerpt`** is a short, sanitized quote: a few lines of code, a single payload shape, one screen of copy. It has a hard limit of 2000 characters.

## What may be committed

The repository is **public**. Two checks enforce these rules: `nrea guard`, run from the pre-commit hook and in CI, and code review.

| Allowed | Never |
|---|---|
| Our own analysis, diagrams, catalogs, scripts | APK, DEX, JAR or IPA files, and decompiled source trees |
| Short excerpts (≤ 40-line code blocks) cited by evidence id | Bulk decompiled code, or whole resource files |
| Notification copy examples, as data points | HAR, mitm or pcap captures; cookies, JWTs, push tokens, API keys |
| Endpoint paths and payload **shapes** | Eli's email, username, user id, phone number or name in screenshots; any test account's email, password, user id or token |
| Sanitized, small screenshots, only when they matter (prefer a text description) | Video recordings |

When in doubt, keep it in `workspace/` and describe it in words.

## Sanitizing

- For HAR files: `uv run nrea sanitize-har raw.har out.sanitized.har --literal <userId> --literal <username>`.
- For screenshots, crop or blur the name and avatar before saving one anywhere outside `workspace/`.
- Notifications may contain the test account's display name. Write `<name>` in place of it in copy examples.
