#!/usr/bin/env python3
"""CT-P5-001 D3-1a: ARDR item 3's cohort plan, its NUMS rule and the first project BEAT's seat (`BeatSeat`).

Class T Regtest development evidence only; never mainnet, never S17-PREP, and no ARDR verdict (FD-CT-67). Sources:
B's D3 draft #258 issuecomment-7150622293 (sections 3.1-3.4, 3.7, 3.8; A's answer issuecomment-7151192706, QD3-2 ...
QD3-12, accepted it), A's follow-up registration 4 shape issuecomment-7153989112 (RB-F4-1, RB-F4-2), A's J6b line
names issuecomment-7156705401 (`ITEM3_FIELDS`), 045b (`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md`
:539, :1059, :1084, :1849, :1889, :1901-1902), FBO (`docs/claude-track/preregistration/FIRST_BEAT_OPERATIONS_V1_EN.md`
:68-69, :189) and D3-0's stage contract (`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/
2026-11-25_item3-d3-0-beat-stages.md` section 1). Format: ARDR_RUN_V1 section "ITEM3 (D3-1a)"; unit note
`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-25_item3-d3-1a.md`.

What it builds (D3-1a′: the draft's size rule split the unit after the BEAT seat; D3-1a″ adds the cohort run, its
synthetic gates, `HEART_EVENTS`, and the driver's late import inside `run_item3` and l0's inside `item3_l0_run`):

- `plan_cohort(c, seed, params, mode)`: cohort c's plan, pure and node-free (RB-F4-2; refusing like item 4's
  `plan_run`): c even ABANDONMENT, odd CAPTURE; gates g = 0 ... 16 at H0 + 144 g, gate 0 the project (the L0 seat's
  rung 0), gates 1 ... 16 synthetic winners; the first BEAT's window, target and rate; H_e and the chain tip.
- `nums_point` / `capture_anchor`: the capture Anchor of `ITEM3_C<c>_U<g>_0` (form U: the point is the output key,
  no script path), item 3W's NUMS rule under item 3's own label grammar and tag (only `lift_x` is item 3W's).
- `BeatSeat`: the first project BEAT as the operator beside the host that holds gate 0's Heart: D3-0's signer stages
  (fund, charge, sign) and the host BEAT worker (`launch_beat_worker`, D3-0b: `BEAT_WORKER_LINES` is what this seat
  expects of it), the step6-compare link through `oe.run_replay` (a black box), the nodes' reads, the raw-log lines.
- `CODES`: every code this module raises and its exit (AGENTS.md section 12).
- D3-1a″: `capture_register` (gate g's raw REGISTER, form U), `heart_events` (item 3W's EVENTS client, one HEART_EVENTS
  line per answer as the worker wrote it) and `item3_run` (one cohort on real nodes: setup and the fan-out, gate 0
  through the L0 seat, the first BEAT, gates 1 ... 16, the chain to H_e + 5; RUN_END DONE, EXCLUDED or FAILED).
- D3-1b (2026-11-25; draft 3.5, A QD3-9; unit note `docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/
  2026-11-25_item3-d3-1b.md`): the cohort's W chain (`Cohort.w_chain`: `wgates`, `wbirths`, D2-2 on the reader node,
  the W-row tool as a subprocess, item3w's functions as ITEM3W runs them), `check_confirmatory` (the lift of D3-1a″'s
  CONFIRMATORY refusal) and `beat_workers_built` (the lift's condition 9).
- W3-3b-5 (2026-11-26; unit note `docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-26_item3w-w33b5.md`):
  ITEM3W's gate 0 runs this module's `BeatSeat` (its `unit` and `raws`) and `stop_l0`, through l0's `item3_l0_run`.

Stdlib only. TEST_ONLY material only: the stages' keys are D3-0's TEST_ONLY scalars; this module holds none.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import claude_track_ardr_driver as D  # noqa: E402
import claude_track_ardr_bidders as B  # noqa: E402
import claude_track_ardr_campaign as C  # noqa: E402
import claude_track_ardr_item2 as I2  # noqa: E402
import claude_track_ardr_item3w as W  # noqa: E402   # `lift_x`; D3-1a″: `serialize`, the carrier, the EVENTS client

oe = D.oe
Refusal, invalid = D.Refusal, D.invalid

# Every code this file raises, with its exit (ARDR_RUN_V1 "ITEM3 (D3-1a)"; a cell reads the calls). Through other
# modules: the driver's `check_item3_params` (ITEM3_PARAMS, ITEM3_H0, ITEM3_GATES, ITEM3_COHORT), item 2's
# `check_l0_set`, the bidders' `l0_p0`, the driver's `read_input` (INPUT_UNAVAILABLE), oe's node calls and (D3-1b) item3w's
# W chain (`wgates`, `wbirths`, `d2_2_step`, `w_policy_values`, `run_tool`: ITEM3W_* and the W-row tool's PREREQUISITEs).
CODES = {
    'MODE': 2, 'DRAW_SEED': 2, 'POLICY_PARAMS_PENDING': 3, 'ITEM3_PARAMS': 2,
    'ITEM3_LABEL': 2,             # not a capture label `ITEM3_C<c>_U<g>_0` of the cohort grammar
    'ITEM3_NUMS_TRIES': 4,        # all 256 counters failed (probability about 2^-256)
    'ITEM3_B6000FZ': 2,           # the b6000fz result file is not its BEAT lines, or its occurrence is not the plan's
    'ITEM3_NOT_REGTEST': 6,       # Node A or Node B on a chain that is not regtest, before any BEAT stage
    'ITEM3_COHORT_UNIT': 4,       # a line's unit is not the cohort's (run = cohort c, `cohort` null)
    'ITEM3_BEAT_ORDER': 4,        # a BeatSeat step out of order (fund, charge, sign, send, observe), or the tip moved
    'ITEM3_BEAT_WINDOW': 2,       # round 0 off W1's tips B + 1 ... B + 143, round k >= 1 before W2 (B + 144)
    'ITEM3_BEAT_STAGE': 2,        # with the stage: a stage refused or printed other values (3 when it timed out)
    'ITEM3_BEAT_FEE_MISMATCH': 2,   # computed fee != the charge's, the wallet row's, the charge base's or a node's
    'ITEM3_REPLAY_LINK': 2,       # step6-compare not exit 0 or not MATCH, or more links than MAX_LINKS
    # D3-1a″ round 2 (2026-11-25): the BEAT's own H0 − 1 comparison not MATCH, or a receipt the seat may not compare.
    # Round 3 (2026-11-25): also a receipt not its file's digest name, or one of the two prestate files alone.
    'ITEM3_BEAT_PRESTATE': 2,
    'ITEM3_BEAT_NOT_INCLUDED': 2,   # no BeatAccepted@<h> with h in [B + 2, B + 143] by tip B + 143, or another outcome
    # D3-1a″ (the cohort run).
    'ITEM3_L0_ADAPTER': 2,        # `item3_run` without the L0 seat (gate 0's one bidder)
    'ITEM3_FUNDING': 2,           # the fan-out not in the block after it was sent
    'ITEM3_REGISTER': 2,          # a REGISTER off the plan's fee and vsize or its one funding output; B_g not it alone
    'ITEM3_BIRTH_MISSED': 2,      # a gate's EVENTS births are not exactly its REGISTER: GATE_END and RUN_END EXCLUDED
    # D3-1b: the W chain and the lift (D3-1a″ fix round 1's CONFIRMATORY_CAMPAIGN_NOT_BUILT is no longer raised here).
    'ITEM3_CONFIRMATORY_OUTSIDE_DRIVER': 6,   # a CONFIRMATORY plan without the driver's inputs, or with a test seam
    'ITEM3_BEAT_WORKERS_NOT_BUILT': 3,   # CONFIRMATORY: a BEAT worker not in its test file, or its built test's list
    'CLUSTER_TOOL_FAILED': 4, 'CLUSTER_OUTPUT_NOT_ASCII': 2,   # D2-2 (section 16's rows; the exit passes 2, 3, 5, 6)
    'WROWS_TOOL_FAILED': 4, 'WROWS_OUTPUT_NOT_ASCII': 2,       # the W-row tool (the ITEM3W section's rows; as D2-2's)
    # Round 4 (2026-11-25; #972 Codex P1 r4701839257): the EVENTS state for an ABANDONMENT BUILD not as of its tip.
    'ITEM3_BUILD_STATE': 4,
}

# ---------------------------------------------------------------------------------------------------------
# The cohort plan (draft 3.1-3.3; 045b :539, :1901).

GATES, COHORTS = D.ITEM3_GATES, D.ITEM3_COHORTS
SPACING = 144                 # B_g = H0 + 144 g: 17 consecutive gates (045b :539; :1320 O_g = B_prev + 144)
TIMEOUT_BLOCKS = 2017         # a Heart with no BEAT ends TIMEOUT at its birth + 2,017 (045b :382; wrows FIRST_BEAT_END)
TIP_DEPTH = 5                 # the chain runs to H_e + 5: H_e has 6 confirmations (item3w TIP_DEPTH)
FIRST_TIP, LAST_TIP, TARGET = 1, 143, 36   # FBO W1: tips B + 1 ... B + 143 (:68-69), target B + 36 (:189)
FIRST_BEAT_RATE = 6000        # the b6000fz occurrence line (045b :1902; QD3-6), checked against the file
KINDS = ('ABANDONMENT', 'CAPTURE')   # 045b :539: even cohort indices abandonment, odd capture


def observation_id(c: int) -> str:
    """The item-3 unit is the cohort: `OBS-3<c:07>` (ARDR_RUN_V1 :546; draft 3.1)."""
    return 'OBS-%d%07d' % (D.EXPERIMENTS.index('ITEM3') + 1, c)


def beat_attempt_id(observation: str, attempt: int = 1) -> str:
    """The first BEAT's attempt id `B0ATT-<observation id>-<nn>` (draft 3.4; J6b row 6: one attempt, nn 01)."""
    if not (type(attempt) is int and 1 <= attempt <= 99):
        raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)
    return 'B0ATT-%s-%02d' % (observation, attempt)


def rung0_fee(b: int, vsize: int) -> int:
    """A synthetic winner's fee, rung 0 at feerate b: ceil(b x v / 1000), v the built bytes' vsize (045b :1571)."""
    return -(-b * vsize // 1000)


def capture_label(c: int, g: int) -> str:
    """`ITEM3_C<c>_U<g>_0` (QD3-5): cohort c, synthetic gate g, the REGISTER's Anchor (n = 0), no padding."""
    text = f'ITEM3_C{c}_U{g}_0'
    parse_capture_label(text)
    return text


CAPTURE_LABEL = re.compile(r'ITEM3_C(0|[1-9][0-9]?)_U([1-9][0-9]?)_0\Z')


def parse_capture_label(text) -> tuple[int, int]:
    """(c, g) of a capture label, c 0 ... 29 and g 1 ... 16; anything else (an ITEM3W label included) ITEM3_LABEL."""
    match = CAPTURE_LABEL.match(text) if type(text) is str else None
    if match is None or not (int(match[1]) < COHORTS and int(match[2]) < GATES):
        raise invalid('ITEM3_LABEL')
    return int(match[1]), int(match[2])


def abandonment_label(g: int) -> str:
    """The D2-1 BUILD label of gate g's wallet W<gg> (draft 3.3: `SYNTHETIC_W<gg>_ANCHOR_H<ggg>`, ggg the gate; J6b
    row 5), an F13 TEST_ONLY key; the run index is the cohort."""
    return f'SYNTHETIC_W{g:02d}_ANCHOR_H{g:03d}'


def plan_cohort(c: int, seed: bytes, params: dict, mode: str, synthetic: int | None = None) -> dict:
    """Cohort c's plan, before any node (RB-F4-2): MODE, DRAW_SEED, the params' shape (ITEM3_PARAMS), PENDING
    (POLICY_PARAMS_PENDING, exit 3), `check_item3_params` with the run (ITEM3_H0, ITEM3_GATES, ITEM3_COHORT) and the
    L0 seat's set at i = 0 (item 2's `check_l0_set`), every mode. Item 3 draws nothing: the seed is only checked.
    Gate rows as ITEM3_PLAN's. D3-1a″: a synthetic gate's `vsize` is its REGISTER's (ABANDONMENT the D2-1 generator's
    213 vB; CAPTURE the raw REGISTER's, which no outpoint, value or deployment id changes) and its `fee_sat`
    `rung0_fee(b, v)`. `synthetic` is a test-only short cohort of that many synthetic gates (RealNodesItem3), never
    in CONFIRMATORY (ITEM3_PARAMS); H_e and the chain tip follow its last gate."""
    if mode not in D.MODES:
        raise invalid('MODE')
    if not (type(seed) is bytes and len(seed) == 32):
        raise invalid('DRAW_SEED')
    if not (isinstance(params, dict) and set(params) == set(D.PARAM_KEYS)):
        raise invalid('ITEM3_PARAMS')
    if D.pending(params):
        raise Refusal('POLICY_PARAMS_PENDING', D.EXIT_PREREQUISITE)
    D.check_item3_params(params, c)
    if synthetic is not None and not (mode != 'CONFIRMATORY' and type(synthetic) is int and 1 <= synthetic < GATES):
        raise invalid('ITEM3_PARAMS')
    last = GATES - 1 if synthetic is None else synthetic
    b, h0 = params['b'], params['H0']
    I2.check_l0_set(I2.l0_ladder(b, 0))   # gate 0's bidder: its two-rung set (FD-CT-133), as item 2 and item 4
    kind = KINDS[c % 2]
    gates = [{'gate': 0, 'height': h0, 'role': 'PROJECT', 'wallet': I2.L0_WALLET, 'anchor': 'L0_KEY',
              'fee_rule': 'L0_LADDER', 'fee_sat': D.item4_project_fee(b), 'vsize': D.ITEM4_VSIZE}]
    for g in range(1, last + 1):
        if kind == 'CAPTURE':
            built = capture_register({'cohort': c, 'H0': h0, 'b': b}, g, W.PLAN_DEP, PLACEHOLDER)
            anchor, vsize = 'NUMS:' + built['label'], built['vsize']
        else:
            anchor, vsize = 'F13:' + abandonment_label(g), B.CANDIDATE_VSIZE
        gates.append({'gate': g, 'height': h0 + SPACING * g, 'role': 'SYNTHETIC', 'wallet': f'W{g:02d}',
                      'anchor': anchor, 'fee_rule': 'RUNG0_AT_B', 'fee_sat': rung0_fee(b, vsize), 'vsize': vsize})
    h_e = h0 + SPACING * last + TIMEOUT_BLOCKS   # the 16th synthetic Heart's TIMEOUT: 5,321 at H0 1,000
    return {'cohort': c, 'run': c, 'mode': mode, 'kind': kind, 'b': b, 'H0': h0, 'params': dict(params),
            'observation_id': observation_id(c), 'gates': gates,
            'first_beat': {'window': [h0 + FIRST_TIP, h0 + LAST_TIP], 'target': h0 + TARGET,
                           'fee_rule': 'B6000FZ_OCCURRENCE', 'rate_sat_per_kvb': FIRST_BEAT_RATE},
            'h_e': h_e, 'chain_tip': h_e + TIP_DEPTH,
            # D3-1a″: the run's fixed miner (ITEM3_MINER), the L0 seat S0 (item 2's index; J6b row 4), the override.
            'miner_policy': D.ITEM3_MINER['ITEM3'], 'l0_seat': 0, 'short_cohort': synthetic}


# ---------------------------------------------------------------------------------------------------------
# The ITEM3 NUMS rule (QD3-5): item 3W's rule with item 3's label and tag.

NUMS_TAG = b'BITAGI_CT_ITEM3_NUMS_V1'
NUMS_TRIES = 256


def nums_digest(label: str, k: int) -> bytes:
    """SHA-256(`BITAGI_CT_ITEM3_NUMS_V1` || 0x00 || L || 0x00 || u32be(k))."""
    return hashlib.sha256(NUMS_TAG + b'\x00' + label.encode('ascii') + b'\x00' + k.to_bytes(4, 'big')).digest()


def nums_point(label: str) -> tuple[int, tuple[int, int]]:
    """(k, P): the first k in 0 ... 255 whose digest, read big-endian, is an x on the curve (BIP340 `lift_x`,
    even y)."""
    parse_capture_label(label)
    for k in range(NUMS_TRIES):
        point = W.lift_x(int.from_bytes(nums_digest(label, k), 'big'))
        if point is not None:
            return k, point
    raise Refusal('ITEM3_NUMS_TRIES', D.EXIT_INTERNAL)


def capture_anchor(c: int, g: int) -> dict:
    """Form U (draft 3.3): vout 1's script 0x51 0x20 || x(P); P itself is the output key, so no script path and no
    key: nobody holds its discrete logarithm, and no BEAT can spend it."""
    label = capture_label(c, g)
    k, point = nums_point(label)
    x = point[0].to_bytes(32, 'big')
    return {'label': label, 'k': k, 'x': x.hex(), 'form': 'U', 'spk': (W.ANCHOR_PREFIX + x).hex()}


# ---------------------------------------------------------------------------------------------------------
# The b6000fz lines the first BEAT and its replacement rounds pay (QD3-6; 045b :1902).

B6000FZ = oe.ROOT / 'docs/claude-track/plans/notes/CT-P3-045b_PREREGISTRATION_DRAFT_EN/2026-11-09_b6000fz_result.json'


def b6000fz_rates(blob: bytes) -> dict:
    """The result file's BEAT lines: `occurrence` (the one OCCURRENCE line of BEAT_OCCURRENCES, 6,000 sat/kvB at 263
    vB) and `replacements` (BEAT_REPLACEMENTS' rates, line 0 first), with the file's SHA-256 (RUN_START's
    `b6000fz_result_sha256`). Any other shape is ITEM3_B6000FZ."""
    try:
        parts = {p['component']: p['lines'] for p in json.loads(blob)['details']['components']}
        occurrence, replacements = parts['BEAT_OCCURRENCES'], parts['BEAT_REPLACEMENTS']
    except (ValueError, KeyError, TypeError):
        raise invalid('ITEM3_B6000FZ') from None
    beat = lambda line, role: (type(line) is dict and line.get('transaction') == 'BEAT' and line.get('role') == role
                               and type(line.get('rate_sat_per_kvb')) is int)   # noqa: E731
    if not (len(occurrence) == 1 and beat(occurrence[0], 'OCCURRENCE') and replacements
            and all(beat(line, 'REPLACEMENT') for line in replacements)):
        raise invalid('ITEM3_B6000FZ')
    return {'sha256': hashlib.sha256(blob).hexdigest(), 'occurrence': occurrence[0]['rate_sat_per_kvb'],
            'replacements': [line['rate_sat_per_kvb'] for line in replacements]}


def beat_rate(rates: dict, k: int) -> tuple[int, dict]:
    """Round k's rate and its `b6000fz` field: round 0 the occurrence line, round k >= 1 replacement line k - 1."""
    if k == 0:
        return rates['occurrence'], {'role': 'OCCURRENCE', 'index': 0, 'rate_sat_per_kvb': rates['occurrence']}
    if not (type(k) is int and 1 <= k <= len(rates['replacements'])):
        raise invalid('ITEM3_BEAT_WINDOW')
    rate = rates['replacements'][k - 1]
    return rate, {'role': 'REPLACEMENT', 'index': k - 1, 'rate_sat_per_kvb': rate}


# ---------------------------------------------------------------------------------------------------------
# The first project BEAT (draft 3.2; D3-0's stages and their order, its note's For A 10).

# D3-0's signer stage workers and their lines (`crates/bitagi-signer/tests/launch_host_e2e_sign.rs`, its D3-0
# section; `tests/claude_track/test_ardr_l0.py` pins them as `BEAT_*` and a cell binds these to that table).
BEAT_FUND_WORKER = 'launch_beat_fund_stage_worker'
BEAT_FUND_LINES = ['fee_script', 'fee_output_key', 'beat_fund_stage']
BEAT_CHARGE_WORKER = 'launch_beat_charge_stage_worker'
BEAT_CHARGE_LINES = ['round', 'rate_sat_per_kvb', 'vsize', 'fee_sat', 'wallet_candidate', 'wallet_fee_sat',
                     'wallet_vsize', 'anchor', 'fee_input', 'txid', 'charge_sequence', 'reservation', 'approval_id',
                     'base_sha256', 'budget_sha256', 'replaces', 'beat_charge_stage']
BEAT_SIGN_WORKER = 'launch_beat_sign_stage_worker'
BEAT_SIGN_LINES = ['round', 'candidate_id', 'raw_tx_sha256', 'txid', 'wtxid', 'vsize', 'export_sha256',
                   'raw_tx_hex', 'beat_sign_stage']
BEAT_FACTS_LINES = ('beat_round', 'beat_rate_sat_per_kvb', 'beat_heart', 'beat_replaces')
BEAT_SIGN_ENTRY_LINE = 'beat_sign_entry'
# What this seat expects of D3-0b's host worker (`crates/bitagi-launch-host/tests/two_node_launch_accept.rs`, not
# built yet; For A): one host turn per process, phase `BITAGI_E3D3_PHASE`, round `BITAGI_E3D3_RUNG`, and these lines.
# D3-1a″ round 2 (2026-11-25; #970 Codex P1 r4697755055): `prestate_receipt` names the Rust receipt a `beat_sign` run
# ends on, the BEAT's own pending H0 − 1 comparison (`h0-receipt-<sha256>.json` in the outbox; `-` for none).
BEAT_WORKER = 'launch_beat_worker'
BEAT_PHASES = ('beat_sign', 'beat_send', 'beat_observe')
BEAT_WORKER_LINES = ['phase', 'round', 'tip_height', 'done', 'replay_receipt', 'verdict', 'outcome', 'included_height',
                     'confirmations', 'hand_offs', 'submitted', 'raw_tx_sha256', 'beat_stage',
                     'prestate_receipt']   # 2026-11-25 (A #970 issuecomment-7168981264 condition 5): the fourteenth
PHASE_VERDICTS = {'beat_sign': ('Wait:OfflineSignaturePending',),
                  'beat_send': ('Act:Broadcast', 'Wait:AwaitingInclusion')}
# D3-1a″ round 3 (2026-11-25; A #970 issuecomment-7172687444 For A 14): the BEAT's prestate comparison's two files,
# which a host run is given both or neither of (`prestate_comparison`, host test :1161-1171, `E3D3_PRESTATE_FILES`).
PRESTATE_ENV = ('BITAGI_E3D3_PRESTATE_RECEIPT', 'BITAGI_E3D3_PRESTATE_REPORT')
ACCEPTED = re.compile(r'BeatAccepted@([1-9][0-9]*)\Z')   # D3-0's fixed outcome string (host `set_outcome`)
MAX_LINKS = 4                 # DEFAULT: step6-compare links in one host phase (draft 3.8: "link 2-4")
CONFIRMATIONS = 6             # the host stops at h + 5 (QD3-2): BEAT_END.host_stopped_at
BEAT_FEE_INPUT_VALUE = 100_000   # the one fee input (item3w FEE_INPUT_VALUE): above a 30,000-sat round and a change
FUNDING_FEE = 5000            # the funding transaction's fee (D1's PUBLIC_FEE)
# The seat's order: fund, charge, sign, send, observe (repeated); a charge after a send or an observe is round k >= 1.
NEXT = {None: ('fund',), 'fund': ('charge',), 'charge': ('sign',), 'sign': ('send',), 'send': ('observe', 'charge'),
        'observe': ('observe', 'charge')}
HEX = re.compile(r'[0-9a-f]{64}\Z')
DECIMAL = re.compile(r'(0|[1-9][0-9]*)\Z')


def check_unit(unit: dict, plan: dict, fields: dict) -> None:
    """Every item-3 line: unit {experiment ITEM3, run = cohort c, gate g or null, cohort null} (draft 3.1; slices
    compare RUN_START's unit with a slice value whose cohort is null), a `cohort` field equal to the run
    (ITEM3_COHORT_UNIT, exit 4, a defence: the run writes nothing else). D3-1a″: RUN_END's `cohort` is its summary
    {`births`, `qualifies`} (draft 3.4), an object, never an index."""
    gate = unit.get('gate') if isinstance(unit, dict) else None
    cohort = fields.get('cohort', plan['cohort'])
    if unit != D.unit_id('ITEM3', plan['cohort'], gate) or plan['run'] != plan['cohort'] \
            or not (gate is None or type(gate) is int and 0 <= gate < GATES) \
            or not (isinstance(cohort, dict) or cohort == plan['cohort']):
        raise Refusal('ITEM3_COHORT_UNIT', D.EXIT_INTERNAL)


def require_regtest(nodes) -> None:
    """Node A's and Node B's `getblockchaininfo` chain is `regtest` (ITEM3_NOT_REGTEST, exit 6): the mainnet interlock
    beside the product's own refusal of a non-Regtest BEAT (beat_act :5-9)."""
    if any(node.call('getblockchaininfo').get('chain') != 'regtest' for node in nodes):
        raise Refusal('ITEM3_NOT_REGTEST', D.EXIT_REFUSAL)


def check_receipt(outbox: Path, name: str) -> None:
    """D3-1a″ round 3 (2026-11-25; A #970 issuecomment-7172687444 For A 14 and P3-1): a `beat_sign` run's
    `prestate_receipt` is the digest name of the host's Rust receipt in `outbox`, `h0-receipt-<SHA-256 of the file's
    bytes>.json` (oe's RECEIPT_NAME), a regular file of at most oe.PRESTATE_FILE_LIMIT bytes (the driver's bounded
    `read_input`); anything else is ITEM3_BEAT_PRESTATE. The seat checks it before the comparison (`_prestate`);
    `oe.run_prestate` checks it again on the file it moves (oe :1814-1824); the host's `beat_receipt` names it so."""
    if not (type(name) is str and oe.RECEIPT_NAME.fullmatch(name)):
        raise invalid('ITEM3_BEAT_PRESTATE')
    try:
        held = D.read_input(outbox / name, oe.PRESTATE_FILE_LIMIT)
    except Refusal:   # INPUT_UNAVAILABLE: missing, a link, not a regular file, too long
        raise invalid('ITEM3_BEAT_PRESTATE') from None
    if hashlib.sha256(held).hexdigest() != name.removeprefix('h0-receipt-').removesuffix('.json'):
        raise invalid('ITEM3_BEAT_PRESTATE')


def funding_tx(source: tuple[str, int, int], value: int, script: bytes) -> bytes:
    """The BEAT's one fee input: P2WSH(OP_TRUE) `source` (txid, vout, value) into `value` paying `script` (vout 0),
    the rest less FUNDING_FEE to P2WSH(OP_TRUE) (version 2, BIP125 signalled, as the driver's `op_true_spend`)."""
    txid, vout, total = source
    outputs = [(value, script), (total - value - FUNDING_FEE, D.PAYOUT_SCRIPT)]
    return W.serialize([((txid, vout), W.OP_TRUE_WITNESS)], outputs).raw


class BeatSeat:
    """The first project BEAT of cohort c (045b :539, :1849: one deployment, its first BEAT only; FBO W1), beside the
    launch host that holds gate 0's Heart (`heart`, its REGISTER txid; the host's tree `root/launch`, its descriptor and
    its online environment `host_env`, the L0 seat's). The run calls, in this order (ITEM3_BEAT_ORDER otherwise):

    1. `fund(source, mine)` at a W1 tip (never W0: a BEAT stage turn at tip B is the judge's `beat_window`): the fund
       stage's script (oe's FUNDING_SCRIPT), one output of BEAT_FEE_INPUT_VALUE to it sent through the relay, mined
       by `mine` in the next block (not a gate block, below the BEAT): BEAT_FUNDING_SENT.
    2. `charge(round=0)` at C, after a host turn at C (the L0 seat's `set_observe`: the host's store at C): the charge
       stage at the b6000fz line's rate; computed fee = ceil(rate x measured vsize / 1000) against the charge's, the
       wallet row's and the charge base's (ITEM3_BEAT_FEE_MISMATCH): BEAT_CHARGED. Round k >= 1 (D3-2) replaces round
       k - 1 at replacement line k - 1, from W2.
    3. `sign()` at C: the host's `beat_sign` (each pending step6-compare through `oe.run_replay`: BEAT_REPLAY_LINK),
       then the sign stage on its hand-off: BEAT_SIGNED. D3-1a″ round 2 (2026-11-25): first, when the run ends on the
       BEAT's own H0 − 1 comparison (`prestate_receipt`), that comparison once and `beat_sign` again (`_prestate`).
    4. `send()` at C: the host's `beat_send` (import, AdmitSignedFinal, Broadcast to A and B), then both nodes' entry:
       BEAT_ADMISSION, the fee against the computed one.
    5. `observe()` at each later tip: one `beat_observe` turn; BeatAccepted@<h> with h in [B + 2, B + 143] by tip
       B + 143 (ITEM3_BEAT_NOT_INCLUDED otherwise); at h + 5 BEAT_LABELS and BEAT_END, and the host turns stop.

    Every worker process is one BEAT_TURN line (its lines as written). `stage` and `replay` are the test seams
    (default `oe.run_stage`, `oe.run_replay`); round 2 (2026-11-25): `prestate` too (default `_run_prestate`).

    W3-3b-5 (2026-11-26; ITEM3W's gate 0, RB5-1): `unit` is the lines' unit (default this cohort's gate 0, checked by
    `check_unit`; ITEM3W gives {ITEM3W, r, 0, null}), and `plan` needs only `H0`, `observation_id`, `first_beat` and the
    gate `height`s (`cohort` and `run` for the default unit). `raws` keeps the bytes of each transaction the seat sends
    (the funding's before `mine` runs, the signed BEAT's), for a miner that mines from explicit lists."""

    def __init__(self, plan: dict, log, pair, relay, root: Path, descriptor: str, heart: str, cargo: str,
                 offline_env: dict, host_env: dict, secrets_, send_user, rates: dict | None = None, clock=None,
                 stage=None, replay=None, prestate=None, unit: dict | None = None):
        self.plan, self.log, self.pair, self.relay = plan, log, pair, relay
        self.root, self.launch, self.descriptor, self.heart = root, root / 'launch', descriptor, heart
        self.cargo, self.offline_env, self.host_env, self.secrets = cargo, offline_env, host_env, secrets_
        self.send_user = send_user
        self.rates = rates if rates is not None else b6000fz_rates(D.read_input(B6000FZ, oe.RAW_TEXT_LIMIT))
        if self.rates['occurrence'] != plan['first_beat']['rate_sat_per_kvb']:
            raise invalid('ITEM3_B6000FZ')   # the plan's rate is the file's occurrence line
        self.clock, self.stage, self.replay = clock or D.CLOCK, stage or self._run_stage, replay or oe.run_replay
        self.prestate, self.prestates = prestate or self._run_prestate, 0   # round 2: the H0 − 1 comparisons run
        self.unit = unit or D.unit_id('ITEM3', plan['cohort'], 0)   # W3-3b-5: ITEM3W's gate 0 gives its own
        self.raws: dict[str, str] = {}   # W3-3b-5: txid -> the hex the seat sent (an explicit list's bytes)
        self.attempt = beat_attempt_id(plan['observation_id'])
        self.b = plan['H0']   # B = H0: the project is born at the cohort's first gate (draft 3.1)
        self.last = None
        self.funding, self.rounds, self.signed, self.sent, self.included, self.ended = None, [], None, None, None, None
        self.links, self.compare_ns = 0, 0   # D3-1a″: the links' time (RUN_END `timing.compare_ns`)

    # The run's calls.

    def fund(self, source: tuple[str, int, int], mine) -> dict:
        self._step('fund')
        require_regtest(self.pair.both())
        tip = self._tip()
        if tip[0] < self.b + FIRST_TIP:
            raise invalid('ITEM3_BEAT_WINDOW')   # no BEAT stage at W0 (FBO :68)
        source_fee = {'txid': source[0], 'vout': source[1], 'value': source[2], 'height': tip[0]}
        # Any facts file the fund stage takes (D3-0 section 1): the base lines with the funding's own source.
        got = self._signer(BEAT_FUND_WORKER, BEAT_FUND_LINES, 'beat_fund_stage', tip, self._base(tip, source_fee))
        if got['fee_script'] != oe.FUNDING_SCRIPT:
            raise Refusal('ITEM3_BEAT_STAGE FUND', D.EXIT_VALIDATION)
        tx = D.Tx(funding_tx(source, BEAT_FEE_INPUT_VALUE, bytes.fromhex(got['fee_script'])))
        self.raws[tx.txid] = tx.raw.hex()   # W3-3b-5: before `mine`, which may list it (ITEM3W's H0 + 2)
        self.relay.rpc('sendrawtransaction', tx.raw.hex())
        block = mine([tx.txid])
        heights = {gate['height'] for gate in self.plan['gates']}
        if tx.txid not in {item['txid'] for item in block['order']} or block['height'] in heights \
                or block['height'] != tip[0] + 1:
            raise Refusal('ITEM3_BEAT_STAGE FUND', D.EXIT_VALIDATION)   # confirmed in the next, non-gate block
        self.funding = {'txid': tx.txid, 'vout': 0, 'value': BEAT_FEE_INPUT_VALUE, 'height': block['height']}
        self._write('BEAT_FUNDING_SENT', txid=tx.txid, hex=tx.raw.hex(), vout=0, value=BEAT_FEE_INPUT_VALUE,
                    script=got['fee_script'], height=block['height'])
        self.last = 'fund'
        return self.funding

    def charge(self, round: int = 0) -> dict:   # noqa: A002 - the stage's own name (`beat_round`)
        self._step('charge')
        if round != len(self.rounds):
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)   # rounds 0, 1, ... in order
        tip = self._tip()
        if not (self.b + FIRST_TIP <= tip[0] <= self.b + LAST_TIP if round == 0 else tip[0] >= self.b + SPACING):
            raise invalid('ITEM3_BEAT_WINDOW')   # round 0 in W1 (FBO :68-69); round k >= 1 from W2 (beat_act :73-77)
        rate, b6000fz = beat_rate(self.rates, round)
        replaces = self.rounds[-1]['wallet_candidate'] if round else '-'
        f = self.funding
        if f['height'] > tip[0]:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)   # the fee input is confirmed at or below C
        got = self._signer(BEAT_CHARGE_WORKER, BEAT_CHARGE_LINES, 'beat_charge_stage', tip,
                           self._facts(tip, round, rate, replaces))
        want = {'round': str(round), 'rate_sat_per_kvb': str(rate), 'anchor': f'{oe.internal(self.heart)}:1',
                'fee_input': f"{oe.internal(f['txid'])}:{f['vout']}", 'replaces': replaces}
        if any(got[k] != v for k, v in want.items()) \
                or not all(HEX.match(got[k]) for k in ('wallet_candidate', 'txid')) \
                or not all(DECIMAL.match(got[k]) for k in ('vsize', 'fee_sat', 'charge_sequence')):
            raise Refusal('ITEM3_BEAT_STAGE CHARGE', D.EXIT_VALIDATION)
        vsize = int(got['vsize'])
        fee = -(-rate * vsize // 1000)   # QD3-6: the line's rate at the measured vsize, rounded up
        base = self._base_fee(round)   # the charge base's `absolute_fee_sat`
        record = {'round': round, 'tip': tip, 'rate': rate, 'vsize': vsize, 'fee': fee, 'txid': got['txid'],
                  'wallet_candidate': got['wallet_candidate'], 'replaces': replaces, 'b6000fz': b6000fz}
        self.rounds.append(record)
        # Draft 3.4's fields; `beat_counters` is left out: the wallet's BEAT counters are crate-private (D3-0 For A 4).
        self._write('BEAT_CHARGED', attempt_id=self.attempt, round=round, b6000fz=b6000fz,
                    wallet_candidate=got['wallet_candidate'], fee_sat=int(got['fee_sat']),
                    wallet_fee_sat=_int(got['wallet_fee_sat']), wallet_vsize=_int(got['wallet_vsize']),
                    anchor=got['anchor'], fee_input=got['fee_input'], charge_sequence=int(got['charge_sequence']),
                    base_sha256=got['base_sha256'])
        if (got['fee_sat'], got['wallet_fee_sat'], got['wallet_vsize'], base) != (str(fee), str(fee), str(vsize), fee):
            raise invalid('ITEM3_BEAT_FEE_MISMATCH')
        self.last = 'charge'
        return record

    def sign(self) -> dict:
        self._step('sign')
        charged = self.rounds[-1]
        tip = self._tip()
        if tip != charged['tip']:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)   # the host signs at the tip the BEAT was built on
        before = set(oe.listing(self.launch / 'outbox'))
        self._host('beat_sign', tip)
        new = sorted(set(oe.listing(self.launch / 'outbox')) - before)
        if len(new) != 1 or not re.fullmatch(r'sign-input-[0-9a-f]{64}\.txt', new[0]):
            raise Refusal('ITEM3_BEAT_STAGE HOST_SIGN', D.EXIT_VALIDATION)
        facts = self._facts(tip, charged['round'], charged['rate'], charged['replaces'], new[0])
        got = self._signer(BEAT_SIGN_WORKER, BEAT_SIGN_LINES, 'beat_sign_stage', tip, facts)
        raw = got['raw_tx_hex']
        if (got['round'], got['txid']) != (str(charged['round']), charged['txid']) \
                or not re.fullmatch(r'(?:[0-9a-f]{2})+', raw) or not DECIMAL.match(got['vsize']) \
                or hashlib.sha256(bytes.fromhex(raw)).hexdigest() != got['raw_tx_sha256']:
            raise Refusal('ITEM3_BEAT_STAGE SIGN', D.EXIT_VALIDATION)
        self.signed = {**{k: got[k] for k in ('candidate_id', 'raw_tx_sha256', 'txid', 'wtxid', 'export_sha256')},
                       'vsize': int(got['vsize'])}
        self.raws[got['txid']] = raw   # W3-3b-5: the signed bytes (ITEM3W lists them at H0 + 3)
        self._write('BEAT_SIGNED', attempt_id=self.attempt, **{k: got[k] for k in (
            'candidate_id', 'raw_tx_sha256', 'txid', 'export_sha256')})
        self.last = 'sign'
        return self.signed

    def send(self) -> dict:
        self._step('send')
        charged, signed = self.rounds[-1], self.signed
        tip = self._tip()
        got = self._host('beat_send', tip, send=True)
        sent = (got['hand_offs'], got['submitted'], got['raw_tx_sha256'])
        if sent != ('1', 'Accepted/Accepted', signed['raw_tx_sha256']):
            raise Refusal('ITEM3_BEAT_STAGE HOST_SEND', D.EXIT_VALIDATION)
        nodes = self._entries(signed['txid'])
        computed = {'rule': 'CEIL_RATE_X_VSIZE', 'rate': charged['rate'], 'v': charged['vsize'], 'fee': charged['fee']}
        self._write('BEAT_ADMISSION', attempt_id=self.attempt, txid=signed['txid'], nodes=nodes,
                    submitted=got['submitted'], computed=computed)
        if not all(nodes.values()) or any(e['wtxid'] != signed['wtxid'] for e in nodes.values()):
            raise Refusal('ITEM3_BEAT_STAGE HOST_SEND', D.EXIT_VALIDATION)   # both nodes hold the signed bytes
        if {(e['fee'], e['vsize']) for e in nodes.values()} != {(charged['fee'], charged['vsize'])} \
                or signed['vsize'] != charged['vsize']:
            raise invalid('ITEM3_BEAT_FEE_MISMATCH')
        self.sent = {'tip': tip, 'txid': signed['txid'], 'nodes': nodes}
        self.last = 'send'
        return self.sent

    def observe(self) -> dict:
        self._step('observe')
        if self.ended is not None:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)   # the host stopped at h + 5
        tip = self._tip()
        got = self._host('beat_observe', tip)
        self.last = 'observe'   # a turn ran: from here a replacement round (D3-2) may follow
        accepted = ACCEPTED.match(got['outcome'])
        last = self.b + LAST_TIP
        if self.included is None:
            if accepted is None and (got['outcome'] != '-' or tip[0] >= last):
                raise invalid('ITEM3_BEAT_NOT_INCLUDED')   # no BeatAccepted by B + 143, or another final outcome
            if accepted is not None:
                h = int(accepted[1])
                if not self.b + FIRST_TIP + 1 <= h <= min(last, tip[0]):
                    raise invalid('ITEM3_BEAT_NOT_INCLUDED')   # the inclusion window [B + 2, B + 143] (FBO W1)
                self.included = h
        elif accepted is None or int(accepted[1]) != self.included:
            raise Refusal('ITEM3_BEAT_STAGE HOST_OBSERVE', D.EXIT_VALIDATION)   # the label must stay BeatAccepted@h
        if self.included is None:
            return {'tip': tip[0], 'included_height': None, 'done': False}
        confirmations = tip[0] - self.included + 1
        if (got['included_height'], got['confirmations']) != (str(self.included), str(confirmations)):
            raise Refusal('ITEM3_BEAT_STAGE HOST_OBSERVE', D.EXIT_VALIDATION)
        if confirmations < CONFIRMATIONS:
            return {'tip': tip[0], 'included_height': self.included, 'done': False}
        self._write('BEAT_LABELS', attempt_id=self.attempt, verdict=got['verdict'], outcome=got['outcome'],
                    included_height=self.included, confirmations=confirmations)
        self.ended = {'status': 'DONE', 'txid': self.signed['txid'], 'included_height': self.included,
                      'host_stopped_at': tip[0]}
        self._write('BEAT_END', attempt_id=self.attempt, **self.ended)
        return {'tip': tip[0], 'included_height': self.included, 'done': True, **self.ended}

    # The seat's own steps.

    def _step(self, name: str) -> None:
        """The step may follow the last one done (`NEXT`); a step counts as done only when it returns."""
        if name not in NEXT[self.last]:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)

    def _write(self, event: str, **fields) -> None:
        if self.unit['experiment'] == 'ITEM3':   # W3-3b-5: ITEM3W's unit is its run's, given (`unit`)
            check_unit(self.unit, self.plan, fields)
        self.log.write(event, self.unit, **fields)

    def _tip(self) -> tuple[int, str]:
        """The tip Node A and Node B agree on (height, display hash)."""
        heights = {node.call('getblockcount') for node in self.pair.both()}
        hashes = {node.call('getbestblockhash') for node in self.pair.both()}
        if len(heights) != 1 or len(hashes) != 1:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)
        return int(heights.pop()), hashes.pop()

    def _base(self, tip: tuple[int, str], fee: dict) -> str:
        """D3-0's ten base lines: the Regtest genesis, C, the fee input `fee`, the host's descriptor, C as the sign
        tip (txids and hashes in internal byte order)."""
        genesis = {node.call('getblockhash', '0') for node in self.pair.both()}
        if len(genesis) != 1:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)
        return (f'genesis={oe.internal(genesis.pop())}\ntip_height={tip[0]}\ntip_hash={oe.internal(tip[1])}\n'
                f"fee_txid={oe.internal(fee['txid'])}\nfee_vout={fee['vout']}\nfee_value={fee['value']}\n"
                f"fee_height={fee['height']}\ndescriptor={self.descriptor}\n" + oe.sign_tip_lines(tip[1], tip[0]))

    def _facts(self, tip: tuple[int, str], k: int, rate: int, replaces: str, entry: str | None = None) -> str:
        """Round k's BEAT facts (D3-0's `BEAT_LINES` after the base lines; the sign stage's `beat_sign_entry` last)."""
        text = self._base(tip, self.funding) + (f'beat_round={k}\nbeat_rate_sat_per_kvb={rate}\n'
                                                f'beat_heart={oe.internal(self.heart)}\nbeat_replaces={replaces}\n')
        return text + (f'{BEAT_SIGN_ENTRY_LINE}={entry}\n' if entry is not None else '')

    def _base_fee(self, k: int) -> int | None:
        """`absolute_fee_sat` of round k's charge base (`launch/handoff/beat-base-<k>.txt`), or None."""
        data = D.read_input(self.launch / 'handoff' / f'beat-base-{k}.txt', D.POLICY_LIMIT)
        values = [line.partition('=')[2] for line in data.decode('ascii').splitlines()
                  if line.startswith('absolute_fee_sat=')]
        return int(values[0]) if len(values) == 1 and DECIMAL.match(values[0]) else None

    def _entries(self, txid: str) -> dict:
        """Each of Node A's and Node B's mempool entry of `txid` (`in_mempool`, base fee, vsize, wtxid), or None."""
        out = {}
        for node in self.pair.both():
            try:
                done = node.raw('getmempoolentry', txid)
            except subprocess.TimeoutExpired:
                raise oe.Prerequisite(f'NODE_CALL_TIMEOUT {node.label}') from None   # U4, as the L0 seat's
            if done.returncode != 0:
                if 'error code: -5' not in done.stderr:
                    raise oe.Prerequisite(f'RPC_FAILED {node.label} getmempoolentry')
                out[node.label] = None
                continue
            entry = oe.cli_result(('getmempoolentry', txid), done.stdout.strip())
            out[node.label] = {'in_mempool': True, 'fee': oe.sats(entry['fees']['base']), 'vsize': int(entry['vsize']),
                               'wtxid': entry['wtxid']}
        return out

    def _signer(self, worker: str, lines: list[str], phase: str, tip: tuple[int, str], facts: str) -> dict:
        """One offline signer stage (`--features offline-ceremony`, the offline build) on a TEST_ONLY facts file
        `root/launch-facts.txt` beside the host's `launch/`; the file and the stage's `TMPDIR` go on every path, and no
        key file's scalar line is left under `root` (as the L0 seat's `_offline`)."""
        path, tmp = self.root / 'launch-facts.txt', None
        try:
            path.write_text(facts, encoding='ascii', newline='')
            path.chmod(0o600)
            tmp = oe.private(self.root / 'beat-tmp')
            env = {**self.offline_env, 'BITAGI_E3D3_LAUNCH_FILE': str(path.resolve()), 'TMPDIR': str(tmp.resolve())}
            return self._turn(worker, lines, env, ['--features', 'offline-ceremony'], oe.SIGNER_PACKAGE,
                              oe.LAUNCH_SIGNER_TEST, phase, tip)
        finally:
            path.unlink(missing_ok=True)
            if tmp is not None:
                shutil.rmtree(tmp)
            shutil.rmtree(self.launch / 'offline', ignore_errors=True)
            oe.scan_key_material(self.root)

    def _host(self, phase: str, tip: tuple[int, str], send: bool = False) -> dict:
        """One host phase: a `launch_beat_worker` run, and while it ends at a pending step6-compare, the link
        (`oe.run_replay`: BEAT_REPLAY_LINK) and the run again with its files. It must end done, for this round, at
        `tip`, with no link pending and the phase's verdict (`PHASE_VERDICTS`). D3-1a″ round 2 (2026-11-25; #970 Codex
        P1 r4697755055, A issuecomment-7168981264 plan (a)): a `beat_sign` phase's first run may end on the BEAT's own
        H0 − 1 comparison instead (`prestate_receipt`); it is compared once (`_prestate`) and `beat_sign` runs again
        with its two files, which the link runs keep. A receipt in any other run (a second one, one in `beat_send` or
        `beat_observe`, one after a link) is ITEM3_BEAT_PRESTATE, and no link runs past it. Round 3 (2026-11-25; A #970
        issuecomment-7172687444): every `beat_sign` run is judged on its own verdict (`_host_run`), and a run is given
        both prestate files or neither: the host environment holds neither (ITEM3_BEAT_PRESTATE before the first run
        otherwise) and only the seat's own comparison gives them, both at once (`_prestate`)."""
        round_ = self.rounds[-1]['round']
        if set(PRESTATE_ENV) & set(self.host_env):
            raise invalid('ITEM3_BEAT_PRESTATE')   # round 3: a prestate file the seat did not make
        env = {**self.host_env, 'BITAGI_E3D3_PHASE': phase, 'BITAGI_E3D3_RUNG': str(round_)}
        if send:
            env['BITAGI_E3D3_SEND_AUTH'] = self.send_user.auth()
        got = self._host_run(env, phase, tip)
        if phase == 'beat_sign' and got['prestate_receipt'] != '-':   # round 2: one comparison in the phase
            env.update(self._prestate(got['prestate_receipt'], tip))
            got = self._host_run(env, phase, tip)
        for _ in range(MAX_LINKS):
            if got['replay_receipt'] == '-' or got['prestate_receipt'] != '-':   # round 2: no link past a receipt
                break
            env.update(self._link(got['replay_receipt']))
            got = self._host_run(env, phase, tip)
        if got['prestate_receipt'] != '-':
            raise invalid('ITEM3_BEAT_PRESTATE')   # round 2: the end check, beside the link's
        if got['replay_receipt'] != '-':
            raise invalid('ITEM3_REPLAY_LINK')
        stage = 'HOST_' + phase.removeprefix('beat_').upper()
        if (got['phase'], got['round'], got['tip_height'], got['done']) != (phase, str(round_), str(tip[0]), 'yes') \
                or phase in PHASE_VERDICTS and got['verdict'] not in PHASE_VERDICTS[phase]:
            raise Refusal(f'ITEM3_BEAT_STAGE {stage}', D.EXIT_VALIDATION)
        return got

    def _host_run(self, env: dict, phase: str, tip: tuple[int, str]) -> dict:
        """One `launch_beat_worker` run (`_turn`, its BEAT_TURN line). D3-1a″ round 3 (2026-11-25; A #970
        issuecomment-7172687444, as #970's For A 3: a host decision is still a line for the driver to judge): a
        `beat_sign` run whose verdict is a host refusal, `Refuse:<code>`, is ITEM3_BEAT_STAGE HOST_SIGN (exit 2) at
        once, before any comparison, link or run it would ask; an honest MISMATCH's `Refuse:PrestateMismatch` among them
        (the run ends exit 0 with `beat_stage` PASS, host test C16 :7246-7250)."""
        got = self._turn(BEAT_WORKER, BEAT_WORKER_LINES, env, [], oe.HOST_PACKAGE, oe.HOST_TEST, phase, tip)
        if phase == 'beat_sign' and got['verdict'].startswith('Refuse:'):
            raise Refusal('ITEM3_BEAT_STAGE HOST_SIGN', D.EXIT_VALIDATION)
        return got

    def _link(self, receipt: str) -> dict:
        """The host's pending step6-compare `receipt` through `oe.run_replay` (the Reference Modeler's command as a
        black box): exit 0 and MATCH, else ITEM3_REPLAY_LINK. Returns the next run's environment."""
        names = re.fullmatch(r'replay-compare-([0-9]+)-[0-9a-f]{64}-([0-9]+)-[0-9a-f]{64}-[0-9]+', receipt)
        if names is None:
            raise invalid('ITEM3_REPLAY_LINK')
        self.links += 1
        try:
            folder = self.root / 'beat-replay'
            if not folder.exists():
                oe.private(folder)
            start = self.clock()
            got = self.replay(self.launch, folder / f'link-{self.links}', receipt)
            self.compare_ns += self.clock() - start
        except oe.Mismatch:
            raise invalid('ITEM3_REPLAY_LINK') from None
        self._write('BEAT_REPLAY_LINK', attempt_id=self.attempt, **{'from': int(names[1])}, through=int(names[2]),
                    outbox=receipt, **{k: got[k] for k in ('manifest_sha256', 'python_result_sha256', 'report_sha256',
                                                            'compare_ms')}, result='MATCH')
        return got['env']

    def _prestate(self, receipt: str, tip: tuple[int, str]) -> dict:
        """D3-1a″ round 2 (2026-11-25; #970 Codex P1 r4697755055, A issuecomment-7168981264 conditions 4 and 5): the
        BEAT's own pending H0 − 1 comparison, `receipt` the Rust receipt's outbox name, through `prestate` (default
        `_run_prestate`: the L0 seat's Python path; the judge runs no Reference Modeler) in a private folder of its own
        under `root/beat-prestate`; `oe.Mismatch` is ITEM3_BEAT_PRESTATE. No line of its own (BEAT_TURN `lines` and
        the next run show it), and its time is in `beat_ns`, never `compare_ns`. Returns the next runs' environment.
        Round 3 (2026-11-25; A #970 issuecomment-7172687444 For A 14 and P3-1): first `receipt` must be its outbox
        file's digest name (`check_receipt`; no folder and no comparison otherwise), and the comparison must give both
        files, `PRESTATE_ENV` (no run with one alone): ITEM3_BEAT_PRESTATE otherwise."""
        check_receipt(self.launch / 'outbox', receipt)   # round 3: before the comparison (oe :1814-1824 checks again)
        self.prestates += 1
        try:
            folder = self.root / 'beat-prestate'
            if not folder.exists():
                oe.private(folder)
            files = self.prestate(folder / f'compare-{self.prestates}', receipt, tip)['env']
        except oe.Mismatch:
            raise invalid('ITEM3_BEAT_PRESTATE') from None
        if set(files) != set(PRESTATE_ENV):
            raise invalid('ITEM3_BEAT_PRESTATE')   # round 3: both files, never one
        return {name: files[name] for name in PRESTATE_ENV}

    def _turn(self, worker, lines, env, features, package, test, phase, tip) -> dict:
        """One worker process and its BEAT_TURN line; a refusal is ITEM3_BEAT_STAGE <stage> (exit 3 for a timeout).
        D3-1a″ fix round 1 (J6b at 520368e0, Codex P2 4692086310): the process printed exactly `lines` in order, as
        `oe.check_stage` requires of `oe.run_stage`, whatever runs the stage (the test seam too), so every host turn,
        each `beat_observe` at or above the inclusion height included, carries its `outcome` line into BEAT_TURN."""
        stage = {BEAT_FUND_WORKER: 'FUND', BEAT_CHARGE_WORKER: 'CHARGE', BEAT_SIGN_WORKER: 'SIGN'}.get(
            worker, 'HOST_' + phase.removeprefix('beat_').upper())
        start = self.clock()
        try:
            got = self.stage(worker, lines, env, features, package, test)
        except oe.Mismatch as error:
            timed_out = str(error).endswith('timed out')
            code = D.EXIT_PREREQUISITE if timed_out else D.EXIT_VALIDATION
            raise Refusal(f'ITEM3_BEAT_STAGE {stage}', code) from None
        if list(got) != list(lines):
            raise Refusal(f'ITEM3_BEAT_STAGE {stage}', D.EXIT_VALIDATION)
        self._write('BEAT_TURN', attempt_id=self.attempt, worker=worker, phase=phase, tip=tip[0], lines=dict(got),
                    start_ns=start, end_ns=self.clock())
        return got

    def _run_stage(self, worker, lines, env, features, package, test) -> dict:
        command = oe.worker_command(self.cargo, test, worker, features, package)
        return oe.run_stage(command, env, worker, lines, secrets_=self.secrets)

    def _run_prestate(self, directory: Path, receipt: str, tip: tuple[int, str]) -> dict:
        """Round 2: `oe.run_prestate` on oe's late path, as oe :3289 calls it: block H0 − 1 below the agreed tip `tip`
        (height, display hash) as both nodes give it, then `produce` and `compare --raw-block` as black boxes (the
        L0 seat's `_phase` runs the same function)."""
        return oe.run_prestate(self.pair, self.launch, directory, receipt, oe.TIP_HEIGHT, tip[0], tip[1])


def _int(text: str):
    return int(text) if DECIMAL.match(text) else None


# ---------------------------------------------------------------------------------------------------------
# D3-1a″: the cohort run (draft 3.1-3.4, 3.8; QD3-5, QD3-7, QD3-8; J6b's `ITEM3_FIELDS`, rows 2-4, 9-11, 15 of D3-1a).

L0_SEAT = {'seat': 'S0', 'kind': I2.L0_KIND, 'wallet': I2.L0_WALLET, 'path': 'PUBLIC'}   # gate 0's bidder (J6b row 4)
ANCHOR_VALUE = W.DUST         # a capture REGISTER's Anchor output (item3w ANCHOR_VALUE)
PLACEHOLDER = {'txid': '00' * 32, 'vout': 0, 'value': B.FUNDING_VALUE}   # the plan's sizes need no real outpoint


def check_confirmatory(plan: dict, method: dict | None, w_policy: bytes | None, seams: tuple = (), l0=None,
                       deadline: dict | None = None, observation_start: dict | None = None) -> None:
    """D3-1b lifts D3-1a″ fix round 1's refusal (review P3-1): a CONFIRMATORY plan runs only with what the driver's
    `_run_item3` gives once the lift's checks hold (ARDR_RUN_V1 "ITEM3 W chain and CONFIRMATORY (D3-1b)"): the method
    policy file read (its SHA-256 known), the W policy file's bytes, no test seam (`seat`, `cluster`, `wrows_tool`) and,
    in `item3_run`, the L0 seat built with the policy's values (`registered`; `item3_l0_run` refuses a plan without
    them, L0_CONFIRMATORY_OUTSIDE_DRIVER). Otherwise ITEM3_CONFIRMATORY_OUTSIDE_DRIVER (exit 6) before any topology,
    node, worker or output, as item 4's `check_confirmatory_release` fails closed. D3-1b fix round 1 (2026-11-25,
    review P3-4): also the driver's `deadline` (`run_deadline`) and `observation_start` (`--started-at`), which the
    driver refuses CONFIRMATORY without (UNIT_SECONDS_MISSING, STARTED_AT_MISSING)."""
    if plan.get('mode') == 'CONFIRMATORY' and (
            method is None or method.get('sha256') is None or w_policy is None or any(s is not None for s in seams)
            or l0 is not None and getattr(l0, 'registered', False) is not True
            or deadline is None or observation_start is None):
        raise Refusal('ITEM3_CONFIRMATORY_OUTSIDE_DRIVER', D.EXIT_REFUSAL)


def draft_method() -> dict:
    """The method values outside CONFIRMATORY without a file: M3W's (item3w `DRAFT_METHOD`), every field drafted (the
    driver's `read_method_policy` without a file)."""
    return {'values': dict(W.DRAFT_METHOD), 'drafted': list(C.T.METHOD_FIELDS), 'sha256': None}


def cluster_truth(plan: dict, winners: dict) -> dict:
    """D2-2's ground truth (CLUSTER_TRUTH_V1 without its schema; ARDR_CLUSTER_V1 section 6): gate g's REGISTER
    `winners[g]` is its plan wallet's (gate 0's the L0 seat's), each wallet its own owner and the L0 seat's the
    project's; no planted link (fresh funding and keys: J6b's W spec)."""
    rows = plan['gates']
    return {'winners': {txid: rows[g]['wallet'] for g, txid in sorted(winners.items())},
            'owners': {row['wallet']: 'PROJECT' if row['role'] == 'PROJECT' else row['wallet'] for row in rows},
            'planted_links': []}


WROWS_TOOL = Path(__file__).absolute().parent / 'claude_track_ardr_wrows.py'   # the W-row tool, never imported
# Condition 9 (draft 3.5): D3-0's three signer stages and D3-0b's host worker, each in its test file, and that test built
# in the repository's build directory (the driver's L0_TARGETS: the offline build, then `target`).
BEAT_TESTS = ((oe.SIGNER_PACKAGE, oe.LAUNCH_SIGNER_TEST, 0, (BEAT_FUND_WORKER, BEAT_CHARGE_WORKER, BEAT_SIGN_WORKER)),
              (oe.HOST_PACKAGE, oe.HOST_TEST, 1, (BEAT_WORKER,)))
BEAT_LIST_SECONDS = 60   # D3-1b fix round 1: a built test's `--list --ignored` (it takes well under a second)


def beat_workers_built(targets: tuple) -> None:
    """CONFIRMATORY (the driver's `_run_item3`; fix round 1: `item3_l0_run` too), before any node: each BEAT worker's
    `fn <worker>()` is in its test file and that test's executable (`<target>/debug/deps/<test>-<16 hex>`) is in its
    build directory; else ITEM3_BEAT_WORKERS_NOT_BUILT (exit 3). D3-1b fix round 1 (2026-11-25, review P3-4): a name
    in the text (a comment, a stub) or a stale executable is not enough, so each such executable must also list every
    worker of its test as an ignored test (`listed_tests`: the exact line `<worker>: test`); one that does not, does
    not run or does not end in BEAT_LIST_SECONDS is refused. A built test older than its source that lists the
    workers passes: cargo rebuilds it at the stage."""
    for package, test, at, workers in BEAT_TESTS:
        try:
            source = (oe.ROOT / 'crates' / package / 'tests' / f'{test}.rs').read_text(encoding='utf-8')
            built = [p for p in (Path(targets[at]) / 'debug' / 'deps').iterdir() if re.fullmatch(
                re.escape(test) + '-[0-9a-f]{16}', p.name) and p.is_file() and os.access(p, os.X_OK)]
        except OSError:
            source, built = '', []
        if not built or any(f'fn {worker}()' not in source for worker in workers) or any(
                not {f'{worker}: test' for worker in workers} <= listed_tests(binary) for binary in built):
            raise Refusal('ITEM3_BEAT_WORKERS_NOT_BUILT', D.EXIT_PREREQUISITE)


def listed_tests(binary: Path) -> set[str]:
    """D3-1b fix round 1: the lines `<binary> --list --ignored` prints (libtest's `<name>: test` for each ignored test),
    run with no input, the PATH alone in its environment and BEAT_LIST_SECONDS; the empty set when it does not start,
    exits non-zero or does not end in time (the process is then killed)."""
    try:
        done = subprocess.run([str(binary), '--list', '--ignored'], capture_output=True, check=False,
                              timeout=BEAT_LIST_SECONDS, stdin=subprocess.DEVNULL,
                              env={'PATH': os.environ.get('PATH', os.defpath)})
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return set(done.stdout.decode('ascii', 'replace').splitlines()) if done.returncode == 0 else set()


def capture_register(plan: dict, g: int, dep: bytes, funding: dict) -> dict:
    """Gate g's capture REGISTER (draft 3.3), unsigned: one input, the fan-out output `funding` {txid, vout, value}
    (P2WSH(OP_TRUE)); vout 0 the REGISTER carrier for `dep` and target B_g (item3w `register_carrier`), vout 1 the
    form U Anchor of `ITEM3_C<c>_U<g>_0` (ANCHOR_VALUE), vout 2 the change (P2WSH(OP_TRUE)); its fee rung 0 at b at its
    own vsize (the values' widths are fixed, so the change does not move it). item3w's `serialize` builds it, and its
    refusals are this module's, code and exit kept."""
    anchor = capture_anchor(plan['cohort'], g)
    spend = [((funding['txid'], funding['vout']), W.OP_TRUE_WITNESS)]

    def build(change: int) -> W.Built:
        return W.serialize(spend, [(0, W.register_carrier(dep, plan['H0'] + SPACING * g)),
                                   (ANCHOR_VALUE, bytes.fromhex(anchor['spk'])), (change, D.PAYOUT_SCRIPT)])
    try:
        fee = rung0_fee(plan['b'], build(W.DUST).vsize)
        built = build(funding['value'] - ANCHOR_VALUE - fee)
    except W.Refusal as refusal:
        raise Refusal(refusal.code, refusal.exit_code) from None
    return {'txid': built.txid, 'hex': built.raw.hex(), 'label': anchor['label'], 'anchor_x': anchor['x'],
            'form': 'U', 'fee_sat': fee, 'vsize': built.vsize}


class _Kept:
    """The worker as item3w's EVENTS client sees it: each request line and its answer kept as the worker wrote it."""

    def __init__(self, worker):
        self.worker, self.h0, self.kept = worker, worker.h0, []

    def ask(self, lines: list[list[str]]) -> list[list[str]]:
        rows = self.worker.ask(lines)
        self.kept.append((lines[0], rows))
        return rows


def _text(rows) -> bytes:
    """Lines as the worker's request and answer files hold them (tab-separated, LF)."""
    return ''.join('\t'.join(map(str, row)) + '\n' for row in rows).encode('ascii')


def heart_events(worker, write, first: int, blocks_hex: list[str], prestate: str | None) -> dict:
    """The Heart events of the blocks first, first + 1, ... (draft 3.4): item3w's EVENTS client (`replay_events`: the
    chunks, each request's prestate check, `event_rows` on each answer; its refusals are this module's), then per answer
    one HEART_EVENTS line (`write`): `first`, `last`, `rows` as the worker wrote them ([height, tx_index|-, kind,
    register txid, cause|-]; W3-3b-2's names, never renamed), `poststate_height`, `poststate_sha256`, `state_dep` (the
    state's deployment id), `request_sha256` (the EVENTS line), `worker_sha256` (the answer's lines). Driver claims
    (J6a). Returns item3w's result (`rows` as its Event, `state`, `calls`)."""
    kept = _Kept(worker)
    try:
        got = W.replay_events(kept, first, blocks_hex, prestate)
        for line, rows in kept.kept:
            last, state = first + len(line[3].split(',')) - 1, rows[-1][2]
            write('HEART_EVENTS', first=first, last=last, rows=[row[1:] for row in rows[:-1]], poststate_height=last,
                  poststate_sha256=hashlib.sha256(bytes.fromhex(state)).hexdigest(),
                  state_dep=W.state_dep(state).hex(), request_sha256=hashlib.sha256(_text([line])).hexdigest(),
                  worker_sha256=hashlib.sha256(_text(rows)).hexdigest())
            first = last + 1
    except W.Refusal as refusal:
        raise Refusal(refusal.code, refusal.exit_code) from None
    return got


def born_at(rows, height: int) -> list[str]:
    """The REGISTER txids the EVENTS rows bear at `height` (its BORN rows, in order)."""
    return [e.register_txid for e in rows if e.kind == 'BORN' and e.height == height]


def state_tip(state) -> tuple[int, str] | None:
    """Round 4 (2026-11-25): a canonical state's as-of (height, display hash), bytes 40-48 (u64 BE, item3w's
    `state_height`) and 48-80 (the block hash, internal order) of W3-3b-2 note 1.6's header; None for no state."""
    height = W.state_height(state)
    return None if height is None else (height, bytes.fromhex(state)[48:80][::-1].hex())


class Cohort:
    """One cohort run's state (`item3_run`): the plan, the raw log, the nodes, the miner and the D2-1 worker, the
    blocks' bytes from H0, the EVENTS state, the timing and what RUN_END reports. Every line goes through `write` (the
    unit and `cohort` check, ITEM3_COHORT_UNIT); `phase` and `gate` are RUN_END FAILED's `phase` and `failed_gate`."""

    def __init__(self, plan: dict, log, deadline: dict | None):
        self.plan, self.log, self.deadline, self.t_start = plan, log, deadline, D.CLOCK()
        self.nodes = self.miner = self.worker = self.dep = self.state = self.top = self.first_beat = self.source = None
        self.held, self.last, self.hexes, self.funding, self.excluded_txids = set(), [0], {}, {}, []
        self.replayed, self.births, self.started, self.reached, self.ended = plan['H0'] - 1, 0, [], False, False
        self.phase, self.gate = 'SETUP', None
        # D3-1b: the W chain's inputs (every EVENTS row from H0, the REGISTERs' outside prevouts, the births) and outputs.
        self.rows, self.values, self.winners, self.project, self.key_pairs, self.wrows = [], {}, {}, None, None, None
        self.timing = {k: 0 for k in ('setup_ns', 'l0_ns', 'beat_ns', 'compare_ns', 'mine_ns', 'mine_blocks',
                                      'events_ns', 'cluster_ns', 'wrows_ns', 'total_ns')}

    def unit(self, gate: int | None = None) -> dict:
        return D.unit_id('ITEM3', self.plan['cohort'], gate)

    def write(self, event: str, at: int | None = None, **fields) -> dict:
        unit = self.unit(at)
        check_unit(unit, self.plan, fields)
        return self.log.write(event, unit, **fields)

    def mine(self, at: int | None = None, txids=()) -> dict:
        """One block (D.mine, the plan's miner), once `txids` are at the miner node."""
        if txids:
            D.wait_until(lambda: set(txids) <= set(self.nodes['miner'].call('getrawmempool')),
                         'the transactions at the miner', D.ACCEPT_SECONDS, I2.POLL)
        start = D.CLOCK()
        block = D.mine(self.log, self.unit(at), self.nodes, self.miner, self.held, self.last, poll=I2.POLL)
        self.timing['mine_ns'] += D.CLOCK() - start
        self.timing['mine_blocks'] += 1
        self.top = block
        if block['height'] >= self.plan['H0']:
            self.hexes[block['height']] = block['block_hex']
        return block

    def events(self, at: int | None) -> list:
        """EVENTS over the blocks since the last answer, to the tip (`heart_events`; phase REPLAY meanwhile)."""
        phase, self.phase = self.phase, 'REPLAY'
        start, first = D.CLOCK(), self.replayed + 1
        got = heart_events(self.worker, lambda event, **fields: self.write(event, at, **fields), first,
                           [self.hexes[h] for h in range(first, self.top['height'] + 1)], self.state)
        self.state, self.replayed = got['state'], self.top['height']
        self.rows.extend(got['rows'])   # D3-1b: the W chain reads them all, H0 ... the tip
        self.timing['events_ns'] += D.CLOCK() - start
        self.phase = phase
        return got['rows']

    def build_state(self, g: int) -> tuple[int, str]:
        """Round 4 (2026-11-25; #972 Codex P1 r4701839257): gate g's BUILD tip (B_g - 1, its hash) once the EVENTS
        state is as of it. From H0 on, the generator's BUILD reconciles its wallet with a validated canonical state as
        of the tip, its height and its hash (`bidder_fixture`; bitagi-wallet `reconcile` :11758-11772, StaleBranch and
        the worker's panic otherwise). So the EVENTS answer runs to the tip first (`events`: HEART_EVENTS lines of gate
        g), and a state whose own as-of height and hash (`state_tip`) are not the tip's is ITEM3_BUILD_STATE (exit 4)
        before BUILD: never the previous gate's state, never none."""
        tip = (self.top['height'], self.top['block_hash'])
        if self.replayed < tip[0]:
            self.events(g)
        if state_tip(self.state) != tip:
            raise Refusal('ITEM3_BUILD_STATE', D.EXIT_INTERNAL)
        return tip

    def late(self) -> bool:
        """The gate-loop deadline (`run_deadline`; the monotonic clock only, as the campaign's): from it on no gate
        starts and no block is mined, and RUN_END is DONE with `deadline_reached` (J6b row 9)."""
        self.reached = self.reached or (self.deadline is not None and D.CLOCK() >= self.deadline['clock_ns'])
        return self.reached

    def summary(self) -> dict:
        n = len(self.plan['gates'])
        self.timing['total_ns'] = D.CLOCK() - self.t_start
        return {'timing': dict(self.timing), 'cohort': {'births': self.births, 'qualifies': self.births == n},
                'first_beat': self.first_beat, 'deadline_reached': self.reached,
                'gates_not_started': [g for g in range(n) if g not in self.started],
                'tip': self.top['height'] if self.top is not None else None, 'excluded_txids': self.excluded_txids,
                'key_pairs': self.key_pairs, 'wrows': self.wrows}   # D3-1b: null unless the W chain ran

    def setup(self, l0) -> None:
        """Block 1 L0's funding (oe.chain_facts reads height 1), D.SETUP_BLOCKS blocks, then one fan-out funding every
        synthetic gate (B.build_funding: one B.FUNDING_VALUE output per gate in gate order, ABANDONMENT to the fee
        script of its F13 TEST_ONLY key, CAPTURE to P2WSH(OP_TRUE)) through the relay: FUNDING_SENT stage FAN_OUT with
        `outputs` [W<gg>, g] (J6b row 3), mined in the next block (ITEM3_FUNDING otherwise), never a gate block, and
        the clustering's `excluded_txids`; then blocks to H0 - 2."""
        funded = l0.fund(self.log, self.unit(), self.nodes)
        if funded.get('block_hex'):   # D3-1b: block 1's coinbase is gate 0's funding (the W chain's prevouts)
            try:
                coinbase = W.parse_block(funded['block_hex'])[1][0]
            except W.Refusal as refusal:
                raise Refusal(refusal.code, refusal.exit_code) from None
            self.values[coinbase.txid] = [value for value, _ in coinbase.outputs]
        coinbases = [self.mine() for _ in range(D.SETUP_BLOCKS)]
        layout = {'direct': [(x['wallet'], x['gate']) for x in self.plan['gates'][1:]], 'owners': []}
        if self.plan['kind'] == 'ABANDONMENT':
            keys = self.worker.keys([('SYNTHETIC', w, abandonment_label(g)) for w, g in layout['direct']])
            scripts = {w: bytes.fromhex(keys[w]['fee_script']) for w, _ in layout['direct']}
        else:
            scripts = {w: D.PAYOUT_SCRIPT for w, _ in layout['direct']}
        built = B.build_funding(layout, (coinbases[0]['coinbase_txid'], 0), coinbases[0]['coinbase_value'], scripts)
        tx = D.Tx(built['raws'][0])
        self.values[tx.txid] = [value for value, _ in tx.outputs]   # D3-1b: the synthetic REGISTERs' funding
        self.nodes['relay'].rpc('sendrawtransaction', tx.raw.hex())
        kinds = {w: {'kind': 'SYNTHETIC'} for w, _ in layout['direct']}
        self.write('FUNDING_SENT', node='relay', txid=tx.txid, hex=tx.raw.hex(), stage='FAN_OUT',
                   **B.funding_sent_fields(built['funding'], tx.txid, kinds))
        block = self.mine(txids=[tx.txid])
        if tx.txid not in {o['txid'] for o in block['order']}:
            raise invalid('ITEM3_FUNDING')
        self.funding = {g: {**f, 'height': block['height']} for (_, g), f in built['funding'].items()}
        self.excluded_txids = built['excluded_txids']
        self.source = (coinbases[1]['coinbase_txid'], 0, coinbases[1]['coinbase_value'])   # the BEAT funding's source
        while self.top['height'] < self.plan['H0'] - 2:
            self.mine()

    def gate0(self, l0) -> str:
        """Gate 0, the project (draft 3.2; item 2's order, item 4's rung-0-only release): the L0 seat's set charged and
        signed at H0 - 2 (`start`, `ready`), block H0 - 1 its floor, rung 0 released by L0's own step 8 and read back
        (`I2._l0_release`: GENERATED, RELEASE, L0_RELAY; ITEM3_REGISTER unless rung 0 alone), block H0 once it is at
        the miner, the EVENTS answer of H0, the host's labels (`observe`, the first set_observe turn at H0: J6b row 17),
        GATE_END. Returns gate 0's REGISTER txid, the Heart the first BEAT beats."""
        plan, h0, obs = self.plan, self.plan['H0'], self.plan['observation_id']
        self.phase, self.gate, start = 'L0', 0, D.CLOCK()
        l0_set = l0.start(self.log, self.unit(0), L0_SEAT, obs, plan['b'], self.nodes)
        self.started.append(0)
        self.write('GATE_START', 0, gate=0, height=h0, observation_id=obs)
        l0.ready(self.log, self.unit(0))
        floor = self.mine(0)
        l0.floor(floor['block_hash'], [(0, floor['t_submit_ns'])])   # rung 0 only (no t_G)
        released = I2._l0_release(self.log, self.unit(0), self.nodes, l0, L0_SEAT, {})['records']
        if [r['k'] for r in released] != [0]:
            raise invalid('ITEM3_REGISTER')
        heart = self.project = released[0]['txid']
        block = self.mine(0, txids=[heart])
        born = born_at(self.events(0), h0)
        self.dep = W.state_dep(self.state)   # the capture carriers' deployment id (W3-3b-2 note 1.6)
        ks = lambda txids: [0] if heart in txids else []   # noqa: E731 - the L0 rung ks among `txids`
        listed = {t['txid'] for t in block['template']['transactions']}
        got = l0.observe(self.log, self.unit(0), in_g=ks({o['txid'] for o in block['order']}), born=ks(born),
                         next_birth=h0 + SPACING, in_template=ks(listed), excluded=born != [heart])
        fields = I2.l0_fields(0, [L0_SEAT], released, l0_set)
        self.timing['l0_ns'] = D.CLOCK() - start
        self.gate_end(0, block, born, heart, {**fields, 'l0_budget_counters': got['counters'],
                                              'l0_charged_not_released_after_g': I2.l0_held_after_g(
                                                  fields, l0_set, got['labels'])})
        return heart

    def beat(self, l0, heart: str, rates: dict, seat) -> None:
        """The first project BEAT (draft 3.2; D3-1a′'s `BeatSeat` and its order): block B + 1 (none at W0), the fund
        stage and its funding mined in B + 2, the host's set_observe at C = B + 2 (its store at C: an L0_TURN, not a
        BEAT phase), charge, sign and send at C with no block between, then one beat_observe turn per block until the
        seat stops at h + 5. Phase BEAT: any refusal is RUN_END FAILED, never EXCLUDED (QD3-7)."""
        self.phase, start = 'BEAT', D.CLOCK()
        beat = seat(plan=self.plan, log=self.log, pair=l0.pair, relay=l0.relay, root=l0.root,
                    descriptor=l0.descriptor, heart=heart, cargo=l0.cargo, offline_env=l0.offline_env,
                    host_env=l0.online, secrets_=l0.secrets, send_user=l0.send, rates=rates)
        self.mine(0)
        beat.fund(self.source, lambda txids: self.mine(0, txids=txids))
        l0.observe_turn(self.log, self.unit(0), 'set_observe')
        beat.charge(0)
        beat.sign()
        beat.send()
        got = {'done': False}
        while not got['done']:
            self.mine(0)
            got = beat.observe()
        self.first_beat = {'txid': got['txid'], 'height': got['included_height']}
        self.timing['beat_ns'], self.timing['compare_ns'] = D.CLOCK() - start, beat.compare_ns

    def synthetic(self, g: int) -> bool:
        """Gate g = 1 ... (draft 3.3): blocks to B_g - 1; then, unless the deadline passed (no gate is left open),
        GATE_START, the REGISTER built at B_g - 1 (ABANDONMENT: round 4's EVENTS answer to B_g - 1, `build_state`, then
        the D2-1 generator's BUILD on that state with gate g's F13 key, GENERATED; CAPTURE: `capture_register` on the
        EVENTS state's deployment id, ITEM3_RAW_REGISTER) at the plan's fee and vsize spending gate g's fan-out output
        alone (ITEM3_REGISTER), sent through the relay (PUBLIC_SENT), block B_g holding it alone (m_g = 0, 045b :1526;
        ITEM3_REGISTER), the EVENTS answer to B_g, GATE_END. False when the deadline stops the run here."""
        row, f = self.plan['gates'][g], self.funding[g]
        if self.top['height'] >= row['height']:
            # Fix round 1 (review P3-2): the first BEAT's host turns ran to h + 5 past B_g - 1 (a BEAT accepted at
            # B + 139 ... B + 143), so gate g's REGISTER can no longer be mined at B_g: the gate opens and ends EXCLUDED
            # ITEM3_BIRTH_MISSED with no transaction of its own, the HEART_EVENTS lines tiled to the tip first.
            if self.late():   # round 5 (#972 Desktop P2 r4702158749): past the deadline no gate opens (J6b row 9)
                return False
            self.phase, self.gate = 'GATES', g
            self.started.append(g)
            self.write('GATE_START', g, gate=g, height=row['height'], observation_id=self.plan['observation_id'])
            self.gate_end(g, None, born_at(self.events(g), row['height']), None, {})
        while self.top['height'] < row['height'] - 1:
            if self.late():
                return False
            self.mine()
        if self.late():
            return False
        self.phase, self.gate = 'GATES', g
        self.started.append(g)
        self.write('GATE_START', g, gate=g, height=row['height'], observation_id=self.plan['observation_id'])
        if self.plan['kind'] == 'CAPTURE':
            reg = capture_register(self.plan, g, self.dep, f)
            self.write('ITEM3_RAW_REGISTER', g, **reg)
        else:
            tip = self.build_state(g)   # round 4: the EVENTS state as of B_g - 1 first (the generator's `reconcile`)
            rung = self.worker.build('SYNTHETIC', row['wallet'], row['height'], tip, f, abandonment_label(g),
                                     [row['fee_sat']], self.state)[0]
            reg = {'txid': rung['txid'], 'hex': rung['hex'], 'fee_sat': rung['fee'], 'vsize': rung['vsize']}
            self.write('GENERATED', g, wallet=row['wallet'], ladder=[row['fee_sat']],
                       rungs=[{k: v for k, v in rung.items() if k != 'hex'}])
        tx = D.Tx(bytes.fromhex(reg['hex']))   # fix round 1 (review P3-5): the signed bytes, never BUILD's claims
        fee = f['value'] - sum(value for value, _ in tx.outputs)
        if (tx.txid, tx.inputs, fee, tx.vsize) != (reg['txid'], [(f['txid'], f['vout'])], row['fee_sat'], row['vsize']):
            raise invalid('ITEM3_REGISTER')
        answer = self.nodes['relay'].rpc('sendrawtransaction', reg['hex'])
        self.write('PUBLIC_SENT', g, node='relay', txid=reg['txid'], hex=reg['hex'], answer=answer)
        block = self.mine(g, txids=[reg['txid']])
        if any(o['txid'] != reg['txid'] for o in block['order']):
            raise invalid('ITEM3_REGISTER')   # B_g holds its REGISTER alone (045b :1526)
        self.gate_end(g, block, born_at(self.events(g), row['height']), reg['txid'], {})
        return True

    def gate_end(self, g: int, block: dict, born: list[str], txid: str, extra: dict) -> None:
        """GATE_END of gate g, OBSERVED when the EVENTS births at B_g are exactly its REGISTER `txid`. Otherwise
        GATE_END and RUN_END EXCLUDED ITEM3_BIRTH_MISSED with the gate (QD3-7; no other cohort replaces it, 045b :539),
        raised (exit 2). The claims J6b compares: `planned_height`, `born`, `born_height`, `winner`, `register_txid`."""
        row = self.plan['gates'][g]
        observed = born == [txid]
        fields = {'gate': g, 'status': 'OBSERVED' if observed else 'EXCLUDED',
                  **({} if observed else {'code': 'ITEM3_BIRTH_MISSED'}), 'observation_id': self.plan['observation_id'],
                  'planned_height': row['height'], 'height': block and block['height'],
                  'block_hash': block and block['block_hash'],
                  'born': born, 'born_height': row['height'] if born else None,
                  'winner': row['wallet'] if observed else None, 'register_txid': txid, **extra}
        self.write('GATE_END', g, **fields)
        if not observed:
            self.write('RUN_END', status='EXCLUDED', code='ITEM3_BIRTH_MISSED', gate=g, **self.summary())
            self.ended = True
            raise invalid('ITEM3_BIRTH_MISSED')
        self.births += 1
        self.winners[g] = txid   # D3-1b: D2-2's truth

    def prevout(self, txid: str, vout: int):
        """The value of a REGISTER's input outside its block: block 1's coinbase (gate 0) or the fan-out (gates 1 ...)."""
        values = self.values.get(txid)
        return values[vout] if values is not None and vout < len(values) else None

    def w_chain(self, w: dict) -> None:
        """D3-1b (draft 3.5): the cohort's W chain once the chain is at H_e + 5, as W3-3b-4's `item3w_run` runs ITEM3W's
        (its note 1.6 steps 7-10), phase W: `wgates` over every EVENTS row from H0 (gate 0 the project, evaluated at
        H_e), `wbirths` (the 6-confirmation tip H_e), `d2_2_step` (the (K) count, then D2-2 on the reader node: one
        CLUSTER_TOOL line), then the W-row tool as a subprocess (one WROWS_TOOL line). item3w's refusals are this
        module's, code and exit kept; a non-zero W-row exit, WGATES_STRONG_LINKS's 2 included, is WROWS_TOOL_FAILED
        <exit> and no W row is kept."""
        self.phase, plan = 'W', self.plan
        try:
            got = W.wgates(self.rows, self.hexes, self.dep, self.prevout, self.project, plan['H0'], plan['h_e'])
            births = W.wbirths(got['wgates'], self.rows, w['values'], plan['H0'], plan['chain_tip'])
            step = W.d2_2_step(got['wgates'], got['block_hashes'], w['method']['values'], self.excluded_txids,
                               cluster_truth(plan, self.winners),
                               lambda inputs: self.d2_2(inputs, w, W.key_pairs(got['wgates']['gates'])))
        except W.Refusal as refusal:
            raise Refusal(refusal.code, refusal.exit_code) from None
        start, folder = D.CLOCK(), w['work'] / 'wrows'
        files = dict(zip(W.WROWS_FILES, (W.compact(got['wgates']), step['d2_2'], w['w_policy'], W.compact(births))))
        folder.mkdir(mode=0o700)
        for name, data in files.items():
            (folder / f'{name}.json').write_bytes(data)
        code, stdout = W.run_tool([sys.executable, str(w['wrows_tool']), '--gates', str(folder / 'wgates.json'), '--d2-2',
                                   str(folder / 'd2_2.json'), '--w-policy', str(folder / 'w_policy.json'), '--births',
                                   str(folder / 'wbirths.json'), '--out', str(folder / 'wrows.json')],
                                  W.WROWS_SECONDS, 'WROWS_TOOL_TIMEOUT', 'WROWS_TOOL_NOT_RUN')
        output = (folder / 'wrows.json').read_bytes() if code == 0 and (folder / 'wrows.json').is_file() else b''
        self.timing['wrows_ns'] = D.CLOCK() - start
        record = W.tool_record(w['wrows_tool'], code, stdout, output)
        self.write('WROWS_TOOL', **record, inputs={name: data.decode('ascii') for name, data in files.items()},
                   inputs_sha256={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
        if code != 0 or not output:   # WGATES_STRONG_LINKS (exit 2) included: no W row is kept
            raise Refusal(f'WROWS_TOOL_FAILED {code}', C.cluster_exit(code))
        if record['output'] is None:
            raise invalid('WROWS_OUTPUT_NOT_ASCII')
        self.key_pairs, self.wrows = step['key_pairs'], record['stdout']

    def d2_2(self, inputs: dict, w: dict, pairs: int) -> bytes:
        """D2-2 on its three inputs (compact JSON + LF, as `item3w_run` writes them) by `w['cluster']`, one CLUSTER_TOOL
        line (prefix false, the gates, the tool's record, the (K) count, the truth, each input's exact text), then
        CLUSTER_TOOL_FAILED <exit> or CLUSTER_OUTPUT_NOT_ASCII; returns D2-2's output bytes."""
        start, folder = D.CLOCK(), w['work'] / 'cluster'
        texts = {name: W.compact(inputs[name]) for name in ('cluster_truth', 'gates', 'method')}
        folder.mkdir(mode=0o700)
        for name, data in texts.items():
            (folder / f'{name}.json').write_bytes(data)
        code, stdout, output = w['cluster'](folder)
        self.timing['cluster_ns'] = D.CLOCK() - start
        record = W.tool_record(C.CLUSTER_TOOL, code, stdout, output)
        self.write('CLUSTER_TOOL', prefix=False, gates=[g['gate'] for g in inputs['gates']['gates']], **record,
                   key_pairs=pairs, truth=inputs['cluster_truth'],
                   inputs={name: data.decode('ascii') for name, data in texts.items()},
                   inputs_sha256={name: hashlib.sha256(data).hexdigest() for name, data in texts.items()},
                   drafted_method_fields=w['method']['drafted'])
        if code != 0 or not output:
            raise Refusal(f'CLUSTER_TOOL_FAILED {code}', C.cluster_exit(code))
        if record['output'] is None:
            raise invalid('CLUSTER_OUTPUT_NOT_ASCII')
        return output


def stop_l0(l0, log, unit: dict, failed: list) -> None:
    """The L0 seat's thread ends before the miner and the nodes stop, and a stop failure never replaces the run's own
    (item 2's order): with no error in `failed` the stop's own is raised; otherwise L0_STOP_FAILED (`unit`), a note on
    the run's first error, which is raised again (its __context__ the stop failure). W3-3b-5 (2026-11-26): moved out of
    `item3_run` unchanged, so ITEM3W's gate 0 (item3w's `item3w_run`) stops its seat the same way."""
    try:
        l0.stop()   # its thread ends before the nodes stop (item 2's order)
    except Exception as stop_error:
        if not failed:
            raise
        try:
            log.write('L0_STOP_FAILED', unit, code=C.failure_code(stop_error), failure=C.failure_code(failed[0]))
        except Exception:   # noqa: BLE001 - the original error is the one reported
            pass
        failed[0].add_note(f'L0 stop: {C.failure_code(stop_error)}')
        raise failed[0]   # implicit chaining: its __context__ is the stop failure


def item3_run(plan: dict, seed: bytes, work: Path, log: D.RawLog, topology, cargo: str,
              observation_start: dict | None = None, l0=None, deadline: dict | None = None, seat=None,
              method: dict | None = None, w_policy: bytes | None = None, cluster=None, wrows_tool: Path | None = None
              ) -> dict:
    """One cohort (`plan_cohort`) on a not yet started `topology` (four nodes, the loopback noban whitelist: item 2's
    `check_topology`), gate 0's bidder the L0 seat `l0` (ITEM3_L0_ADAPTER without it); `deadline` the driver's
    `run_deadline` (or None); `seat` the BEAT seat's class (`BeatSeat`; a test seam). Before RUN_START: the b6000fz
    file (ITEM3_B6000FZ). Then RUN_START and ITEM3_PLAN, the nodes (ITEM3_NOT_REGTEST before L0), setup, gate 0, the
    first BEAT, gates 1 ... and the chain to H_e + 5 (`Cohort`), the last EVENTS answer, RUN_END DONE
    (`deadline_reached` when the deadline stopped it). A missed birth is EXCLUDED ITEM3_BIRTH_MISSED (raised, exit
    2); any other failure RUN_END FAILED with its phase (SETUP, L0, BEAT, GATES, REPLAY, END) and gate, raised. The L0
    seat's thread stops before the miner and the nodes, and a stop failure never replaces the run's own (item 2's
    order).

    D3-1b: a whole chain (not stopped by the deadline) ends with the W chain (`Cohort.w_chain`, phase W) on `method`
    ({'values', 'drafted', 'sha256'}; without it M3W's drafted values) and `w_policy` (the W policy file's bytes; without
    it the W policy draft's), checked before RUN_START (`w_policy_values`); `cluster(folder)` runs D2-2 (default: on
    the topology's reader, the relay, `item3w.cluster_command`) and `wrows_tool` is the W-row tool (test seams). A
    CONFIRMATORY plan needs the driver's inputs (`check_confirmatory`). The `cluster` and `wrows` folders, as the
    worker's, are removed at the end: the raw log holds their inputs and outputs."""
    if l0 is None:
        raise invalid('ITEM3_L0_ADAPTER')
    check_confirmatory(plan, method, w_policy, (seat, cluster, wrows_tool), l0, deadline,   # before RUN_START, any node
                       observation_start)   # fix round 1 (review P3-4): the deadline and the job's start too
    p2p_arguments = I2.check_topology(topology)
    w = {'method': method or draft_method(), 'w_policy': W.draft_w_policy() if w_policy is None else w_policy,
         'wrows_tool': wrows_tool or WROWS_TOOL, 'work': work,
         'cluster': cluster or W.cluster_command(C.CLUSTER_TOOL, topology.nodes['relay'])}
    try:
        w['values'] = W.w_policy_values(w['w_policy'])
    except W.Refusal as refusal:
        raise Refusal(refusal.code, refusal.exit_code) from None
    rates = b6000fz_rates(D.read_input(B6000FZ, oe.RAW_TEXT_LIMIT))
    if rates['occurrence'] != plan['first_beat']['rate_sat_per_kvb']:
        raise invalid('ITEM3_B6000FZ')
    worker_dir = work / 'worker'
    worker_dir.mkdir()
    run = Cohort(plan, log, deadline)
    miner, failed = None, []
    try:
        try:
            doc = {k: plan[k] for k in ('gates', 'first_beat', 'h_e', 'chain_tip')}
            run.write('RUN_START', observation_start=observation_start or {'source': 'LOCAL_EXPLORATORY', 'utc': None},
                      miner_policy=plan['miner_policy'], node_versions=D.ROLE_VERSIONS, params=plan['params'],
                      gates=[x['gate'] for x in plan['gates']], deadline=deadline, cohort=plan['cohort'],
                      cohort_kind=plan['kind'], h0=plan['H0'], b=plan['b'], plan_sha256=C.doc_sha256(doc),
                      l0_seat=plan['l0_seat'], l0_seat_source=I2.l0_seat_source(plan, l0),
                      b6000fz_result_sha256=rates['sha256'], short_cohort=plan['short_cohort'],
                      p2p_arguments=p2p_arguments, w_policy_sha256=hashlib.sha256(w['w_policy']).hexdigest(),
                      method_policy_sha256=w['method']['sha256'], method_values=w['method']['values'],
                      drafted_method_fields=w['method']['drafted'])   # D3-1b: as ITEM3W's RUN_START
            run.write('ITEM3_PLAN', **doc)
            topology.start()
            run.nodes = topology.nodes
            require_regtest([run.nodes['A'], run.nodes['B']])
            miner = run.miner = D.MinerProcess(run.nodes['miner'], plan['miner_policy'])
            run.worker = B.Worker(cargo, seed, plan['cohort'], plan['H0'], worker_dir)
            run.setup(l0)
            run.timing['setup_ns'] = D.CLOCK() - run.t_start
            run.beat(l0, run.gate0(l0), rates, seat or BeatSeat)
            finished = all(run.synthetic(g) for g in range(1, len(plan['gates'])))   # False: the deadline
            run.gate = None
            while finished and run.top['height'] < plan['chain_tip'] and not run.late():
                run.mine()
            if run.top['height'] > run.replayed:
                run.events(None)   # the HEART_EVENTS lines tile H0 ... the tip
            if run.top['height'] == plan['chain_tip']:   # D3-1b: the whole chain, so its W chain (draft 3.5)
                run.w_chain(w)
            run.phase = 'END'
            summary = run.summary()
            run.write('RUN_END', status='DONE', **summary)
            run.ended = True
            return {'status': 'DONE', 'run': plan['cohort'], 'kind': plan['kind'], **summary}
        except BaseException as error:
            failed.append(error)
            if isinstance(error, Exception) and not run.ended:
                try:
                    run.write('RUN_END', status='FAILED', code=C.failure_code(error), phase=run.phase,
                              failed_gate=run.gate, **run.summary())
                except Exception:   # noqa: BLE001 - the original error is the one reported
                    pass
            raise
    finally:
        try:
            stop_l0(l0, log, run.unit(), failed)   # W3-3b-5: one function, ITEM3W's gate 0 calls it too
        finally:
            if miner is not None:
                miner.stop()
            topology.stop()
            for folder in (worker_dir, work / 'cluster', work / 'wrows'):
                shutil.rmtree(folder, ignore_errors=True)
