# Current slice

- [ ] (no slice in progress)

Last finished (2026-12-02): Q-056 slice 2 of 3, in `7668e71`. The combination matrix: `findings/sim/matrix.yaml` (14 dimensions, one impossible combination, six timelines), `nrea sim matrix --write`, and the generated `findings/longitudinal/matrix.md`.

Review:
- Test first throughout. The new tests failed on the missing module, then passed one feature at a time.
- The design came from a throwaway prototype at kickoff. Running the whole rule set over every combination took 3.5 s per timeline. Running each rule alone took about 20 ms per timeline, and intersecting the results gave the same 392 groups.
- Two deviations from the inherited plan:
  - `excluded` lists only combinations that cannot exist. The plan had listed moot ones, such as the re-ask arm while notifications are on, which would have hidden what the matrix is meant to find.
  - A timeline gets its own title in `matrix.yaml`, because the scenarios' titles describe their profiles, which the matrix replaces.
- Verified three ways:
  - plain runs of every combination on small matrices, in the tests
  - a property against plain runs of random combinations on random timelines; it caught both bugs planted to test it (settings hidden from the profile, channel rules dropped)
  - a one-off run of all 114,688 combinations on two timelines: 104 and 392 groups, the same sizes
- One slip: a `run_in_background` command ended in `&`, so the harness reported it done at once and the job ran detached (`tasks/lessons.md`).

Next up is in `STATUS.md` → Handoff: `/kickoff Q-056` for slice 3, the reading.
