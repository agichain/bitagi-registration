#!/usr/bin/env python3
"""CT-P5-001 ITEM3W W3-1: the ARDR W-row tool (STRONG_LINK, counted cost c*, W_C and the cluster review rows).

Class T Regtest development evidence when run on the Class T campaign. The format is
`docs/claude-track/formats/ARDR_WROWS_V1.md`. Sources: 045b section 14.18 (frozen by #664, main 317ecbf5:
`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md`, the W rows, STRONG_LINK, W-DATA (ii) and
tooling 1); A's unit post #258 issuecomment-6625707272 (W3-1); A's ruling #258 issuecomment-6626613826 (names,
one file).

What it does (section 1 of this file, W3-1):

- Reads the per-gate inputs (`BITAGI_CT_ARDR_WGATES_V1`), the same run's unchanged D2-2 output
  (`BITAGI_CT_ARDR_CLUSTER_V1`, `tools/claude_track_ardr_cluster.py`) and the W policy
  (`BITAGI_CT_ARDR_W_POLICY_V1`). It reads no node and no chain: the driver (W3-3) classifies each block's
  transactions and states them.
- Recomputes each gate's opening height O_g from the birth heights and refuses a stated `open_height` that
  differs; computes F_g, V_g, the block floor m_g (vsize-weighted lower median of the other transactions'
  own feerates) and the counted cost c*_g with exact fractions, floored once at the end.
- Builds the STRONG_LINK clustering ((K) equal Anchor key; (S) a direct spend of an output of R_g itself
  worth at least the bound), transitively, cluster ids `S<first gate>`.
- Reports W_C under STRONG_LINK and, with D2-2's ownership clustering (Class T), under ownership; re-keys
  D2-2's 4- and 15-gate reports as D_C4 and D_C15 with trigger and effective heights; computes D_C_REPEAT
  outside every `reports` list. Each row's effective height is max(trigger height + 5, deadline), where the
  deadline is B_g + 2,016 of the latest gate whose W-DATA (ii) adverse value the row used.

Section 2 of this file (W3-2, the tenure and population module) reads the per-birth records
(`BITAGI_CT_ARDR_WBIRTHS_V1`) when they are given, checks them against section 1's gate values, and reports
the linkage-free rows: D_Z15, D_T, D_P, W_P, W_DATA, their repeats, the established prefix and the
W_PENDING_DATA status.

It records; it never judges. A's judge computes the expected lists itself; the two do not import each
other. This file imports nothing from the repository, so one SHA-256 covers all code that runs. Exit codes
(AGENTS.md section 12): 0 output written (not a verdict), 2 validation failure, 3 missing prerequisite,
4 internal error, 5 security policy (optimized Python). Stdlib only.
"""
from __future__ import annotations

import argparse
import contextlib
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import traceback

sys.dont_write_bytecode = True

# AGENTS.md section 12, as in tools/claude_track_ardr_cluster.py:47.
EXIT_DONE, EXIT_VALIDATION, EXIT_PREREQUISITE, EXIT_INTERNAL, EXIT_SECURITY = 0, 2, 3, 4, 5

OUTPUT_SCHEMA = 'BITAGI_CT_ARDR_WROWS_V1'
WGATES_SCHEMA = 'BITAGI_CT_ARDR_WGATES_V1'
W_POLICY_SCHEMA = 'BITAGI_CT_ARDR_W_POLICY_V1'
D2_2_SCHEMA = 'BITAGI_CT_ARDR_CLUSTER_V1'
LABELS = ['TOOL_RECORD_NOT_VERDICT', 'NO_NODE_READ']

INPUT_LIMIT = 16 * 1024 * 1024   # as the cluster tool
MAX_GATES = 100_000
# STRONG_LINK (K) lists every pair of a key's holders, so n same-key gates give n(n - 1)/2 links: the input
# bounds do not bound that (Codex #777 r4525700044; A's decision r4525779672). The (K) pairs over all keys are
# counted before any is built and refused past this bound (WGATES_STRONG_LINKS, exit 2). It admits 447 gates on
# one key (99,681 pairs); the derivation from the campaign is in the W3-3a note (2026-11-10_item3w-w33a.md
# section 1). (S) links are not counted here: each is one entry of some gate's `spends`, so the 16 MiB input
# bound already bounds them.
MAX_STRONG_LINKS = 100_000
MAX_TXS_PER_GATE = 100_000
MAX_SAT = 21_000_000 * 100_000_000
MAX_HEIGHT = 2**32 - 1
MAX_VSIZE = 4_000_000          # a block's weight limit / 1: no transaction is larger
MAX_POLICY_VALUE = 1_000_000_000

# 045b section 14.18, "Evaluated prefix": a report with trigger height h takes effect at h + 5 (6 confirmations).
EFFECTIVE_OFFSET = 5
# 045b section 14.18, W-DATA (ii): the deadline is 2,016 blocks after the gate's birth height B_g.
DATA_RESOLUTION_BLOCKS = 2016
# 045b section 14.18, Definitions: O_g is B_prev + 144.
OPEN_SPACING = 144
# 045b section 14.18, Repeat reviews: a D-C run that continues gets a review at every further 15 gates.
REPEAT_GATES = 15
# The D2-2 thresholds list stays [4, 15] (045b section 14.18 tooling 1).
D2_2_THRESHOLDS = [4, 15]

W_POLICY_KEYS = {'schema', 'w_cost_cap_sat', 'w_window_gates', 'v_ref_vb', 'strong_link_min_value_sat'}
FIELDS = ('winner', 'package_fee', 'block_floor', 'opening', 'link')   # W-DATA (ii) unresolved fields
COST_FIELDS = frozenset({'winner', 'package_fee', 'block_floor', 'opening'})   # adverse value c* = cap
LINK_FIELDS = frozenset({'winner', 'link'})   # adverse value: unknown control in every adjacent run

HEX64 = re.compile(r'[0-9a-f]{64}\Z')
UNKNOWN = 'UNKNOWN'   # an unknown-only run (R3), as in ARDR_CLUSTER_V1 section 5
PROJECT = 0           # a project gate in a run sequence: never a cluster, it breaks every run
CLUSTERINGS = {'link_based': 'LINK_BASED', 'ownership': 'OWNERSHIP'}
STRONG_LINK = 'STRONG_LINK'

D2_2_KEYS = {'schema', 'labels', 'chain', 'window', 'inputs', 'method', 'gates', 'winners', 'walk_truncated',
             'incomplete', 'links', 'link_based', 'ownership', 'metrics'}


class Refusal(Exception):
    """A typed outcome: a stable code and its exit code. No input text and no path is echoed."""

    def __init__(self, code: str, exit_code: int = EXIT_VALIDATION):
        super().__init__(code)
        self.code, self.exit_code = code, exit_code


def need(condition: bool, code: str, exit_code: int = EXIT_VALIDATION) -> None:
    if not condition:
        raise Refusal(code, exit_code)


# ---------------------------------------------------------------------------------------------------------
# Section 0: strict JSON input and new-file output (as tools/claude_track_ardr_cluster.py:90-145, 724-748).

def _no_float(text: str):
    raise Refusal('FLOAT_IN_INPUT')


def _no_constant(text: str):
    raise Refusal('NONFINITE_IN_INPUT')


def _unique(pairs):
    keys = [key for key, _ in pairs]
    need(len(keys) == len(set(keys)), 'DUPLICATE_KEY')
    return dict(pairs)


def loads(text: str, code: str):
    try:
        return json.loads(text, parse_float=_no_float, parse_constant=_no_constant, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise Refusal(code) from None


def read_input(path: Path) -> bytes:
    """One regular file, read once without following a final symlink, at most INPUT_LIMIT bytes."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise Refusal('INPUT_UNAVAILABLE', EXIT_PREREQUISITE) from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Refusal('INPUT_NOT_REGULAR', EXIT_PREREQUISITE)
        chunks, size = [], 0
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            size += len(chunk)
            need(size <= INPUT_LIMIT, 'INPUT_BOUND')
            chunks.append(chunk)
        return b''.join(chunks)
    finally:
        os.close(fd)


def parse_input(blob: bytes, schema: str, code: str) -> dict:
    try:
        text = blob.decode('utf-8')
    except UnicodeDecodeError:
        raise Refusal(code) from None
    value = loads(text, code)
    need(isinstance(value, dict) and value.get('schema') == schema, code)
    return value


def pending(value) -> bool:
    """A PENDING marker anywhere: a string value that starts with "PENDING" (ARDR_RUN_V1 section 3)."""
    if isinstance(value, str):
        return value.startswith('PENDING')
    if isinstance(value, dict):
        return any(pending(item) for item in value.values())
    if isinstance(value, list):
        return any(pending(item) for item in value)
    return False


def integer(value, low: int, high: int, code: str) -> int:
    need(type(value) is int and low <= value <= high, code)
    return value


def sha256(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def fraction_json(value: Fraction) -> dict:
    return {'num': value.numerator, 'den': value.denominator}


# ---------------------------------------------------------------------------------------------------------
# Section 1: W3-1, the W-row tool (045b section 14.18 tooling 1; R18-3).
#
# 1a. Inputs (format doc sections 2-4).

def check_w_policy(doc: dict) -> dict:
    """Exactly the five keys (as the cluster tool refuses its own, cluster :190-192). The values are the tool's
    inputs; the judge refuses a policy whose value differs from its constant citing 045b section 14.18."""
    try:
        marked = pending(doc)
    except RecursionError:   # a list or object nested past the interpreter's limit (WRW31 P3-1)
        raise Refusal('W_POLICY_INPUT') from None
    need(not marked, 'W_POLICY_PENDING', EXIT_PREREQUISITE)
    need(set(doc) == W_POLICY_KEYS, 'W_POLICY_KEYS')
    return {'w_cost_cap_sat': integer(doc['w_cost_cap_sat'], 1, MAX_POLICY_VALUE, 'W_POLICY_CAP'),
            'w_window_gates': integer(doc['w_window_gates'], 1, MAX_GATES, 'W_POLICY_WINDOW'),
            'v_ref_vb': integer(doc['v_ref_vb'], 1, MAX_VSIZE, 'W_POLICY_V_REF'),
            'strong_link_min_value_sat': integer(doc['strong_link_min_value_sat'], 1, MAX_SAT,
                                                 'W_POLICY_LINK_BOUND')}


def _txid(value, code: str) -> str:
    need(isinstance(value, str) and HEX64.match(value) is not None, code)
    return value


def check_package(items, unresolved: set) -> list[dict]:
    need(isinstance(items, list) and 1 <= len(items) <= MAX_TXS_PER_GATE, 'GATE_PACKAGE')
    out, seen = [], set()
    for item in items:
        need(isinstance(item, dict) and set(item) == {'txid', 'fee_sat', 'vsize_vb'}, 'GATE_PACKAGE')
        txid = _txid(item['txid'], 'GATE_PACKAGE')
        need(txid not in seen, 'GATE_PACKAGE_DUPLICATE')
        seen.add(txid)
        fee = item['fee_sat']
        need(fee is None or (type(fee) is int and 0 <= fee <= MAX_SAT), 'GATE_PACKAGE_FEE')
        out.append({'txid': txid, 'fee_sat': fee,
                    'vsize_vb': integer(item['vsize_vb'], 1, MAX_VSIZE, 'GATE_PACKAGE_VSIZE')})
    # A null fee is the package_fee flag, and the flag needs a null fee (format doc section 2).
    need(any(t['fee_sat'] is None for t in out) == ('package_fee' in unresolved), 'GATE_UNRESOLVED_PACKAGE_FEE')
    return out


def check_others(items) -> list[dict]:
    need(isinstance(items, list) and len(items) <= MAX_TXS_PER_GATE, 'GATE_OTHERS')
    out = []
    for item in items:
        need(isinstance(item, dict) and set(item) == {'fee_sat', 'vsize_vb'}, 'GATE_OTHERS')
        out.append({'fee_sat': integer(item['fee_sat'], 0, MAX_SAT, 'GATE_OTHERS_FEE'),
                    'vsize_vb': integer(item['vsize_vb'], 1, MAX_VSIZE, 'GATE_OTHERS_VSIZE')})
    return out


def check_spends(items) -> list[dict]:
    need(isinstance(items, list) and 1 <= len(items) <= MAX_TXS_PER_GATE, 'GATE_SPENDS')
    out, seen = [], set()
    for item in items:
        need(isinstance(item, dict) and set(item) == {'txid', 'vout', 'value_sat'}, 'GATE_SPENDS')
        point = (_txid(item['txid'], 'GATE_SPENDS'), integer(item['vout'], 0, 2**32 - 1, 'GATE_SPENDS'))
        need(point not in seen, 'GATE_SPENDS_DUPLICATE')
        seen.add(point)
        out.append({'txid': point[0], 'vout': point[1],
                    'value_sat': integer(item['value_sat'], 0, MAX_SAT, 'GATE_SPENDS_VALUE')})
    return out


GATE_KEYS = {'gate', 'project', 'birth_height', 'open_height', 'winner_txid', 'package', 'others', 'anchor_key',
             'spends', 'unresolved'}


def check_gate(item) -> dict:
    need(isinstance(item, dict) and set(item) == GATE_KEYS, 'GATE_KEYS')
    gate = integer(item['gate'], 0, MAX_HEIGHT, 'GATE_NUMBER')
    need(type(item['project']) is bool, 'GATE_PROJECT')
    birth = integer(item['birth_height'], 0, MAX_HEIGHT, 'GATE_BIRTH_HEIGHT')
    flags = item['unresolved']
    need(isinstance(flags, list) and all(isinstance(f, str) and f in FIELDS for f in flags)
         and flags == sorted(set(flags), key=FIELDS.index), 'GATE_UNRESOLVED')
    unresolved = set(flags)
    need(not (item['project'] and unresolved), 'GATE_PROJECT_UNRESOLVED')   # the project knows its own birth
    opening = item['open_height']
    need((opening is None) == ('opening' in unresolved), 'GATE_UNRESOLVED_OPENING')
    if opening is not None:
        integer(opening, 0, MAX_HEIGHT, 'GATE_OPEN_HEIGHT')
    others = item['others']
    need((others is None) == ('block_floor' in unresolved), 'GATE_UNRESOLVED_BLOCK_FLOOR')
    winner, package, key, spends = item['winner_txid'], item['package'], item['anchor_key'], item['spends']
    if 'winner' in unresolved:
        # An unresolved winner has no package, key or spends; package_fee and link are implied, not listed.
        need(winner is None and package is None and key is None and spends is None
             and not unresolved & {'package_fee', 'link'}, 'GATE_UNRESOLVED_WINNER')
    else:
        _txid(winner, 'GATE_WINNER')
        package = check_package(package, unresolved)
        need(winner in {t['txid'] for t in package}, 'GATE_WINNER_NOT_IN_PACKAGE')   # R_g is in pkg_g
        need((key is None or spends is None) == ('link' in unresolved), 'GATE_UNRESOLVED_LINK')
        if key is not None:
            _txid(key, 'GATE_ANCHOR_KEY')
        if spends is not None:
            spends = check_spends(spends)
    return {'gate': gate, 'project': item['project'], 'birth_height': birth, 'open_height': opening,
            'winner_txid': winner, 'package': package, 'others': None if others is None else check_others(others),
            'anchor_key': key, 'spends': spends, 'unresolved': unresolved}


def check_wgates(doc: dict) -> dict:
    need(set(doc) == {'schema', 'first_effective_height', 'evaluated_height', 'gates'}, 'WGATES_KEYS')
    first = integer(doc['first_effective_height'], 0, MAX_HEIGHT, 'WGATES_FIRST_EFFECTIVE')
    evaluated = integer(doc['evaluated_height'], 0, MAX_HEIGHT, 'WGATES_EVALUATED')
    items = doc['gates']
    need(isinstance(items, list) and 1 <= len(items) <= MAX_GATES, 'WGATES_SHAPE')
    gates, winners = [], set()
    for at, item in enumerate(items):
        gate = check_gate(item)
        need(at == 0 or gate['gate'] == gates[-1]['gate'] + 1, 'GATES_NOT_CONSECUTIVE')
        need(at > 0 or gate['birth_height'] >= first, 'BIRTH_BEFORE_FIRST_EFFECTIVE')
        need(at == 0 or gate['birth_height'] > gates[-1]['birth_height'], 'BIRTHS_NOT_ASCENDING')
        need(gate['birth_height'] <= evaluated, 'GATE_ABOVE_EVALUATED')
        if gate['winner_txid'] is not None:
            need(gate['winner_txid'] not in winners, 'DUPLICATE_WINNER')
            winners.add(gate['winner_txid'])
        # O_g from the births (045b section 14.18 Definitions): first_effective_height with no birth before,
        # else B_prev + 144, B_prev the latest accepted birth before B_g, project or not.
        recomputed = first if at == 0 else gates[-1]['birth_height'] + OPEN_SPACING
        need(gate['birth_height'] >= recomputed, 'BIRTH_BEFORE_OPEN')
        need(gate['open_height'] in (None, recomputed), 'OPEN_HEIGHT_MISMATCH')
        gate['recomputed_open'] = recomputed
        gates.append(gate)
    return {'first_effective_height': first, 'evaluated_height': evaluated, 'gates': gates}


def _clusters(value, won: list[int], code: str) -> dict[int, str]:
    """A D2-2 clustering's `clusters` list as winning gate -> cluster id; it must cover the winners once."""
    need(isinstance(value, dict) and isinstance(value.get('clusters'), list)
         and isinstance(value.get('reports'), dict), code)
    out: dict[int, str] = {}
    for item in value['clusters']:
        need(isinstance(item, dict) and isinstance(item.get('id'), str) and item['id'] != UNKNOWN
             and isinstance(item.get('gates'), list), code)
        for gate in item['gates']:
            need(type(gate) is int and gate not in out, code)
            out[gate] = item['id']
    need(sorted(out) == sorted(won), code)
    return out


def _d2_2_reports(value, code: str) -> dict[int, list[dict]]:
    reports = value['reports']
    need(set(reports) == {str(t) for t in D2_2_THRESHOLDS}, code)
    out = {}
    for threshold in D2_2_THRESHOLDS:
        rows = reports[str(threshold)]
        need(isinstance(rows, list), code)
        for row in rows:
            need(isinstance(row, dict) and isinstance(row.get('cluster'), str) and row.get('threshold') == threshold
                 and all(type(row.get(k)) is int for k in ('trigger_gate', 'first_gate', 'last_gate', 'length'))
                 and isinstance(row.get('unknown_gates'), list)
                 and all(type(g) is int for g in row['unknown_gates']), code)
            need(row['first_gate'] <= row['trigger_gate'] <= row['last_gate']
                 and row['length'] == row['last_gate'] - row['first_gate'] + 1 >= threshold, code)
            # W3-3b-1 fix round: each unknown gate once, ascending, as D2-2 lists them (cluster :551, :568).
            need(all(a < b for a, b in zip(row['unknown_gates'], row['unknown_gates'][1:])), code)
        out[threshold] = rows
    return out


# W3-3b-1 (A #779 issuecomment-6776904566; the LATENT `d_c_rows` row of the W3-3a note section 4): d_c_rows makes
# one row per report and length // 15 - 1 D_C_REPEAT rows per 15-report, so its rows grow with the 15-reports'
# lengths, which the 16 MiB input bound does not limit. The unchanged D2-2 writes each run once per threshold, and
# a won gate lies in one run of a clustering, an unknown gate in at most three (its UNKNOWN run and the runs of the
# clusters on its two sides; cluster :534-583), so one clustering's 15-report lengths sum to at most this many
# times the gate count. check_d2_2 refuses more, and a repeated report key, before any row is built.
MAX_RUNS_PER_GATE = 3


def check_d2_2(doc: dict, gates: list[dict]) -> dict:
    """The unchanged D2-2 tool's output for the same run (ARDR_CLUSTER_V1 section 7); its gates must be these."""
    # A PENDING marker is a missing prerequisite, as in the W policy and the births (WRW32 delta residual (c)).
    try:
        marked = pending(doc)
    except RecursionError:
        raise Refusal('D2_2_INPUT') from None
    need(not marked, 'D2_2_PENDING', EXIT_PREREQUISITE)
    need(set(doc) == D2_2_KEYS, 'D2_2_KEYS')
    method, info = doc['method'], doc['gates']
    need(isinstance(method, dict) and method.get('thresholds') == D2_2_THRESHOLDS, 'D2_2_THRESHOLDS')
    need(isinstance(info, dict) and info.get('count') == len(gates) and info.get('first') == gates[0]['gate']
         and info.get('last') == gates[-1]['gate']
         and info.get('project') == [g['gate'] for g in gates if g['project']], 'D2_2_GATES_MISMATCH')
    need(info.get('unknown') == [g['gate'] for g in gates if 'winner' in g['unresolved']], 'D2_2_UNKNOWN_MISMATCH')
    rows = doc['winners']
    need(isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
         and [(r.get('gate'), r.get('winner_txid')) for r in rows]
         == [(g['gate'], g['winner_txid']) for g in gates if g['winner_txid'] is not None], 'D2_2_WINNERS_MISMATCH')
    need(type(doc['incomplete']) is bool, 'D2_2_SHAPE')
    won = [g['gate'] for g in gates if g['winner_txid'] is not None]
    out = {'incomplete': doc['incomplete']}
    for name in CLUSTERINGS:
        value = doc[name]
        if name == 'ownership' and value is None:
            out[name] = None   # no ground truth (Class E): no ownership rows
            continue
        code = f'D2_2_{name.upper()}'
        out[name] = {'cluster_of': _clusters(value, won, code), 'reports': _d2_2_reports(value, code)}
        # W3-3b-1 (MAX_RUNS_PER_GATE above): the lengths of the 15-reports, which d_c_rows repeats, within the bound
        # (checked first: it holds nothing), then each (threshold, cluster, trigger gate) once, as D2-2 writes it.
        reports = out[name]['reports']
        need(sum(row['length'] for row in reports[REPEAT_GATES]) <= MAX_RUNS_PER_GATE * len(gates),
             'D2_2_REPORTS_BOUND')
        keys = [(t, row['cluster'], row['trigger_gate']) for t in D2_2_THRESHOLDS for row in reports[t]]
        need(len(set(keys)) == len(keys), 'D2_2_REPORTS_BOUND')
    need(out['link_based'] is not None, 'D2_2_LINK_BASED')
    return out


# 1b. Per-gate values (045b section 14.18 Definitions).

def block_floor(others: list[dict]) -> Fraction:
    """m_g: the smallest own feerate r_i such that the other transactions with r <= r_i hold at least half the
    other transactions' total vsize (the vsize-weighted lower median); 0 when there are none."""
    if not others:
        return Fraction(0)
    rates = sorted((Fraction(t['fee_sat'], t['vsize_vb']), t['vsize_vb']) for t in others)
    total = sum(v for _, v in rates)
    held = 0
    for rate, vsize in rates:
        held += vsize
        if 2 * held >= total:
            return rate
    raise AssertionError('unreachable: the last rate holds the whole vsize')


def counted_cost(opening_block: bool, fee: int, vsize: int, floor: Fraction, policy: dict) -> int:
    """c*_g = 0 unless opening-block; else max(0, floor(min(cap; F - m V; V_REF (F / V - m)))), exact, one floor."""
    if not opening_block:
        return 0
    cap = policy['w_cost_cap_sat']
    value = min(Fraction(cap), fee - floor * vsize, policy['v_ref_vb'] * (Fraction(fee, vsize) - floor))
    return max(0, value.numerator // value.denominator)


def gate_values(gate: dict, policy: dict) -> dict:
    unresolved = gate['unresolved']
    opening = None if 'opening' in unresolved else gate['birth_height'] == gate['recomputed_open']
    fee = vsize = None
    if gate['package'] is not None:
        vsize = sum(t['vsize_vb'] for t in gate['package'])
        if 'package_fee' not in unresolved:
            fee = sum(t['fee_sat'] for t in gate['package'])
    floor = None if gate['others'] is None else block_floor(gate['others'])
    cost_adverse = bool(unresolved & COST_FIELDS)
    if cost_adverse:
        cost = policy['w_cost_cap_sat']   # W-DATA (ii): c*_g = 30,000 at the deadline
    else:
        cost = counted_cost(opening, fee, vsize, floor, policy)
    return {'gate': gate['gate'], 'project': gate['project'], 'birth_height': gate['birth_height'],
            'open_height': gate['recomputed_open'], 'opening_block': opening, 'winner_txid': gate['winner_txid'],
            'package_fee_sat': fee, 'package_vsize_vb': vsize,
            'block_floor': None if floor is None else fraction_json(floor),
            'counted_cost_sat': cost, 'cost_adverse': cost_adverse,
            'unknown_control': bool(unresolved & LINK_FIELDS),
            'unresolved': [f for f in FIELDS if f in unresolved],
            'deadline_height': gate['birth_height'] + DATA_RESOLUTION_BLOCKS if unresolved else None}


# 1c. STRONG_LINK (045b section 14.18): (K) equal Anchor key; (S) gate h's winning REGISTER directly spends an
# output of R_g itself (g < h) worth at least the bound. Unknown control takes part in no link.

class UnionFind:
    def __init__(self, items):
        self.parent = {item: item for item in items}

    def find(self, item):
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a, b) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)

    def groups(self) -> list[list]:
        out: dict = {}
        for item in self.parent:
            out.setdefault(self.find(item), []).append(item)
        return sorted(sorted(group) for group in out.values())


def strong_links(gates: list[dict], policy: dict) -> list[dict]:
    known = [g for g in gates if not g['unresolved'] & LINK_FIELDS]
    gate_of = {g['winner_txid']: g['gate'] for g in known}
    links = []
    by_key: dict[str, list[int]] = {}
    for g in known:
        by_key.setdefault(g['anchor_key'], []).append(g['gate'])
    # Counted over all keys before any pair is built (W3-3a): a controlled refusal, not a MemoryError.
    pairs = sum(len(holders) * (len(holders) - 1) // 2 for holders in by_key.values())
    need(pairs <= MAX_STRONG_LINKS, 'WGATES_STRONG_LINKS')
    for key, holders in by_key.items():
        for i, a in enumerate(holders):
            for b in holders[i + 1:]:
                links.append({'kind': 'K', 'gates': [a, b], 'via': key})
    bound = policy['strong_link_min_value_sat']
    for h in known:
        found: dict[int, dict] = {}
        for spend in h['spends']:
            g = gate_of.get(spend['txid'])
            if g is not None and g < h['gate'] and spend['value_sat'] >= bound:
                if g not in found or (spend['vout'] < found[g]['vout']):
                    found[g] = spend
        for g, spend in found.items():
            links.append({'kind': 'S', 'gates': [g, h['gate']], 'via': f"{spend['txid']}:{spend['vout']}"})
    return sorted(links, key=lambda link: (link['gates'], link['kind']))


def strong_link_clusters(gates: list[dict], links: list[dict]) -> dict[int, str]:
    uf = UnionFind([g['gate'] for g in gates if not g['unresolved'] & LINK_FIELDS])
    for link in links:
        uf.union(*link['gates'])
    return {gate: f'S{group[0]}' for group in uf.groups() for gate in group}


# 1d. Runs (045b section 4.4 R1, R3 and reading (b), as ARDR_CLUSTER_V1 section 5; written here again
# because this file imports nothing).

def runs(sequence: list, gates: list[int]) -> list[dict]:
    """Per cluster C: every maximal interval of gates each won by C or unknown (None) holding a gate won by C;
    plus every maximal interval of unknown gates as cluster UNKNOWN. A project gate breaks every run."""
    out = []
    for cluster in sorted({c for c in sequence if isinstance(c, str)}):
        at = 0
        while at < len(sequence):
            if sequence[at] not in (cluster, None):
                at += 1
                continue
            end = at
            while end < len(sequence) and sequence[end] in (cluster, None):
                end += 1
            if cluster in sequence[at:end]:
                out.append({'cluster': cluster, 'start': at, 'end': end,
                            'first_won': sequence.index(cluster, at, end)})
            at = end
    at = 0
    while at < len(sequence):
        if sequence[at] is not None:
            at += 1
            continue
        end = at
        while end < len(sequence) and sequence[end] is None:
            end += 1
        out.append({'cluster': UNKNOWN, 'start': at, 'end': end, 'first_won': at})
        at = end
    return out


def sequence_of(gates: list[dict], cluster_of: dict[int, str]) -> list:
    return [PROJECT if g['project'] else cluster_of.get(g['gate']) for g in gates]


# 1e. Rows.

def _deadline(rows: list[dict], used) -> int | None:
    deadlines = [r['deadline_height'] for r in rows if used(r)]
    return max(deadlines) if deadlines else None


def _row(kind: str, clustering: str, cluster: str, trigger: dict, deadline: int | None, count: int,
         extra: dict) -> dict:
    effective = trigger['birth_height'] + EFFECTIVE_OFFSET
    if deadline is not None:
        effective = max(effective, deadline)
    return {'row': kind, 'clustering': clustering, 'cluster': cluster, 'trigger_gate': trigger['gate'],
            'trigger_height': trigger['birth_height'], 'effective_height': effective, 'deadline_height': deadline,
            'count': count, **extra}


def w_c_rows(values: list[dict], clustering: str, cluster_of: dict[int, str], policy: dict,
             unknown_used) -> list[dict]:
    """W-C: at the first gate t of a run where gates t-14 ... t are all in the run, each at c* = cap, and C has
    won a gate of the run at or before t. One report per run; trigger height B_t."""
    window, cap = policy['w_window_gates'], policy['w_cost_cap_sat']
    out = []
    for run in runs(sequence_of(values, cluster_of), [v['gate'] for v in values]):
        for t in range(max(run['start'] + window - 1, run['first_won']), run['end']):
            span = values[t - window + 1:t + 1]
            if all(v['counted_cost_sat'] == cap for v in span):
                deadline = _deadline(span, lambda v: v['cost_adverse'] or unknown_used(v))
                out.append(_row('W_C', clustering, run['cluster'], values[t], deadline, window,
                                {'window_first_gate': span[0]['gate'], 'window_sum_sat': cap * window,
                                 'first_gate': values[run['start']]['gate'],
                                 'last_gate': values[run['end'] - 1]['gate']}))
                break
    return out


def d_c_rows(values: list[dict], clustering: str, reports: dict[int, list[dict]]) -> tuple[list, list]:
    """D2-2's 4- and 15-gate reports as D_C4 and D_C15, and D_C_REPEAT at every further 15 gates of a
    15-run (lengths 30, 45, ...). Unknown gates of the run up to the trigger give the deadline."""
    at = {v['gate']: v for v in values}
    first = values[0]['gate']
    rows, repeats = [], []
    for threshold in D2_2_THRESHOLDS:
        for report in reports[threshold]:
            need(first <= report['first_gate'] and report['last_gate'] <= values[-1]['gate']
                 and all(report['first_gate'] <= g <= report['last_gate'] and 'winner' in at[g]['unresolved']
                         for g in report['unknown_gates']), 'D2_2_REPORT_GATES')
            extra = {'first_gate': report['first_gate'], 'last_gate': report['last_gate'], 'length': report['length']}

            def deadline_to(trigger: int) -> int | None:
                return _deadline([at[g] for g in report['unknown_gates'] if g <= trigger], lambda v: True)

            trigger = report['trigger_gate']
            rows.append(_row(f'D_C{threshold}', clustering, report['cluster'], at[trigger], deadline_to(trigger),
                             threshold, extra))
            if threshold != REPEAT_GATES:
                continue
            k = 2
            while REPEAT_GATES * k <= report['length']:
                gate = max(report['first_gate'] + REPEAT_GATES * k - 1, trigger)
                repeats.append(_row('D_C_REPEAT', clustering, report['cluster'], at[gate], deadline_to(gate),
                                    REPEAT_GATES * k, extra))
                k += 1
    return rows, repeats


def _groups_of(cluster_of: dict[int, str]) -> list[list[int]]:
    out: dict[str, list[int]] = {}
    for gate, cluster in cluster_of.items():
        out.setdefault(cluster, []).append(gate)
    return sorted(sorted(group) for group in out.values())


def _split(rows: list[dict], evaluated: int, key) -> tuple[list, list]:
    rows = sorted(rows, key=key)
    return [r for r in rows if r['effective_height'] <= evaluated], [r for r in rows if r['effective_height'] > evaluated]


def w_rows(wgates_blob: bytes, d2_2_blob: bytes, policy_blob: bytes, births_blob: bytes | None = None) -> dict:
    policy = check_w_policy(parse_input(policy_blob, W_POLICY_SCHEMA, 'W_POLICY_INPUT'))
    wgates = check_wgates(parse_input(wgates_blob, WGATES_SCHEMA, 'WGATES_INPUT'))
    gates = wgates['gates']
    d2_2 = check_d2_2(parse_input(d2_2_blob, D2_2_SCHEMA, 'D2_2_INPUT'), gates)
    values = [gate_values(g, policy) for g in gates]
    links = strong_links(gates, policy)
    by_strong = strong_link_clusters(gates, links)
    for value in values:
        value['strong_link_cluster'] = by_strong.get(value['gate'])
    w_reports = w_c_rows(values, STRONG_LINK, by_strong, policy, lambda v: v['unknown_control'])
    d_reports, repeats = [], []
    for name, label in CLUSTERINGS.items():
        clustering = d2_2[name]
        if clustering is None:
            continue
        if name == 'ownership':
            w_reports += w_c_rows(values, label, clustering['cluster_of'], policy,
                                  lambda v: 'winner' in v['unresolved'])
        rows, more = d_c_rows(values, label, clustering['reports'])
        d_reports += rows
        repeats += more
    evaluated = wgates['evaluated_height']
    by_trigger = lambda r: (r['trigger_gate'], r['clustering'], r['cluster'], r['count'])   # noqa: E731
    w_list, w_later = _split(w_reports, evaluated, by_trigger)
    d_list, d_later = _split(d_reports, evaluated, by_trigger)
    r_list, r_later = _split(repeats, evaluated, by_trigger)
    tenure = None
    if births_blob is not None:   # section 2 (W3-2), checked against section 1's own gate values
        births = check_wbirths(parse_input(births_blob, WBIRTHS_SCHEMA, 'WBIRTHS_INPUT'))
        match_births(births, wgates, values)
        tenure = linkage_free(births, policy, values)
    for value in values:
        del value['cost_adverse'], value['unknown_control']
    inputs = {'wgates_sha256': sha256(wgates_blob), 'd2_2_sha256': sha256(d2_2_blob),
              'w_policy_sha256': sha256(policy_blob)}
    extra = {}
    if births_blob is not None:   # only with births: without them the output is section 1's, byte for byte
        inputs['wbirths_sha256'] = sha256(births_blob)
        extra['linkage_free'] = tenure
    return {
        'schema': OUTPUT_SCHEMA, 'labels': LABELS, **extra,
        'inputs': inputs,
        'w_policy': policy, 'first_effective_height': wgates['first_effective_height'],
        'evaluated_height': evaluated, 'd2_2_incomplete': d2_2['incomplete'],
        'gates': values,
        'strong_link': {'links': links,
                        'clusters': [{'id': f'S{group[0]}', 'gates': group,
                                      'project': any(values[g - values[0]['gate']]['project'] for g in group)}
                                     for group in _groups_of(by_strong)]},
        'd_reports': d_list, 'w_reports': w_list, 'repeat_reviews': r_list,
        'not_yet_effective': sorted(w_later + d_later + r_later, key=lambda r: (r['row'],) + by_trigger(r)),
    }


# ---------------------------------------------------------------------------------------------------------
# Section 2: W3-2, the tenure and population module (045b section 14.18 tooling 2; R18-4). Pure functions of
# the per-birth records (`BITAGI_CT_ARDR_WBIRTHS_V1`); section 1 calls them only when births are given.

WBIRTHS_SCHEMA = 'BITAGI_CT_ARDR_WBIRTHS_V1'
LINKAGE_FREE = 'LINKAGE_FREE'
ZERO_BEAT = 'ZERO_BEAT'          # the subject of the D-Z rows (one linkage-free count)
BIRTH_FIELDS = ('cost', 'history')   # W-DATA (ii): c* unresolved; BEAT and ending history unresolved

# 045b section 14.18 (judge constants of tooling 4; not W policy keys), lines of the frozen 045b (#664, main
# 317ecbf5), the same lines as at #664 head 084d2c37.
TENURE_OFFSET_BLOCKS = 4033      # 045b :1358 Tenure: ENDED at a height <= B_i + 4,033
TENURE_WINDOW_BIRTHS = 30        # 045b :1365 the tenure window i-29 ... i
TENURE_FAIL_MIN = 15             # 045b :1415 D-T: tenure failures first reach 15
W_COST_SUM_SAT = 450_000         # 045b :1387 W-P: E >= 450,000
# Core :520-521 and :734-735: TIMEOUT once H > current_anchor_height + 2,016, the first timeout height being
# current_anchor_height + 2,017; REGISTER sets current_anchor_height to the birth height (Core :659). So with no
# BEAT the Heart ends TIMEOUT at B + 2,017 (045b :382 item 3, "birth + 2,017"); an unresolved birth's D-Z height.
FIRST_BEAT_END = 2017
ZERO_BEAT_RUN = 15               # 045b :1412 (4.4 :435) D-Z15; :1427 repeats at every further 15
POP_CHECKPOINT_BLOCKS = 2016     # 045b :1418 D-P: H_k = H0 + 2,016k
POP_BAND = (4033, 10080)         # 045b :1419 D-P cohort ages
POP_MIN_COHORT = 15              # 045b :1420 D-P is evaluated with at least 15 births
D_T_REPEAT_STEP = 30             # 045b :1428 D_T_REPEAT at i_0 + 30, i_0 + 60, ...
D_P_REPEAT_STEP = 3              # 045b :1429 D_P_REPEAT at k_0 + 3, k_0 + 6, ...
HISTORY_DEADLINE = TENURE_OFFSET_BLOCKS + DATA_RESOLUTION_BLOCKS   # 045b :1398, :1444 its W-DATA deadline
# The most D-P checkpoints one births file may ask for (WRW32 P3-1): it bounds H_e - h0, the namespace's span,
# not one Heart's lifetime. 1,500 = Core MAX_LIFETIME 3,024,000 / 2,016 (Core :183, :733 terminal_height =
# birth_height + 3,024,000) is used only as a size: a namespace evaluated more than about 3.02 million blocks
# (about 57 years) after H0 is refused, and no 045b campaign comes near that. ITEM3W runs H0 = 1000 to
# H_end = 12,000, 5 checkpoints (045b :1523); the Class E campaign's 60 BEATs (045b :1286), at most 2,016 blocks
# apart, end within about 121,000 blocks of the project's birth, about 61 checkpoints (WRW32 delta N-1).
MAX_POP_CHECKPOINTS = 1500

BIRTH_KEYS = {'gate', 'project', 'birth_height', 'open_height', 'opening_block', 'counted_cost_sat',
              'beat_heights', 'end_height', 'end_cause', 'unresolved'}
CAUSE = re.compile(r'[A-Z][A-Z0-9_]{0,63}\Z')


# 2a. Input (format doc section 8).

def check_birth(item, evaluated: int) -> dict:
    need(isinstance(item, dict) and set(item) == BIRTH_KEYS, 'BIRTH_KEYS')
    gate = integer(item['gate'], 0, MAX_HEIGHT, 'BIRTH_GATE')
    need(type(item['project']) is bool, 'BIRTH_PROJECT')
    birth = integer(item['birth_height'], 0, evaluated, 'BIRTH_HEIGHT')
    flags = item['unresolved']
    need(isinstance(flags, list) and all(isinstance(f, str) and f in BIRTH_FIELDS for f in flags)
         and flags == sorted(set(flags), key=BIRTH_FIELDS.index), 'BIRTH_UNRESOLVED')
    unresolved = set(flags)
    need(not (item['project'] and unresolved), 'BIRTH_PROJECT_UNRESOLVED')
    opening, flag = item['open_height'], item['opening_block']
    need((opening is None) == (flag is None), 'BIRTH_OPENING')
    if opening is not None:
        integer(opening, 0, MAX_HEIGHT, 'BIRTH_OPENING')
        need(type(flag) is bool and flag == (birth == opening), 'BIRTH_OPENING')
    cost = item['counted_cost_sat']
    need((cost is None) == ('cost' in unresolved), 'BIRTH_UNRESOLVED_COST')
    if cost is not None:
        integer(cost, 0, MAX_SAT, 'BIRTH_COST')
    beats, end, cause = item['beat_heights'], item['end_height'], item['end_cause']
    if 'history' in unresolved:
        need(beats is None and end is None and cause is None, 'BIRTH_UNRESOLVED_HISTORY')
    else:
        # Each BEAT is at most 2,016 blocks after the anchor before it (the birth, then the previous BEAT): Core
        # ends the Heart TIMEOUT once H > current_anchor_height + 2,016 (Core :518-521; :734-739, "A BEAT mined
        # in the first_timeout_height is too late"). Fix round 1 (pre-PR review finding 2).
        need(isinstance(beats, list) and len(beats) <= MAX_TXS_PER_GATE
             and all(type(b) is int and birth <= b <= evaluated for b in beats) and beats == sorted(beats)
             and all(b - a < FIRST_BEAT_END for a, b in zip([birth] + beats, beats)), 'BIRTH_BEATS')
        need((end is None) == (cause is None), 'BIRTH_END')
        last = beats[-1] if beats else birth
        if end is None:
            # Not ended through H_e: Core ends a Heart 2,017 blocks after its last BEAT (or birth) at the latest.
            need(last + FIRST_BEAT_END > evaluated, 'BIRTH_END_MISSING')
        else:
            # Core applies each Stage 1 update at once, so a later transaction of the same block can end the
            # Heart BROKEN at its birth or at its last BEAT's height (Core :538-540, :749-751 "a newly born Heart
            # may be BROKEN later in the same block"; crates/bitagi-core/src/stage1/tests.rs C-31). WRW32 P3-2.
            integer(end, birth, evaluated, 'BIRTH_END')
            need(isinstance(cause, str) and CAUSE.match(cause) is not None, 'BIRTH_END_CAUSE')
            need(last <= end <= last + FIRST_BEAT_END, 'BIRTH_END')
    return {'gate': gate, 'project': item['project'], 'birth_height': birth, 'open_height': opening,
            'opening_block': flag, 'counted_cost_sat': cost, 'beat_heights': beats, 'end_height': end,
            'end_cause': cause, 'unresolved': unresolved}


def check_wbirths(doc: dict) -> dict:
    # A PENDING marker (ARDR_RUN_V1 section 3) is a missing prerequisite, as in the W policy (WRW32 P3-3).
    try:
        marked = pending(doc)
    except RecursionError:
        raise Refusal('WBIRTHS_INPUT') from None
    need(not marked, 'W_BIRTHS_PENDING', EXIT_PREREQUISITE)
    need(set(doc) == {'schema', 'h0', 'evaluated_height', 'tip_height', 'births'}, 'WBIRTHS_KEYS')
    h0 = integer(doc['h0'], 0, MAX_HEIGHT, 'WBIRTHS_H0')
    evaluated = integer(doc['evaluated_height'], 0, MAX_HEIGHT, 'WBIRTHS_EVALUATED')
    # D-P walks every checkpoint H0 + 2,016k <= H_e: bounded (WRW32 P3-1).
    need(max(0, evaluated - h0) // POP_CHECKPOINT_BLOCKS <= MAX_POP_CHECKPOINTS, 'WBIRTHS_CHECKPOINTS')
    tip = integer(doc['tip_height'], evaluated, MAX_HEIGHT, 'WBIRTHS_TIP')   # H_e is never above the tip
    items = doc['births']
    need(isinstance(items, list) and 1 <= len(items) <= MAX_GATES, 'WBIRTHS_SHAPE')
    births = []
    for at, item in enumerate(items):
        birth = check_birth(item, evaluated)
        need(at == 0 or birth['gate'] == births[-1]['gate'] + 1, 'BIRTHS_NOT_CONSECUTIVE')
        need(at == 0 or birth['birth_height'] > births[-1]['birth_height'], 'BIRTHS_NOT_ASCENDING')
        births.append(birth)
    return {'h0': h0, 'evaluated_height': evaluated, 'tip_height': tip, 'births': births}


def match_births(births: dict, wgates: dict, values: list[dict]) -> None:
    """The births are the gate list's births with section 1's values: same gates, heights, opening and c*
    (a null c* exactly where section 1 used the adverse value)."""
    need(births['evaluated_height'] == wgates['evaluated_height'], 'WBIRTHS_EVALUATED_MISMATCH')
    need(len(births['births']) == len(values), 'WBIRTHS_GATES_MISMATCH')
    for birth, value in zip(births['births'], values):
        need((birth['gate'], birth['project'], birth['birth_height'])
             == (value['gate'], value['project'], value['birth_height']), 'WBIRTHS_GATES_MISMATCH')
        opening = None if value['opening_block'] is None else value['open_height']
        need((birth['open_height'], birth['opening_block']) == (opening, value['opening_block']),
             'WBIRTHS_OPENING_MISMATCH')
        expected = None if value['cost_adverse'] else value['counted_cost_sat']
        need(birth['counted_cost_sat'] == expected, 'WBIRTHS_COST_MISMATCH')


# 2b. Per-birth status (045b section 14.18 Tenure, W-DATA (ii), missing data in the review rows).

def birth_status(birth: dict, policy: dict, evaluated: int) -> dict:
    """Tenure and zero-BEAT status with their establishment heights (None: not established through H_e)."""
    b, history = birth['birth_height'], 'history' not in birth['unresolved']
    deadline_history = b + HISTORY_DEADLINE if not history else None
    deadline_cost = b + DATA_RESOLUTION_BLOCKS if 'cost' in birth['unresolved'] else None
    cost = policy['w_cost_cap_sat'] if deadline_cost is not None else birth['counted_cost_sat']
    if history:
        end = birth['end_height']
        failed = end is not None and end <= b + TENURE_OFFSET_BLOCKS
        established = end if failed else b + TENURE_OFFSET_BLOCKS
        beats = birth['beat_heights']
        zero = not beats
        zero_at = (end if end is not None else None) if zero else beats[0]
        zero_natural = zero_at
    else:
        # Unresolved history: PENDING until its one W-DATA deadline, then failed, not CURRENT and zero-BEAT.
        failed, established, zero = True, deadline_history, True
        zero_at, zero_natural = deadline_history, b + FIRST_BEAT_END
    return {
        'gate': birth['gate'], 'project': birth['project'], 'birth_height': b,
        'open_height': birth['open_height'], 'opening_block': birth['opening_block'],
        'counted_cost_sat': cost, 'beat_heights': birth['beat_heights'], 'end_height': birth['end_height'],
        'end_cause': birth['end_cause'], 'unresolved': [f for f in BIRTH_FIELDS if f in birth['unresolved']],
        'tenure_failed': failed, 'established_height': established,
        'tenure_status': ('PENDING' if established is None or established > evaluated
                          else 'FAILED' if failed else 'SUCCEEDED'),
        'zero_beat': zero, 'zero_beat_height': zero_at, 'zero_beat_trigger_height': zero_natural,
        'cost_deadline_height': deadline_cost, 'history_deadline_height': deadline_history,
    }


def current_at(status: dict, height: int) -> bool:
    """CURRENT at the height: not ended at or below it. An unresolved history is never CURRENT (adverse)."""
    if status['history_deadline_height'] is not None:
        return False
    return status['end_height'] is None or status['end_height'] > height


def _lf_row(kind: str, trigger: int, deadline: int | None, counts: dict, subject=None, gate=None,
            effective: int | None = None) -> dict:
    if effective is None:
        effective = trigger + EFFECTIVE_OFFSET
        if deadline is not None:
            effective = max(effective, deadline)
    return {'row': kind, 'clustering': LINKAGE_FREE, 'cluster': subject, 'trigger_gate': gate,
            'trigger_height': trigger, 'effective_height': effective, 'deadline_height': deadline,
            'count': counts.pop('count'), **counts}


# 2c. D-Z (section 4.4 :435, kept with R3: an unresolved birth counts as zero-BEAT; the project breaks runs).

def d_z_rows(statuses: list[dict], evaluated: int) -> tuple[list, list]:
    rows, repeats = [], []
    run: list[dict] = []
    for status in statuses + [None]:
        zero = (status is not None and not status['project'] and status['zero_beat']
                and status['zero_beat_height'] is not None and status['zero_beat_height'] <= evaluated)
        if zero:
            run.append(status)
            if len(run) % ZERO_BEAT_RUN == 0:
                deadlines = [s['history_deadline_height'] for s in run if s['history_deadline_height'] is not None]
                trigger = max(s['zero_beat_trigger_height'] for s in run)
                row = _lf_row('D_Z15' if len(run) == ZERO_BEAT_RUN else 'D_Z_REPEAT', trigger,
                              max(deadlines) if deadlines else None, {'count': len(run),
                                                                       'first_gate': run[0]['gate']},
                              subject=ZERO_BEAT, gate=status['gate'])
                (rows if len(run) == ZERO_BEAT_RUN else repeats).append(row)
            continue
        run = []
    return rows, repeats


# 2d. The established prefix, D-T and W-P (045b section 14.18 Established prefix, D-T, W-P, Repeat reviews).

def prefix_events(statuses: list[dict], evaluated: int) -> list[tuple[int, int]]:
    """(height, top index i) at each height through H_e where i changes; i counts non-project births from 1."""
    births = [s for s in statuses if not s['project']]
    events, highest = [], None
    for index, status in enumerate(births, start=1):
        at = status['established_height']
        if at is None or at > evaluated:
            break
        highest = at if highest is None else max(highest, at)
        if events and events[-1][0] == highest:
            events[-1] = (highest, index)
        else:
            events.append((highest, index))
    return events


def window(births: list[dict], top: int) -> list[dict]:
    return births[max(0, top - TENURE_WINDOW_BIRTHS):top]


def tenure_rows(statuses: list[dict], evaluated: int) -> tuple[list, list, list]:
    births = [s for s in statuses if not s['project']]
    d_rows, w_rows_, repeats = [], [], []
    d_t_on = w_p_on = False
    i_0 = None
    for height, top in prefix_events(statuses, evaluated):
        span = window(births, top)
        failures = sum(1 for s in span if s['tenure_failed'])
        if failures >= TENURE_FAIL_MIN:
            if not d_t_on:
                d_t_on, i_0, step = True, top, 1
                d_rows.append(_lf_row('D_T', height, None, {'count': failures, 'top_index': top}))
            while top >= i_0 + D_T_REPEAT_STEP * step:
                repeats.append(_lf_row('D_T_REPEAT', height, None, {'count': failures, 'top_index': top}))
                step += 1
        else:
            d_t_on = False
        e = sum(s['counted_cost_sat'] for s in span if s['tenure_failed'])
        a = sum(s['counted_cost_sat'] for s in span if not s['tenure_failed'])
        if e >= W_COST_SUM_SAT and e > a:
            if not w_p_on:
                w_p_on = True
                deadlines = [s['cost_deadline_height'] for s in span if s['cost_deadline_height'] is not None]
                w_rows_.append(_lf_row('W_P', height, max(deadlines) if deadlines else None,
                                       {'count': len(span), 'e_sat': e, 'a_sat': a, 'top_index': top}))
        else:
            w_p_on = False
    return d_rows, w_rows_, repeats


# 2e. D-P (045b section 14.18 D-P, Repeat reviews).

def d_p_rows(statuses: list[dict], h0: int, evaluated: int) -> tuple[list, list]:
    births = [s for s in statuses if not s['project']]
    rows, repeats = [], []
    on, k_0 = False, None
    k = 1
    low = high = 0   # the cohort is births[low:high]: both band edges rise with k over ascending births (P3-1)
    while h0 + POP_CHECKPOINT_BLOCKS * k <= evaluated:
        h_k = h0 + POP_CHECKPOINT_BLOCKS * k
        while high < len(births) and births[high]['birth_height'] <= h_k - POP_BAND[0]:
            high += 1
        while low < high and births[low]['birth_height'] < h_k - POP_BAND[1]:
            low += 1
        cohort = births[low:high]
        current = sum(1 for s in cohort if current_at(s, h_k))
        if len(cohort) >= POP_MIN_COHORT and current * 2 < len(cohort):   # 045b :1421
            deadlines = [s['history_deadline_height'] for s in cohort if s['history_deadline_height'] is not None]
            counts = {'count': len(cohort), 'current': current, 'checkpoint': k}
            deadline = max(deadlines) if deadlines else None
            if not on:
                on, k_0 = True, k
                rows.append(_lf_row('D_P', h_k, deadline, counts))
            elif (k - k_0) % D_P_REPEAT_STEP == 0:
                repeats.append(_lf_row('D_P_REPEAT', h_k, deadline, counts))
        else:
            on = False   # not evaluated (fewer than 15) counts as false for the edge trigger
        k += 1
    return rows, repeats


# 2f. W-DATA (045b section 14.18 W-DATA (i) and (ii)).

def data_status(births: dict, statuses: list[dict], values: list[dict]) -> tuple[dict, list]:
    """A gate is named for every unresolved field, section 1's (winner, package fee, block floor, opening,
    link) and the birth's (cost, history), until the latest of their deadlines (WRW32 P2-1: a gate whose only
    unresolved field is `link` has no birth field, 045b :1396-1397)."""
    evaluated, tip = births['evaluated_height'], births['tip_height']
    lag = tip - evaluated
    pending = []
    for status, value in zip(statuses, values):
        deadlines = [d for d in (value['deadline_height'], status['cost_deadline_height'],
                                 status['history_deadline_height']) if d is not None]
        if deadlines:
            pending.append({'gate': status['gate'], 'fields': value['unresolved'] + status['unresolved'],
                            'from_height': status['birth_height'] + EFFECTIVE_OFFSET,
                            'deadline_height': max(deadlines)})
    named = [p['gate'] for p in pending if p['from_height'] <= evaluated < p['deadline_height']]
    rows = []
    if lag > DATA_RESOLUTION_BLOCKS:
        trigger = evaluated + DATA_RESOLUTION_BLOCKS + 1
        rows.append(_lf_row('W_DATA', trigger, None, {'count': lag}, effective=trigger))
    state = 'W_PENDING_DATA' if lag > 0 or named else 'NONE'
    return {'state': state, 'lag_blocks': lag, 'pending_gates': named, 'pending_data': pending}, rows


def linkage_free(births: dict, policy: dict, values: list[dict]) -> dict:
    evaluated = births['evaluated_height']
    statuses = [birth_status(b, policy, evaluated) for b in births['births']]
    z_rows, z_repeats = d_z_rows(statuses, evaluated)
    t_rows, p_rows_w, t_repeats = tenure_rows(statuses, evaluated)
    p_rows, p_repeats = d_p_rows(statuses, births['h0'], evaluated)
    status, w_data = data_status(births, statuses, values)
    events = prefix_events(statuses, evaluated)
    top = events[-1][1] if events else 0
    span = window([s for s in statuses if not s['project']], top)
    key = lambda r: (r['trigger_height'], r['row'], r['trigger_gate'] or 0)   # noqa: E731
    # Reports are listed once effective at or below H_e; W_DATA is effective at its trigger on the tip.
    d_list, d_later = _split(z_rows + t_rows + p_rows, evaluated, key)
    w_list, w_later = _split(p_rows_w, evaluated, key)
    r_list, r_later = _split(z_repeats + t_repeats + p_repeats, evaluated, key)
    return {
        'h0': births['h0'], 'evaluated_height': evaluated, 'tip_height': births['tip_height'],
        'births': statuses,
        'established_prefix': {'top_index': top, 'window_first_index': max(1, top - TENURE_WINDOW_BIRTHS + 1)
                               if top else 0,
                               'failures': sum(1 for s in span if s['tenure_failed'])},
        'data': status,
        'd_reports': d_list, 'w_reports': w_list + w_data, 'repeat_reviews': r_list,
        'not_yet_effective': sorted(d_later + w_later + r_later, key=lambda r: (r['row'],) + key(r)),
    }


# ---------------------------------------------------------------------------------------------------------
# The command.

def write_output(path: Path, result: dict) -> None:
    """As tools/claude_track_ardr_cluster.py:724-748: create new; a failed write after creation is exit 4 and
    the partial file this call created is removed."""
    text = json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n'
    try:
        stream = path.open('x', encoding='ascii', newline='')
    except FileExistsError:
        raise Refusal('OUTPUT_EXISTS', EXIT_PREREQUISITE) from None
    except OSError:
        raise Refusal('OUTPUT_UNAVAILABLE', EXIT_PREREQUISITE) from None
    created = None
    try:
        created = os.fstat(stream.fileno())
        stream.write(text)
        stream.close()
    except OSError:
        with contextlib.suppress(OSError):
            stream.close()
        with contextlib.suppress(OSError):
            now = os.lstat(path)
            if created is not None and (now.st_dev, now.st_ino) == (created.st_dev, created.st_ino):
                path.unlink()
        raise Refusal('OUTPUT_WRITE_FAILED', EXIT_INTERNAL) from None


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--gates', required=True, type=Path, help='BITAGI_CT_ARDR_WGATES_V1')
    p.add_argument('--d2-2', required=True, type=Path, dest='d2_2', help="the same run's D2-2 output")
    p.add_argument('--w-policy', required=True, type=Path, dest='w_policy', help='BITAGI_CT_ARDR_W_POLICY_V1')
    p.add_argument('--births', type=Path, help='BITAGI_CT_ARDR_WBIRTHS_V1 (section 2, optional)')
    p.add_argument('--out', required=True, type=Path, help='new output file')
    return p


def main(argv: list[str] | None = None) -> int:
    if sys.flags.optimize or not __debug__:
        print(json.dumps({'code': 'OPTIMIZED_PYTHON', 'exit': EXIT_SECURITY, 'result': 'FAIL'}, sort_keys=True))
        return EXIT_SECURITY
    args = parser().parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.out.exists() or args.out.is_symlink():
            raise Refusal('OUTPUT_EXISTS', EXIT_PREREQUISITE)
        blobs = [read_input(args.gates), read_input(args.d2_2), read_input(args.w_policy),
                 None if args.births is None else read_input(args.births)]
        result = w_rows(*blobs)
        write_output(args.out, result)
    except Refusal as refusal:
        print(json.dumps({'code': refusal.code, 'exit': refusal.exit_code, 'result': 'FAIL'}, sort_keys=True))
        return refusal.exit_code
    summary = {'result': 'DONE', 'exit': EXIT_DONE, 'gates': len(result['gates']),
               'w_reports': len(result['w_reports']), 'd_reports': len(result['d_reports']),
               'repeat_reviews': len(result['repeat_reviews'])}
    if 'linkage_free' in result:
        summary['linkage_free'] = {name: len(result['linkage_free'][name])
                                   for name in ('d_reports', 'w_reports', 'repeat_reviews')}
    print(json.dumps(summary, sort_keys=True))
    return EXIT_DONE


# The closed-output rule of tools/claude_track_exit.py (AGENTS.md section 12; #302, #377), copied here
# unchanged from its lines 42-113 at main 3031f432 because this file imports nothing from the repository (one
# SHA-256 must cover all code that runs). A cell checks that the copy equals that file's code.

def _flushed(stream) -> bool:
    """Whether the stream is absent or flushes; one that fails is pointed at /dev/null."""
    if stream is None:
        return True
    try:
        stream.flush()
        return True
    except OSError:
        pass
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, stream.fileno())
    finally:
        os.close(devnull)
    return False


class _Noting:
    """A stream whose failed writes are noted before they propagate; everything else is the stream's own."""

    def __init__(self, stream):
        self._stream = stream
        self.failed = False

    def write(self, text):
        try:
            return self._stream.write(text)
        except OSError:
            self.failed = True
            raise

    def writelines(self, lines):   # through write(), so a failed line is noted too
        for line in lines:
            self.write(line)

    def __getattr__(self, name):
        if name == '_stream':   # an instance built without __init__ (copy, pickle) has none: no recursion
            raise AttributeError(name)
        return getattr(self._stream, name)


def run(main) -> None:
    """Call main() and exit with its code, or with EXIT_INTERNAL when stdout or stderr could not be written."""
    streams = (sys.stdout, sys.stderr)
    noted = [None if stream is None else _Noting(stream) for stream in streams]
    sys.stdout, sys.stderr = (stream if wrapper is None else wrapper for stream, wrapper in zip(streams, noted))
    try:
        code = _call(main)
    finally:
        sys.stdout, sys.stderr = streams
    if any(wrapper is not None and wrapper.failed for wrapper in noted):
        code = EXIT_INTERNAL
    for stream in streams:
        if not _flushed(stream):
            code = EXIT_INTERNAL
    raise SystemExit(code)


def _call(main):
    """main()'s exit code; EXIT_INTERNAL for a broken pipe or any other exception (its traceback printed)."""
    try:
        return main()
    except SystemExit as exit_:   # argparse and require_debug_mode exit from inside main()
        return exit_.code
    except BrokenPipeError:
        return EXIT_INTERNAL
    except Exception:   # an internal error: the traceback the interpreter would print, before the final flush
        try:
            traceback.print_exc()
        except OSError:
            pass   # noted by the stderr delegate
        return EXIT_INTERNAL


if __name__ == '__main__':
    run(main)
