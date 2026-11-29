# ARDR item 3 NC-HC05 cell runner, version 1 (CT-P5-001 D3-2)

Class T Regtest development evidence only. Never mainnet, never S17-PREP, no ARDR verdict (FD-CT-67). Every value
is DRAFT / PENDING_FREEZE. The tool is `tools/claude_track_ardr_item3_hc05.py`; its cells are
`tests/claude_track/test_ardr_item3_hc05.py`; its unit note is
`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-25_item3-d3-2-hc05.md`. Sources: B's D3 draft (#258
issuecomment-7150622293) sections 3.6 and 4, A's answer issuecomment-7151192706 (QD3-2, QD3-6, QD3-9), the inventory's
NC-HC05 row (`CT-P5-001_INVENTORY_EN.md:95`), FBO :218 and 045b :1287 (its dated line of 2026-11-09).

## 1. Scope

- **EXPLORATORY only.** The tool takes no policy and no registration. `--mode`, `--policy`, `--registration` and
  `--registration-sha256` (with a value or `=value`) are refused before the parser and any node
  (`HC05_REGISTRATION`); so is a hand-built plan whose cohort is not EXPLORATORY.
- **Outside the closures up to FU3.** It imports the driver, the item-3 module, item 4 (`mine4`) and the L0 module.
  Late, and only when it runs as a script, it also imports `claude_track_exit` (listed since fix round 4). Nothing
  imports it, so no closure root up to FU3 that the registration tool walks (`check_closure`, reg :1000-1030)
  reaches it. FU4 pins this module and roots it (#962, `CLOSURE_ROOTS_FOLLOW_UP_4`).
- **The cohort.** It runs item 3's cohort plan c (default 1; the TEST_ONLY planner seed, P4's `b` 6,000, H0 1,000):
  item 3's setup and gate 0 (`Cohort.setup`, `Cohort.gate0`), then the first BEAT only. No synthetic gate runs.
  B = H0.
- **Labels.** Every line's header is EXPLORATORY with null policy and registration hashes. Its `labels` are the
  driver's five plus `NC_HC05_NON_CONFIRMATORY`.
- **The miner.** The process runs `ITEM3_CENSOR_144`, the driver's CENSOR filter under item 3's name. From B + 1 on,
  every block carries a CENSOR context whose one outpoint is gate 0's Anchor (the Heart's vout 1; every BEAT round
  spends it). The windows of 144 blocks tile B + 1 to the variant's last height, the last one ending there. Above
  it, the last window's context drops nothing.

## 2. Variants (heights at B = 1,000)

| Variant | Entry point | The BEAT is left out of | Replacement rounds | Ends |
|---|---|---|---|---|
| `REFUSAL` (a) | `refusal`: the registration's cell | B + 1 ... B + 144 (1,001 ... 1,144) | 1 at E = B + 144 | inclusion at B + 145; the host stops at h + 5 |
| `TIMEOUT` (b) | `timeout`: a hosted job only | B + 1 ... B + 2,017 (1,001 ... 3,017) | 1 at E, 2 at B + 1,512 | the Heart's TIMEOUT at B + 2,017 |

The first BEAT follows item 3's order: block B + 1, the fund stage and its block, the host's `set_observe` at
C = B + 2, then round 0's charge (the occurrence line, 6,000 sat/kvB) and its sign at C. Then:

- **REFUSAL.**
  1. `prioritisetransaction` of −100,000,000 sat on Node A and Node B (oe's `FEE_DELTA`, oe :411-413).
  2. Both nodes' `testmempoolaccept` must refuse the signed bytes. The host's `beat_send` at C must hand nothing off,
     end on `Refuse:AdmissionRejected` (oe's `reject_both`), and leave the BEAT in neither mempool.
  3. The delta is taken back, and both nodes must admit the bytes again.
  4. One block, then one observe turn at C + 1, which brings the host's store to the tip.
  5. The seat's own `send` of round 0 again, with all its checks: the same signed bytes, with no new charge or
     signature (045b :1167, :1713).
- **TIMEOUT.** The seat's own send at C.

Then one block and one `beat_observe` turn per tip until the BEAT ends. The block after a send waits for its BEAT at
the miner. REFUSAL with no outcome past E + 1 + 5 (B + 150) is refused. At each round tip, after its observe turn:
`plan_round`, BEAT_ROUND, then item 3's `charge(round=k)`, `sign` and `send`. Round k pays b6000fz replacement
line k − 1 (QD3-6), at most two rounds (FBO :218); a round whose planned fee is over 30,000 sat is refused before
its charge. Each round's `beat_sign` must run exactly one H0 − 1 comparison of its own, through the seat's path (the
D3-0b note's LATENT row). Variant (b) has its own entry point; its real-node cell needs `BITAGI_ARDR_HC05_HOSTED=1`.

## 3. Lines

- **RUN_START**: item 3's run fields (`observation_start`, `miner_policy` `ITEM3_CENSOR_144`, `node_versions`, `params`,
  `gates` [0], `cohort`, `cohort_kind`, `h0`, `b`, `l0_seat` 0, `b6000fz_result_sha256`, `p2p_arguments`). It also
  carries `hc05`: `variant`, `censor` {`first`, `last`}, `rounds` (their tips), `outcome_by` (REFUSAL's B + 150, else
  null), `max_rounds` 2, `fee_cap_sat` 30,000 and `plan_vsize` 263.
- **The setup and gate 0**: item 3's lines, as the cohort run writes them (ARDR_RUN_V1 "ITEM3 cohort run (D3-1a″)").
- **The blocks from B + 1** (item 4's `mine4`): MEMPOOL, TEMPLATE, BLOCK, MINER_FILTER (`kind` CENSOR, `policy`,
  `censor_index` or null, `first`, `last`, `filtered`) and BLOCK_ACCEPTED.
- **The BEAT lines of draft 3.4**, from item 3's seat: BEAT_FUNDING_SENT, BEAT_CHARGED, BEAT_TURN, BEAT_REPLAY_LINK,
  BEAT_SIGNED, BEAT_ADMISSION, BEAT_LABELS and BEAT_END. Every line but BEAT_FUNDING_SENT carries `attempt_id`, and
  every line's unit is gate 0's. BEAT_ADMISSION is written once per send: the refused one (`nodes` A and B null,
  `submitted` the host's `-`), the re-broadcast, and each round's. BEAT_END has `status`, `txid`, `included_height`,
  `host_stopped_at` and `mined`.
- **BEAT_INJECT** (REFUSAL only, APPLY then UNDO): `attempt_id`, `variant`, `action`, `txid`, `nodes` (each node's
  `testmempoolaccept` answer after the delta: `allowed`, `reject_reason`), `delta` (sat) and `tip`.
- **BEAT_ROUND** (one per replacement round, before its charge): `attempt_id`, `round`, `b6000fz_index` (replacement
  line k − 1), `rate` (sat/kvB), `fee_sat` (⌈rate × 263 / 1000⌉, the line's own fee), `vsize` (263) and
  `cap_refused` (`fee_sat` > 30,000).
- **HEART_EVENTS**: item 3's, from H0 to the tip at the end.
- **RUN_END** DONE: `variant`, `tip`, `timing` and `beat` {`sends`, `rounds`, `mined`, `end`}. RUN_END FAILED: `code`,
  `phase` (SETUP, L0, BEAT, REPLAY, END), `failed_gate`, `variant` and `tip`.
- **L0_STOP_FAILED** (fix round 4): after a failed run, when the L0 seat's stop fails too. It has `code` (the stop's)
  and `failure` (the run's RUN_END `code`), at the run's unit, as item 3's run writes it (item3 `item3_run`'s `finally`, RV-329).
  The run's own error is raised, with the note `L0 stop: <code>`. A stop that fails after RUN_END DONE is raised.

Apart, never merged into one success (inv :95):

- **A successful broadcast.** BEAT_ADMISSION, and `beat.sends`: each send's round, tip, `submitted`, `hand_offs`,
  `raw_tx_sha256` and `held_by`.
- **An accepted BEAT.** BEAT_END `status` DONE with `included_height`, which is the host's BeatAccepted@h only.
- **The inclusion.** BEAT_END `mined` (`txid`, `height`, `block_hash`), read from the block's own order.
- **The replay.** BEAT_LABELS and `status`, from the host's report: DONE, TIMEOUT for HeartTimedOut@(B + 2,016) at
  a tip ≥ B + 2,017, OPEN for no outcome by B + 2,017, and ENDED for any other outcome.

## 4. Codes (AGENTS.md section 12)

| Code | Exit | Where | When |
|---|---|---|---|
| `HC05_REGISTRATION` | 2 | `main`, `hc05_run` | a registration argument; a plan that is not EXPLORATORY; before any node |
| `HC05_VARIANT` | 2 | `plan_hc05` | not REFUSAL or TIMEOUT |
| `HC05_ROUND_LIMIT` | 2 | `plan_round` | a replacement round other than 1 or 2 |
| `HC05_ROUND_CAP` | 2 | `replace_round` | the round's planned fee over 30,000 sat: after its BEAT_ROUND, before its charge |
| `HC05_INJECTION_NOT_SEEN` | 2 | `inject`, `send_refused`, `mined`, `observe` | a node admits the bytes under the delta; the first send went out; a BEAT round mined, or accepted by the host, at or below the window's last |
| `HC05_UNDO` | 4 | `inject` | after UNDO a node still refuses the bytes, or a delta or admission call fails |
| `HC05_ROUND_PRESTATE` | 2 | `_host` | a round's `beat_sign` phase ran no H0 − 1 comparison of its own, or more than one |
| `ITEM3_BEAT_ORDER` | 4 | `resend`, `observe` | a re-broadcast not after the refused send and an observe turn at a later tip; a turn after the end; a re-broadcast after BEAT_END (fix round 4: a host outcome at C + 1, such as HeartBroken@C + 1, ends the BEAT ENDED, and the cell then ends here with exit 4, although the host's result is valid; the cell has failed either way) |
| `ITEM3_BEAT_STAGE <stage>` | 2, 3 | `send_refused`, `observe`, `_end`, item 3's seat | a refused first send whose verdict is not `Refuse:AdmissionRejected`; an outcome that leaves BeatAccepted@h; HeartTimedOut@d with d ≠ B + 2,016 or below tip B + 2,017; the seat's, the re-broadcast's included (3 for a time-out) |
| `ITEM3_BEAT_FEE_MISMATCH` | 2 | `replace_round`, item 3's seat | the round's charge not on the planned b6000fz line; the seat's fee checks, the re-broadcast's included |
| `ITEM3_BEAT_NOT_INCLUDED` | 2 | `observe` | REFUSAL: no outcome at a tip past `outcome_by`, E + 1 + 5 (B + 150) |
| `OUTPUT_EXISTS` | 3 | `main` | `--work` or `--out` exists |
| `OPTIMIZED_PYTHON` | 6 | `main` | `python3 -O` |

Every other code comes through unchanged, with its exit. These are item 3's seat and cohort codes (ARDR_RUN_V1's
item-3 sections), the L0 seat's codes, the driver's and item 4's miner codes, `PREREQUISITE <words>` (3) and
`MISMATCH <words>` (2). Item 3's round 3 rules hold on every round: a receipt that is not its file's digest name, or a
prestate file in the host environment, is `ITEM3_BEAT_PRESTATE`; a `beat_sign` refusal is `ITEM3_BEAT_STAGE HOST_SIGN`.

## 5. What the runner does not judge

- **The pass rule.** The rule is A's, in item 3's follow-up registration (045b :1287): the b6000fz lines, the cap and
  `max_beat_replacements`. RUN_END DONE means that the steps ran. It is not a pass. The cap refusal and the
  round limit are fail-closed plan checks, not verdicts.
- **No ARDR judge input.** BEAT_INJECT and BEAT_ROUND are this runner's lines only. The judge refuses an event it
  does not list (RAW_LOG_EVENT, judge :1872).
- **Not built.** These are left out: removal of the BEAT from both mempools (the other half of inv :95's "censored or
  removed"), a second BEAT, a reorg while the BEAT waits, monitor alarms and a CutoverReplay basis.
- **Real nodes.** `RealNodesHc05` is local only and skipped by default. By the code, the REFUSAL re-broadcast's
  `beat_send` run imports the export again and finds it `AlreadyRecorded`; since #971 (`beat_imported`) that run goes
  on, and before #971 it ended `E3D3_IMPORT` (the unit note's section 9). *2026-11-25 (fix round 3): B's reading of the code, not an observed run; no real-node run of this path exists yet (the D3-0b note :733), and variant (a) on real nodes is its first.*
