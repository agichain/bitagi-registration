# ARDR_WROWS_V1: the ARDR W-row tool's inputs, W policy and output

Status: ITEM3W W3-1, W3-2, W3-3a (the strong-link bound and the `*_INPUT` rows) and W3-3b-1 (the D2-2 reports bound, a dated addition at the end) of the CT-P5-001 driver (045b section 14.18 tooling 1 and 2, R18-3 and R18-4; A's unit post #258
issuecomment-6625707272; A's ruling #258 issuecomment-6626613826 on the names and one file). The tool is
`tools/claude_track_ardr_wrows.py`; its tests are `tests/claude_track/test_ardr_wrows.py`. Run on the Class T
campaign, its output is Class T Regtest development evidence only. FD-CT-104 is recorded (record 53,
`docs/claude-track/decisions/FD-CT-BATCH53_2026-11-05.md` section 1.1; 045b :1654), so section 14.18 stays in
the frozen 045b (freeze condition 10, :1589). FD-CT-104 records the consequence change only; the W values are
045b's frozen text (045b :1646). ITEM3W goes in the item 3 and item 4 follow-up registration (045b :1573), and
this tool is needed then.

045b (`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md` section 14.18) is frozen by the merge
of #664 (main `317ecbf5`). Each `045b :N` here is a line of that frozen file. For N ≤ 1,667 it is also the
same line as at #664's head `084d2c37` of 11-04, which the W3-1 and W3-2 notes cite (045b :30, freeze
verification C12); later lines, such as :1903, were added at the freeze. The freeze changed no
rule or value this document states (`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-10_item3w-w3-frozen.md`
section 4). A later change to one is a follow-up registration (045b section 14.21) and a new version of this
document.

The tool records; it never judges. A's judge (tooling 4) computes the expected W and D lists itself from
the plan; the two do not import each other. The file imports nothing from the repository, not even
`tools/claude_track_exit.py` (its closed-output rule is written inline), so one SHA-256 covers all code
that runs; the follow-up registration binds that SHA-256 (tooling 1, 4).

The D2-2 tool `tools/claude_track_ardr_cluster.py`, its method schema `BITAGI_CT_ARDR_CLUSTER_METHOD_V1` and
the registered method policy `BITAGI_CT_ARDR_METHOD_POLICY_V1` are unchanged (the first registration pins
the D2-2 file's SHA-256, 045b :1032). This tool reads D2-2's output; it does not extend D2-2.

One file, two sections: section 1 is W3-1 (sections 1-7 of this document); section 2 is W3-2, the tenure
and population module (tooling 2; sections 8-10 here). Section 2 runs only when per-birth records are given
(`--births`), and is checked against section 1's own gate values.

## 1. Command

    claude_track_ardr_wrows.py --gates <file> --d2-2 <file> --w-policy <file> [--births <file>] --out <new file>

No node is read and no chain is scanned: the driver (W3-3) classifies each block's transactions and states
them in the gate list. Each input file is read once (a regular file, the final component not a symlink, at
most 16 MiB) as UTF-8 JSON with no float, no non-finite constant and no duplicate key. The output file must
not exist; it is never overwritten.

## 2. Gate list (`BITAGI_CT_ARDR_WGATES_V1`)

    {"schema": "BITAGI_CT_ARDR_WGATES_V1",
     "first_effective_height": <int>,
     "evaluated_height": <int>,
     "gates": [<gate>, ...]}

`evaluated_height` is the highest height through which the inputs are read at 6 confirmations (in the
Class T plan, H_end). The gates are **every accepted birth** at or after `first_effective_height`, the
project's included, in birth order, numbered consecutively as in the same run's D2-2 gate list. Each gate
is exactly:

| Key | Value |
|---|---|
| `gate` | integer; each next one is the previous plus 1 (`GATES_NOT_CONSECUTIVE`) |
| `project` | `true` for the project's own birth |
| `birth_height` | B_g; strictly ascending (`BIRTHS_NOT_ASCENDING`), the first ≥ `first_effective_height`, every one ≤ `evaluated_height` (`GATE_ABOVE_EVALUATED`) |
| `open_height` | O_g as the driver read it, or `null` when the opening flag is unresolved |
| `winner_txid` | R_g (display hex), or `null` when the winner is unresolved |
| `package` | pkg_g: `[{"txid", "fee_sat", "vsize_vb"}]`, R_g among them; `fee_sat` `null` where a prevout could not be read; `null` with an unresolved winner |
| `others` | the other transactions of B_g: `[{"fee_sat", "vsize_vb"}]` (own fee from prevouts), or `null` when the block floor is unresolved |
| `anchor_key` | the 32-byte witness program of R_g's `vout[1]` (64 hex), or `null` |
| `spends` | the outpoints R_g spends: `[{"txid", "vout", "value_sat"}]`, or `null` |
| `unresolved` | the unresolved fields, in this order: `winner`, `package_fee`, `block_floor`, `opening`, `link` |

Every vsize is ⌈weight / 4⌉ (045b section 14.18), as the driver measured it. A `null` and its flag go
together (`GATE_UNRESOLVED_*`): `opening` ⇔ `open_height` null; `block_floor` ⇔ `others` null;
`package_fee` ⇔ some package `fee_sat` null; `link` ⇔ `anchor_key` or `spends` null; `winner` ⇒
`winner_txid`, `package`, `anchor_key` and `spends` all null, with `package_fee` and `link` implied and not
listed. A project gate has no unresolved field (`GATE_PROJECT_UNRESOLVED`). A txid wins one gate only
(`DUPLICATE_WINNER`).

**Opening height.** The tool recomputes O_g from the birth heights (045b section 14.18 Definitions): the first
gate opens at `first_effective_height`; every other at B_prev + 144, with B_prev the previous accepted birth,
project or not. A stated `open_height` that differs is refused (`OPEN_HEIGHT_MISMATCH`), and so is a birth
before its opening height (`BIRTH_BEFORE_OPEN`). A gate is **opening-block** when B_g = O_g.

The gate list's input code (W3-3a; A #776 issuecomment-6768250495, nit). Some of its other codes are named above, and `WGATES_STRONG_LINKS` is in section 5; this document does not list the rest:

| Code | Exit | Raised by | When |
|---|---|---|---|
| `WGATES_INPUT` | 2 | W-row tool | the gate list is not UTF-8 or not one JSON object of schema `BITAGI_CT_ARDR_WGATES_V1`, or is nested too deep to read; its strict-JSON refusals are the shared `FLOAT_IN_INPUT`, `NONFINITE_IN_INPUT` and `DUPLICATE_KEY` (section 1) |

## 3. D2-2 output (`BITAGI_CT_ARDR_CLUSTER_V1`)

The unchanged D2-2 tool's output file for the same run (ARDR_CLUSTER_V1 section 7), with its exact
top-level key set (`D2_2_KEYS`). It must be the same run's: its `method.thresholds` are [4, 15]
(`D2_2_THRESHOLDS`); its gate count, first, last and project gates are the gate list's
(`D2_2_GATES_MISMATCH`); its unknown gates are exactly the gates with an unresolved winner
(`D2_2_UNKNOWN_MISMATCH`); its `winners` are the gate list's winners in order (`D2_2_WINNERS_MISMATCH`). Each
clustering's `clusters` must cover the winning gates once (`D2_2_LINK_BASED`, `D2_2_OWNERSHIP`). Every
report's first and last gates must lie in the gate list and each of its unknown gates in its run with an
unresolved winner (`D2_2_REPORT_GATES`); `incomplete` must be a boolean (`D2_2_SHAPE`). `ownership` is `null`
without ground truth (Class E); then no ownership row is made. A PENDING marker anywhere in the file is exit 3
`D2_2_PENDING` (checked first; WRW32 delta residual (c)); the unchanged D2-2 tool writes none, since it refuses
a PENDING method (`METHOD_PENDING`, cluster :191). `incomplete` is carried to the output as
`d2_2_incomplete`; the tool does not refuse it (ARDR_CLUSTER_V1 section 5 gives it to the judge).

| Code | Exit | Raised by | When |
|---|---|---|---|
| `D2_2_INPUT` | 2 | W-row tool | the D2-2 output is not UTF-8 or not one JSON object of schema `BITAGI_CT_ARDR_CLUSTER_V1`, or is nested too deep to read or for the PENDING walk; its strict-JSON refusals are the shared `FLOAT_IN_INPUT`, `NONFINITE_IN_INPUT` and `DUPLICATE_KEY` (section 1) |

## 4. W policy (`BITAGI_CT_ARDR_W_POLICY_V1`)

    {"schema": "BITAGI_CT_ARDR_W_POLICY_V1", "w_cost_cap_sat": 30000, "w_window_gates": 15,
     "v_ref_vb": 213, "strong_link_min_value_sat": 30000}

One JSON object, an input of this tool and not of D2-2 (045b section 14.18 tooling 1, :1623): the method
policy `BITAGI_CT_ARDR_METHOD_POLICY_V1` (ARDR_RUN_V1 section 15) and D2-2's method schema keep their exact
key sets. Today only this tool reads it. The driver's `experiments.ITEM3W.w_policy` entry (`path`, `sha256`)
and its checks come with W3-3; the follow-up registration binds its SHA-256 and this tool's SHA-256 (tooling 1
and 4).

Exactly these five keys (`W_POLICY_KEYS`; another schema is `W_POLICY_INPUT`), as the cluster tool refuses
its own (cluster :190-192). A PENDING value is exit 3 `W_POLICY_PENDING`; a policy nested too deep for the
PENDING walk is `W_POLICY_INPUT`. Each value is an integer in a range: `w_cost_cap_sat` 1 … 1,000,000,000
(`W_POLICY_CAP`), `w_window_gates` 1 … 100,000 (`W_POLICY_WINDOW`), `v_ref_vb` 1 … 4,000,000
(`W_POLICY_V_REF`), `strong_link_min_value_sat` 1 … 2,100,000,000,000,000 (`W_POLICY_LINK_BOUND`). The tool takes the values as
inputs (045b :1044 amended, :1579); the judge refuses a policy whose value differs from its constant that cites
045b section 14.18. The draft is `tests/claude_track/ardr_item3w_w_policy_draft.json` (the values of 045b
:1623: 30000, 15, 213, 30000).

The W policy's codes are in this table. 045b :1623 says "ARDR_RUN_V1 gains a W-policy row beside
`METHOD_POLICY_SHAPE`", and this departs from that text. 045b cites ARDR_RUN_V1 by line (045b :1903), so a row
inserted in section 15's table would move every cited line after it. A dated "Addition to section 15" at the
end of ARDR_RUN_V1, as its "Addition to section 4" does (045b :1032), would move none. A rules where the rows
go (unit note `2026-11-10_item3w-w3-frozen.md`, question A1); until then they are here, and ARDR_RUN_V1 :1180
carries one same-line pointer to this section.

| Code | Exit | Raised by | When |
|---|---|---|---|
| `W_POLICY_INPUT` | 2 | W-row tool | the W policy is not UTF-8 or not one JSON object of schema `BITAGI_CT_ARDR_W_POLICY_V1`, or is nested too deep to read or for the PENDING walk; its strict-JSON refusals are the shared `FLOAT_IN_INPUT`, `NONFINITE_IN_INPUT` and `DUPLICATE_KEY` (section 1) |
| `W_POLICY_KEYS` | 2 | W-row tool | any key set other than the five above |
| `W_POLICY_PENDING` | 3 | W-row tool | a PENDING value |
| `W_POLICY_CAP` | 2 | W-row tool | `w_cost_cap_sat` is not an integer 1 … 1,000,000,000 |
| `W_POLICY_WINDOW` | 2 | W-row tool | `w_window_gates` is not an integer 1 … 100,000 |
| `W_POLICY_V_REF` | 2 | W-row tool | `v_ref_vb` is not an integer 1 … 4,000,000 |
| `W_POLICY_LINK_BOUND` | 2 | W-row tool | `strong_link_min_value_sat` is not an integer 1 … 2,100,000,000,000,000 |

Constants that are not policy keys (045b section 14.18): the effective-height offset 5 (6 confirmations),
the W-DATA deadline 2,016 blocks after B_g, the opening spacing 144 and the repeat step 15.

## 5. Method

**Per gate** (045b section 14.18 Definitions), with exact fractions:

- F_g and V_g: the sums of the package's fees and vsizes.
- m_g, the block floor: for each other transaction r_i = fee_i / vsize_i (its own fee, not an ancestor or
  package rate); m_g is the smallest r_i such that the other transactions with r ≤ r_i hold at least half
  the other transactions' total vsize (2 × held ≥ total); 0 when there are none.
- c*_g = 0 unless opening-block; otherwise
  max(0, floor(min(cap; F_g − m_g × V_g; V_REF × (F_g / V_g − m_g)))), floored once at the end.

**W-DATA (ii) adverse values.** An unresolved winner, package fee, block floor or opening flag gives
c*_g = cap (`counted_cost_sat` is the cap). An unresolved winner or link makes the gate **unknown control**
in STRONG_LINK (and an unresolved winner in D2-2's clusterings, where D2-2 already has it as unknown): it
takes part in no link and is inside every adjacent run. A gate with any unresolved field has the deadline
B_g + 2,016 (`deadline_height`).

**STRONG_LINK** (045b section 14.18), over the gates that are not unknown control, the project's included:

- (K) two gates whose `anchor_key` is equal;
- (S) gate h's `spends` holds an outpoint of R_g itself (its txid is gate g's `winner_txid`, g < h) worth at
  least `strong_link_min_value_sat`. An output of another package transaction (an in-block ancestor or
  descendant of R_g), a spend of a transaction that spent R_g (two hops) and a smaller output make no link.

Links join transitively (union-find); a cluster's id is `S` followed by its first gate number. `links`
lists `{"kind": "K" | "S", "gates": [g, h], "via"}` (the key, or `<txid>:<vout>` of the lowest vout among
such outputs), by gate pair, K before S. (K) lists every pair of a key's holders.

**Link bound** (W3-3a; Codex #777 r4525700044, A's decision r4525779672). n gates with one key give
n(n − 1)/2 (K) links, which the input bounds do not bound. Before any link is built, the tool sums n(n − 1)/2
over all keys (the gates that are not unknown control) and refuses a sum above `MAX_STRONG_LINKS` = 100,000;
100,000 pairs are listed. (S) links are not counted in it: each is one `spends` entry, which the 16 MiB input
bound already bounds. The value's derivation is in the W3-3a unit note
(`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-10_item3w-w33a.md` section 1).

| Code | Exit | Raised by | When |
|---|---|---|---|
| `WGATES_STRONG_LINKS` | 2 | W-row tool | the (K) pairs, summed over all Anchor keys, exceed 100,000 |

**Runs** are those of 045b section 4.4 as ARDR_CLUSTER_V1 section 5 states them (R1, R3, reading (b)): for
cluster C, a maximal interval of gates each won by C or unknown control that holds a gate won by C; every
maximal interval of unknown gates is a run of `UNKNOWN`; a project gate breaks every run.

**Rows.** Each row's trigger height is B of its trigger gate; its effective height is
max(trigger height + 5, deadline), where the deadline is the latest `deadline_height` among the gates whose
adverse value the row used, or none.

- **W_C** under STRONG_LINK and, with D2-2's ownership clusters (Class T), under ownership: at the first gate
  t of a run such that gates t − (window − 1) … t are all in the run, each has `counted_cost_sat` equal to the
  cap, and C has won a gate of the run at or before t (as D2-2's trigger rule; for `UNKNOWN` the run's first
  gate). One report per run. It records `window_first_gate`, `window_sum_sat` (cap × window), and the run's
  `first_gate` and `last_gate`. The deadline is taken over the window's gates with an adverse c*, or that are
  unknown control in that clustering.
- **D_C4, D_C15**: D2-2's 4- and 15-gate reports of `link_based` (`LINK_BASED`) and `ownership`
  (`OWNERSHIP`), unchanged in key (clustering, cluster, trigger gate), with `first_gate`, `last_gate` and
  `length` as D2-2 gave them. The deadline is taken over the report's unknown gates at or before the trigger.
- **D_C_REPEAT** (045b section 14.18 Repeat reviews): for each 15-gate report whose run length is at least
  15k (k = 2, 3, …), a row at gate max(first_gate + 15k − 1, the 15-report's trigger gate), `count` 15k. It
  is kept in `repeat_reviews`, outside D2-2's `reports` and outside `d_reports`, so the [4, 15] thresholds
  and the item 1 and item 3 expected lists do not change.

Every row carries `row`, `clustering`, `cluster`, `trigger_gate`, `trigger_height`, `effective_height`,
`deadline_height` and `count` (the gates counted: 4, 15, 15k, or the window). A row whose effective height is
above `evaluated_height` is not in its list: it is in `not_yet_effective` (045b: reports are listed when
their effective height is ≤ H_end).

## 6. Output (`BITAGI_CT_ARDR_WROWS_V1`)

One JSON object, ASCII, keys sorted, separators `,` and `:`, ending in one LF byte:

| Key | Value |
|---|---|
| `schema` | `BITAGI_CT_ARDR_WROWS_V1` |
| `labels` | `TOOL_RECORD_NOT_VERDICT`, `NO_NODE_READ` |
| `inputs` | SHA-256 of the gate list, the D2-2 output and the W policy files' bytes; with births also `wbirths_sha256` |
| `linkage_free` | section 10; present only with births |
| `w_policy` | the four values as read |
| `first_effective_height`, `evaluated_height` | as read |
| `d2_2_incomplete` | D2-2's `incomplete` |
| `gates` | per gate: `gate`, `project`, `birth_height`, `open_height` (recomputed), `opening_block` (`null` if unresolved), `winner_txid`, `package_fee_sat`, `package_vsize_vb`, `block_floor` (`{"num", "den"}` or `null`), `counted_cost_sat`, `unresolved`, `deadline_height`, `strong_link_cluster` (`null` for unknown control) |
| `strong_link` | `links` and `clusters` (`id`, `gates`, `project`) |
| `d_reports` | D_C4 and D_C15 rows, sorted by (trigger gate, clustering, cluster, count) |
| `w_reports` | W_C rows (W_C), sorted by (trigger gate, clustering, cluster) |
| `repeat_reviews` | D_C_REPEAT rows, sorted as `d_reports` |
| `not_yet_effective` | rows whose effective height is above `evaluated_height`, sorted by row, then as above |

The output is a function of the input files only. Without births it has no `linkage_free` and no
`inputs.wbirths_sha256` key, so it is byte for byte section 1's output.

## 7. Exit codes

`0` output written (not a verdict) · `2` validation failure · `3` missing prerequisite (an input file, a
PENDING W policy value (`W_POLICY_PENDING`), a PENDING marker in the births file (`W_BIRTHS_PENDING`,
section 8), a PENDING marker in the D2-2 output (`D2_2_PENDING`, section 3), the output already existing or not
creatable) · `4` internal error (including an
output that cannot be written and a closed standard stream) · `5` security policy (optimized Python). A PENDING
marker in the gate list is exit 2 (a `GATE_*` code), not 3: every string field there is a 64-hex txid or key or
an enum flag, so the marker fails that field's check first.

The output file is created new (`open(..., 'x')`), as ARDR_CLUSTER_V1 section 8: `OUTPUT_EXISTS` and
`OUTPUT_UNAVAILABLE` are exit 3; a failed write, flush or close after creation is exit 4
`OUTPUT_WRITE_FAILED`, and the partial file is removed. A refusal prints one JSON line
`{"code", "exit", "result": "FAIL"}` with a fixed code word; no input text and no path. The closed-output
rule of `tools/claude_track_exit.py` (AGENTS.md section 12) applies unchanged: its code (lines 42-113 at main
3031f432) is copied into this file, since the file imports nothing from the repository. So an exception that
escapes, a standard stream that cannot be flushed, and a write that fails and is swallowed (argparse's
`--help` and usage messages, also with `-u`) end with exit 4, as the cluster tool does.

## 8. Births (`BITAGI_CT_ARDR_WBIRTHS_V1`, section 2)

    {"schema": "BITAGI_CT_ARDR_WBIRTHS_V1", "h0": <int>, "evaluated_height": <int>, "tip_height": <int>,
     "births": [<birth>, ...]}

`h0` is the run's H0 (the D-P checkpoints are H_k = H0 + 2,016k). `evaluated_height` is H_e, the highest
height through which the rows are evaluated (replay `SYNCED`, nodes `AGREED`, every prevout read); it must
equal the gate list's (`WBIRTHS_EVALUATED_MISMATCH`). `tip_height` is the 6-confirmation tip, at least H_e
(`WBIRTHS_TIP`). The births are the gate list's gates, one each, in order (`WBIRTHS_GATES_MISMATCH`,
`BIRTHS_NOT_CONSECUTIVE`, `BIRTHS_NOT_ASCENDING`), each exactly:

| Key | Value |
|---|---|
| `gate`, `project`, `birth_height` | as the gate list |
| `open_height`, `opening_block` | section 1's recomputed O_g and opening flag, both `null` when the opening flag is unresolved (`WBIRTHS_OPENING_MISMATCH`) |
| `counted_cost_sat` | section 1's c*_g, or `null` exactly where section 1 used the adverse value (`WBIRTHS_COST_MISMATCH`) |
| `beat_heights` | the accepted BEAT heights, ascending (a height may repeat: several BEATs in one block), each in [B, H_e] and at most 2,016 after the one before it, the first at most 2,016 after B (Core ends the Heart TIMEOUT once H > current_anchor_height + 2,016, Core :518-521, :734-739) (`BIRTH_BEATS`) |
| `end_height`, `end_cause` | the height at which the Heart is ENDED and Core's cause name (upper-case word), both `null` when it is not ended through H_e |
| `unresolved` | `cost` (c* not established), `history` (BEAT and ending history not established), in this order |

`cost` ⇔ `counted_cost_sat` null (`BIRTH_UNRESOLVED_COST`); `history` ⇔ `beat_heights`, `end_height` and
`end_cause` all null (`BIRTH_UNRESOLVED_HISTORY`). An end lies in [last BEAT, last BEAT + 2,017], the last BEAT
being the birth height when there is none (`BIRTH_END`): Core applies each Stage 1 update at once, so a later
transaction of the same block can end the Heart BROKEN at its birth or its last BEAT's height (Core :538-540,
:749-751; WRW32 P3-2). A Heart not ended through H_e must have last BEAT + 2,017 > H_e (`BIRTH_END_MISSING`). A
project birth has no unresolved field. The driver (W3-3) produces this file from the replay's own events; this
tool does not replay Core.

A PENDING marker (a string value that starts with `PENDING`, ARDR_RUN_V1 section 3) anywhere in the births file
is exit 3 `W_BIRTHS_PENDING`, as a PENDING W policy value is (WRW32 P3-3). The D-P checkpoints
H0 + 2,016k ≤ H_e are at most 1,500 (`WBIRTHS_CHECKPOINTS`, exit 2; WRW32 P3-1). This bounds the namespace's
span H_e − H0, not a Heart's life; 1,500 × 2,016 is Core's MAX_LIFETIME 3,024,000 (Core :183, :733), taken as a
size (a namespace evaluated more than about 3.02 million blocks after H0 is refused), far above ITEM3W's 5 checkpoints (H0 1000 to H_end 12,000, 045b :1523) and
the Class E campaign's about 61 (60 BEATs, 045b :1286, each at most 2,016 blocks after the one before).

| Code | Exit | Raised by | When |
|---|---|---|---|
| `WBIRTHS_INPUT` | 2 | W-row tool | the births file is not UTF-8 or not one JSON object of schema `BITAGI_CT_ARDR_WBIRTHS_V1`, or is nested too deep to read or for the PENDING walk; its strict-JSON refusals are the shared `FLOAT_IN_INPUT`, `NONFINITE_IN_INPUT` and `DUPLICATE_KEY` (section 1) |

## 9. Method (section 2)

Constants (045b section 14.18; the judge's tooling 4 constants, not W policy keys): tenure offset 4,033, tenure
window 30, D-T minimum 15, W-P sum 450,000, D-Z run 15, checkpoint spacing 2,016, D-P band [4,033; 10,080],
minimum cohort 15, D-P floor CURRENT × 2 < cohort, repeat steps 30 (D-T) and 3 (D-P). The adverse c* is the
policy's `w_cost_cap_sat`. The project's birth is in no window, sum, cohort or zero-BEAT run (it breaks a run).

**Per birth.** Tenure fails when the Heart is ENDED at a height ≤ B + 4,033; the status is established at the
end height when it failed, otherwise at B + 4,033. A birth is zero-BEAT when it has no accepted BEAT; that is
established at its end height (a Heart with no BEAT ends at B + 2,017 at the latest); a BEAT establishes it
as not zero-BEAT. CURRENT at a height: not ENDED at or below it.

**W-DATA (ii), one deadline per field.** An unresolved c* counts the cap, with deadline B + 2,016. An
unresolved history has one deadline, B + 4,033 + 2,016 (2,016 after the height at which its tenure status
would be established, 045b :1398, :1444): until then the birth is PENDING and holds the established prefix;
at the deadline it counts as tenure failed, not CURRENT and zero-BEAT.

**Established prefix and tenure window.** At height h, i is the highest index (non-project births counted
from 1) such that every birth with index ≤ i is established at or below h; the window is births i − 29 … i.
D-T and W-P are evaluated at each height through H_e where i changes (the window depends only on i).

- **D_T**: the window's failures reach 15; edge-triggered (it fires again only after the condition has been
  false). `count` failures, `top_index` i. **D_T_REPEAT**: while D-T stays true, at the first height where
  i ≥ i_0 + 30m (m = 1, 2, …), i_0 the top index of the D_T report.
- **W_P**: E (sum of c* over the window's failed births) ≥ 450,000 and E > A (the same over its succeeded
  births); edge-triggered. `e_sat`, `a_sat`, `top_index`, `count` (births in the window). Deadline: the latest
  c* deadline among the window's births.
- **D_Z15** (section 4.4 :435, with R3): a run of consecutive births each established zero-BEAT (an unresolved
  history counts, at the deadline); the project breaks a run. A row at the run's 15th gate (`D_Z15`) and at
  every further 15th (`D_Z_REPEAT`), `cluster` `ZERO_BEAT`, `trigger_gate` that gate, `count` the run length
  so far, `first_gate`. Its trigger height is the latest establishment among those births (an unresolved one
  at B + 2,017), its deadline the latest history deadline among them.
- **D_P**: at each checkpoint H_k ≤ H_e (k ≥ 1), the cohort is the births with H_k − 10,080 ≤ B ≤ H_k − 4,033.
  With at least 15 it is evaluated, and fires when CURRENT × 2 < cohort size; a checkpoint not evaluated
  counts as false for the edge trigger. `count` the cohort, `current`, `checkpoint` k. **D_P_REPEAT**: while
  it stays true, at k_0 + 3m. Deadline: the latest history deadline in the cohort.
- **W_DATA** (W-DATA (i)): when the tip is more than 2,016 above H_e, a row at trigger height H_e + 2,017,
  effective at that height (the tip is read at 6 confirmations), `count` the lag.

Every linkage-free row carries `row`, `clustering` `LINKAGE_FREE`, `cluster` (`ZERO_BEAT` or `null`),
`trigger_gate` (D-Z only, else `null`), `trigger_height`, `effective_height` = max(trigger height + 5,
deadline) (W_DATA: its trigger), `deadline_height` and `count`, with the counts above. A row is listed once its
effective height is at or below H_e; the others are in `not_yet_effective`.

**Status.** `W_PENDING_DATA` while H_e is below the tip or any gate is named: a gate with an unresolved field
is named from B_g + 5 until its latest deadline (045b fixture (i): gate 10 from 2,445 to 4,456). The fields are
the union of section 1's (`winner`, `package_fee`, `block_floor`, `opening`, `link`, deadline B_g + 2,016) and
the birth's (`cost`, `history`), in that order, one entry per gate with the latest deadline; so a gate whose
only unresolved field is `link` is named too (045b :1396-1397; WRW32 P2-1).

## 10. Output `linkage_free`

| Key | Value |
|---|---|
| `h0`, `evaluated_height`, `tip_height` | as read |
| `births` | per birth: the input fields (c* with the adverse value applied), `tenure_failed`, `established_height`, `tenure_status` at H_e (`FAILED`, `SUCCEEDED`, `PENDING`), `zero_beat`, `zero_beat_height`, `zero_beat_trigger_height`, `cost_deadline_height`, `history_deadline_height` |
| `established_prefix` | at H_e: `top_index`, `window_first_index`, `failures` |
| `data` | `state` (`W_PENDING_DATA` or `NONE`), `lag_blocks`, `pending_gates` (named at H_e), `pending_data` (`gate`, `fields` (section 1's, then the birth's), `from_height`, `deadline_height`) |
| `d_reports` | D_Z15, D_T, D_P rows, by trigger height, then row |
| `w_reports` | W_P and W_DATA rows |
| `repeat_reviews` | D_Z_REPEAT, D_T_REPEAT, D_P_REPEAT rows |
| `not_yet_effective` | rows whose effective height is above H_e |

## Addition to section 3 (2026-11-12, ITEM3W W3-3b-1): the D2-2 reports bound

A #779 issuecomment-6776904566 (the LATENT `d_c_rows` row of the W3-3a unit note section 4): each D2-2 report
gives one D_C row, and a 15-gate report of length L also gives ⌊L / 15⌋ − 1 D_C_REPEAT rows (section 5), so the
rows grow with the reports' lengths, which the 16 MiB input bound does not limit. The unchanged D2-2 tool gives
every run of length at least T one report (ARDR_CLUSTER_V1 section 5); in one clustering a won gate lies in one
run and an unknown gate in at most three (its `UNKNOWN` run and the runs of the clusters on its two sides), so a
clustering's 15-gate reports' lengths sum to at most 3 × the gate count. For each clustering, after section 3's
checks of it and before any row is built, the tool refuses 15-gate reports whose lengths sum to more than 3 × the
gate count (`MAX_RUNS_PER_GATE`; the gate count is the gate list's, the project's included), and then two reports
with the same (threshold, cluster, trigger gate). The row belongs to section 3; it is here so that no cited line
moves (:83, :102, :133, :172-181, :289).

| Code | Exit | Raised by | When |
|---|---|---|---|
| `D2_2_REPORTS_BOUND` | 2 | W-row tool | in one clustering, the 15-gate reports' lengths sum to more than 3 × the gate count, or two reports have the same (threshold, cluster, trigger gate) |

Fix round (2026-11-12, pre-PR review): section 3's clustering checks also require each report's `unknown_gates`
to be strictly ascending, each gate once, as D2-2 lists them (`D2_2_LINK_BASED` or `D2_2_OWNERSHIP`, exit 2).
With `D2_2_REPORT_GATES` (each listed gate in the report's run, with an unresolved winner), a report then lists at
most its length of unknown gates, so the deadline scans of its D_C and D_C_REPEAT rows, one scan of the list per
row, stay within the bound above. Before it, a 15-report of 3,000 gates with one gate listed 10^6 times was
accepted after some 15 s of scans, and the time grows with the list's length times the report's rows.
