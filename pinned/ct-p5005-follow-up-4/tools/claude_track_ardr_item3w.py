#!/usr/bin/env python3
"""CT-P5-001 ITEM3W W3-3b-3a: keyless ITEM3W Anchors (NUMS points, one OP_TRUE leaf) and raw Regtest builders.

Class T Regtest development evidence only; never mainnet, never S17-PREP, and no ARDR verdict (FD-CT-67).
Sources: 045b section 14.18 (`docs/claude-track/plans/CT-P3-045b_PREREGISTRATION_DRAFT_EN.md` :1520 "There are
no random draws and no private keys. Every Anchor comes from a label `ITEM3W_<plant>_<role>_<n>` by the NUMS
rule"; :1531 the uncontrollable and the OP_TRUE-leaf Anchors; :1583 and :1661, R18-8); B's W3-3b draft section 3
"-3a" as A accepted it (A 6825769036: "label SHA-256 with a counter, BIP340 lift_x even y, form U and form L");
Core sections 6.1, 7.2, 7.3, 12 and 13; BIP340 `lift_x` and BIP341 `taproot_tweak_pubkey`. The rule text, the
three vectors, the cells and the mutants are in the unit note
`docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-12_item3w-w33b3a.md`.

What it builds (W3-3b-4: the driver imports it late, in `_run_item3w`; its pinned line is the follow-up
registration 4's, A's):

- `parse_label` / `label`: the label grammar `ITEM3W_<plant>_<role>_<n>`.
- `nums_point`: the label's NUMS point P (try-and-increment over a tagged SHA-256, BIP340 `lift_x`, even y).
  Nobody knows the discrete logarithm of P, so no ITEM3W Anchor has a private key.
- `anchor`: form U (T2's `G<j>_0`: P is the output key, no script path) or form L (P is the internal key of a
  tree with one leaf, OP_TRUE at leaf version 0xc0; spent by the script path with no signature).
- `register_carrier` / `beat_carrier`: Core section 7.2 and 7.3 carriers, the bytes that
  `tools/claude_track_7a.py` `_carrier` accepts.
- `Builder`: unsigned version-2 raw transactions whose funding inputs are P2WSH(OP_TRUE) as the driver's
  (`claude_track_ardr_driver.op_true_spend`): REGISTER, BEAT, decoy, filler, CPFP child, batch REGISTER and
  gift REGISTER. vsize is ceil(weight / 4). A Builder is refused on any chain but regtest.
- `CODES`: every refusal code and its exit code.

W3-3b-3b adds (unit note `docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-12_item3w-w33b3b.md`; the
driver does not call any of it before W3-3b-4):

- `plant_plan`: the 19 plants of 045b :1537-1554 as data: gates, heights, owners, labels, BEATs and the
  transactions of each B_j, built with the Builder so that each package's V is measured (ceil(weight / 4)).
- `events` / `event_rows` / `replay_events`: the client of the worker's `EVENTS` command (W3-3b-2), with the
  prestate-height check before each request (A #843 issuecomment-6838435138, For A 1), the row checks and the
  chunking of `claude_track_ardr_campaign.Chain.flush`.
- `classify` / `wgates`: each birth block into pkg_g and the other transactions (045b :1323-1329), with the
  CURRENT spends taken from the EVENTS rows, never from a running state rebuilt here; the W-row gate list.
- `wbirths`: EVENTS into the W-row births file (`h0` 1000, H_e 12,000, the chain to H_e + 5).
- `d2_2_inputs` / `d2_2_step`: the unchanged D2-2 tool's three inputs (gate 0 `project` true) and the (K)
  pre-count of its `by_key` set, refused above 100,000 before D2-2 runs.

W3-3b-5 (unit note `docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-26_item3w-w33b5.md`; ARDR_RUN_V1 "ITEM3W
gate 0 (W3-3b-5)") builds gate 0 by D3-1a's path: `plan_run`'s `gate0`, and `item3w_run` with the L0 seat and item 3's
`BeatSeat` (given by l0's `item3w_l0_run`; this module never imports item 3, which imports it).

Exit codes (AGENTS.md section 12): 0 done, 2 validation failure, 4 internal error, 6 release-policy refusal (a
chain other than regtest; optimized Python). Stdlib only. No private key, seed or keyed descriptor anywhere.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import NamedTuple

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
# The driver's OP_TRUE script, payout script and encoders, read at import time (LEAF_SCRIPT, LEAF_HASH, PAYOUT).
# So the driver must import this module late, inside the function that needs it, as it imports item2 and item4:
# a top-level import of this module in the driver meets a partially initialised driver here (unit note section 6).
import claude_track_ardr_driver as D  # noqa: E402

# Every code this module raises, with its exit code (AGENTS.md section 12). W3-3b-4 copies the table into
# ARDR_RUN_V1; a cell checks that the codes raised in this file are exactly these keys.
CODES = {
    'ITEM3W_LABEL': 2,              # not a label of the grammar below
    'ITEM3W_NUMS_TRIES': 4,         # all 256 counters failed (probability about 2^-256)
    'ITEM3W_TAPTWEAK_RANGE': 4,     # t >= N, or Q at infinity (BIP341 taproot_tweak_pubkey; about 2^-128)
    'ITEM3W_NOT_REGTEST': 6,        # a Builder or the command on a chain other than regtest
    'ITEM3W_DEP': 2,                # a deployment id that is not 32 bytes
    'ITEM3W_TARGET': 2,             # a target gate height that is not a u64
    'ITEM3W_OUTPOINT': 2,           # a txid that is not 64 lowercase hex, a vout that is not a u32, a repeat
    'ITEM3W_VALUE': 2,              # an amount outside [DUST, MAX_MONEY] (a carrier: 0), a negative change
    'ITEM3W_TX_SHAPE': 2,           # no input, or a weight above the standard 400,000 (min_vsize above it)
    'ITEM3W_ROLE': 2,               # an Anchor of the wrong role kind, or not n = 0, for a REGISTER-shaped tx
    'ITEM3W_ANCHOR': 2,             # an Anchor tuple that is not exactly `anchor(its label)` (a forged key)
    'ITEM3W_BEAT_LABEL': 2,         # a BEAT's new Anchor is not the same Heart's next label
    'ITEM3W_UNSPENDABLE': 2,        # a BEAT that would spend a form U Anchor (no script path exists)
    'OPTIMIZED_PYTHON': 6,          # the command under `python3 -O` (the driver's code and exit)
    # W3-3b-3b (unit note 2026-11-12_item3w-w33b3b.md section 1.9).
    'ITEM3W_PLANT': 2,              # not a plant of PLANTS
    'ITEM3W_EVENTS_PRESTATE': 2,    # a prestate whose as-of height (bytes 40-48) is not first - 1, or `-` off H0
    'ITEM3W_EVENTS_EMPTY': 2,       # an EVENTS request with no block
    'ITEM3W_EVENTS_BOUND': 2,       # one block whose EVENTS request would exceed the worker's 4 MiB bound
    'ITEM3W_EVENTS_FIELDS': 2,      # an answer line that is not six fields `EVENT_ROW ...`
    'ITEM3W_EVENTS_HEIGHT': 2,      # row heights not ascending, or outside the request's heights
    'ITEM3W_EVENTS_KIND': 2,        # a kind, cause, tx_index or register txid outside the W3-3b-2 mapping
    'ITEM3W_EVENTS_POSTSTATE': 2,   # no POSTSTATE last, at another height, or its state not as of that height
    'ITEM3W_BLOCK': 2,              # a block that does not parse or whose merkle root differs; a block missing
    'ITEM3W_WINNER': 2,             # a BORN row's tx_index that is not its txid in the block, or no Anchor
    'ITEM3W_CURRENT_SPEND': 2,      # a BEAT or BROKEN row's tx_index on the coinbase, the winner or no tx
    'ITEM3W_WINNER_EXCLUDED': 2,    # R_g descends from a CURRENT spend of B_g (045b leaves pkg_g without R_g)
    'ITEM3W_PREVOUT': 2,            # a prevout value that is not a satoshi amount, or a negative fee
    'ITEM3W_WBIRTHS': 2,            # a gate's Heart rows: not one BORN at its birth height, or two ENDED
    'ITEM3W_CHAIN_TIP': 2,          # the chain tip below H_e + 5 (H_e without 6 confirmations)
    'ITEM3W_D2_2_KEY_PAIRS': 2,     # the (K) pairs of D2-2's by_key set exceed 100,000 (before D2-2 runs)
    # W3-3b-4 (unit note 2026-11-25_item3w-w33b4.md section 1.6).
    # W3-3b-5 (2026-11-26): no longer from the driver: `item3w_run` with neither the L0 seat nor the TEST_ONLY hook.
    'ITEM3W_GATE0_NOT_BUILT': 3,    # gate 0 (the project REGISTER and first BEAT) is W3-3b-5's: every run, every mode
    # W3-3b-5: also L0 releasing other than rung 0 alone, or a seat's bytes not its txid (the REGISTER's, the BEAT's).
    'ITEM3W_GATE0': 2,              # gate 0 as given is not H0's one birth, or its carrier names another deployment
    'ITEM3W_MODE': 2,               # `plan_run` with a mode outside CONFIRMATORY, EXPLORATORY, PR_SMOKE
    'ITEM3W_W_POLICY_VALUES': 2,    # a W policy whose cap or V_REF is not a positive integer (the births' c*)
    'ITEM3W_W_POLICY_NOT_ASCII': 2,  # fix round 1 (P3-3): a W policy file that is not ASCII (WROWS_TOOL's text)
}


class Refusal(Exception):
    """A typed outcome: a code of `CODES` and its exit code. No input text is echoed."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code, self.exit_code = code, CODES[code]


def need(condition: bool, code: str) -> None:
    if not condition:
        raise Refusal(code)


# ---------------------------------------------------------------------------------------------------------
# secp256k1 over integers (affine points; None is the point at infinity). As BIP340's reference code, with
# the inverse by pow(x, -1, p) in place of pow(x, p - 2, p) (the same value, faster).

P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def point_add(a, b):
    """a + b, doubling when a = b."""
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0] and a[1] != b[1]:
        return None
    if a == b:
        lam = 3 * a[0] * a[0] * pow(2 * a[1], -1, P) % P
    else:
        lam = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (lam * lam - a[0] - b[0]) % P
    return x, (lam * (a[0] - x) - a[1]) % P


def point_mul(k: int, point):
    """k * point by double-and-add."""
    result = None
    for i in range(k.bit_length() - 1, -1, -1):
        result = point_add(result, result)
        if (k >> i) & 1:
            result = point_add(result, point)
    return result


def lift_x(x: int):
    """BIP340 lift_x: the point with x-coordinate x and even y, or None (x >= p, or x^3 + 7 not a square)."""
    if not 0 <= x < P:
        return None
    c = (pow(x, 3, P) + 7) % P
    y = pow(c, (P + 1) // 4, P)
    if y * y % P != c:
        return None
    return x, (y if y % 2 == 0 else P - y)


def tagged_hash(tag: str, message: bytes) -> bytes:
    """TH(t, m) = SHA-256(SHA-256(t) || SHA-256(t) || m), t ASCII (BIP340; Core 2.3 for its own tags)."""
    tag_hash = hashlib.sha256(tag.encode('ascii')).digest()
    return hashlib.sha256(tag_hash + tag_hash + message).digest()


# ---------------------------------------------------------------------------------------------------------
# Labels and the NUMS rule (the unit note section 1 states both in words).

# 045b section 14.18 table order (:1535-1554); run r of ITEM3W is the r-th plant (draft QW3B-4).
PLANTS = ('T1', 'T2', 'T3', 'T4', 'T5', 'T6A', 'T6B', 'T7', 'T8', 'T9A', 'T9B', 'T10', 'T11A', 'T11B', 'T12',
          'T13A', 'T13B', 'T14A', 'T14B')
# Role G<j>: the Heart of gate j; L<j>: the mined losing decoy in B_j; U<j>: the unmined decoy of B_j. Gate 0 is
# the project (the L0 seat's TEST_ONLY key, not a NUMS point), so j >= 1. n: 0 for the REGISTER Anchor, k for
# the k-th BEAT's new Anchor. j and n are decimal with no leading zero, at most six digits.
LABEL = re.compile(r'ITEM3W_([0-9A-Z]{2,4})_([GLU])([1-9][0-9]{0,5})_(0|[1-9][0-9]{0,5})\Z')

NUMS_TAG = b'BITAGI_CT_ITEM3W_NUMS_V1'
NUMS_TRIES = 256


class Label(NamedTuple):
    plant: str
    kind: str
    j: int
    n: int


def parse_label(label) -> Label:
    """The label's fields, or ITEM3W_LABEL."""
    match = LABEL.match(label) if type(label) is str and label.isascii() else None
    need(match is not None and match[1] in PLANTS, 'ITEM3W_LABEL')
    return Label(match[1], match[2], int(match[3]), int(match[4]))


def label(plant: str, kind: str, j: int, n: int) -> str:
    """The label of gate (or decoy) j's role `kind` and Anchor n in plant `plant`; refused unless it parses."""
    text = f'ITEM3W_{plant}_{kind}{j}_{n}'
    parse_label(text)
    return text


def nums_digest(label_text: str, k: int) -> bytes:
    """SHA-256(`BITAGI_CT_ITEM3W_NUMS_V1` || 0x00 || L || 0x00 || u32be(k))."""
    return hashlib.sha256(NUMS_TAG + b'\x00' + label_text.encode('ascii') + b'\x00' + k.to_bytes(4, 'big')).digest()


def nums_point(label_text: str) -> tuple[int, tuple[int, int]]:
    """(k, P): the first k in 0..255 whose digest, read big-endian, is a valid x (lift_x, even y)."""
    parse_label(label_text)
    for k in range(NUMS_TRIES):
        point = lift_x(int.from_bytes(nums_digest(label_text, k), 'big'))
        if point is not None:
            return k, point
    raise Refusal('ITEM3W_NUMS_TRIES')


# ---------------------------------------------------------------------------------------------------------
# Anchors: form U and form L (BIP341 with one leaf).

LEAF_VERSION = 0xc0
LEAF_SCRIPT = D.OP_TRUE_SCRIPT   # 0x51
# The one leaf's hash, which is the merkle root: TH(`TapLeaf`, 0xc0 || 0x01 || 0x51).
LEAF_HASH = tagged_hash('TapLeaf', bytes([LEAF_VERSION]) + D.varint(len(LEAF_SCRIPT)) + LEAF_SCRIPT)
ANCHOR_PREFIX = b'\x51\x20'   # Core 6.1: 0x51 0x20 <32-byte witness program>


class Anchor(NamedTuple):
    label: str
    plant: str
    kind: str
    j: int
    n: int
    k: int                    # the counter the NUMS rule took
    internal_key: bytes       # x(P)
    form: str                 # 'U' or 'L'
    tweak: int | None         # t (form L)
    output_key: bytes         # x(P) for form U, x(Q) for form L
    parity: int | None        # y(Q) mod 2 (form L)
    spk: bytes                # 0x51 0x20 || output_key
    control: bytes | None     # (0xc0 | parity) || x(P) (form L)

    @property
    def witness(self) -> tuple[bytes, bytes] | None:
        """The script-path witness stack [0x51, control block]; None for form U (it cannot be spent)."""
        return None if self.control is None else (LEAF_SCRIPT, self.control)


def form_of(fields: Label) -> str:
    """Form U for T2's `G<j>_0` (the uncontrollable REGISTER Anchors, 045b :1531); form L for every other label."""
    return 'U' if (fields.plant, fields.kind, fields.n) == ('T2', 'G', 0) else 'L'


def taproot_tweak(point) -> tuple[int, tuple[int, int]]:
    """(t, Q) for internal key `point` and the one-leaf tree: t = int(TH(`TapTweak`, x(P) || h)), Q = P + t G."""
    t = int.from_bytes(tagged_hash('TapTweak', point[0].to_bytes(32, 'big') + LEAF_HASH), 'big')
    need(t < N, 'ITEM3W_TAPTWEAK_RANGE')
    q = point_add(point, point_mul(t, G))
    need(q is not None, 'ITEM3W_TAPTWEAK_RANGE')
    return t, q


def anchor(label_text: str) -> Anchor:
    """The Anchor named by a label."""
    fields = parse_label(label_text)
    k, point = nums_point(label_text)
    internal = point[0].to_bytes(32, 'big')
    if form_of(fields) == 'U':
        return Anchor(label_text, *fields, k, internal, 'U', None, internal, None, ANCHOR_PREFIX + internal, None)
    t, q = taproot_tweak(point)
    output = q[0].to_bytes(32, 'big')
    parity = q[1] % 2
    return Anchor(label_text, *fields, k, internal, 'L', t, output, parity, ANCHOR_PREFIX + output,
                  bytes([LEAF_VERSION | parity]) + internal)


def vector(label_text: str) -> dict:
    """The label's values as the note's vectors give them (hex, big-endian): the digests of the counters that
    failed, the counter taken, P, h, t, Q, the scriptPubKey and the control block."""
    a = anchor(label_text)
    k, point = nums_point(label_text)
    form_l = a.form == 'L'
    q = taproot_tweak(point)[1] if form_l else None
    return {'label': a.label, 'failed_digests': [nums_digest(label_text, i).hex() for i in range(k)], 'k': a.k,
            'form': a.form, 'internal_key': a.internal_key.hex(), 'internal_y': point[1].to_bytes(32, 'big').hex(),
            'leaf_hash': LEAF_HASH.hex() if form_l else None,
            'tweak': a.tweak.to_bytes(32, 'big').hex() if form_l else None,
            'output_key': a.output_key.hex(), 'output_y': q[1].to_bytes(32, 'big').hex() if form_l else None,
            'parity': a.parity, 'script_pubkey': a.spk.hex(), 'control_block': a.control.hex() if form_l else None}


# ---------------------------------------------------------------------------------------------------------
# Carriers (Core 7.2, 7.3): the bytes tools/claude_track_7a.py `_carrier` accepts.

U64_MAX = 2**64 - 1
REGISTER_CODE, BEAT_CODE = b'R', b'B'


def _dep(dep) -> bytes:
    need(type(dep) is bytes and len(dep) == 32, 'ITEM3W_DEP')
    return dep


def register_carrier(dep: bytes, target: int) -> bytes:
    """0x6a 0x30 || `BITAGI` || 0x01 || `R` || dep || u64be(target): 50 bytes."""
    need(type(target) is int and 0 <= target <= U64_MAX, 'ITEM3W_TARGET')
    payload = b'BITAGI\x01' + REGISTER_CODE + _dep(dep) + target.to_bytes(8, 'big')
    return bytes([0x6a, len(payload)]) + payload


def beat_carrier(dep: bytes) -> bytes:
    """0x6a 0x28 || `BITAGI` || 0x01 || `B` || dep: 42 bytes."""
    payload = b'BITAGI\x01' + BEAT_CODE + _dep(dep)
    return bytes([0x6a, len(payload)]) + payload


# ---------------------------------------------------------------------------------------------------------
# Raw transactions. Unsigned: every funding input is P2WSH(OP_TRUE) with the witness script as its only witness
# item (the driver's `op_true_spend`), and a form L Anchor is spent by its script path. Version 2, BIP125
# sequence 0xfffffffd, locktime 0, as the driver's.

REGTEST = 'regtest'   # getblockchaininfo's `chain` on a Regtest node
PAYOUT = D.PAYOUT_SCRIPT   # P2WSH(OP_TRUE): no key exists
OP_TRUE_WITNESS = (D.OP_TRUE_SCRIPT,)
SEQUENCE = b'\xfd\xff\xff\xff'
MAX_MONEY = 21_000_000 * 100_000_000
DUST = 330   # Core's dust limit for P2WSH and P2TR outputs at the default 3 sat/vB dust relay fee
PAD_VALUE = DUST   # each pad output of a filler or batch: P2WSH(OP_TRUE), 43 vbytes
MAX_WEIGHT = 400_000   # Core's MAX_STANDARD_TX_WEIGHT
HEX64 = re.compile(r'[0-9a-f]{64}\Z')


class Built(NamedTuple):
    raw: bytes
    txid: str      # display hex
    weight: int    # 3 x stripped size + total size
    vsize: int     # ceil(weight / 4) (045b :1327: never the sigop-adjusted mempool vsize)


def require_regtest(network) -> None:
    """ITEM3W runs only on Regtest (A 6626613826 item 2): any other chain is ITEM3W_NOT_REGTEST, exit 6."""
    need(type(network) is str and network == REGTEST, 'ITEM3W_NOT_REGTEST')


def _outpoint(outpoint) -> tuple[str, int]:
    ok = (type(outpoint) is tuple and len(outpoint) == 2 and type(outpoint[0]) is str
          and HEX64.match(outpoint[0]) is not None and type(outpoint[1]) is int and 0 <= outpoint[1] <= 0xffffffff)
    need(ok, 'ITEM3W_OUTPOINT')
    return outpoint


def _sats(value) -> int:
    need(type(value) is int and 0 <= value <= MAX_MONEY, 'ITEM3W_VALUE')
    return value


def serialize(inputs: list, outputs: list) -> Built:
    """`inputs` [(outpoint, witness items)], `outputs` [(value, script)]: the segwit serialization, its txid,
    weight and vsize. A carrier (a script starting 0x6a) carries 0; every other output DUST to MAX_MONEY."""
    need(len(inputs) > 0, 'ITEM3W_TX_SHAPE')
    points = [_outpoint(point) for point, _ in inputs]
    need(len(set(points)) == len(points), 'ITEM3W_OUTPOINT')
    for value, script in outputs:
        need(type(value) is int and (value == 0 if script[:1] == b'\x6a' else DUST <= value <= MAX_MONEY),
             'ITEM3W_VALUE')
    need(len(outputs) > 0 and sum(value for value, _ in outputs) <= MAX_MONEY, 'ITEM3W_VALUE')
    body = D.varint(len(inputs)) + b''.join(bytes.fromhex(txid)[::-1] + vout.to_bytes(4, 'little') + b'\x00'
                                            + SEQUENCE for txid, vout in points)
    body += D.varint(len(outputs)) + b''.join(value.to_bytes(8, 'little') + D.varint(len(script)) + script
                                              for value, script in outputs)
    witness = b''.join(D.varint(len(items)) + b''.join(D.varint(len(item)) + item for item in items)
                       for _, items in inputs)
    version, locktime = (2).to_bytes(4, 'little'), bytes(4)
    raw = version + b'\x00\x01' + body + witness + locktime
    stripped = version + body + locktime
    weight = 3 * len(stripped) + len(raw)
    need(weight <= MAX_WEIGHT, 'ITEM3W_TX_SHAPE')
    return Built(raw, D.dsha(stripped)[::-1].hex(), weight, (weight + 3) // 4)


def fewest_pads(build, min_vsize) -> int:
    """The fewest pad outputs p with build(p).vsize >= min_vsize (vsize grows by 43 per pad, 45 past a count
    varint step)."""
    need(type(min_vsize) is int and 0 <= min_vsize <= MAX_WEIGHT // 4, 'ITEM3W_TX_SHAPE')
    pads = max(0, -(-(min_vsize - build(0).vsize) // 43))
    while pads > 0 and build(pads - 1).vsize >= min_vsize:
        pads -= 1
    while build(pads).vsize < min_vsize:
        pads += 1
    return pads


class Builder:
    """The raw builders for one deployment on one chain; refused unless the chain is regtest. `funding` is a
    list of P2WSH(OP_TRUE) outpoints (txid display hex, vout); values are satoshis."""

    def __init__(self, network, dep):
        require_regtest(network)
        self.dep = _dep(dep)

    @staticmethod
    def _funding(funding) -> list:
        return [(point, OP_TRUE_WITNESS) for point in funding]

    def _register(self, funding, anchor_: Anchor, kinds: str, anchor_value: int, target: int, rest) -> Built:
        need(type(anchor_) is Anchor and anchor_.kind in kinds and anchor_.n == 0, 'ITEM3W_ROLE')
        need(anchor_ == anchor(anchor_.label), 'ITEM3W_ANCHOR')
        outputs = [(0, register_carrier(self.dep, target)), (anchor_value, anchor_.spk)]
        return serialize(self._funding(funding), outputs + [(value, PAYOUT) for value in rest])

    def register(self, funding, anchor_: Anchor, anchor_value: int, target: int, change=()) -> Built:
        """A REGISTER (Core 12): vout[0] the REGISTER carrier, vout[1] gate j's Anchor (`G<j>_0`), then the
        change outputs (P2WSH(OP_TRUE); a linked plant's next gate spends one of them)."""
        return self._register(funding, anchor_, 'G', anchor_value, target, change)

    def decoy(self, funding, anchor_: Anchor, anchor_value: int, target: int, change=()) -> Built:
        """A REGISTER-shaped decoy (045b T6a/T6b): the REGISTER shape with a decoy's Anchor (`L<j>_0` mined
        losing, `U<j>_0` unmined)."""
        return self._register(funding, anchor_, 'LU', anchor_value, target, change)

    def gift(self, funding, anchor_: Anchor, anchor_value: int, target: int, gift_value: int, change=()) -> Built:
        """A gift REGISTER (045b T13a/T13b): a REGISTER whose vout[2] is the gift (P2WSH(OP_TRUE)) that the next
        owner's REGISTER spends; change outputs follow it."""
        return self._register(funding, anchor_, 'G', anchor_value, target, (gift_value, *change))

    def batch(self, funding, in_value: int, anchor_: Anchor, anchor_value: int, target: int, fee: int,
              min_vsize: int) -> Built:
        """A batch REGISTER (045b T12): carrier, Anchor, one change output, then the fewest pads that make its
        vsize at least `min_vsize`; it pays exactly `fee` (the change takes the rest of `in_value`)."""
        in_value, anchor_value, fee = _sats(in_value), _sats(anchor_value), _sats(fee)

        def build(pads: int, change: int = DUST) -> Built:
            return self._register(funding, anchor_, 'G', anchor_value, target, (change,) + (PAD_VALUE,) * pads)
        pads = fewest_pads(build, min_vsize)
        return build(pads, in_value - anchor_value - fee - PAD_VALUE * pads)

    def beat(self, current: Anchor, outpoint, fee_inputs, new: Anchor, new_value: int, change=()) -> Built:
        """A BEAT (Core 13): input 0 spends the CURRENT Anchor by its script path, inputs 1.. are fee inputs;
        vout[0] the BEAT carrier, vout[1] the Heart's next Anchor (same plant and role, n + 1), then change."""
        same_heart = (type(current) is Anchor and type(new) is Anchor and current.kind == 'G'
                      and (new.plant, new.kind, new.j, new.n)
                      == (current.plant, current.kind, current.j, current.n + 1))
        need(same_heart, 'ITEM3W_BEAT_LABEL')
        need(current == anchor(current.label), 'ITEM3W_ANCHOR')
        need(new == anchor(new.label), 'ITEM3W_ANCHOR')
        need(current.form == 'L', 'ITEM3W_UNSPENDABLE')
        inputs = [(outpoint, current.witness)] + self._funding(fee_inputs)
        outputs = [(0, beat_carrier(self.dep)), (new_value, new.spk)] + [(value, PAYOUT) for value in change]
        return serialize(inputs, outputs)

    def filler(self, funding, in_value: int, feerate: int, min_vsize: int) -> Built:
        """A filler (045b T14a, fixture (x)), not REGISTER-shaped: one change output and the fewest pads that make
        its vsize at least `min_vsize`, all P2WSH(OP_TRUE); its fee is exactly feerate x vsize (sat/vB)."""
        in_value, feerate = _sats(in_value), _sats(feerate)
        inputs = self._funding(funding)

        def build(pads: int, change: int = DUST) -> Built:
            return serialize(inputs, [(change, PAYOUT)] + [(PAD_VALUE, PAYOUT)] * pads)
        pads = fewest_pads(build, min_vsize)
        return build(pads, in_value - feerate * build(pads).vsize - PAD_VALUE * pads)

    def cpfp(self, parent, in_value: int, fee: int) -> Built:
        """An in-block child (045b T9a/T9b): one P2WSH(OP_TRUE) input (a REGISTER's change output) into one
        P2WSH(OP_TRUE) output, paying exactly `fee`. Its vsize does not depend on the values."""
        return serialize(self._funding([parent]), [(_sats(in_value) - _sats(fee), PAYOUT)])


# =========================================================================================================
# W3-3b-3b (unit note 2026-11-12_item3w-w33b3b.md): the plant plan, the EVENTS client, the classification into
# the W-row gate list, EVENTS into the births, the D2-2 inputs and the (K) pre-count. W3-3b-4 calls them from
# the driver's run loop; nothing calls them before that.

def _ceil(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


# ---------------------------------------------------------------------------------------------------------
# The common plan (045b :1523-1532).

H0 = 1000                  # 045b :1523 H0 = 1000; gate 0 is the project, born at H_P = H0 (:1524)
H_END = 12_000             # 045b :1523 H_end = 12,000, the evaluated height H_e of every ITEM3W run
TIP_DEPTH = 5              # the chain runs to H_end + 5, so H_end has 6 confirmations (W-DATA (i), 045b :1394)
OPEN_SPACING = 144         # 045b :1320 O_g = B_prev + 144; :1525 B_j = H0 + 144j
MAINTAIN_SPACING = 1008    # 045b :1532 "Maintained": a BEAT every 1,008 blocks after birth, to H_end
CHEAP_FEE = 600            # 045b :1527 the product floor
W_CAP = 30_000             # 045b :1336, :1528 (the W policy's `w_cost_cap_sat`)
V_REF = 213                # 045b :1338 (the W policy's `v_ref_vb`)
ANCHOR_VALUE = DUST        # every Anchor output (Core 13 sets no amount)
X_VALUE = 10_000_000       # the X funding transaction's one output: gate 1 of a linked plant (045b :1529)
FRESH_VALUE = 1_000_000    # each excluded-source output that a Heart, a decoy or a filler spends (:1530)
FEE_INPUT_VALUE = 100_000  # each BEAT's fee input, from the excluded source, confirmed outside every B_j (:1526)
BEAT_FEE = CHEAP_FEE       # below 30,000 / 213 sat/vB, so T4's BEATs keep killing the BEAT mutant (045b :1564)
LINK_MIN = 100_000         # 045b :1529 a linked REGISTER spends an output of at least 100,000 sat
FILLER_FEERATE = 10        # 045b :1553 T14: fee exactly 10 x its measured vsize (m_g = 10)
FILLER_MIN_VSIZE = 1_000   # 045b :1553 "about 1,000 vB": the fewest pads that reach 1,000 vB
BATCH_MIN_VSIZE = 2_130    # 045b :1550 T12: V >= 2,130 vB
BATCH_FEE = 30_000         # 045b :1550 T12: 30,000 sat absolute
PLAN_DEP = bytes(32)       # the plan's sizes do not depend on the deployment id; a run builds with its own

# The 19 plants of 045b :1537-1554, as (funding, gates, spacing, fee, BEATs, extra).
# funding  LINKED: owner X, wallets W0-W3 round-robin; gate 1 spends the X funding transaction (inside the
#          boundary), each later REGISTER the previous winner's change (:1529). UNLINKED: owner X, a fresh key
#          and fresh funding from the excluded source per Heart (:1530). DISTINCT: one owner per birth, fresh
#          funding. GIFT (T13): one owner per birth; R_j pays the gift that R_{j+1} spends with its own funding.
# fee      CHEAP 600. CAP F_cap(V, 0). FLOOR F_cap(V, 10) (T14b). CPFP: the REGISTER 600 with two change outputs
#          and a child of the first paying F_cap(V_R + V_child, 0) - 600 (T9). BATCH 30,000 at V >= 2,130 (T12).
# BEATs    MAINTAINED (:1532); NONE; SAME_BLOCK one BEAT in B_j, then none (T4, T5); T10; T11B.
# extra    decoys (T6), child_block 0 or 1 (T9a in B_j, T9b in B_j + 1), below_cap (T8 gate 8 at F_cap - 1),
#          gift (T13), filler (T14).
SPECS = {
    'T1': ('LINKED', 15, 144, 'CHEAP', 'MAINTAINED', {}),
    'T2': ('UNLINKED', 15, 144, 'CHEAP', 'NONE', {}),
    'T3': ('LINKED', 15, 144, 'CAP', 'MAINTAINED', {}),
    'T4': ('UNLINKED', 15, 144, 'CAP', 'SAME_BLOCK', {}),
    'T5': ('UNLINKED', 15, 144, 'CHEAP', 'SAME_BLOCK', {}),
    'T6A': ('LINKED', 15, 144, 'CHEAP', 'MAINTAINED', {'decoys': True}),
    'T6B': ('LINKED', 15, 144, 'CAP', 'MAINTAINED', {'decoys': True}),
    'T7': ('LINKED', 15, 145, 'CAP', 'MAINTAINED', {}),
    'T8': ('LINKED', 23, 144, 'CAP', 'MAINTAINED', {'below_cap': (8,)}),
    'T9A': ('LINKED', 15, 144, 'CPFP', 'MAINTAINED', {'child_block': 0}),
    'T9B': ('LINKED', 15, 144, 'CPFP', 'MAINTAINED', {'child_block': 1}),
    'T10': ('UNLINKED', 16, 144, 'CHEAP', 'T10', {}),
    'T11A': ('DISTINCT', 20, 432, 'CHEAP', 'MAINTAINED', {}),
    'T11B': ('DISTINCT', 30, 288, 'CHEAP', 'T11B', {}),
    'T12': ('LINKED', 15, 144, 'BATCH', 'MAINTAINED', {}),
    'T13A': ('GIFT', 15, 144, 'CAP', 'MAINTAINED', {'gift': 29_999}),
    'T13B': ('GIFT', 15, 144, 'CAP', 'MAINTAINED', {'gift': 30_000}),
    'T14A': ('LINKED', 15, 144, 'CAP', 'MAINTAINED', {'filler': True}),
    'T14B': ('LINKED', 15, 144, 'FLOOR', 'MAINTAINED', {'filler': True}),
}
PROJECT_OWNER, PROJECT_WALLET = 'PROJECT', 'P'


def f_cap(vsize: int, floor) -> int:
    """F_cap(V, m) = max(30,000 + ceil(m V), ceil((30,000 / 213 + m) V)), exact (045b :1528)."""
    m = Fraction(floor)
    return max(W_CAP + _ceil(m * vsize), _ceil((Fraction(W_CAP, V_REF) + m) * vsize))


def block_floor(others: list[dict]) -> Fraction:
    """m_g (045b :1330-1332): the smallest own feerate r_i such that the other transactions with r <= r_i hold at
    least half the other transactions' vsize; 0 when there are none (the W-row tool's `block_floor`)."""
    if not others:
        return Fraction(0)
    rates = sorted((Fraction(t['fee_sat'], t['vsize_vb']), t['vsize_vb']) for t in others)
    total, held = sum(vsize for _, vsize in rates), 0
    for rate, vsize in rates:
        held += vsize
        if 2 * held >= total:
            return rate
    raise AssertionError('unreachable: the last rate holds the whole vsize')


def counted_cost(opening_block: bool, fee: int, vsize: int, floor: Fraction, cap: int = W_CAP,
                 v_ref: int = V_REF) -> int:
    """c*_g (045b :1335-1337): 0 unless opening-block; else max(0, floor(min(cap; F - m V; V_REF (F / V - m)))),
    exact, floored once (the W-row tool's `counted_cost`)."""
    if not opening_block:
        return 0
    value = min(Fraction(cap), fee - floor * vsize, v_ref * (Fraction(fee, vsize) - floor))
    return max(0, value.numerator // value.denominator)


def beat_heights(rule: str, j: int, birth: int) -> list[int]:
    """Heart j's planned BEAT heights (045b :1532 and the T4, T5, T10 and T11b rows), each at or below H_end."""
    if rule == 'MAINTAINED':
        return list(range(birth + MAINTAIN_SPACING, H_END + 1, MAINTAIN_SPACING))
    offsets = {'NONE': (), 'SAME_BLOCK': (0,), 'T11B': (1000, 2000, 3000),
               'T10': (2016,) if j <= 14 else (1, 2017) if j == 15 else (2016, 4032)}[rule]
    return [birth + offset for offset in offsets if birth + offset <= H_END]


def build_tx(builder: Builder, tx: dict, outpoint) -> Built:
    """One planned transaction (a `plant_plan` entry) built with the Builder; `outpoint(source, vout)` gives
    the outpoint of each input source (a planned transaction's name, or an excluded-source funding output)."""
    points = [outpoint(source, vout) for source, vout, _ in tx['inputs']]
    in_value = sum(value for _, _, value in tx['inputs'])
    kind = tx['builder']
    if kind == 'cpfp':
        return builder.cpfp(points[0], in_value, tx['fee'])
    if kind == 'filler':
        return builder.filler(points, in_value, tx['feerate'], tx['min_vsize'])
    if kind == 'beat':
        return builder.beat(anchor(tx['spends']), points[0], points[1:], anchor(tx['label']), tx['anchor_value'],
                            change=tx['change'])
    if kind == 'batch':
        return builder.batch(points, in_value, anchor(tx['label']), tx['anchor_value'], tx['target'], tx['fee'],
                             tx['min_vsize'])
    if kind == 'gift':
        return builder.gift(points, anchor(tx['label']), tx['anchor_value'], tx['target'], tx['gift'],
                            change=tx['change'])
    return getattr(builder, kind)(points, anchor(tx['label']), tx['anchor_value'], tx['target'], change=tx['change'])


def placeholder_txid(plant: str, source: str) -> str:
    """The stand-in txid of a funding source when the plan is measured (sizes do not depend on txids)."""
    return hashlib.sha256(f'ITEM3W_PLAN:{plant}:{source}'.encode('ascii')).hexdigest()


def plant_plan(plant: str) -> dict:
    """Plant `plant` of 045b :1537-1554 as data (unit note section 1.1). Gate 0 is the project (H_P = H0, its
    REGISTER the L0 seat's, not built here); gate j >= 1 is born at B_j = H0 + spacing x j with target O_j (the
    next birth height, Core 12). Each gate lists its owner and wallet, its REGISTER Anchor label, the planned
    transactions of B_j in block order (then T9b's child of B_j + 1, and T6a's and T6b's unmined decoy with
    `height` None),
    its package and the package's measured vsize V and fee F, the block floor and c*, and its BEATs. Every
    transaction is built here with the Builder (the funding sources stand in by `placeholder_txid`), so V is
    ceil(weight / 4) of the bytes, and each fee that depends on V (F_cap) is computed from the measured V."""
    need(plant in SPECS, 'ITEM3W_PLANT')
    funding, count, spacing, fee_rule, beat_rule, extra = SPECS[plant]
    builder = Builder(REGTEST, PLAN_DEP)
    built: dict[str, Built] = {}

    def outpoint(source: str, vout: int) -> tuple[str, int]:
        return (built[source].txid if source in built else placeholder_txid(plant, source)), vout

    def make(tx: dict) -> dict:
        result = build_tx(builder, tx, outpoint)
        built[tx['name']] = result
        tx.update(vsize=result.vsize, weight=result.weight)
        return tx

    births = [H0] + [H0 + spacing * j for j in range(1, count + 1)]
    gates, link, gift_in = [], ['X', 0, X_VALUE], None
    for j in range(1, count + 1):
        birth, opening = births[j], births[j - 1] + OPEN_SPACING
        owner, wallet = ('X', f'W{(j - 1) % 4}') if funding in ('LINKED', 'UNLINKED') else (f'O{j}', f'W{j}')
        inputs = [link] if funding == 'LINKED' else [[f'FUND_R{j}', 0, FRESH_VALUE]] + ([gift_in] if gift_in else [])
        in_value = sum(value for _, _, value in inputs)
        gift = extra['gift'] if funding == 'GIFT' and j < count else None
        register = {'name': f'R{j}', 'label': label(plant, 'G', j, 0), 'height': birth, 'inputs': inputs,
                    'target': opening, 'anchor_value': ANCHOR_VALUE}
        txs, package = [register], [f'R{j}']
        floor = FILLER_FEERATE if extra.get('filler') else 0

        def r_values(fee: int, child_in: int = 0) -> dict:
            rest = in_value - ANCHOR_VALUE - fee - (gift or 0) - child_in
            return {'fee': fee, 'change': ([child_in] if child_in else []) + [rest]}
        if fee_rule == 'BATCH':
            register.update(builder='batch', fee=BATCH_FEE, min_vsize=BATCH_MIN_VSIZE)
            make(register)
            outputs = D.Tx(built[f'R{j}'].raw).outputs
            register['change'] = [outputs[2][0]]
            link_vout = 2
        else:
            register.update(builder='gift' if gift is not None else 'register', gift=gift)
            child = None
            if fee_rule == 'CPFP':
                register.update(r_values(CHEAP_FEE, DUST))
                make(register)
                child = {'name': f'CHILD{j}', 'builder': 'cpfp', 'height': birth + extra['child_block'],
                         'inputs': [[f'R{j}', 2, DUST]], 'fee': 0}
                make(child)
                child_fee = f_cap(register['vsize'] + child['vsize'], 0) - CHEAP_FEE
                child.update(fee=child_fee, inputs=[[f'R{j}', 2, child_fee + DUST]])
                register.update(r_values(CHEAP_FEE, child_fee + DUST))
                txs.append(child)
                if extra['child_block'] == 0:
                    package.append(child['name'])
            elif fee_rule in ('CAP', 'FLOOR'):
                register.update(r_values(0))
                make(register)   # V first: a size does not depend on the values
                fee = f_cap(register['vsize'], floor if fee_rule == 'FLOOR' else 0)
                register.update(r_values(fee - (1 if j in extra.get('below_cap', ()) else 0)))
            else:
                register.update(r_values(CHEAP_FEE))
            make(register)
            if child is not None:
                make(child)
            link_vout = 3 if fee_rule == 'CPFP' else 2
        if extra.get('decoys'):
            for kind, height in (('L', birth), ('U', None)):
                txs.append(make({'name': f'{kind}{j}', 'builder': 'decoy', 'label': label(plant, kind, j, 0),
                                 'height': height, 'inputs': [[f'FUND_{kind}{j}', 0, FRESH_VALUE]], 'target': opening,
                                 'anchor_value': ANCHOR_VALUE, 'fee': CHEAP_FEE,
                                 'change': [FRESH_VALUE - ANCHOR_VALUE - CHEAP_FEE]}))
        if extra.get('filler'):
            filler = make({'name': f'FILLER{j}', 'builder': 'filler', 'height': birth,
                           'inputs': [[f'FUND_FILLER{j}', 0, FRESH_VALUE]], 'feerate': FILLER_FEERATE,
                           'min_vsize': FILLER_MIN_VSIZE})
            filler['fee'] = FILLER_FEERATE * filler['vsize']
            txs.append(filler)
        in_package = [tx for tx in txs if tx['name'] in package]
        vsize, fee = sum(tx['vsize'] for tx in in_package), sum(tx['fee'] for tx in in_package)
        beats = [{'name': f'BEAT{j}_{m}', 'builder': 'beat', 'height': height, 'spends': label(plant, 'G', j, m - 1),
                  'label': label(plant, 'G', j, m),
                  'inputs': [[f'R{j}' if m == 1 else f'BEAT{j}_{m - 1}', 1, ANCHOR_VALUE],
                             [f'FUND_BEAT{j}_{m}', 0, FEE_INPUT_VALUE]],
                  'anchor_value': ANCHOR_VALUE, 'change': [FEE_INPUT_VALUE - BEAT_FEE], 'fee': BEAT_FEE}
                 for m, height in enumerate(beat_heights(beat_rule, j, birth), start=1)]
        gates.append({'gate': j, 'birth_height': birth, 'open_height': opening, 'opening_block': birth == opening,
                      'owner': owner, 'wallet': wallet, 'label': register['label'],
                      'form': form_of(parse_label(register['label'])), 'txs': txs, 'package': package,
                      'package_vsize': vsize, 'package_fee': fee, 'block_floor': floor,
                      'counted_cost': counted_cost(birth == opening, fee, vsize, Fraction(floor)), 'beats': beats})
        link = [f'R{j}', link_vout, register['change'][-1]]
        gift_in = [f'R{j}', 2, gift] if gift is not None else None
    # Every BEAT has one shape (one form L Anchor and one fee input in, carrier, Anchor and change out): one is
    # built and its size stands for all (building each would take some 25 ms per BEAT).
    first = next((beat for gate in gates for beat in gate['beats']), None)
    beat_vsize = None if first is None else make(dict(first))['vsize']
    for gate in gates:
        for beat in gate['beats']:
            beat['vsize'] = beat_vsize
    wallets = sorted({gate['wallet'] for gate in gates}, key=lambda w: int(w[1:]))
    return {'plant': plant, 'run': PLANTS.index(plant) + 1, 'h0': H0, 'h_end': H_END, 'chain_tip': H_END + TIP_DEPTH,
            'first_effective_height': H0, 'funding': funding, 'fee_rule': fee_rule, 'beat_rule': beat_rule,
            'project': {'gate': 0, 'birth_height': H0, 'open_height': H0, 'opening_block': True,
                        'owner': PROJECT_OWNER, 'wallet': PROJECT_WALLET},
            'gates': gates, 'beat_vsize': beat_vsize,
            'planted_links': [{'kind': 'ANCESTRY', 'wallets': wallets}] if funding == 'LINKED' else []}


def block_order(plan: dict, height: int) -> list[str]:
    """The planned transactions of the block at `height` in block order (the explicit list W3-3b-4's miner
    takes): each gate's own transactions planned there (its REGISTER first, then its child, its mined decoy
    and its filler), then the BEATs due there in gate order."""
    names = [tx['name'] for gate in plan['gates'] for tx in gate['txs'] if tx['height'] == height]
    return names + [beat['name'] for gate in plan['gates'] for beat in gate['beats'] if beat['height'] == height]


def cluster_truth(plan: dict, txids: dict) -> dict:
    """D2-2's ground truth for the run (CLUSTER_TRUTH_V1 without its schema; ARDR_CLUSTER_V1 section 6):
    `txids` maps a planned REGISTER-shaped transaction's name (`PROJECT`, `R<j>`, `L<j>`, `U<j>`) to the run's
    txid. Owners and wallets are the plan's; each decoy is its own unlinked wallet and owner. The planted link of
    a linked plant is its owner's ANCESTRY over its wallets (045b :1529); no other plant plants a link."""
    winners, owners = {}, {PROJECT_WALLET: PROJECT_OWNER}
    if 'PROJECT' in txids:
        winners[txids['PROJECT']] = PROJECT_WALLET
    for gate in plan['gates']:
        owners[gate['wallet']] = gate['owner']
        if f"R{gate['gate']}" in txids:
            winners[txids[f"R{gate['gate']}"]] = gate['wallet']
        for kind in 'LU':
            name = f"{kind}{gate['gate']}"
            if any(tx['name'] == name for tx in gate['txs']):
                owners[f'D{name}'] = f'DECOY_{name}'
                if name in txids:
                    winners[txids[name]] = f'D{name}'
    return {'winners': winners, 'owners': dict(sorted(owners.items())), 'planted_links': plan['planted_links']}


# ---------------------------------------------------------------------------------------------------------
# The EVENTS client (W3-3b-2 note sections 1 and 5 item 1; A #843 issuecomment-6838435138 For A 1). `worker` is
# any object with `ask(lines) -> rows` and `h0`, as `claude_track_ardr_bidders.Worker` (bidders :519-613).

EVENTS_CHUNK_BYTES = 3 * 1024 * 1024    # campaign `BIRTHS_CHUNK_BYTES` (campaign :56); a cell binds the two
WORKER_REQUEST_BYTES = 4 * 1024 * 1024  # the worker's MAX_REQUEST_BYTES (ardr_bidder_generator.rs :56)
REQUEST_HEAD_BYTES = 4096               # room for the request's other lines (its name and SEED) and the LFs
STATE_HEADER = b'BITAGIS\x01'           # a canonical state's bytes 0-8 (W3-3b-2 note 1.6)
STATE_HEADER_LEN = 92                   # its header; then 88 bytes per CURRENT record
STATE_HEX = re.compile(r'(?:[0-9a-f]{2})+\Z')
DECIMAL = re.compile(r'(0|[1-9][0-9]{0,19})\Z')
# W3-3b-2 note 1.3: each kind's causes (`-` for none). ENDED with MAX_AGE or TIMEOUT is a Stage 0 ending, the one
# row whose tx_index is `-`.
EVENT_CAUSES = {'BORN': ('-',), 'BEAT': ('-',), 'BROKEN': ('BROKEN_ONE', 'BROKEN_ALL'),
                'ENDED': ('MAX_AGE', 'TIMEOUT', 'BROKEN')}
STAGE0_CAUSES = ('MAX_AGE', 'TIMEOUT')


class Event(NamedTuple):
    height: int
    tx_index: int | None    # None for a Stage 0 ending
    kind: str               # BORN, BEAT, BROKEN, ENDED
    register_txid: str      # the Heart's REGISTER txid, display hex
    cause: str | None


def state_height(state_hex) -> int | None:
    """A canonical state's as-of height (bytes 40-48, u64 BE), or None if `state_hex` is not lowercase hex of a
    state with the `BITAGI` `S` 0x01 header (W3-3b-2 note 1.6)."""
    if not (type(state_hex) is str and len(state_hex) >= 2 * STATE_HEADER_LEN and STATE_HEX.match(state_hex)):
        return None
    raw = bytes.fromhex(state_hex)
    return int.from_bytes(raw[40:48], 'big') if raw[:8] == STATE_HEADER else None


def state_dep(state_hex: str) -> bytes:
    """The deployment id in a canonical state (bytes 8-40; W3-3b-2 note 1.6), for W3-3b-4 to compare with the
    carriers' `dep`."""
    need(state_height(state_hex) is not None, 'ITEM3W_EVENTS_POSTSTATE')
    return bytes.fromhex(state_hex)[8:40]


def check_prestate(prestate, first, h0: int) -> None:
    """Before each EVENTS request (A #843 issuecomment-6838435138 For A 1; W3-3b-2 note 1.1, 1.5): a prestate's
    as-of height is first - 1; with no prestate (`-`, None here) first is H0. The worker checks neither."""
    need(type(first) is int and first >= 1, 'ITEM3W_EVENTS_PRESTATE')
    if prestate is None:
        need(first == h0, 'ITEM3W_EVENTS_PRESTATE')
    else:
        need(state_height(prestate) == first - 1, 'ITEM3W_EVENTS_PRESTATE')


def event_rows(rows: list[list[str]], first: int, count: int) -> dict:
    """The client's checks of one EVENTS answer for heights first ... first + count - 1 (W3-3b-2 note section 5
    item 1): every line but the last is six fields `EVENT_ROW <height> <tx_index|-> <kind> <register txid>
    <cause|->` (ITEM3W_EVENTS_FIELDS); the heights ascend inside the request (ITEM3W_EVENTS_HEIGHT); the kind,
    cause and tx_index are of note 1.3 (tx_index `-` exactly for a Stage 0 ending) and the txid is 64 lowercase hex
    (ITEM3W_EVENTS_KIND); the last line is `POSTSTATE <last height> <hex>` with that state's as-of height the last
    height (ITEM3W_EVENTS_POSTSTATE)."""
    last = first + count - 1
    need(len(rows) >= 1, 'ITEM3W_EVENTS_POSTSTATE')
    out, previous = [], first
    for row in rows[:-1]:
        need(len(row) == 6 and row[0] == 'EVENT_ROW', 'ITEM3W_EVENTS_FIELDS')
        _, height_text, index_text, kind, txid, cause = row
        need(DECIMAL.match(height_text) is not None and previous <= int(height_text) <= last, 'ITEM3W_EVENTS_HEIGHT')
        need(kind in EVENT_CAUSES and cause in EVENT_CAUSES[kind] and HEX64.match(txid) is not None,
             'ITEM3W_EVENTS_KIND')
        stage0 = kind == 'ENDED' and cause in STAGE0_CAUSES
        need(index_text == '-' if stage0 else DECIMAL.match(index_text) is not None, 'ITEM3W_EVENTS_KIND')
        previous = int(height_text)
        out.append(Event(previous, None if stage0 else int(index_text), kind, txid, None if cause == '-' else cause))
    tail = rows[-1]
    need(len(tail) == 3 and tail[0] == 'POSTSTATE' and tail[1] == str(last), 'ITEM3W_EVENTS_POSTSTATE')
    need(state_height(tail[2]) == last, 'ITEM3W_EVENTS_POSTSTATE')
    return {'rows': out, 'state': tail[2]}


def events(worker, first: int, blocks_hex: list[str], prestate: str | None) -> dict:
    """One `EVENTS` request for the consecutive blocks first, first + 1, ... on `prestate` (the canonical state
    after first - 1, or None for the empty state below H0), through `worker.ask` as `Worker.births` (bidders
    :603-613). The prestate check comes before the request; the answer goes through `event_rows`. Returns the
    rows (`Event`) and the final state."""
    check_prestate(prestate, first, worker.h0)
    need(len(blocks_hex) > 0, 'ITEM3W_EVENTS_EMPTY')
    line = ['EVENTS', str(first), '-' if prestate is None else prestate, ','.join(blocks_hex)]
    need(sum(len(field) + 1 for field in line) + REQUEST_HEAD_BYTES <= WORKER_REQUEST_BYTES, 'ITEM3W_EVENTS_BOUND')
    return event_rows(worker.ask([line]), first, len(blocks_hex))


def chunks(blocks_hex: list[str]) -> list[list[str]]:
    """The requests' blocks, cut as `claude_track_ardr_campaign.Chain.flush` cuts BIRTHS (campaign :206-226): a
    block joins the chunk while the chunk's hex stays within EVENTS_CHUNK_BYTES, and a chunk holds at least one."""
    out, at = [], 0
    while at < len(blocks_hex):
        chunk, size = [], 0
        for block_hex in blocks_hex[at:]:
            if chunk and size + len(block_hex) > EVENTS_CHUNK_BYTES:
                break
            chunk.append(block_hex)
            size += len(block_hex) + 1
        out.append(chunk)
        at += len(chunk)
    return out


def replay_events(worker, first: int, blocks_hex: list[str], prestate: str | None = None) -> dict:
    """EVENTS over the consecutive blocks from `first`, chunked (`chunks`), each request on the state the one
    before returned; the prestate check runs before every request. Chained requests give the one-request answer
    (W3-3b-2 note 1.5). Returns all rows, the final state and the number of requests."""
    need(len(blocks_hex) > 0, 'ITEM3W_EVENTS_EMPTY')
    rows, state, height, calls = [], prestate, first, 0
    for chunk in chunks(blocks_hex):
        answer = events(worker, height, chunk, state)
        rows.extend(answer['rows'])
        state, height, calls = answer['state'], height + len(chunk), calls + 1
    return {'rows': rows, 'state': state, 'calls': calls}


def current_spends(rows: list[Event], height: int) -> frozenset:
    """W3-3b-2 note 1.5: the CURRENT spends of the block at `height` (the transactions that spend an Anchor
    CURRENT at their running-state position) are exactly the tx_index values of its BEAT and BROKEN rows. No
    running state is rebuilt here."""
    return frozenset(row.tx_index for row in rows if row.height == height and row.kind in ('BEAT', 'BROKEN'))


# ---------------------------------------------------------------------------------------------------------
# The classification of a birth block B_g (045b :1323-1329) and the W-row gate list (ARDR_WROWS_V1 section 2).

WGATES_SCHEMA = 'BITAGI_CT_ARDR_WGATES_V1'
WBIRTHS_SCHEMA = 'BITAGI_CT_ARDR_WBIRTHS_V1'
COST_FIELDS = frozenset({'winner', 'package_fee', 'block_floor', 'opening'})   # c* takes the cap (the W-row tool's)


class BlockTx(NamedTuple):
    index: int
    txid: str
    inputs: list      # [(prev txid display hex, vout)]
    outputs: list     # [(value, script)]
    weight: int
    vsize: int


def block_tx(index: int, tx: D.Tx) -> BlockTx:
    # vsize is ceil(weight / 4) of the bytes, never the sigop-adjusted mempool vsize (045b :1327).
    return BlockTx(index, tx.txid, tx.inputs, tx.outputs, tx.weight, (tx.weight + 3) // 4)


def _tx_end(data: bytes, at: int) -> int:
    """The end of the serialized transaction that starts at `at` (the layout the driver's `Tx` reads)."""
    reader = D.Reader(data)
    reader.at = at
    reader.take(4)
    segwit = data[reader.at:reader.at + 2] == b'\x00\x01'
    if segwit:
        reader.take(2)
    count = reader.varint()
    for _ in range(count):
        reader.take(36)
        reader.take(reader.varint())
        reader.take(4)
    for _ in range(reader.varint()):
        reader.take(8)
        reader.take(reader.varint())
    if segwit:
        for _ in range(count):
            for _ in range(reader.varint()):
                reader.take(reader.varint())
    reader.take(4)
    return reader.at


def parse_block(block_hex) -> tuple[str, list[BlockTx]]:
    """A block's hash (display hex) and its transactions, each parsed by the driver's `Tx`; the merkle root must
    be the txids' (ITEM3W_BLOCK)."""
    need(type(block_hex) is str and len(block_hex) > 160 and STATE_HEX.match(block_hex) is not None, 'ITEM3W_BLOCK')
    raw = bytes.fromhex(block_hex)
    try:
        reader = D.Reader(raw)
        reader.at = 80
        count, txs = reader.varint(), []
        at = reader.at
        while len(txs) < count and at < len(raw):
            end = _tx_end(raw, at)
            txs.append(block_tx(len(txs), D.Tx(raw[at:end])))
            at = end
    except D.Refusal:
        raise Refusal('ITEM3W_BLOCK') from None
    need(1 <= count == len(txs) and at == len(raw), 'ITEM3W_BLOCK')
    need(D.merkle_root([bytes.fromhex(tx.txid)[::-1] for tx in txs]) == raw[36:68], 'ITEM3W_BLOCK')
    return D.dsha(raw[:80])[::-1].hex(), txs


def register_shaped(tx: BlockTx, dep: bytes) -> bool:
    """045b :1329: `vout[0]` is the REGISTER carrier script of Core 7.2 for this deployment, any target."""
    script = tx.outputs[0][1]
    return len(script) == 50 and script[:42] == register_carrier(dep, 0)[:42]


def anchor_key(tx: BlockTx) -> str | None:
    """The 32-byte witness program of `vout[1]` in the Anchor form 0x51 0x20 (Core 6.1), as D2-2 reads a winner's
    key (cluster `anchor_key`)."""
    if len(tx.outputs) < 2:
        return None
    script = tx.outputs[1][1]
    return script[2:].hex() if len(script) == 34 and script[:2] == ANCHOR_PREFIX else None


def _closure(start: set, edges: list) -> set:
    found, todo = set(start), list(start)
    while todo:
        for following in edges[todo.pop()]:
            if following not in found:
                found.add(following)
                todo.append(following)
    return found


def classify(block_hex: str, winner_txid: str, winner_index: int, current: frozenset, dep: bytes, prevout) -> dict:
    """The birth block B_g into the W-row gate fields (045b :1323-1329; ARDR_WROWS_V1 section 2).

    - pkg_g: R_g (the BORN row's transaction, at `winner_index`), its ancestors inside B_g and its descendants
      inside B_g, less every CURRENT spend and its descendants. A sibling (another child of an ancestor) is
      neither an ancestor nor a descendant of R_g, so it is not in pkg_g.
    - others: every other transaction of B_g but the coinbase, pkg_g, the REGISTER-shaped ones for `dep` and the
      CURRENT spends with their descendants.
    - `current`: the tx_index values of the block's BEAT and BROKEN rows (`current_spends`).
    - `prevout(txid, vout)`: the value of an output outside the block, or None when it cannot be read (an
      output of the block's own transactions is read from the block). A None fee in pkg_g is `package_fee`
      unresolved; one among the others `block_floor` (others null); one among R_g's prevouts `link` (spends
      null). Every vsize is ceil(weight / 4)."""
    block_hash, txs = parse_block(block_hex)
    need(type(winner_index) is int and 0 < winner_index < len(txs) and txs[winner_index].txid == winner_txid,
         'ITEM3W_WINNER')
    winner = txs[winner_index]
    key = anchor_key(winner)
    need(key is not None, 'ITEM3W_WINNER')
    need(all(type(i) is int and 0 < i < len(txs) and i != winner_index for i in current), 'ITEM3W_CURRENT_SPEND')
    at = {tx.txid: tx.index for tx in txs}
    parents = [{at[txid] for txid, _ in tx.inputs if at.get(txid, tx.index) < tx.index} for tx in txs]
    children = [set() for _ in txs]
    for tx in txs:
        for parent in parents[tx.index]:
            children[parent].add(tx.index)
    excluded = _closure(set(current), children)   # the CURRENT spends and their descendants in B_g
    need(winner_index not in excluded, 'ITEM3W_WINNER_EXCLUDED')
    family = _closure({winner_index}, parents) | _closure({winner_index}, children)
    package = sorted(family - excluded)
    others = [tx.index for tx in txs[1:] if tx.index not in family and not register_shaped(tx, dep)
              and tx.index not in excluded]

    def value(txid: str, vout: int):
        if txid in at:
            outputs = txs[at[txid]].outputs
            need(vout < len(outputs), 'ITEM3W_PREVOUT')
            return outputs[vout][0]
        got = prevout(txid, vout)
        need(got is None or (type(got) is int and 0 <= got <= MAX_MONEY), 'ITEM3W_PREVOUT')
        return got

    def fee(tx: BlockTx):
        values = [value(txid, vout) for txid, vout in tx.inputs]
        if None in values:
            return None
        paid = sum(values) - sum(amount for amount, _ in tx.outputs)
        need(paid >= 0, 'ITEM3W_PREVOUT')
        return paid
    pkg = [{'txid': txs[i].txid, 'fee_sat': fee(txs[i]), 'vsize_vb': txs[i].vsize} for i in package]
    rest = [{'fee_sat': fee(txs[i]), 'vsize_vb': txs[i].vsize} for i in others]
    spends = [{'txid': txid, 'vout': vout, 'value_sat': value(txid, vout)} for txid, vout in winner.inputs]
    floor_open = any(item['fee_sat'] is None for item in rest)
    link_open = any(item['value_sat'] is None for item in spends)
    unresolved = ([name for name, flag in (('package_fee', any(item['fee_sat'] is None for item in pkg)),
                                           ('block_floor', floor_open), ('link', link_open)) if flag])
    return {'block_hash': block_hash, 'package': pkg, 'others': None if floor_open else rest, 'anchor_key': key,
            'spends': None if link_open else spends, 'unresolved': unresolved,
            'package_index': package, 'others_index': others}


def wgates(rows: list[Event], blocks: dict, dep: bytes, prevout, project_txid: str, first_effective: int = H0,
           evaluated: int = H_END) -> dict:
    """The W-row gate list (`BITAGI_CT_ARDR_WGATES_V1`, ARDR_WROWS_V1 section 2): every accepted birth (a BORN
    row) at or below H_e, in order, numbered from 0, `project` true for the project's REGISTER (gate 0 in the
    plan); each birth block (`blocks`: height -> block hex) classified with its own BEAT and BROKEN rows;
    `open_height` the previous birth, the project's included, + 144 (the first: `first_effective`). With the
    replay from H0 the previous birth is always known, so no opening is unresolved here. Returns the document and
    each gate's block hash (D2-2's `block_hash`)."""
    gates, hashes, previous = [], {}, None
    for row in rows:
        if row.kind != 'BORN' or row.height > evaluated:
            continue
        need(row.height in blocks, 'ITEM3W_BLOCK')
        got = classify(blocks[row.height], row.register_txid, row.tx_index, current_spends(rows, row.height), dep,
                       prevout)
        gate = len(gates)
        gates.append({'gate': gate, 'project': row.register_txid == project_txid, 'birth_height': row.height,
                      'open_height': first_effective if previous is None else previous + OPEN_SPACING,
                      'winner_txid': row.register_txid, 'package': got['package'], 'others': got['others'],
                      'anchor_key': got['anchor_key'], 'spends': got['spends'], 'unresolved': got['unresolved']})
        hashes[gate] = got['block_hash']
        previous = row.height
    return {'wgates': {'schema': WGATES_SCHEMA, 'first_effective_height': first_effective,
                       'evaluated_height': evaluated, 'gates': gates}, 'block_hashes': hashes}


def gate_cost(gate: dict, policy: dict) -> int:
    """c*_g of a gate whose cost fields are resolved, from the W policy's cap and V_REF (045b :1335-1337)."""
    fee = sum(item['fee_sat'] for item in gate['package'])
    vsize = sum(item['vsize_vb'] for item in gate['package'])
    return counted_cost(gate['birth_height'] == gate['open_height'], fee, vsize, block_floor(gate['others']),
                        policy['w_cost_cap_sat'], policy['v_ref_vb'])


def wbirths(wgates_doc: dict, rows: list[Event], policy: dict, h0: int = H0, chain_tip: int = H_END + TIP_DEPTH
            ) -> dict:
    """The W-row births (`BITAGI_CT_ARDR_WBIRTHS_V1`, ARDR_WROWS_V1 section 8) of the gate list's gates, from the
    EVENTS rows at or below H_e (W3-3b-2 note 1.5): `beat_heights` the Heart's BEAT rows' heights (a height
    repeats for BEATs in one block), `end_height` and `end_cause` its ENDED row, both null when there is none.
    `open_height` and `opening_block` are the gate list's, both null when `opening` is unresolved, even though the
    W-row tool's output then carries the recomputed O_g (WRW31; W3-1 note :216-217). `counted_cost_sat` is c*_g,
    null exactly where the W-row tool takes the adverse value; a gate with no winner has no history. `tip_height`
    is the 6-confirmation tip, `chain_tip` - 5 (the chain runs to H_e + 5)."""
    evaluated = wgates_doc['evaluated_height']
    need(type(chain_tip) is int and chain_tip - TIP_DEPTH >= evaluated, 'ITEM3W_CHAIN_TIP')
    hearts: dict[str, list[Event]] = {}
    for row in rows:
        if row.height <= evaluated:
            hearts.setdefault(row.register_txid, []).append(row)
    births = []
    for gate in wgates_doc['gates']:
        unresolved = set(gate['unresolved'])
        opening = 'opening' not in unresolved
        cost = None if unresolved & COST_FIELDS else gate_cost(gate, policy)
        item = {'gate': gate['gate'], 'project': gate['project'], 'birth_height': gate['birth_height'],
                'open_height': gate['open_height'] if opening else None,
                'opening_block': gate['birth_height'] == gate['open_height'] if opening else None,
                'counted_cost_sat': cost, 'beat_heights': None, 'end_height': None, 'end_cause': None,
                'unresolved': [] if cost is not None else ['cost']}
        if gate['winner_txid'] is None:
            item['unresolved'].append('history')
        else:
            heart = hearts.get(gate['winner_txid'], [])
            ended = [row for row in heart if row.kind == 'ENDED']
            need([row.height for row in heart if row.kind == 'BORN'] == [gate['birth_height']] and len(ended) <= 1,
                 'ITEM3W_WBIRTHS')
            item.update(beat_heights=sorted(row.height for row in heart if row.kind == 'BEAT'),
                        end_height=ended[0].height if ended else None, end_cause=ended[0].cause if ended else None)
        births.append(item)
    return {'schema': WBIRTHS_SCHEMA, 'h0': h0, 'evaluated_height': evaluated, 'tip_height': chain_tip - TIP_DEPTH,
            'births': births}


# ---------------------------------------------------------------------------------------------------------
# D2-2's inputs and the (K) pre-count (draft section 3 "-3b"; `find_links`, cluster :492-519).

GATES_SCHEMA = 'BITAGI_CT_ARDR_GATES_V1'
METHOD_SCHEMA = 'BITAGI_CT_ARDR_CLUSTER_METHOD_V1'
TRUTH_SCHEMA = 'BITAGI_CT_ARDR_CLUSTER_TRUTH_V1'
# The W-row tool's MAX_STRONG_LINKS (QW-1; W3-3a note section 1), which a cell binds to this value. D2-2's
# `find_links` builds one pair per two winners with one Anchor key (cluster :511-512), as the W-row tool's (K) does.
MAX_KEY_PAIRS = 100_000


def key_pairs(gates: list[dict]) -> int:
    """The (K) pairs of D2-2's `by_key` set (cluster :498, :503, :511-512): over the gates with a winner, the
    project's included, the sum over Anchor keys of n(n - 1) / 2 for the n winners holding the key."""
    holders: dict[str, int] = {}
    for gate in gates:
        if gate['winner_txid'] is not None:
            need(gate['anchor_key'] is not None, 'ITEM3W_WINNER')   # D2-2 reads every winner's key
            holders[gate['anchor_key']] = holders.get(gate['anchor_key'], 0) + 1
    return sum(n * (n - 1) // 2 for n in holders.values())


def d2_2_inputs(wgates_doc: dict, block_hashes: dict, method: dict, excluded_txids, truth: dict) -> dict:
    """The unchanged D2-2 tool's three inputs (ARDR_CLUSTER_V1 sections 2-4): GATES_V1 from the W-row gate list,
    in order, with each gate's `project` as there (gate 0, the project, true: 045b :1524; ITEM1's converter writes
    false, truth :126) and a winner's `block_hash`; METHOD_V1 from the method values (`floor_height`,
    `max_depth`, `max_window_blocks`, `thresholds`) and the run's excluded source; CLUSTER_TRUTH_V1 from
    `cluster_truth`."""
    gates = []
    for gate in wgates_doc['gates']:
        row = {'gate': gate['gate'], 'winner_txid': gate['winner_txid'], 'project': gate['project']}
        if gate['winner_txid'] is not None:
            row['block_hash'] = block_hashes[gate['gate']]
        gates.append(row)
    return {'gates': {'schema': GATES_SCHEMA, 'gates': gates},
            'method': {'schema': METHOD_SCHEMA,
                       'boundary': {'floor_height': method['floor_height'], 'excluded_txids': sorted(excluded_txids)},
                       'max_depth': method['max_depth'], 'max_window_blocks': method['max_window_blocks'],
                       'thresholds': list(method['thresholds'])},
            'cluster_truth': {'schema': TRUTH_SCHEMA, **truth}}


def d2_2_step(wgates_doc: dict, block_hashes: dict, method: dict, excluded_txids, truth: dict, run) -> dict:
    """The (K) pre-count, then D2-2. Above MAX_KEY_PAIRS the run is refused (ITEM3W_D2_2_KEY_PAIRS, exit 2) before
    D2-2 builds its pairs; otherwise `run(inputs)` runs the unchanged D2-2 tool on the three inputs (W3-3b-4: as
    `claude_track_ardr_campaign.run_cluster`, on the reader node) and its record is returned."""
    pairs = key_pairs(wgates_doc['gates'])
    need(pairs <= MAX_KEY_PAIRS, 'ITEM3W_D2_2_KEY_PAIRS')   # before D2-2 runs
    inputs = d2_2_inputs(wgates_doc, block_hashes, method, excluded_txids, truth)
    result = run(inputs)
    return {'key_pairs': pairs, 'inputs': inputs, 'd2_2': result}


# =========================================================================================================
# W3-3b-4 (unit note 2026-11-25_item3w-w33b4.md): the planner that the registration tool's planner row can call
# (A #258 issuecomment-7153989112, RB-F4-2) and the run loop that the driver's `_run_item3w` calls. The driver
# reaches the run loop only once W3-3b-5 builds gate 0 (`plan_run` refuses every mode until then, A 7153275200
# option (ii)); the cells run it with a TEST_ONLY stand-in for gate 0.

RUN_COUNT = len(PLANTS)        # 19 runs: unit run r = 0 ... 18 is plant PLANTS[r] (A 7153275200 RB-W2)
GATE0_BUILT = True             # W3-3b-5 (2026-11-26): gate 0, the project's REGISTER and first BEAT by the D3 path
# W3-3b-5 (unit note 2026-11-26_item3w-w33b5.md; B's RB5-1 ... RB5-3, #258 issuecomment-7181501242): gate 0 by D3-1a's
# path. The L0 ladder's b is 045b :1901's "`b` = 6,000 for every experiment, `H0` = 1,000" (RB5-3; P4's ITEM3W entry
# has no params); the seat is item 3's S0 (item 2's index 0). The first BEAT is item 3's (045b :1524 "as in item 3"):
# FBO W1's tips B + 1 ... B + 143 (:68-69), target B + 36 (:189), the b6000fz occurrence rate (045b :1902), with B = H0.
# item3 cannot be imported here (it imports this module; Item3Closure), so these copy item 3's FIRST_TIP, LAST_TIP,
# TARGET and FIRST_BEAT_RATE, and a cell binds the two (the unit note's deviation 2).
GATE0_B = 6000
GATE0_SEAT = 0
FIRST_BEAT_TIPS, FIRST_BEAT_TARGET, FIRST_BEAT_RATE = (1, 143), 36, 6000
OBS_BASE = 5_000_000           # ITEM3W's observation ids OBS-95000000 ... (A 7161898579; slices `observation_id`)
FAN_OUT_FEE = 100_000          # the fan-out's fee (it is never relayed: the funding block's explicit list holds it)
X_FEE = 1_000                  # the X funding transaction's fee (a linked plant)
# EXPLORATORY without a file (045b :1580, A 7153989112): the W policy draft's bytes and M3W's method values.
DRAFT_W_POLICY = {'schema': 'BITAGI_CT_ARDR_W_POLICY_V1', 'w_cost_cap_sat': W_CAP, 'w_window_gates': 15,
                  'v_ref_vb': V_REF, 'strong_link_min_value_sat': 30_000}
DRAFT_METHOD = {'floor_height': 1, 'max_depth': 24, 'max_window_blocks': 40_000, 'thresholds': [4, 15]}
WROWS_SECONDS = 3600           # the W-row tool's limit, as D2-2's CLUSTER_SECONDS
WROWS_FILES = ('wgates', 'd2_2', 'w_policy', 'wbirths')   # its four inputs as WROWS_TOOL names them (J6b)
# W3-3b-5: L0 and BEAT are gate 0's (RB5-1), in the order the run first enters them (its labels re-enter L0).
PHASES = ('SETUP', 'FUNDING', 'BLOCKS', 'L0', 'EVENTS', 'BEAT', 'WGATES', 'WBIRTHS', 'KEY_PAIRS', 'CLUSTER', 'WROWS',
          'END')


def observation_id(r: int) -> str:
    """Run r's id: `OBS-9` and OBS_BASE + r in seven digits (A #258 issuecomment-7161898579; the slices' rule)."""
    return 'OBS-%d%07d' % (D.EXPERIMENTS.index('ITEM3W') + 1, OBS_BASE + r)


def plan_run(r, mode: str) -> dict:
    """RB-F4-2: run r's plan, before any node and pure. r = 0 ... 18 names plant PLANTS[r] (the plan's `run` is
    r + 1); another r is ITEM3W_PLANT, another mode ITEM3W_MODE. Until W3-3b-5 builds gate 0 every mode is refused,
    ITEM3W_GATE0_NOT_BUILT (exit 3): no plant REGISTER is born before the project's birth at H0 (SSoT section 11.2;
    every plant targets O_j >= H0 + 144), so a run without it has no gate for D2-2 or the W-row tool.

    W3-3b-5 (2026-11-26): gate 0 is built (GATE0_BUILT). The plan adds `mode` and `gate0`: the L0 seat (S0), its b
    (GATE0_B, whose two-rung set item 2's `check_l0_set` must take, as item 3's `plan_cohort`), the run's observation id
    and the first BEAT (item 3's `first_beat`, with B = H0)."""
    import claude_track_ardr_item2 as I2   # late: the planner row's import closure follows it
    need(type(mode) is str and mode in D.MODES, 'ITEM3W_MODE')
    need(type(r) is int and 0 <= r < RUN_COUNT, 'ITEM3W_PLANT')
    plan = plant_plan(PLANTS[r])
    need(GATE0_BUILT, 'ITEM3W_GATE0_NOT_BUILT')
    I2.check_l0_set(I2.l0_ladder(GATE0_B, 0))   # gate 0's bidder: its two-rung set (FD-CT-133), as item 3's
    plan.update(mode=mode, gate0={'l0_seat': GATE0_SEAT, 'b': GATE0_B, 'observation_id': observation_id(r),
                                  'first_beat': {'window': [H0 + FIRST_BEAT_TIPS[0], H0 + FIRST_BEAT_TIPS[1]],
                                                 'target': H0 + FIRST_BEAT_TARGET, 'fee_rule': 'B6000FZ_OCCURRENCE',
                                                 'rate_sat_per_kvb': FIRST_BEAT_RATE}})
    return plan


def draft_w_policy() -> bytes:
    """The W policy draft's bytes (`tests/claude_track/ardr_item3w_w_policy_draft.json`, A's W, 131 B): sorted keys,
    no spaces, no final LF."""
    return json.dumps(DRAFT_W_POLICY, sort_keys=True, separators=(',', ':')).encode('ascii')


def compact(doc) -> bytes:
    """An input file of D2-2 or of the W-row tool: sorted keys, no spaces, one LF (D2-2's own output form)."""
    return (json.dumps(doc, sort_keys=True, separators=(',', ':')) + '\n').encode('ascii')


def w_policy_values(blob: bytes) -> dict:
    """The W policy as the births read it (c*'s cap and V_REF): ASCII bytes (WROWS_TOOL carries the file as text;
    else ITEM3W_W_POLICY_NOT_ASCII, exit 2, before any node) of a JSON object whose `w_cost_cap_sat` and `v_ref_vb`
    are positive integers, else ITEM3W_W_POLICY_VALUES (exit 2). The W-row tool checks the whole file itself."""
    need(type(blob) is bytes and blob.isascii(), 'ITEM3W_W_POLICY_NOT_ASCII')
    try:
        doc = json.loads(blob)
    except (ValueError, UnicodeDecodeError, RecursionError):
        doc = None
    need(isinstance(doc, dict) and all(type(doc.get(k)) is int and doc[k] >= 1 for k in ('w_cost_cap_sat', 'v_ref_vb')),
         'ITEM3W_W_POLICY_VALUES')
    return doc


def funding(plan: dict, coinbase: tuple[str, int], project: bool = True) -> dict:
    """The run's funding (045b :1526, :1529-1530), mined in one block before H0, so outside every B_j: one fan-out
    from the first mature coinbase (D2-2's excluded source) with one output per planned FUND_* input at its planned
    value, in plan order; for a linked plant an output that the X funding transaction (inside the boundary) spends
    into X_VALUE; one FRESH_VALUE output for gate 0; then the change. W3-3b-5 (RB5-1): gate 0 built (`project`
    False) has no FUND_PROJECT output: its REGISTER spends block 1, L0's funding."""
    sources = {source: value for gate in plan['gates'] for tx in gate['txs'] + gate['beats']
               for source, _, value in tx['inputs'] if source.startswith('FUND_')}
    if plan['funding'] == 'LINKED':
        sources['X'] = X_VALUE + X_FEE
    if project:   # W3-3b-4's TEST_ONLY gate-0 hook spends it
        sources['FUND_PROJECT'] = FRESH_VALUE
    change = coinbase[1] - sum(sources.values()) - FAN_OUT_FEE
    need(change >= DUST, 'ITEM3W_VALUE')
    fan = D.Tx(D.op_true_spend([(coinbase[0], 0)], list(sources.values()) + [change]))
    vouts = {name: vout for vout, name in enumerate(sources)}
    x = D.Tx(D.op_true_spend([(fan.txid, vouts['X'])], [X_VALUE])) if 'X' in vouts else None
    return {'fan': fan, 'x': x, 'vouts': vouts, 'values': sources}


class Listed:
    """The miner process as `D.mine` calls it: each block is the explicit list in `filler` ([{name, hex}])."""

    def __init__(self, miner):
        self.miner, self.filler = miner, []

    def build_block(self) -> dict:
        return self.miner.build_listed(self.filler)


def heart_events(log, unit, answer: dict, first: int, count: int, dep: bytes) -> None:
    """One HEART_EVENTS line per EVENTS answer (J6a, the judge's `heart_events_check`): the rows as the worker wrote
    them, the POSTSTATE's height and SHA-256 and the deployment id, so the lines tile H0 ... the tip."""
    rows = [[str(e.height), '-' if e.tx_index is None else str(e.tx_index), e.kind, e.register_txid, e.cause or '-']
            for e in answer['rows']]
    log.write('HEART_EVENTS', unit, first=first, last=first + count - 1, rows=rows, poststate_height=first + count - 1,
              poststate_sha256=hashlib.sha256(bytes.fromhex(answer['state'])).hexdigest(), state_dep=dep.hex())


def tool_record(tool: Path, code: int, stdout: bytes, output: bytes) -> dict:
    """The shared fields of CLUSTER_TOOL and WROWS_TOOL: the file run, its exit, its summary and its output."""
    try:
        summary = json.loads(stdout)
    except (ValueError, UnicodeDecodeError):
        summary = None
    try:
        text = output.decode('ascii') if output else None
    except UnicodeDecodeError:
        text = None
    return {'tool_sha256': hashlib.sha256(tool.read_bytes()).hexdigest(), 'exit': code, 'stdout': summary,
            'output': text, 'output_sha256': hashlib.sha256(output).hexdigest(), 'output_bytes': len(output)}


def run_tool(command: list, seconds: int, timeout: str, not_run: str) -> tuple[int, bytes]:
    """A tool's subprocess; past `seconds` or not started it is the missing prerequisite `timeout` or `not_run` (exit
    3, as campaign.run_cluster)."""
    import os
    import subprocess
    import claude_track_regtest_offline_export as oe
    env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    try:
        done = subprocess.run(command, capture_output=True, timeout=seconds, check=False, env=env,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise oe.Prerequisite(timeout) from None
    except OSError:
        raise oe.Prerequisite(not_run) from None
    return done.returncode, done.stdout


def cluster_command(tool: Path, reader):
    """D2-2 on the reader node, as `campaign.run_cluster` runs it: `run(folder)` gives (exit, stdout, output)."""
    def run(folder: Path) -> tuple[int, bytes, bytes]:
        out = folder / 'cluster.json'
        command = [sys.executable, str(tool), '--gates', str(folder / 'gates.json'), '--method',
                   str(folder / 'method.json'), '--truth', str(folder / 'cluster_truth.json'), '--out', str(out),
                   '--chain', 'regtest', '--bitcoin-cli', str(reader.cli), '--datadir', str(reader.datadir),
                   '--rpcport', str(reader.rpcport)]
        code, stdout = run_tool(command, 3600, 'CLUSTER_TOOL_TIMEOUT', 'CLUSTER_TOOL_NOT_RUN')
        return code, stdout, out.read_bytes() if out.is_file() else b''
    return run


def item3w_run(plan: dict, unit_run: int, topology, log, worker, work: Path, method: dict, w_policy: bytes,
               cluster_tool: Path, cluster=None, wrows_tool: Path | None = None, miner=None, gate0=None,
               observation_start: dict | None = None, l0=None, item3=None) -> dict:
    """One ITEM3W run (draft section 3 "-4"; 045b :1630): the plants from the funding on, every B_j from its explicit
    list (`block_order`) to H_end + 5; then EVENTS from H0 to the tip (each request on the POSTSTATE before, no
    prestate passed as None), the W-row gate list and births, the (K) count, D2-2 on the reader node and the W-row
    tool. Any refusal ends the run RUN_END FAILED with its code and phase (PHASES) and is raised again; the W-row
    tool's refusal (WGATES_STRONG_LINKS included) is WROWS_TOOL_FAILED <exit> and the run keeps no W row.

    `method` is {'values', 'drafted', 'sha256'}; `w_policy` the W policy file's bytes; `cluster(folder)` runs D2-2 on
    the three inputs written there (default: `cluster_command(cluster_tool, the relay)`, D3-1b's reader node).

    W3-3b-5 (2026-11-26; unit note 2026-11-26_item3w-w33b5.md; RB5-1, RB5-2): gate 0 by D3-1a's path, given `l0` (the
    L0 seat) and `item3` (the item-3 module, which l0's `item3_l0_run` alone imports: `BeatSeat`, `L0_SEAT`, the b6000fz
    lines, `require_regtest`, `stop_l0`). Block 1 is L0's funding (`l0.fund`); the fan-out spends block 2's coinbase
    and has no FUND_PROJECT; the L0 seat acts at H0 - 2 ... H0 (block H0's list is its rung 0 alone), its labels after
    EVENTS(H0); then `BeatSeat` with B = H0: its funding (block 3's coinbase) listed at H0 + 2, the BEAT at H0 + 3,
    each from the seat's own bytes. Gate 0's lines (section 22's L0 lines, GENERATED, RELEASE, the eight BEAT lines)
    carry gate 0, every other line gate null; RUN_END DONE adds section 22's L0 fields and `first_beat`. `gate0` is
    W3-3b-4's TEST_ONLY hook for its cells ({'outpoint', 'value', 'chain', 'h0'} -> the REGISTER's hex for block H0;
    never the driver's, never in CONFIRMATORY). Without either, ITEM3W_GATE0_NOT_BUILT before any node."""
    import claude_track_ardr_campaign as campaign   # late, as the driver imports this module
    built = l0 is not None and item3 is not None
    need(built != (gate0 is not None) and (built or plan.get('mode') != 'CONFIRMATORY'), 'ITEM3W_GATE0_NOT_BUILT')
    w_doc = w_policy_values(w_policy)
    unit, nodes, h0, tip = D.unit_id('ITEM3W', unit_run), topology.nodes, plan['h0'], plan['chain_tip']
    unit0 = D.unit_id('ITEM3W', unit_run, 0)   # W3-3b-5: gate 0's lines (RB5-1)
    gate0_record = {'source': 'TEST_ONLY_STAND_IN'}
    if built:   # before RUN_START, as item 3's: the b6000fz file and the plan's rate
        import claude_track_ardr_item2 as I2
        zero = plan['gate0']
        rates = item3.b6000fz_rates(D.read_input(item3.B6000FZ, D.oe.RAW_TEXT_LIMIT))
        if rates['occurrence'] != zero['first_beat']['rate_sat_per_kvb']:
            raise D.invalid('ITEM3_B6000FZ')
        check_confirmatory(plan, method, observation_start, cluster_tool, (cluster, wrows_tool, miner), l0)   # P3-1
        gate0_record = {'source': I2.l0_seat_source({'l0_seat': zero['l0_seat'], 'mode': plan['mode']}, l0),
                  'l0_seat': zero['l0_seat'], 'b': zero['b'], 'first_beat': zero['first_beat'],
                  'b6000fz_result_sha256': rates['sha256']}
    wrows_tool = wrows_tool or Path(__file__).absolute().parent / 'claude_track_ardr_wrows.py'   # after the check
    timing = {'setup_ns': 0, 'l0_ns': 0, 'beat_ns': 0, 'compare_ns': 0, 'mine_ns': 0, 'mine_blocks': 0,
              'events_ns': 0, 'events_calls': 0, 'cluster_ns': 0, 'wrows_ns': 0, 'total_ns': 0}
    t_start, state, failed, extra = D.CLOCK(), {'phase': 'SETUP'}, [], {}
    made = miner is None
    try:
        topology.start()   # before RUN_START, as the campaign (U3 decision (i)): a setup failure writes no line
        try:
            start = observation_start or {'source': 'LOCAL_EXPLORATORY', 'utc': None}
            log.write('RUN_START', unit, observation_start=start,
                      miner_policy=D.ITEM3W_MINER_POLICY, node_versions=D.ROLE_VERSIONS,
                      plant={'name': plan['plant'], 'number': plan['run']},
                      plan={'h0': h0, 'h_end': plan['h_end'], 'chain_tip': tip, 'gates': len(plan['gates']),
                            'first_effective_height': plan['first_effective_height'],
                            'sha256': hashlib.sha256(compact(plan)).hexdigest()},
                      w_policy_sha256=hashlib.sha256(w_policy).hexdigest(), method_policy_sha256=method['sha256'],
                      drafted_method_fields=method['drafted'], method_values=method['values'], gate0=gate0_record)
            # after RUN_START, as the campaign's (campaign :281, :290): its failure is a started unit, FAILED in SETUP
            miner = miner or D.MinerProcess(nodes['miner'], D.ITEM3W_MINER_POLICY)
            listed, held, last, blocks = Listed(miner), set(), [0], {}

            def mine(filler: list) -> dict:
                t0 = D.CLOCK()
                listed.filler = filler
                block = D.mine(log, unit, nodes, listed, held, last, poll=campaign.POLL_SECONDS)
                timing['mine_ns'] += D.CLOCK() - t0
                timing['mine_blocks'] += 1
                blocks[block['height']] = block['block_hex']
                state['tip'] = [block['height'], block['block_hash']]
                return block
            outputs = {}   # txid -> outputs of the transactions outside the plants (the W chain's prevouts)
            if built:   # W3-3b-5: block 1 is L0's funding (D3-1a's `l0.fund`), the Regtest interlock first
                item3.require_regtest([nodes['A'], nodes['B']])
                funded = l0.fund(log, unit0, nodes)
                blocks[1], state['tip'] = funded['block_hex'], [1, funded['block_hash']]
                coinbase = parse_block(funded['block_hex'])[1][0]   # the project REGISTER's input
                outputs[coinbase.txid] = coinbase.outputs
            setup = [mine([])]
            while max(blocks) < D.SETUP_BLOCKS:
                setup.append(mine([]))
            timing['setup_ns'] = D.CLOCK() - t_start
            state['phase'] = 'FUNDING'
            fund = funding(plan, (setup[0]['coinbase_txid'], setup[0]['coinbase_value']), project=not built)
            fan, x = fund['fan'], fund['x']
            mine([{'name': 'FAN_OUT', 'hex': fan.raw.hex()}] + ([{'name': 'X', 'hex': x.raw.hex()}] if x else []))
            log.write('ITEM3W_FUNDING', unit, height=max(blocks), excluded_txids=[fan.txid],
                      fan_out={'txid': fan.txid, 'hex': fan.raw.hex()},
                      x_funding=None if x is None else {'txid': x.txid, 'hex': x.raw.hex()},
                      sources={name: [fund['vouts'][name], value] for name, value in fund['values'].items()})
            state['phase'] = 'BLOCKS'
            while max(blocks) < h0 - (2 if built else 1):
                mine([])
            chain = nodes['miner'].call('getblockchaininfo')['chain']   # the node's own answer (-3a hand-over 4)
            if built:   # W3-3b-5 (RB5-1): item 3's gate 0, `Cohort.gate0`'s order on the explicit lists
                state['phase'] = 'L0'
                t0 = D.CLOCK()
                l0_set = l0.start(log, unit0, item3.L0_SEAT, zero['observation_id'], zero['b'], nodes)
                l0.ready(log, unit0)
                floor = mine([])   # H0 - 1
                l0.floor(floor['block_hash'], [(0, floor['t_submit_ns'])])   # rung 0 only (no t_G)
                released = I2._l0_release(log, unit0, nodes, l0, item3.L0_SEAT, {})['records']
                need([r['k'] for r in released] == [0], 'ITEM3W_GATE0')   # rung 0 alone, as item 3's
                raw = l0.got['exports'][0]['raw_tx_hex']   # the bytes L0 signed and step 8 sent (l0 `_release`)
                project = D.Tx(bytes.fromhex(raw))
                need(project.txid == released[0]['txid'], 'ITEM3W_GATE0')
                D.wait_until(lambda: project.txid in nodes['miner'].call('getrawmempool'),
                             'the transactions at the miner', D.ACCEPT_SECONDS, campaign.POLL_SECONDS)
                block0 = mine([{'name': 'PROJECT', 'hex': raw}])
            else:   # W3-3b-4's TEST_ONLY hook (its cells only)
                project = D.Tx(bytes.fromhex(gate0({'outpoint': (fan.txid, fund['vouts']['FUND_PROJECT']),
                                                    'value': FRESH_VALUE, 'chain': chain, 'h0': h0})))
                mine([{'name': 'PROJECT', 'hex': project.raw.hex()}])
            state['phase'] = 'EVENTS'
            head = events(worker, h0, [blocks[h0]], None)   # the empty state below H0: None, never '-'
            timing['events_calls'] += 1
            dep = state_dep(head['state'])
            heart_events(log, unit, head, h0, 1, dep)
            born = [row for row in head['rows'] if row.kind == 'BORN']
            need([row.register_txid for row in born] == [project.txid] and project.outputs[0][1][10:42] == dep,
                 'ITEM3W_GATE0')   # the project is H0's birth, and its carrier names the replay's deployment
            if built:
                state['phase'] = 'L0'   # the host's labels after EVENTS(H0) (RB5-1), item 3's `observe`
                ks = lambda txids: [0] if project.txid in txids else []   # noqa: E731 - L0's rung ks among `txids`
                got = l0.observe(log, unit0, in_g=ks({o['txid'] for o in block0['order']}),
                                 born=ks([row.register_txid for row in born]),
                                 next_birth=h0 + OPEN_SPACING,
                                 in_template=ks({t['txid'] for t in block0['template']['transactions']}),
                                 excluded=False)
                fields = I2.l0_fields(0, [item3.L0_SEAT], released, l0_set)   # fix round 1 (A #258 7183634879 item 4):
                extra = {**fields, 'l0_budget_counters': got['counters'],   # and the held rungs after G, as item 3's
                         'l0_charged_not_released_after_g': I2.l0_held_after_g(fields, l0_set, got['labels'])}
                timing['l0_ns'] = D.CLOCK() - t0
                state['phase'] = 'BEAT'   # RB5-2: item 3's first BEAT with B = H0
                t0 = D.CLOCK()
                seat_plan = {'H0': h0, 'observation_id': zero['observation_id'], 'first_beat': zero['first_beat'],
                             'gates': [{'height': h0}] + [{'height': g['birth_height']} for g in plan['gates']]}
                beat = item3.BeatSeat(plan=seat_plan, log=log, pair=l0.pair, relay=l0.relay, root=l0.root,
                                      descriptor=l0.descriptor, heart=project.txid, cargo=l0.cargo,
                                      offline_env=l0.offline_env, host_env=l0.online, secrets_=l0.secrets,
                                      send_user=l0.send, rates=rates, unit=unit0)
                mine([])   # B + 1: no BEAT stage at W0
                beat.fund((setup[1]['coinbase_txid'], 0, setup[1]['coinbase_value']),
                          lambda txids: mine([{'name': 'BEAT_FUNDING', 'hex': beat.raws[t]} for t in txids]))
                l0.observe_turn(log, unit0, 'set_observe')   # the host's store at C (D3-1a's order)
                beat.charge(0)
                beat.sign()
                sent = beat.send()['txid']
                need(D.Tx(bytes.fromhex(beat.raws[sent])).txid == sent, 'ITEM3W_GATE0')
                listing, done = [{'name': 'BEAT0_1', 'hex': beat.raws[sent]}], {'done': False}
                while not done['done']:   # the BEAT in the next block's list (H0 + 3), then empty blocks to h + 5
                    mine(listing)
                    listing, done = [], beat.observe()
                extra['first_beat'] = {'txid': done['txid'], 'height': done['included_height']}
                timing['beat_ns'], timing['compare_ns'] = D.CLOCK() - t0, beat.compare_ns
            state['phase'] = 'BLOCKS'
            builder, built_txs = Builder(chain, dep), {}

            def outpoint(source: str, vout: int) -> tuple[str, int]:
                if source in built_txs:
                    return built_txs[source].txid, vout
                return (x.txid, 0) if source == 'X' else (fan.txid, fund['vouts'][source])
            by_height, unmined = {}, {}
            for gate in plan['gates']:
                for tx in gate['txs'] + gate['beats']:
                    built_txs[tx['name']] = build_tx(builder, tx, outpoint)
                    if tx['height'] is None:
                        unmined.setdefault(gate['birth_height'], []).append(tx['name'])
            heights = {tx['height'] for gate in plan['gates'] for tx in gate['txs'] + gate['beats']
                       if tx['height'] is not None}
            by_height.update({height: block_order(plan, height) for height in heights})
            for height in range(max(blocks) + 1, tip + 1):   # W3-3b-5: from h + 5 (no plant height below B_1)
                for name in unmined.get(height, []):   # T6's U_j: in the miner's mempool just before B_j, in no list
                    raw = built_txs[name].raw.hex()
                    answer = nodes['relay'].rpc('sendrawtransaction', raw)
                    log.write('PUBLIC_SENT', unit, node='relay', txid=built_txs[name].txid, hex=raw, answer=answer,
                              name=name)
                    campaign.wait_named(lambda: built_txs[name].txid in nodes['miner'].call('getrawmempool'),
                                        'the unmined decoy at the miner', 'DECOY_NOT_AT_MINER')
                mine([{'name': name, 'hex': built_txs[name].raw.hex()} for name in by_height.get(height, [])])
            state['phase'] = 'EVENTS'
            rows, at, prestate = list(head['rows']), h0 + 1, head['state']
            for chunk in chunks([blocks[height] for height in range(h0 + 1, tip + 1)]):
                t0 = D.CLOCK()
                answer = events(worker, at, chunk, prestate)
                timing['events_ns'] += D.CLOCK() - t0
                timing['events_calls'] += 1
                heart_events(log, unit, answer, at, len(chunk), dep)
                rows.extend(answer['rows'])
                at, prestate = at + len(chunk), answer['state']
            state['phase'] = 'WGATES'
            outputs.update({tx.txid: tx.outputs for tx in (fan, x, project) if tx is not None})
            outputs.update({b.txid: D.Tx(b.raw).outputs for b in built_txs.values()})

            def prevout(txid: str, vout: int):
                return outputs[txid][vout][0] if txid in outputs and vout < len(outputs[txid]) else None
            got = wgates(rows, blocks, dep, prevout, project.txid, plan['first_effective_height'], plan['h_end'])
            state['phase'] = 'WBIRTHS'
            births = wbirths(got['wgates'], rows, w_doc, h0, tip)
            state['phase'] = 'KEY_PAIRS'
            folder = work / 'cluster'
            folder.mkdir(mode=0o700)

            def run_d2_2(inputs: dict) -> bytes:
                state['phase'] = 'CLUSTER'
                t0 = D.CLOCK()
                texts = {name: compact(inputs[name]) for name in ('cluster_truth', 'gates', 'method')}
                for name, data in texts.items():
                    (folder / f'{name}.json').write_bytes(data)
                code, stdout, output = (cluster or cluster_command(cluster_tool, nodes['relay']))(folder)
                timing['cluster_ns'] = D.CLOCK() - t0
                record = tool_record(cluster_tool, code, stdout, output)
                log.write('CLUSTER_TOOL', unit, prefix=False, gates=[g['gate'] for g in inputs['gates']['gates']],
                          **record, key_pairs=key_pairs(got['wgates']['gates']), truth=inputs['cluster_truth'],
                          inputs={name: data.decode('ascii') for name, data in texts.items()},
                          inputs_sha256={name: hashlib.sha256(data).hexdigest() for name, data in texts.items()},
                          drafted_method_fields=method['drafted'])
                if code != 0 or not output:
                    raise D.Refusal(f'CLUSTER_TOOL_FAILED {code}', campaign.cluster_exit(code))
                if record['output'] is None:
                    raise D.invalid('CLUSTER_OUTPUT_NOT_ASCII')
                return output
            names = {'PROJECT': project.txid, **{name: b.txid for name, b in built_txs.items()}}
            step = d2_2_step(got['wgates'], got['block_hashes'], method['values'], [fan.txid],
                             cluster_truth(plan, names), run_d2_2)
            state['phase'] = 'WROWS'
            t0 = D.CLOCK()
            files = dict(zip(WROWS_FILES, (compact(got['wgates']), step['d2_2'], w_policy, compact(births))))
            wfolder = work / 'wrows'
            wfolder.mkdir(mode=0o700)
            for name, data in files.items():
                (wfolder / f'{name}.json').write_bytes(data)
            code, stdout = run_tool([sys.executable, str(wrows_tool), '--gates', str(wfolder / 'wgates.json'),
                                     '--d2-2', str(wfolder / 'd2_2.json'), '--w-policy', str(wfolder / 'w_policy.json'),
                                     '--births', str(wfolder / 'wbirths.json'), '--out', str(wfolder / 'wrows.json')],
                                    WROWS_SECONDS, 'WROWS_TOOL_TIMEOUT', 'WROWS_TOOL_NOT_RUN')
            output = (wfolder / 'wrows.json').read_bytes() if code == 0 and (wfolder / 'wrows.json').is_file() else b''
            timing['wrows_ns'] = D.CLOCK() - t0
            record = tool_record(wrows_tool, code, stdout, output)
            log.write('WROWS_TOOL', unit, **record, inputs={name: data.decode('ascii') for name, data in files.items()},
                      inputs_sha256={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
            if code != 0 or not output:   # WGATES_STRONG_LINKS (exit 2) included: no W row is kept
                raise D.Refusal(f'WROWS_TOOL_FAILED {code}', campaign.cluster_exit(code))
            if record['output'] is None:   # fix round 1 (P3-3): as CLUSTER_OUTPUT_NOT_ASCII
                raise D.invalid('WROWS_OUTPUT_NOT_ASCII')
            state['phase'] = 'END'
            timing['total_ns'] = D.CLOCK() - t_start
            summary = {'plant': plan['plant'], 'gates': len(got['wgates']['gates']), 'key_pairs': step['key_pairs'],
                       'tip': state['tip'], 'wrows': record['stdout'], **extra}   # W3-3b-5: ARDR_RUN_V1 :1983's
            log.write('RUN_END', unit, status='DONE', timing=timing, **summary)
            return {**summary, 'timing': timing}
        except BaseException as error:
            failed.append(error)
            if isinstance(error, Exception):
                try:
                    log.write('RUN_END', unit, status='FAILED', code=campaign.failure_code(error),
                              phase=state['phase'], timing=timing)
                except Exception:   # noqa: BLE001 - the first error is the one raised
                    pass
            raise
    finally:
        try:
            if built:   # W3-3b-5: the L0 seat's thread first, a stop failure never the run's own (item 3's)
                item3.stop_l0(l0, log, unit0, failed)
        finally:
            if made and miner is not None:
                miner.stop()
            topology.stop()


def check_confirmatory(plan: dict, method: dict, observation_start: dict | None, cluster_tool, seams: tuple = (),
                       l0=None) -> None:
    """W3-3b-5 fix round 1 (2026-11-26, review P3-1; unit note 2026-11-26_item3w-w33b5.md section 9): a CONFIRMATORY
    plan runs only with what the driver's `_run_item3w` gives, as item 3's `check_confirmatory`: the method policy file
    read (its SHA-256 known), the job's `observation_start` (`--started-at`; STARTED_AT_MISSING in the driver), the
    tree's D2-2 (`campaign.CLUSTER_TOOL`; CLUSTER_TOOL_IN_CONFIRMATORY in the driver), no test seam (`item3w_run`'s
    `cluster`, `wrows_tool` and `miner`; l0's `item3w_l0_run`'s `clock`) and, in `item3w_run`, the L0 seat built with
    the registered policy's values (`registered` True; `item3w_l0_run` builds it so only with them, else
    L0_CONFIRMATORY_OUTSIDE_DRIVER). Otherwise ITEM3_CONFIRMATORY_OUTSIDE_DRIVER (exit 6; item 3's code, as no ITEM3W
    code fits) before any node, worker or output: RUN_START's `gate0.source` REGISTERED_POLICY needs a registered seat.
    Outside CONFIRMATORY nothing is checked."""
    import claude_track_ardr_campaign as campaign   # late, as in `item3w_run`
    if plan.get('mode') == 'CONFIRMATORY' and (
            type(method) is not dict or method.get('sha256') is None or observation_start is None
            or any(seam is not None for seam in seams) or Path(cluster_tool) != campaign.CLUSTER_TOOL
            or l0 is not None and getattr(l0, 'registered', False) is not True):
        raise D.Refusal('ITEM3_CONFIRMATORY_OUTSIDE_DRIVER', D.EXIT_REFUSAL)


# ---------------------------------------------------------------------------------------------------------
# Command line: `vector --network regtest --label L` prints the label's vector as one JSON line.

def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = top.add_subparsers(dest='command', required=True)
    v = sub.add_parser('vector', help="one label's NUMS point and Anchor")
    v.add_argument('--network', required=True, help='the chain; anything but regtest is refused')
    v.add_argument('--label', required=True)
    return top


def main(argv: list[str] | None = None) -> int:
    if not __debug__:
        print(json.dumps({'result': 'FAIL', 'code': 'OPTIMIZED_PYTHON', 'exit': CODES['OPTIMIZED_PYTHON']}))
        return CODES['OPTIMIZED_PYTHON']
    args = parser().parse_args(argv)
    try:
        require_regtest(args.network)
        summary = vector(args.label)
    except Refusal as refusal:
        print(json.dumps({'result': 'FAIL', 'code': refusal.code, 'exit': refusal.exit_code}, sort_keys=True))
        return refusal.exit_code
    print(json.dumps({'result': 'DONE', **summary, 'exit': 0}, sort_keys=True))
    return 0


if __name__ == '__main__':
    import claude_track_exit
    claude_track_exit.run(main)
