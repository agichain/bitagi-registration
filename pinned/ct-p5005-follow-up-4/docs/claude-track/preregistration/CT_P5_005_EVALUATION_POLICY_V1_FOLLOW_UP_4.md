# CT-P5-005 evaluation policy, follow-up registration 4 (ARDR item 3 and ITEM3W)

**CT-P5-005 follow-up registration 4 (Claude plan). This file becomes registered content when the registration file that carries its SHA-256 (`evaluation_policy_sha256`) merges on `main`; from then on any change is a new file and a new follow-up registration.**

Work item: CT-P5-005 (ROADMAP row 9). Protocol impact: `NONE`. Class T development;
`release_authorization` NONE. Main source: the frozen 045b,
`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md`; `045b:N` is a line of that file as frozen by
PR #664 and pinned by this registration. "The first policy" is
`docs/claude-track/preregistration/CT_P5_005_EVALUATION_POLICY_V1_FIRST.md`. "The decision" is the Founder's
FD-CT-133, `docs/claude-track/decisions/FD-CT-133_2026-11-12.md`. "A's shape decision" is A's post on #258
(issuecomment-7153989112), "A's D3 answer" A's post on #258 (issuecomment-7151192706) and "A's ITEM3W answer" A's
post on #258 (issuecomment-7153275200), Claude decisions. "The seed note" is
`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-26_item3-follow-up-seed-provenance.md` (the pull request
that adds P4 gives its date). "The item-3 policy" is
`docs/claude-track/preregistration/ARDR_POLICY_V1_CLASS_T_REGTEST_ITEM3_FOLLOW_UP.json` (A's shape decision names it
P4's file); P4 is the 32-byte SHA-256 of that file with the seed `PENDING_FREEZE` (section 6). "The W policy" is
`docs/claude-track/preregistration/ARDR_W_POLICY_V1_CLASS_T_REGTEST_ITEM3.json` and "M3W" is
`docs/claude-track/preregistration/ARDR_METHOD_POLICY_V1_CLASS_T_REGTEST_ITEM3W.json`. "The first ARDR policy" is
`docs/claude-track/preregistration/ARDR_POLICY_V1_CLASS_T_REGTEST_FIRST.json`, "the ITEM2 policy" is
`docs/claude-track/preregistration/ARDR_POLICY_V1_CLASS_T_REGTEST_ITEM2_FOLLOW_UP.json` and "the item-4 policy" is
`docs/claude-track/preregistration/ARDR_POLICY_V1_CLASS_T_REGTEST_ITEM4_FOLLOW_UP.json`. "The first-BEAT operations"
are `docs/claude-track/preregistration/FIRST_BEAT_OPERATIONS_V1_EN.md` and "the fee policy" is
`docs/claude-track/preregistration/FEE_POLICY_V1_EN.md`. "The inventory" is
`docs/claude-track/plans/CT-P5-001_INVENTORY_EN.md`, and "the work table" `docs/claude-track/WORK_TABLE.md`.

```text
Status: NO PRODUCTION NETWORK ACTIVE · DO NOT ACTIVATE · Class P NO-GO · DO NOT GENESIS
Generation: D3.5 (Exact D3 Core unchanged)
release_authorization NONE. No Profile approval, signing, broadcast or GO authority.
This file is a Claude plan, not a Founder decision. It makes no Class E or Class P claim.
```

## 1. What the registration is

- The registration is the exact bytes of one file,
  `docs/claude-track/preregistration/CT_P5_005_REGISTRATION_V1_FOLLOW_UP_4.json`. Its identity is the SHA-256 of
  those bytes; nothing is re-serialized before hashing (045b:288-291). That file and this one, whose SHA-256 it
  carries as `evaluation_policy_sha256`, are the evaluation policy of this follow-up registration (045b:289).
- It cites the first registration, `docs/claude-track/preregistration/CT_P5_005_REGISTRATION_V1_FIRST.json`, by
  `prior_registration_sha256`, the SHA-256 of that file's bytes (045b:319-320). It has its own receipts and needs
  one more Founder tag signature (045b:318-321). It does not change the first registration or follow-up
  registrations 1, 1b, 2 and 3.
- This file states rules only. Every SHA-256 is in the registration file (`prior_registration_sha256`,
  `pinned_files`, `ardr_policy_sha256`, `d2_2_tool_sha256`, `wrows_tool_sha256`, `w_policy_sha256`, `node_versions`
  and the `seed` block), which pins this file's own hash. This file carries none of them, no block hash, no seed and
  no commit id. The registration tool refuses a policy that carries the SHA-256 of a pinned file or of the first
  registration (`EVALUATION_POLICY_CARRIES_PIN`).
- The registration file is one JSON object of schema `BITAGI_CT_P5_005_REGISTRATION_V1_FOLLOW_UP_4` in canonical
  bytes (sorted keys, two-space indent, ASCII, one LF at the end), at most 64 KiB. Its keys are a closed set of
  fifteen: `schema`, `release_class`, `prior_registration_sha256`, `evaluation_policy_sha256`, `experiments`,
  `ardr_policy_sha256`, `pinned_files`, `registration_key_ed25519_fingerprint`, `node_versions`, `schemas`, `seed`,
  `node_b`, `d2_2_tool_sha256`, `wrows_tool_sha256` and `w_policy_sha256`. `experiments` is exactly `["ITEM3",
  "ITEM3W"]`, the driver's order. `ardr_policy_sha256` has exactly two entries, the SHA-256 of the item-3 policy with
  its seed and then M3W's (the readers take the registered hashes as one list). `d2_2_tool_sha256` is the SHA-256 of
  the pinned cluster tool (the unchanged D2-2 file), `wrows_tool_sha256` that of the pinned W-row tool and
  `w_policy_sha256` that of the pinned W policy (045b:1623, :1642); each equals its `pinned_files` entry, and the
  item-3 policy names the same W policy and M3W, by path and SHA-256, for both experiments. It has no `fee_trace`,
  `xd1`, `xd1_criteria` or `p5002` key.
- `tools/claude_track_p5005_registration.py check --scope FOLLOW_UP_4 --final` recomputes every SHA-256 from the
  tree at the registration commit and refuses any other bytes. The first registration must be in the tree as strict
  JSON with the first registration's schema and no marker word. Last, in a separate `python3 -B -I` process run in
  the tree, it calls the tree's own readers and the tree's two item-3 planners:
  1. the ARDR driver's `load_policy` in CONFIRMATORY must take ITEM3 and ITEM3W under the item-3 policy, with the
     registration file's SHA-256, the policy's SHA-256 and seed, the registered list of the item-3 policy and M3W, the
     p_0 rule of section 2, M3W as the method policy and, once the driver returns it, the W policy
     (`DRIVER_REFUSES_REGISTRATION`);
  2. the same call must refuse every other experiment the driver knows (ITEM1, ITEM2, the four item-4 experiments
     and POOL) with `EXPERIMENT_NOT_REGISTERED` (`DRIVER_RUNS_UNREGISTERED_EXPERIMENT`); with the registration file,
     it must also refuse ITEM3 and ITEM3W under the first ARDR policy, the ITEM2 policy and the item-4 policy with
     `POLICY_NOT_REGISTERED` (`DRIVER_TAKES_UNREGISTERED_POLICY`);
  3. the judge's `parse_registration` must list the item-3 policy and M3W, its `registered_experiment` must take the
     two and refuse every other experiment the judge knows, its `registered_d2_2_sha256`, `registered_wrows_sha256`
     and `registered_w_policy_sha256` must give the registration's three tool and policy hashes, and its
     `parse_item3_policy` and `parse_item3w_policy` in CONFIRMATORY must accept the item-3 policy with 30 cohorts and
     19 runs (`JUDGE_REFUSES_REGISTRATION`, `JUDGE_JUDGES_UNREGISTERED_EXPERIMENT`);
  4. the item-3 module's `plan_cohort` in CONFIRMATORY must accept every registered cohort, `c` = 0 to 29, with the
     item-3 policy's ITEM3 params and seed, and the ITEM3W module's `plan_run` in CONFIRMATORY every registered run,
     `r` = 0 to 18 (`PLANNER_REFUSES_REGISTERED_RUN`).

  A reader or planner that a later unit adds is `READER_NOT_BUILT` or `PLANNER_NOT_BUILT` (exit 3) while the tree
  does not hold it, and a pinned file the tree does not hold is `PINNED_FILE_MISSING` (exit 3): no registration can be
  made from such a tree.
- Each confirmatory observation cites the `registration_sha256` it is evaluated under and carries its start time
  (045b:297-298). Every raw-log line of a CONFIRMATORY ARDR run carries it, and the driver refuses registration
  bytes whose SHA-256 differs from the one given (`REGISTRATION_BYTES_CHANGED`).
- Release class: CLASS_T. The experiment is Class T Regtest (045b:361-362). Class E freezes stay refused until
  045b section 10 item 7 holds: CR-20, the time-authentication method, the public channel, and issue #110 closed
  (045b:943-946). The receipt identity binds CLASS_T.

## 2. Scope

- This registration holds ARDR item 3: the experiments ITEM3 and ITEM3W of the item-3 policy, which lists these two
  and nothing else.
  - ITEM3 is 30 cohorts, `c` = 0 to 29 (045b:523, :1250). Even cohorts are zero-BEAT abandonment cohorts and odd
    cohorts uncontrollable-Anchor capture cohorts, 15 each. Each cohort covers 17 consecutive gates: the project wins
    the first gate and runs its first BEAT under the frozen first-BEAT operations, and a synthetic winner takes each
    of the other 16 (045b:539). `b` is 6,000 sat/kvB and `H0` 1,000 (045b:1901; F10, :1196).
  - ITEM3W is 19 single-plant runs, `r` = 0 to 18, one for each plant of 045b:1537-1554 in that order, to height
    12,000 (045b:1523, :1585), with no random draw and no seed-derived key: the plants' Anchors are NUMS points
    (045b:1520), and gate 0 uses the L0 seat's fixed TEST_ONLY keys (045b:1221). It is a required inventory
    experiment with 0 exclusions (045b:1514, :1089).
- Why one registration. 045b puts ITEM3W in the follow-up registration of items 3 and 4 (045b:523, :1573), and
  ITEM3W NOT_ESTABLISHED makes both the section 4.5 repeat-winner row and item 3 NOT_ESTABLISHED (045b:1518). Item 3's
  outcome (`item3-outcome`) reads the ITEM3 and ITEM3W records together under item 4's binding rule, which refuses
  records of two policies or two registrations (`RECORD_BINDING`, `docs/claude-track/formats/ARDR_JUDGE_V1.md`
  section 25). A's scope decision (#258 issuecomment-7149229274) gave item 4 a registration of its own (follow-up
  registration 3) and item 3 with ITEM3W this one; A's shape decision puts the two under one policy and one
  registration.
- **Values this registration fixes.** 045b leaves them to item 3's follow-up registration. They are values of the
  item-3 policy or constants of the pinned tools, and this registration fixes them by pinning those (A's D3 answer,
  QD3-2 to QD3-12; A's ITEM3W answer; A's shape decision):
  - `H0` 1,000 and 17 gates per cohort (QD3-10; F10, 045b:1196, :1901);
  - the item-3 miner policy `ITEM2_DEFAULT` (QD3-12), and the ITEM3W miner policy `ITEM3W_EXPLICIT_LIST`, which mines
    each B_j from an explicit transaction list with no mempool fill (045b:1630);
  - each synthetic winner's fee is rung 0 at feerate `b` (R18-9; 045b:1571, :1662);
  - an abandonment cohort's synthetic winners use F13 TEST_ONLY keys from the seed (045b:1221) and never submit a
    BEAT; a capture cohort's synthetic winner registers a form-U NUMS Anchor under the tag `BITAGI_CT_ITEM3_NUMS_V1`,
    whose key nobody holds, so no BEAT is possible (045b:539; QD3-5);
  - the project's first BEAT pays the `b6000fz` occurrence line, 6,000 sat/kvB times its measured vsize, with one
    fee input, and a replacement round `k` pays the `b6000fz` replacement line `k` − 1 (045b:1889, :1902; QD3-6);
  - the launch host runs the first project BEAT on the real nodes and stops at that BEAT's sixth confirmation; the
    height it stops at is logged, and the project Heart's later TIMEOUT is judged by no row (QD3-2, QD3-10);
  - M3W, the D2-2 method policy of both experiments: ITEM1's registered method policy with `max_depth` 24 and every
    other value unchanged (floor height 1, window 40,000 blocks, thresholds [4, 15]). The longest plant chain, T8,
    has 23 gates (045b:1544): with ITEM1's depth 16 its D2-2 report would be `incomplete`, which counts as an
    exclusion (045b:400-403), and ITEM3W allows none (045b:1514). The method policy's schema is unchanged
    (045b:1579, :1623), and the registered list is keyed by the method policy's SHA-256 (045b:1035);
  - the W policy, one file for ITEM3 and ITEM3W: schema `BITAGI_CT_ARDR_W_POLICY_V1` and 045b:1623's four values,
    `w_cost_cap_sat` 30000, `w_window_gates` 15, `v_ref_vb` 213 and `strong_link_min_value_sat` 30000. The judge
    refuses a W policy whose value differs from its constant that cites 045b section 14.18 (045b:1579). Where these
    four values were put before the Founder: [B4-30: A fills this from the record found or from the new showing].
- **The L0 p_0 rule.** Under this registration the project seat's L0 rung-0 feerate `p_0`, in ITEM3's cohorts and in
  ITEM3W's gate 0, is the largest integer `p_0` with `2b ≤ p_0 ≤ 4b` whose 045b:537 ladder has exactly two rungs,
  counted at `i` = 0 and `v` = 213. Its rule name in the policy, the driver and the judge is `MAX_P0_TWO_RUNGS` (the
  decision, section 2; follow-up registrations 1b and 3 state the same rule). For `b` = 6,000 *(2026-11-26: for ITEM3W too, by 045b:1901's "`b` = 6,000 for every experiment", which covers ITEM3W; B's reading, A accepted it, #258 issuecomment-7182262915; P4's ITEM3W entry keeps no `params`)* it is 16,000 sat/kvB,
  and the L0 set is [3,408, 5,112] sat. Both experiments' `l0_seat` in the item-3 policy holds this rule, 24
  attempts, `CONTINUE_WITHIN_LIMITS` and the Class T L0 budget record; ITEM3W's gate 0 uses the L0 seat's fixed
  TEST_ONLY keys, not keys from the seed (045b:1221; A's shape decision). This replaces, for item 3 under this
  registration, the `p0_rule` `CEIL_2_5_B` of 045b:1901. 045b's bytes are not edited.
- **NC-HC05.** 045b:1287's dated line, which governs here, has item 3's follow-up registration add, before its first
  CONFIRMATORY cohort, the injection cell, NC-HC05 in item 3's shape (the inventory, :95: the project's BEAT removed
  from both mempools or refused, then broadcast again and replaced), and its pass rule against the `b6000fz` BEAT
  lines (045b:1902) under the 30,000-sat cap and `max_beat_replacements`; the work table's row B4-19 asks the same
  of this registration, which adds both. The cell is non-confirmatory: it enters no registered N and is not an
  experiment of this registration. It runs with the pinned NC-HC05 runner `tools/claude_track_ardr_item3_hc05.py`
  (EXPLORATORY only; format `docs/claude-track/formats/ARDR_ITEM3_HC05_V1.md`), during the 30-hour lead of section 5
  and before the first CONFIRMATORY cohort (QD3-9). Below, B is the height at which the cohort's project REGISTER is
  accepted (gate 0, at `H0` 1,000), and E = B + 144, the first BEAT's cutover height (the first-BEAT operations,
  :70). A's rule in this policy for variant (a), the registration's cell: it passes when all of these are seen in
  the run's raw lines, each reported apart:
  (i) both Node A and Node B refuse the first broadcast;
  (ii) at the next tip the host broadcasts the same signed bytes again, within the per-tip attempt bound
  (045b:1167) and, below E, only with a MATCH chain up to that tip (FD-CT-105's third limit on the same line; the
  first-BEAT operations, :218's dated line);
  (iii) the BEAT is in no block from B + 1 to B + 144;
  (iv) replacement round 1 is built at E at the `b6000fz` replacement line 0, its fee from the BEAT's own vsize, at
  most 30,000 sat;
  (v) round 1 is included at B + 145, reaches six confirmations, and its replay matches; inclusion and replay are
  reported apart and never merged into success (the inventory, :95);
  (vi) there is no third round (at most two rounds, the first-BEAT operations, :218), no round above 30,000 sat, and
  the replacements stay within `max_beat_replacements` 100 (045b:1899).
  Broadcast success is told apart from an accepted BEAT. A condition not seen makes the cell fail: the failure is
  recorded with a finding, and it changes no threshold and no item-3 verdict. Variant (b) runs as a hosted job
  outside the registration; its expected result is replacement rounds at E and at B + 1,512 (`b6000fz` replacement
  lines 0 and 1) and TIMEOUT reported at B + 2,017, with no BEAT accepted. At the cap boundary, a round whose fee
  would be above 30,000 sat is refused before any charge (045b:1167: the host counts the caps before it charges;
  045b:1902: the cap refuses the `b6000fz` BEAT replacement rungs 51 to 100, priced above it).
- **Not run.** These are listed as not run and are no evidence either way, as 045b:383 does for item 4: a second
  project BEAT (so TR-9 is not item 3's under this registration; the inventory, section 2), NC-IC08, NC-WA04, the
  monitor's alarms (the zero-BEAT report is the W-row tool's D_Z15, QD3-4), the project Heart's later TIMEOUT, and
  pair 9, whose witness waits for RM v15 (045b:1849's dated line, case (3)). D-T and D-P are recorded in item 3 and
  judged only in ITEM3W (045b:1574). 045b:1262's CANNOT_RUN does not apply: the BEAT execution unit is on `main` (A's
  D3 answer, item 0).
- **Thresholds.** They are 045b's, unchanged: section 4.3 item 3 (045b:382) with its section 4.6 and §14.18 rows
  (045b:523, :539, :1412, :1574); ITEM3W's rows (045b:1514-1585); and the minimum transitions the inventory's section
  2 lists for item 3 and ITEM3W (045b:1279 and its dated line). ITEM3W's reports are judged under two rows (045b:1517):
  a wrong D-C or W-C report is a NO-GO of the section 4.5 repeat-winner row (045b:503, whose dated line judges
  ITEM3W's D-C and W-C reports there, with 0 exclusions), and a wrong D-Z15, D-T, D-P, W-P, `W_PENDING_DATA` or
  `W_DATA` report is a NO-GO of item 3 (045b:382). ITEM3W NOT_ESTABLISHED makes both that row and item 3
  NOT_ESTABLISHED (045b:1518). 045b is the one source of all of these; this file adds none. The changed p_0 rule is a
  changed design, so this is a new policy identity with its reason (045b:483-485); no item-3 result is relabelled.
- Not in this registration:
  - ITEM1 and POOL stay under the first registration, ITEM2 under follow-up registration 1b and item 4 under
    follow-up registration 3. The driver refuses them under the registration file, and so does the judge.
  - Follow-up registration 1's and 2's content (XD-1, P5-003, P5-004, the incident V1 verifier, P5-002).
- Runs before this registration's receipts are EXPLORATORY and are not evidence under it. No item-3 or ITEM3W run
  under any other policy or seed is judged under this registration.

## 3. Pinned content

- `pinned_files` is a closed set of 37 files, each by path and SHA-256 recomputed from the tree:
  - the item-3 policy, with its seed; the W policy; M3W;
  - the Class T L0 budget record (each experiment's `l0_seat.budget_sha256`, 045b:1898);
  - the seed note, with the block hash and the seed added (section 6);
  - the decision file;
  - frozen 045b and its `b6000fz` request and result notes, the freeze-time planner run at `b` = 6,000 whose lines
    the first BEAT pays (045b:1902);
  - the inventory, whose section 2 is the minimum transition list (045b:1279, dated line);
  - the first-BEAT operations and the fee policy, under which each cohort's first BEAT runs (045b:539), as the first
    registration pins them;
  - the ARDR tools the runs, the judgement and the NC-HC05 cell use: eight roots, the driver, the judge, the slices
    tool, the cluster tool (the unchanged D2-2 file), the W-row tool, the item-3 and ITEM3W modules and the NC-HC05
    runner, and every tools module in their import closure, eighteen files (`TOOL_CLOSURE_NOT_PINNED` otherwise). The
    closure is the static one (`import` and `from ... import` lines); a module loaded another way (`__import__`,
    `importlib`) is not followed and is left to the unit's non-author review. The one such call in these files today,
    the driver's `__import__('claude_track_ardr_bidders')`, loads a pinned file;
  - the campaign and judge workflows;
  - five ARDR format documents: `ARDR_RUN_V1.md`, `ARDR_JUDGE_V1.md`, `ARDR_CLUSTER_V1.md`, `ARDR_WROWS_V1.md` and
    `ARDR_ITEM3_HC05_V1.md`. The first holds the text of the p_0 rule.
- Twenty-three of these files are also pinned by follow-up registration 3, and twenty-six by the first registration.
- The registration tool checks the item-3 policy itself: its experiments are exactly the two; for each, the L0
  budget hash is the pinned record's, `p0_rule` is `MAX_P0_TWO_RUNGS` and so is the pinned driver's `L0_P0_RULE`
  (`L0_P0_RULE`), and the W policy and the method policy it names are the pinned W policy and M3W, by path and
  SHA-256 (`W_POLICY_NOT_EMBEDDED`, `METHOD_POLICY_NOT_EMBEDDED`); and its bytes with the seed put back to
  `PENDING_FREEZE` have the SHA-256 P4 fixed before the seed block (`POLICY_NOT_P4`, section 6). It checks that the W
  policy is exactly its schema and 045b:1623's four values (`W_POLICY_VALUES`) and that M3W is the tree's ITEM1 method
  policy with `max_depth` 24 (`METHOD_POLICY_VALUES`).
- It also records values that are not repository files: the Bitcoin Core 31.1 and 30.3 archive and `bitcoind`
  values as the campaign workflow pins them; seven schema names (the item-3 policy's, the L0 budget record's, M3W's,
  the W policy's, the raw log's, the collection's and the observation list's); and the seed provenance (section 6).
- `registration_key_ed25519_fingerprint`: the same registration-only key as the first registration, in ssh-keygen
  `SHA256:` form. The tool takes it from the first registration in the tree and refuses any other
  (`KEY_FINGERPRINT_NOT_PRIOR`). The public repository's owner and name are not written in this repository
  (045b:1185).
- 045b, the inventory, the seed note, the decision file, the first-BEAT operations and the fee policy stay byte for
  byte as pinned from the registration to item 3's verdict. Corrections in that interval go in decision records, not
  in those files. A change to a pinned tool, workflow or format document before the verdict needs a new registration
  (section 10).

## 4. Runs and their commands

- The driver commit used for the confirmatory runs and A's judge are on `main` before the registration. A driver
  change after it needs a new registration (045b:311-316); so does a change of the run's start margin (045b:1903).
- From the registration to the verdict, `main` changes only by a merge commit or a squash merge. Otherwise the
  verdict record names that commit (045b:1031).
- Units: ITEM3's unit is the cohort, `c` = 0 to 29, observation `OBS-3<c:07>`, one deployment per cohort with gates
  0 to 16 (045b:1084; 045b:1849's dated line, case (1); QD3-8). ITEM3W's unit is the run, `r` = 0 to 18,
  observation `OBS-95<r:06>` (`'OBS-9%07d' % (5_000_000 + r)`).
- Dispatch: the campaign workflow `claude-track-ardr` (`.github/workflows/claude-track-ardr.yml`), dispatched by A
  from `main`, first attempt only, one dispatch per experiment, run names `ardr CONFIRMATORY ITEM3` and
  `ardr CONFIRMATORY ITEM3W`. Inputs: `experiment`, `mode` CONFIRMATORY, the unit range and slice inputs, `policy`
  the item-3 policy's path, `registration` the registration file's path in that commit, `registration_sha256` its
  SHA-256, and `s04_run_id`. Its jobs are `plan` (`tools/claude_track_ardr_slices.py plan`), `slice` (the driver's
  `run`, one unit at a time) and `collect`. A `RECOLLECT` dispatch is collect-only recovery of one CONFIRMATORY
  dispatch.
- The unit range is `unit_first` 0 and `unit_last` 29 for ITEM3, and 0 and 18 for ITEM3W. The slice inputs
  (`units_per_slice`, `unit_minutes`) split the units over slice jobs and change no unit's content. They are part of
  the run command the registration fixes (045b:311-316): A sets them before the registration from measured
  EXPLORATORY runs (ITEM3 cohorts; ITEM3W under R18-7, 045b:1556, :1660) and writes them in the registration pull
  request, as for the earlier follow-up registrations. The pinned slices tool's own limits bound them.
- Judgement: A's judge `tools/claude_track_ardr_judge.py` in mode CONFIRMATORY with this registration: per cohort
  `item3`, then `experiment --experiment ITEM3`; per run `item3w`, then `experiment --experiment ITEM3W`; each over
  every completed dispatch of that experiment whose head is on `main`'s first-parent history (045b:1034). The judge
  workflow `claude-track-ardr-judge` (`.github/workflows/claude-track-ardr-judge.yml`) runs these from `main`, first
  attempt only, with `experiment` ITEM3 or ITEM3W, `mode` CONFIRMATORY and `registration` the registration file's
  path; one judge dispatch judges one experiment. ITEM3's `experiment` is in the judge workflow from A's unit J6b
  (#961; `docs/claude-track/formats/ARDR_JUDGE_V1.md` section 33), and ITEM3W's from A's unit B4-21b.
- Item 3's outcome: the pinned judge's `item3-outcome --mode CONFIRMATORY` (A's unit B4-21b) over the ITEM3 and
  ITEM3W `experiment` records. As for item 4, it is not in the judge workflow, since one judge dispatch judges one
  experiment; it is a separate call of the same judge file (`RECORD_TOOL`), and the two records must share one policy
  and one registration (`RECORD_BINDING`; `docs/claude-track/formats/ARDR_JUDGE_V1.md` sections 25 and 27, item 4's
  rule).

## 5. Receipts and timing

- Receipts are the FD-CT-92 row 1 witnesses (045b:276-285, :322-329): an annotated tag in the separate public
  repository signed with the registration-only SSH key, with a published GitHub release on it, and at least one
  Bitcoin-confirmed OpenTimestamps proof over the signed tag object (045b:307-310). Every required witness must be
  strictly earlier than the first observation, not only the earliest (045b:299-302).
- The first CONFIRMATORY observation of ITEM3 or ITEM3W starts no earlier than the latest witness time plus 24 hours
  plus a 6-hour margin (30 hours). The witness times are the release's `published_at` and each proof's block-header
  time. The receipt check's own rule stays at least 24 hours (045b:309-310, :326-327). Every follow-up registration
  uses the same 30-hour lead (the first policy, section 5).
- A run that starts before the proof's block time is not CONFIRMATORY, whatever the judge's git-time bound says
  (045b:1034).

## 6. The seed and the node reads

- **Rule.** The seed rule is 045b:1901's, unchanged: seed = SHA-256(ASCII `BITAGI_CT_ARDR_SEED_V1` ‖ 0x00 ‖ P4 ‖
  H4). P4 is the 32-byte SHA-256 of the item-3 policy with the seed `PENDING_FREEZE`. H4 is the 32 bytes of the
  `getblockhash` display hex of Bitcoin mainnet height H_s4 = 977,857.
- **Order.** The item-3 policy with the seed `PENDING_FREEZE`, whose SHA-256 is P4, was on `main` and H_s4 was named
  before that block existed (the seed note, sections 1 and 2; the pull request that adds P4, merged
  2026-11-26T10:00:23Z). So the seed cannot be chosen. The seed value is the only
  change to the item-3 policy after P4 was fixed. The seed matters for ITEM3, whose abandonment cohorts' TEST_ONLY
  keys derive from it (F13, 045b:1221); ITEM3W draws nothing (045b:1520, :1585).
- **Reads.** When Node A's tip is at least H_s4 + 2, the Founder reads `getblockhash` of H_s4 and that block's header
  `time` on Node A and on Node B. The registration records Node A's read in `seed` (`block_hash`,
  `block_header_time`, with `block_height`, `policy_pending_freeze_sha256` and `seed`) and Node B's in `node_b`
  (`getblockhash_<H_s4>`, `getblockheader_<H_s4>_time`). The time is the integer `time` of the block header, in
  seconds; any other form is refused, never converted.
- **Stop conditions.** The two hashes must be equal, and so must the two times. The header time must be later than
  the merge of the pull request that added P4. If either fails, the seed step stops until A re-decides (the seed
  note). The registration tool refuses such a file (`NODE_B_SEED_BLOCK_HASH`, `NODE_B_SEED_BLOCK_TIME`,
  `SEED_BLOCK_NOT_AFTER_POLICY`).
- The header time is not an input of the seed.
- The registration tool recomputes the seed from P4 and the recorded block hash, requires the item-3 policy to carry
  that seed, and requires P4, the block hash and the seed to be written in the pinned seed note (`SEED`,
  `SEED_NOT_IN_NOTE`).

## 7. Observation completeness

- The judged set of an experiment is every completed `ardr CONFIRMATORY ITEM3` (or `ITEM3W`) dispatch whose head is
  on `main`'s first-parent history. The judge's `experiment` command binds the run list to GitHub's dispatch listing
  (server times): a list that leaves out such a dispatch is refused (`RUN_LIST_INCOMPLETE`), and a listed run that
  is not in the listing as a completed run, or was created before the bound, is refused (`RUN_LIST_DISAGREES`)
  (045b:1034; `docs/claude-track/formats/ARDR_JUDGE_V1.md` section 20).
- This covers item 3 only. Issue #110 stays a condition for Class E (045b:943-946).

## 8. Stopping, exclusion and re-dispatch

- Fixed N, 30 cohorts and 19 runs, no early stopping, no extension after seeing results (045b:571-574).
- ITEM3. The unit of a run and of an exclusion is the cohort (045b:1084). A cohort qualifies when all 17 births happen
  at their planned gates; a cohort with a missed birth is reported, replaced by no other cohort and counts as an
  exclusion (045b:539; the driver's `ITEM3_BIRTH_MISSED`, QD3-7). A failed first BEAT of the project Heart is NO-GO,
  any failure (045b:382); the driver ends that cohort's run `RUN_END` FAILED in phase BEAT and does not turn it into
  an exclusion. A run that A shows failed through a tool defect rather than the system under test is counted as
  excluded, and A opens a finding, without rewriting the result (QD3-7; the work table's STEP-04 condition, #258
  issuecomment-6794099311). That exclusion never covers a first BEAT that failed in phase BEAT: such a cohort stays
  NO-GO (045b:382, any failure), and a tool defect A shows there only opens a finding. A missed or misplaced report of the 15th zero-BEAT gate is a tooling defect and NO-GO
  (045b:382, :539). A cohort whose birth + 2,017 height was not reached is censored and reported, never counted as a
  success (045b:382). ITEM3 is NOT_ESTABLISHED when no cohort reached birth + 2,017 (045b:382), when more than 3 of
  its 30 cohorts are missing, EXCLUDED or otherwise not judged (the 10% rule, 045b:571-574, :1089), or when a
  transition the inventory lists for item 3 is reached by no judged cohort (045b:1279). A NO-GO comes before
  NOT_ESTABLISHED.
- ITEM3W. The unit is the run. It is a required inventory experiment with 0 exclusions (045b:1514, :1089): a run
  missing, EXCLUDED or otherwise not judged makes ITEM3W NOT_ESTABLISHED, and so does a transition the inventory
  lists for ITEM3W that no judged run reaches (045b:1279, :1585).
- Outcomes, by 045b's mapping (045b:1517, :1518). A NO-GO of ITEM3 is a NO-GO of item 3 (045b:382). A NO-GO of
  ITEM3W belongs to the row its report names: a wrong D-C or W-C report is a NO-GO of the section 4.5 repeat-winner
  row (045b:503, judged there with 0 exclusions), and a wrong D-Z15, D-T, D-P, W-P, `W_PENDING_DATA` or `W_DATA`
  report is a NO-GO of item 3 (045b:382). ITEM3W NOT_ESTABLISHED makes both that row and item 3 NOT_ESTABLISHED.
  Item 3 is therefore NO-GO when ITEM3 is NO-GO or ITEM3W has an item-3 NO-GO; otherwise NOT_ESTABLISHED when ITEM3 or
  ITEM3W is NOT_ESTABLISHED or has no record; otherwise GO. NOT_ESTABLISHED never gives GO.
- Each unit is dispatched once. Only a unit whose slice record shows it never started may be dispatched again; a
  unit with any recorded observation is judged or excluded, and an exclusion counts under its experiment's rule
  (045b:576-580). A run cut off by the runner's limit before collect counts as missing, never as a success
  (045b:1903).

## 9. Values computed before data

These are values computed from the rules cited, before any CONFIRMATORY item-3 observation exists. They are not
thresholds and not criteria. The judge's verdict comes from the collected data and 045b's thresholds only.

- ITEM3, every cohort: the project's birth at H0 = 1,000 and the 16 synthetic births 144 blocks apart, at H0 + 144k
  (`k` = 1 to 16), 1,144 to 3,304 (the inventory, :115-116); each synthetic Heart's TIMEOUT at its birth + 2,017,
  3,161 to 5,321; the evaluated height 5,321 and the chain to 5,326, the evaluated height with six confirmations; the
  15th zero-BEAT gate's D_Z15 at trigger height 5,177 (the inventory, section 4.2).
- A synthetic winner's fee, rung 0 at `b` 6,000 and 213 vB, is 1,278 sat, and its counted cost in a birth block with
  no other transaction is 1,278 sat (045b:1335-1336). The W list is empty at rung-0 fees while `b` ≤ 70,417 sat/kvB
  (045b:539), so it is empty here.
- The project's first BEAT at the `b6000fz` occurrence line pays 1,578 sat at 263 vB; the L0 set at `p_0` 16,000
  sat/kvB is [3,408, 5,112] sat.
- ITEM3W's expected lists are the plant table's (045b:1537-1554).

## 10. Scope change

- A changed threshold is a new policy identity with its reason; results under the old one are kept, new
  confirmatory testing is needed, and an old failing run is never relabelled as a pass (045b:483-485).
- A budget record change that only raises BEAT caps is a disclosed operational change; the Founder approves its
  exact hash (045b:790-805). The item-3 runs stay inside the Class T L0 record, so that record is unchanged here.
- Any other change to the registered content (a pinned file, the item-3 policy or its seed, the W policy, M3W, the
  scope, a driver, planner or judge change) is a new registration of the 045b:318-321 shape (045b:311-321).

## 11. What this file does not do

It records no Founder decision, grants no GO and holds no key, secret, credential, public repository name, block
hash, seed or commit id. The receipts, their verification and the judgement are separate records.
