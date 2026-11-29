# Item-3 follow-up policy: the policy bytes, the W policy, M3W and seed provenance, step 2 (H_s4 named) (2026-11-26)

```text
Status: NO PRODUCTION NETWORK ACTIVE · DO NOT ACTIVATE · Class P NO-GO · DO NOT GENESIS
Generation: D3.5 (Exact D3 Core unchanged)
```

Class T development record only. This is a Claude plan (A, CT-P5-005 owner), not a Founder decision, and it grants
no approval, signing, broadcast or release authority. It is step 2 of the seed rule for CT-P5-005 follow-up
registration 4, which carries ARDR item 3: ITEM3 (30 cohorts) and ITEM3W (19 plants) under one policy, P4 (A's shape
decision #258 issuecomment-7153989112). `045b:N` is a line of the frozen
`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md`, which this unit does not change. The model is the
item-4 follow-up (FU3): policy #950 and its note
`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-25_item4-follow-up-seed-provenance.md`.

## 1. The three files and P4

All three use the serialization of the first policy, the ITEM2 follow-up policy and P3: sorted keys, compact, ASCII,
no trailing newline.

| File (`docs/claude-track/preregistration/`) | Bytes | SHA-256 | What it is |
|---|---|---|---|
| `ARDR_W_POLICY_V1_CLASS_T_REGTEST_ITEM3.json` (W) | 131 | `0c2baa62bc2e82659113ca5686d6dd45471e298cf46071838babdfe5f7619837` | the bytes of the test draft `tests/claude_track/ardr_item3w_w_policy_draft.json`: schema `BITAGI_CT_ARDR_W_POLICY_V1` and 045b:1623's four values (`w_cost_cap_sat` 30000, `w_window_gates` 15, `v_ref_vb` 213, `strong_link_min_value_sat` 30000) |
| `ARDR_METHOD_POLICY_V1_CLASS_T_REGTEST_ITEM3W.json` (M3W) | 122 | `caf11938251fcf2758915eed58ec79df2c5fd1c8d7424c53091ab085deebd944` | the ITEM1 method policy (`d9eaa10f…`) parsed, `max_depth` set to 24, nothing else changed (floor 1, window 40,000, thresholds [4, 15]); the same serialization with depth 16 gives the ITEM1 file back |
| `ARDR_POLICY_V1_CLASS_T_REGTEST_ITEM3_FOLLOW_UP.json` (the policy) | 1,373 | P4, below | the item-3 follow-up policy, seed `PENDING_FREEZE` |

- **P4** = SHA-256 of the policy file with the seed `PENDING_FREEZE` =
  `06f598aeaee70a9a5786eb232b2ec1d87c373758ac21406bd1dec43696d529da` (1,373 bytes).
- W was a DRAFT until the follow-up registration that carries ITEM3W (work table B4-15). The test draft stays where
  it is (its tests and ARDR_WROWS_V1 name it); W is its frozen copy, and ITEM3 and ITEM3W both name it.
- M3W is ITEM3W's own method policy (A's QW4-5, #258 issuecomment-7153275200). With the ITEM1 file's depth 16 the T8
  plant's cluster report is always `incomplete`, which 045b:400 counts as an exclusion, and ITEM3W allows none
  (045b:1043, :1089; an ITEM3W NOT_ESTABLISHED also makes item 3 NOT_ESTABLISHED, :1518). Depth 24 is the longest
  plant chain, T8's 23, plus 1. ITEM3 takes the same file (A's shape decision, change 2; the answer to J6's RB-3).
- The policy's contents and sources:

| Key | Value | Source |
|---|---|---|
| `schema` | `BITAGI_CT_ARDR_POLICY_V1` | the first policy, ARDR_RUN_V1 section 3 |
| `bidders` | `[]` | 045b:1901 (the first policy's `bidders`) |
| `counts` | `ITEM3` 30, `ITEM3W` 19 | 045b:523, :539, :1250 (30 cohorts); :1581, :1585 (19 runs) |
| `experiments.ITEM3.miner_policy` | `ITEM2_DEFAULT` | 045b:1049 (ARDR_RUN_V1 section 7's `ITEM2_DEFAULT`); A's shape decision |
| `experiments.ITEM3.params` | `b` 6,000, `H0` 1,000, `gates_per_run` 17 | 045b:1901 (F10: `b` 6,000, `H0` 1,000, ITEM3 17 per cohort), :539 |
| `experiments.ITEM3W.miner_policy` | `ITEM3W_EXPLICIT_LIST` | 045b:1630 (a named ITEM3W miner policy that mines each block from an explicit transaction list), :1049; A's shape decision; the name is the driver's from W3-3b-4 (section 3) |
| `experiments.ITEM3W.params` | none | A's shape decision: ITEM3W takes no `params` |
| `experiments.<E>.l0_seat`, both | `p0_rule` `MAX_P0_TWO_RUNGS`, `max_gate_attempts` 24, `exact_height_miss` `CONTINUE_WITHIN_LIMITS`, `budget_sha256` `7d0a7a35ffa4df11311955d11e00b8c9c0f0f7df5c6e84c222911d447c7f4dd4`; no `seat` key | P3's four values, with P3's sources (FD-CT-133; 045b:98, :1901; the SHA-256 of `docs/claude-track/preregistration/CAMPAIGN_BUDGET_V1_CLASS_T_REGTEST_L0.json`). ITEM3W keeps `l0_seat` too (A's shape decision, change 1: gate 0's key is the L0 seat's TEST_ONLY key, and a CONFIRMATORY L0 entry reads its values from the policy) |
| `experiments.<E>.w_policy`, both | `path` and `sha256` of W | 045b:1623 (the follow-up registration binds the W policy's SHA-256); A's shape decision |
| `experiments.<E>.method_policy`, both | `path` and `sha256` of M3W | 045b:1630 (a method policy for the run); A's QW4-5 and shape decision |
| `seed` | `PENDING_FREEZE` | 045b:1901 |

- Not in these files: the 19 plants, the W-row and D2-2 tools' working values and item 3's other DRAFT values are
  constants of the pinned tools and of 045b; follow-up registration 4 fixes them by pinning those tools (#962's
  `FOLLOW_UP_4` scope), and its evaluation policy lists them.

## 2. H_s4

- **H_s4 = 977,857** (Bitcoin mainnet height): Node A's tip 977,657 in the Founder's 2026-11-26 read (09:04:54Z,
  FD-CT-154 (2)) plus 200. A names it here, in the pull request that adds P4, before that block exists.
- The rule (A's QF4-6, #258 issuecomment-7160665539): Node A's tip at this pull request's merge plus 150 to 200
  blocks, the tip taken from the Founder's 2026-11-26 read of block 977,600 for follow-up registration 3 (the FU3
  note, section 4, step 1). At about 156 blocks per day (the FU3 note, section 2) that is about one day after the
  merge.
- 045b:1901 named the first policy's H_s as the Node A tip plus 12. FOU-64 lets A choose the follow-up height, as A
  did for 1b (976,000) and FU3 (977,600). The order that matters is unchanged: P4 is on `main` before block H_s4 is
  mined.
- The seed rule is 045b:1901's, unchanged (A's QF4-5): seed = SHA-256(ASCII `BITAGI_CT_ARDR_SEED_V1` ‖ 0x00 ‖ P4 ‖
  H4), where P4 is the 32 bytes above and H4 is the 32 bytes of the `getblockhash` display hex of block H_s4.

## 3. Two writers

- A wrote the three files: W as the test draft's bytes, M3W from the ITEM1 file as section 1 says, and the policy
  from the key list above.
- B wrote P4 separately for RB-F4-1 (#258 issuecomment-7160176227): a TEST_ONLY copy with a dummy seed that is not
  registered, SHA-256(ASCII `TEST_ONLY_W33B4_DUMMY_SEED`) in hex. B's copy is 1,423 bytes, SHA-256
  `416061b2f33c9366afe9662709fec4df45aede9468035f1a521687f506e584e8`. A's construction with the same dummy seed gives
  the same 1,423 bytes, byte for byte; with the seed `PENDING_FREEZE` it gives P4's 1,373 bytes (A's receipt #258
  issuecomment-7160665539). So B's copy names W and M3W by the same paths and SHA-256 values.
- B's `check-policy` runs with that copy (B's local checks, on B's D3-1a policy-shape commit `798aa72a` with
  W3-3b-4's `b2b96e16` cherry-picked on top; the two one-line conflicts, in the driver's `check_l0_seat_shape` and the
  L0 tool's `confirmatory_l0_seat`, resolved to take both experiments):

| Mode | Experiment | Exit | Result |
|---|---|---|---|
| EXPLORATORY | ITEM3 | 0 | DONE, miner `ITEM2_DEFAULT` |
| EXPLORATORY | ITEM3W | 0 | DONE, miner `ITEM3W_EXPLICIT_LIST` |
| PR_SMOKE | ITEM3, ITEM3W | 0, 0 | DONE |
| CONFIRMATORY, with a TEST_ONLY registration | ITEM3, ITEM3W | 0, 0 | DONE (the `confirmatory_l0_seat` value check passes) |

- The two commits are needed together: with `798aa72a` alone the driver refuses P4 with `POLICY_COUNTS`, with
  `b2b96e16` alone with `POLICY_L0_SEAT`. Neither commit is on `main` yet.
- `check-policy` opens neither W nor M3W. A run compares their SHA-256 values before any node (ITEM3W: W3-3b-4;
  ITEM3: D3-1b), and D3-1b and W3-3b-5 bind the counts 30 and 19 (B's defaults, which A took in
  #258 issuecomment-7160665539).
- The Reviewer re-derives the bytes when it checks the registration.

## 4. Checks run on this branch (2026-11-25, on `main` `81af6e95`; TEST_ONLY scratch copies outside the repository)

| Check | Result |
|---|---|
| `tools/claude_track_ardr_driver.py check-policy --mode EXPLORATORY` with the policy file, ITEM3; the same in PR_SMOKE | `POLICY_COUNTS`, exit 2: the driver on `main` has no ITEM3W (B's two commits, section 3) |
| The same with `--experiment ITEM3W` | refused by the argument parser, exit 2: ITEM3W is not an experiment of the driver on `main` |
| The same in CONFIRMATORY with no registration, ITEM3 | `REGISTRATION_MISSING`, exit 3 |
| The judge's `policy_head` on the policy file | `SEED_PENDING` (EXPLORATORY), `POLICY_PENDING` (CONFIRMATORY), exit 3 |
| The same on the TEST_ONLY dummy-seed copy | `POLICY_SHAPE`, exit 2: the judge on `main` has no ITEM3W, and no `parse_item3_policy` or `parse_item3w_policy` (J6b, #961; B4-21b) |
| The registration tool of #962 (`claude/a-fu4-reg` at `dc85ec4c`): `check_policy_item3`, with its P4 placeholder set to P4, and `check_w_and_method_policies` on these three files | accepted; on the dummy-seed copy `check_policy_item3` returns that seed (P4 again with the seed put back) |
| `tests/claude_track/test_ardr_item3_follow_up_policy.py` (new, five cells, reads only) | pass: the three files' bytes and sources as in section 1, B's copy as in section 3, and P4, the files and the seed rule named in this note; the policy is read with its seed put back to `PENDING_FREEZE`, so the cells hold after the seed pull request too |

Mutants of the new cells, each applied to a scratch copy of the files the module reads (all applied; Python, no
build):

| Mutant | State | Killed by |
|---|---|---|
| The policy's ITEM3 `gates_per_run` 16 | `KILLED_SEMANTIC` | `test_the_policy_is_p4_built_from_its_sources`, `test_b_second_writer_copy_is_p4_with_the_dummy_seed` |
| M3W `max_depth` 23 | `KILLED_SEMANTIC` | `test_m3w_is_the_item1_method_policy_with_depth_24`, `test_the_policy_is_p4_built_from_its_sources` |
| W with a trailing newline | `KILLED_SEMANTIC` | `test_w_is_the_test_draft`, `test_the_policy_is_p4_built_from_its_sources` |
| The ITEM3W miner policy renamed | `KILLED_SEMANTIC` | `test_the_policy_is_p4_built_from_its_sources`, `test_b_second_writer_copy_is_p4_with_the_dummy_seed` |
| P4 removed from this note | `KILLED_SEMANTIC` | `test_the_seed_note_names_p4_the_files_and_the_rule` |
| Control (not a mutant): the policy with a TEST_ONLY seed in place of `PENDING_FREEZE`, the seed pull request's form | passes | |

## 5. Next steps (not done here)

1. When Node A's tip is at least H_s4 + 2, the Founder reads `getblockhash` of H_s4 and that block's header time on
   Node A and on Node B (FOU-64). The two hashes must be equal, and so must the two header times; any difference
   stops the seed step until A re-decides.
2. If the header time of block H_s4 is not later than the merge time of the pull request that adds P4, the seed step
   stops until A re-decides.
3. A records the reads in that day's decision file, computes the seed (with the registration tool's `seed --scope
   FOLLOW_UP_4` command and on its own from the rule) and opens a pull request that changes only the policy's `seed`
   value, with the read values and the computation in a dated section of this note. The Reviewer recomputes the seed
   without the tool. W and M3W do not change.
4. Follow-up registration 4 pins the policy with the seed, this note, W, M3W and the tools (#962's `FOLLOW_UP_4`
   scope: `ardr_policy_sha256` [the policy with the seed, M3W], `w_policy_sha256` W's). Its pull request follows the
   seed pull request and B's and A's units (D3-1a, D3-1b, D3-2, W3-3b-4, W3-3b-5, J6b, B4-21b). Before it, A finds
   where the four W values were put before the Founder, or puts them before the Founder anew (work table B4-30).

## 6. Step 3: the reads and the seed (dated addition, 2026-11-28)

- **The reads (FOU-64).** On 2026-11-28 (UTC) the Founder read block 977,857 on Node A (tip 977,912) and on Node B
  (tip 977,896) (decision file `docs/claude-track/decisions/FD-CT-156_2026-11-28.md`):
  - `getblockhash 977857` = `00000000000000000001b9f6a0d09760cd086208dd13e895cfa83296aad87e79` on both nodes.
  - header `time` 1795815938 (2026-11-27T21:45:38Z) on both nodes; `mediantime` 1795813421 on both nodes.
  - The two hashes are equal (section 5, step 1 holds). The header time is later than #983's `merged_at`
    1795687223 (2026-11-26T10:00:23Z; section 5, step 2 holds), so P4 was on `main` before block 977,857 was mined.
  - Node B's 80-byte header (`getblockheader … false`), checked by A: its double SHA-256 is the hash above, the hash
    is below the target of its bits `1701f0a3`, and its time field is 1795815938. Node A's hash was compared with
    Node B's on Node A (`HASH_SAME`), with the same `time` and `mediantime`.
- **The seed.** seed = SHA-256(ASCII `BITAGI_CT_ARDR_SEED_V1` ‖ 0x00 ‖ P4 ‖ H4) =
  `25ad3b635fb7e366c206ecc96bb9f1492d997aaf6838b08c58b379c95b5fc58e`, with
  P4 = `06f598aeaee70a9a5786eb232b2ec1d87c373758ac21406bd1dec43696d529da` and
  H4 = the block hash above. A computed it twice: with `tools/claude_track_p5005_registration.py seed --scope
  FOLLOW_UP_4` from #962's branch (two node read files, exit 0) and on its own from the rule. The Reviewer
  recomputes it without the tool.
- **The policy.** The seed pull request changes only the policy's `seed` value, from `PENDING_FREEZE` to the seed.
  The new file is 1,423 bytes, SHA-256
  `a7980838bf1e19c78e7e16bddb0846deac41bdd1579a40936d642014138c11c1`.
  Putting `PENDING_FREEZE` back gives P4's 1,373 bytes again.
  W and M3W do not change.
- **Next.** Follow-up registration 4 pins this policy and this note (section 5, step 4). Its pull request follows this
  one and the units section 5, step 4 names.
