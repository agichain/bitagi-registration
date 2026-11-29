#!/usr/bin/env python3
"""CT-P5-001 D3-2: the NC-HC05 cell runner (the project's first BEAT refused, re-broadcast, censored and replaced).

Class T Regtest development evidence only; never mainnet, never S17-PREP, no ARDR verdict (FD-CT-67); EXPLORATORY
only (a registration argument is HC05_REGISTRATION). It records; the pass rule (the b6000fz lines, the 30,000-sat cap,
`max_beat_replacements`) is A's, in item 3's follow-up registration (045b :1287, its 2026-11-09 dated line). Sources:
B's D3 draft #258 issuecomment-7150622293 sections 3.6 and 4, A's answer issuecomment-7151192706 (QD3-2, QD3-6,
QD3-9), inv :95, FBO :218, the b6000fz result (:1561, :1579). Format `docs/claude-track/formats/ARDR_ITEM3_HC05_V1.md`;
unit note `docs/claude-track/plans/notes/CT-P5-001_DRIVER_EN/2026-11-25_item3-d3-2-hc05.md`.

It imports the driver, the item-3 module, item 4 (`mine4`), the L0 module and, as a script, `claude_track_exit`; nothing
imports it, so no ARDR closure up to FU3 reaches it (reg `check_closure` :1000-1030 follows every import); FU4 pins and
roots it (#962). It orders item 3's pieces: the cohort's setup and gate 0 (`Cohort`), the first BEAT's seat (`BeatSeat`,
`charge(round=k)`, one H0 - 1 comparison per `beat_sign`), the CENSOR filter `ITEM3_CENSOR_144`. No synthetic gate runs.

- REFUSAL (a): a -1 BTC `prioritisetransaction` on Node A and Node B before step 8 (oe :411-413) so both refuse the
  first broadcast at C; the delta taken back; the same signed bytes again at the next tip; the BEAT left out of
  B + 1 ... B + 144; round 1 at E = B + 144 (replacement line 0) mined at B + 145; the host stops at h + 5.
- TIMEOUT (b, a hosted job only, entry point `timeout`): the BEAT left out of B + 1 ... B + 2,017 (fix round 2: the
  draft's B + 2,016 lets round 2 in at B + 2,017), rounds 1 and 2 at E and B + 1,512, the Heart's TIMEOUT at B + 2,017.

Stdlib only. TEST_ONLY material only (the planner stand-in seed; D3-0's TEST_ONLY stage keys).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import claude_track_ardr_driver as D  # noqa: E402
import claude_track_ardr_item3 as I3  # noqa: E402
import claude_track_ardr_item4 as I4  # noqa: E402   # `mine4`: one block with its item-4 context
import claude_track_ardr_l0 as L  # noqa: E402   # the cohort's topology and L0 seat, as `item3_l0_run`

oe, Refusal, invalid = D.oe, D.Refusal, D.invalid

LABEL = 'NC_HC05_NON_CONFIRMATORY'   # on every line, beside the driver's labels
# variant: (the window's last offset from B, the replacement rounds' tips' offsets): draft 3.6. Fix round 2 (P2-1):
# TIMEOUT's window ends at B + 2,017, one block past the draft's, which would mine round 2 there (For A).
VARIANTS = {'REFUSAL': (144, (144,)), 'TIMEOUT': (2017, (144, 1512))}
SLACK = 5                      # fix round 2 (P2-2): REFUSAL waits for an outcome to E + 1 + 5 (B + 150, its h + 5)
PARAMS = {'b': 6000, 'H0': 1000, 'gates_per_run': D.ITEM3_GATES}   # P4's values (draft 3.9), EXPLORATORY here
SEED = bytes(32)               # TEST_ONLY: the registration tool's planner stand-in; item 3 draws nothing
MAX_ROUNDS = 2                 # FBO :218: at most two replacement rounds
FEE_CAP = L.BUDGET_DRAFT['max_fee_per_candidate_sat']   # 30,000 sat (045b :1899): over it a round is refused
PLAN_VSIZE = 263               # the b6000fz BEAT lines' vsize: the reserve prices every BEAT at 263 vB (045b :1889)
INJECTED = 'Refuse:AdmissionRejected'   # fix round 1: the refused first send's verdict, oe's `reject_both` (oe :380)
REGISTRATION_ARGUMENTS = ('--mode', '--policy', '--registration', '--registration-sha256')   # the driver's
# Every code this file raises, with its exit (ARDR_ITEM3_HC05_V1 section 4); the modules' own pass through unchanged.
CODES = {
    'HC05_REGISTRATION': 2, 'HC05_VARIANT': 2, 'HC05_ROUND_LIMIT': 2, 'HC05_ROUND_CAP': 2,
    'HC05_INJECTION_NOT_SEEN': 2, 'HC05_UNDO': 4, 'HC05_ROUND_PRESTATE': 2,
    'ITEM3_BEAT_ORDER': 4, 'ITEM3_BEAT_STAGE': 2, 'ITEM3_BEAT_FEE_MISMATCH': 2,   # item 3's, raised here too
    'ITEM3_BEAT_NOT_INCLUDED': 2,   # fix round 2 (P2-2): REFUSAL with no outcome past `outcome_by`
    'OUTPUT_EXISTS': 3, 'OPTIMIZED_PYTHON': 6,   # the driver's
}


def plan_hc05(variant: str, c: int = 1) -> dict:
    """The cell before any node: item 3's cohort plan c (EXPLORATORY, the TEST_ONLY seed, P4's values; its gate 0 and
    first BEAT only), the variant (HC05_VARIANT otherwise), the window the miner leaves the BEAT out of, the
    replacement rounds' tips and REFUSAL's last tip for the host's outcome (`outcome_by`; fix round 2, P2-2)."""
    if variant not in VARIANTS:
        raise invalid('HC05_VARIANT')
    cohort = I3.plan_cohort(c, SEED, PARAMS, 'EXPLORATORY')
    b, (last, tips) = cohort['H0'], VARIANTS[variant]
    return {'variant': variant, 'cohort': cohort, 'censor': {'first': b + 1, 'last': b + last},
            'rounds': [b + t for t in tips], 'outcome_by': b + tips[-1] + 1 + SLACK if variant == 'REFUSAL' else None,
            'max_rounds': MAX_ROUNDS, 'fee_cap_sat': FEE_CAP, 'plan_vsize': PLAN_VSIZE}


def plan_round(rates: dict, k: int) -> dict:
    """Replacement round k (1 ... MAX_ROUNDS, else HC05_ROUND_LIMIT) before its charge: replacement line k - 1."""
    if not (type(k) is int and 1 <= k <= MAX_ROUNDS):
        raise invalid('HC05_ROUND_LIMIT')
    return line_row(rates, k, k - 1)


def line_row(rates: dict, k: int, index: int) -> dict:
    """BEAT_ROUND's fields: b6000fz replacement line `index`, its fee ceil(rate x 263 / 1000) (the line's own fee), and
    `cap_refused` when that fee is over FEE_CAP (29,719 at line 49 passes, 30,282 at line 50 does not)."""
    rate = rates['replacements'][index]
    fee = -(-rate * PLAN_VSIZE // 1000)
    return {'round': k, 'b6000fz_index': index, 'rate': rate, 'fee_sat': fee, 'vsize': PLAN_VSIZE,
            'cap_refused': fee > FEE_CAP}


def censor_context(cell: dict, height: int, heart: str) -> dict:
    """Block `height`'s ITEM3_CENSOR_144 context (`item4_filter`): a spend of gate 0's Anchor (the Heart's vout 1,
    which every BEAT round spends) is dropped, with its descendants, in its window's 144 blocks. The windows tile
    B + 1 ... the cell's `last`, the last one ending at `last` (fix round 2: TIMEOUT's from B + 1,874); above it the
    last window's context drops nothing (`censor_index` null)."""
    b, last = cell['cohort']['H0'], cell['censor']['last']
    first = b + 1 + D.CENSOR_BLOCKS * ((min(height, last) - b - 1) // D.CENSOR_BLOCKS)
    return {'kind': 'CENSOR', 'first': min(first, last - D.CENSOR_BLOCKS + 1), 'txids': [], 'outpoints': [[heart, 1]]}


def mined(cell: dict, seat: 'Hc05Seat', block: dict) -> None:
    """The BEAT's inclusion from the block's own order (a round's txid), apart from the host's replay (inv :95): at or
    below the window's last HC05_INJECTION_NOT_SEEN; above it the first such block is `seat.mined`."""
    hits = [o['txid'] for o in block['order'] if o['txid'] in {r['txid'] for r in seat.rounds}]
    if hits and block['height'] <= cell['censor']['last']:
        raise invalid('HC05_INJECTION_NOT_SEEN')
    if hits and seat.mined is None:
        seat.mined = {'txid': hits[0], 'height': block['height'], 'block_hash': block['block_hash']}


class Hc05Seat(I3.BeatSeat):
    """Item 3's first-BEAT seat with the cell's steps (`cell`: `plan_hc05`'s plan): each host run's lines and each
    round's signed bytes kept (`_turn`), one H0 - 1 comparison per round's `beat_sign` (`_host`), the variants' steps
    and `observe` with the cell's window, not FBO W1's. The seat's order (`NEXT`) holds for every step: `resend`, after
    its own order check, goes back to the sign whose bytes it sends again (fix round 2)."""

    def __init__(self, cell: dict, **seat):
        super().__init__(**seat)
        self.cell, self.raws, self.host_runs, self.sends, self.planned, self.mined = cell, {}, [], [], [], None

    def _turn(self, worker, lines, env, features, package, test, phase, tip) -> dict:
        got = super()._turn(worker, lines, env, features, package, test, phase, tip)
        if worker == I3.BEAT_SIGN_WORKER:
            self.raws[self.rounds[-1]['round']] = got['raw_tx_hex']   # the bytes `inject` asks the nodes about
        elif worker == I3.BEAT_WORKER:
            self.host_runs.append(got)
        return got

    def _host(self, phase: str, tip: tuple[int, str], send: bool = False) -> dict:
        """D3-0b's LATENT row (its note section 4): each round's launch id is a candidate of its own, so its `beat_sign`
        compares its own H0 - 1 receipt once, through the seat's path; HC05_ROUND_PRESTATE otherwise, before signing."""
        before = self.prestates
        got = super()._host(phase, tip, send)
        if phase == 'beat_sign' and self.prestates != before + 1:
            raise invalid('HC05_ROUND_PRESTATE')
        return got

    def inject(self, action: str, delta: int) -> None:
        """BEAT_INJECT: `delta` on the signed txid at Node A and Node B (oe's `fee_delta`: it submits nothing), then
        each node's `testmempoolaccept` of the signed bytes: after APPLY both refuse (HC05_INJECTION_NOT_SEEN), after
        UNDO both admit (HC05_UNDO, exit 4, also for a failed node call)."""
        tip, txid, raw = self._tip(), self.signed['txid'], self.raws[self.rounds[-1]['round']]
        try:
            for node in self.pair.both():
                self.pair.fee_delta(node, txid, delta)
            answers = {node.label: node.rpc('testmempoolaccept', [raw])[0] for node in self.pair.both()}
        except (oe.Prerequisite, oe.Mismatch):
            if action == 'UNDO':
                raise Refusal('HC05_UNDO', D.EXIT_INTERNAL) from None
            raise
        nodes = {label: {'allowed': a.get('allowed'), 'reject_reason': a.get('reject-reason')}
                 for label, a in answers.items()}
        self._write('BEAT_INJECT', attempt_id=self.attempt, variant=self.cell['variant'], action=action, txid=txid,
                    nodes=nodes, delta=delta, tip=tip[0])
        if any(a['allowed'] is not (action == 'UNDO') for a in nodes.values()):
            raise Refusal('HC05_UNDO', D.EXIT_INTERNAL) if action == 'UNDO' else invalid('HC05_INJECTION_NOT_SEEN')

    def send_refused(self) -> dict:
        """The first broadcast under the APPLY delta (the seat's `send` step): the host's `beat_send` at C, read from
        its last run's lines when the seat refuses its end (a refusal is no send verdict, `PHASE_VERDICTS`). Both nodes
        refuse: no hand-off, no send verdict, the BEAT in neither mempool (HC05_INJECTION_NOT_SEEN otherwise). Fix
        round 1: only INJECTED is the injection's refusal; any other is the seat's ITEM3_BEAT_STAGE HOST_SEND."""
        self._step('send')
        tip, runs = self._tip(), len(self.host_runs)
        try:
            got = self._host('beat_send', tip, send=True)
        except Refusal as refusal:
            got = self.host_runs[-1] if len(self.host_runs) > runs else {}
            keys = ('phase', 'round', 'tip_height', 'done', 'replay_receipt', 'prestate_receipt', 'verdict')
            if refusal.code != 'ITEM3_BEAT_STAGE HOST_SEND' or [got.get(k) for k in keys] \
                    != ['beat_send', str(self.rounds[-1]['round']), str(tip[0]), 'yes', '-', '-', INJECTED]:
                raise
        nodes = self._admission(tip, got)
        if got['verdict'] in I3.PHASE_VERDICTS['beat_send'] or got['hand_offs'] != '0' or any(nodes.values()):
            raise invalid('HC05_INJECTION_NOT_SEEN')   # the first broadcast went out
        self.last = 'send'
        return self.sends[-1]

    def resend(self) -> dict:
        """The re-broadcast (045b :1167, :1713): after an observe turn at a later tip (the host's store there), the
        host's `beat_send` of the same round with no new charge or signature. Fix round 2 (P2-3): it is the seat's own
        `send` with every check of it (item3 `BeatSeat.send`): one hand-off of BEAT_SIGNED's bytes, Accepted/Accepted, both
        nodes holding it (ITEM3_BEAT_STAGE HOST_SEND), each node's fee and vsize the computed ones and the signed vsize
        the charged one (ITEM3_BEAT_FEE_MISMATCH)."""
        tip = self._tip()
        if self.ended is not None or self.last != 'observe' or not self.sends or self.sends[-1]['hand_offs'] != '0' \
                or tip[0] <= self.sends[-1]['tip']:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)
        self.last = 'sign'   # the same signed bytes: the seat's `send` follows their sign
        return self.send()

    def replace_round(self, row: dict) -> dict:
        """Replacement round row['round'] at this tip (`plan_round`'s row): BEAT_ROUND first, HC05_ROUND_CAP before any
        charge when its fee is over the cap; then the seat's charge, whose b6000fz line must be the plan's
        (ITEM3_BEAT_FEE_MISMATCH otherwise), its sign (its own H0 - 1 comparison) and its send."""
        self._write('BEAT_ROUND', attempt_id=self.attempt, **row)
        self.planned.append(row)
        if row['cap_refused']:
            raise invalid('HC05_ROUND_CAP')
        charged = self.charge(row['round'])
        line = {'role': 'REPLACEMENT', 'index': row['b6000fz_index'], 'rate_sat_per_kvb': row['rate']}
        if charged['b6000fz'] != line:
            raise invalid('ITEM3_BEAT_FEE_MISMATCH')
        self.sign()
        return self.send()

    def observe(self) -> dict:
        """One `beat_observe` turn: BeatAccepted@h above the window's last (HC05_INJECTION_NOT_SEEN at or below it),
        then turns to h + 5 with the outcome kept and the tip's confirmations (ITEM3_BEAT_STAGE HOST_OBSERVE otherwise);
        any other outcome, or none by the Heart's TIMEOUT height B + 2,017, ends the BEAT there (`_end`). Fix round 2
        (P2-2): REFUSAL with no outcome past `outcome_by` (E + 1 + 5) is ITEM3_BEAT_NOT_INCLUDED."""
        self._step('observe')
        if self.ended is not None:
            raise Refusal('ITEM3_BEAT_ORDER', D.EXIT_INTERNAL)   # the host stopped
        tip = self._tip()
        got = self._host('beat_observe', tip)
        self.last = 'observe'
        accepted = I3.ACCEPTED.match(got['outcome'])
        if self.included is None and accepted is not None:
            self.included = int(accepted[1])
            if self.included <= self.cell['censor']['last']:
                raise invalid('HC05_INJECTION_NOT_SEEN')   # accepted inside the window
        elif self.included is not None and (accepted is None or int(accepted[1]) != self.included):
            raise Refusal('ITEM3_BEAT_STAGE HOST_OBSERVE', D.EXIT_VALIDATION)
        if self.included is None:
            if got['outcome'] == '-' and tip[0] < self.b + I3.TIMEOUT_BLOCKS:
                if self.cell['outcome_by'] is not None and tip[0] > self.cell['outcome_by']:
                    raise invalid('ITEM3_BEAT_NOT_INCLUDED')   # REFUSAL's bound, not ~1,870 turns to OPEN
                return {'tip': tip[0], 'included_height': None, 'done': False}
            return self._end(got, tip)
        confirmations = tip[0] - self.included + 1
        if (got['included_height'], got['confirmations']) != (str(self.included), str(confirmations)):
            raise Refusal('ITEM3_BEAT_STAGE HOST_OBSERVE', D.EXIT_VALIDATION)
        if confirmations < I3.CONFIRMATIONS:
            return {'tip': tip[0], 'included_height': self.included, 'done': False}
        return self._end(got, tip)

    def _end(self, got: dict, tip: tuple[int, str]) -> dict:
        """BEAT_LABELS and BEAT_END at the host's last turn. `status` is the host's replay only: DONE for its
        BeatAccepted@h, TIMEOUT for HeartTimedOut@<d>, OPEN for no outcome by B + 2,017, ENDED for any other; the
        block's inclusion (`mined`) is its own field, never a status (inv :95). The runner judges none of them. Fix
        round 2 (P3-2): HeartTimedOut@d only for d = B + 2,016 at a tip >= B + 2,017 (the Heart's last valid BEAT
        height, machine.rs :3674-3675); any other d or tip is ITEM3_BEAT_STAGE HOST_OBSERVE."""
        outcome, deadline = got['outcome'], self.b + I3.TIMEOUT_BLOCKS
        if outcome.startswith('HeartTimedOut@') and (outcome != f'HeartTimedOut@{deadline - 1}' or tip[0] < deadline):
            raise Refusal('ITEM3_BEAT_STAGE HOST_OBSERVE', D.EXIT_VALIDATION)
        status = 'DONE' if self.included is not None else 'TIMEOUT' if outcome.startswith('HeartTimedOut@') \
            else 'OPEN' if outcome == '-' else 'ENDED'
        self._write('BEAT_LABELS', attempt_id=self.attempt, verdict=got['verdict'], outcome=outcome,
                    included_height=self.included, confirmations=I3._int(got['confirmations']))
        self.ended = {'status': status, 'txid': self.signed['txid'], 'included_height': self.included,
                      'host_stopped_at': tip[0], 'mined': self.mined}
        self._write('BEAT_END', attempt_id=self.attempt, **self.ended)
        return {'tip': tip[0], 'done': True, **self.ended}

    def send(self) -> dict:
        """The seat's own send of a new round (its checks and BEAT_ADMISSION), recorded as a broadcast too."""
        sent = super().send()
        self._broadcast(sent['tip'], self.host_runs[-1], sent['nodes'])
        return sent

    def _admission(self, tip: tuple[int, str], got: dict) -> dict:
        """BEAT_ADMISSION of a send the cell makes itself (the seat's fields), then its broadcast record."""
        charged, nodes = self.rounds[-1], self._entries(self.signed['txid'])
        self._write('BEAT_ADMISSION', attempt_id=self.attempt, txid=self.signed['txid'], nodes=nodes,
                    submitted=got['submitted'], computed={'rule': 'CEIL_RATE_X_VSIZE', 'rate': charged['rate'],
                                                          'v': charged['vsize'], 'fee': charged['fee']})
        self._broadcast(tip, got, nodes)
        return nodes

    def _broadcast(self, tip: tuple[int, str], got: dict, nodes: dict) -> None:
        """A send's broadcast record (RUN_END `beat.sends`): its round and tip, the host's `submitted`, `hand_offs`
        and `raw_tx_sha256`, the nodes holding the BEAT; apart from any accepted BEAT."""
        self.sends.append({'round': self.rounds[-1]['round'], 'tip': tip[0], 'submitted': got['submitted'],
                           'hand_offs': got['hand_offs'], 'raw_tx_sha256': got['raw_tx_sha256'],
                           'held_by': sorted(label for label, entry in nodes.items() if entry)})

    def summary(self) -> dict:
        """RUN_END's `beat`: the sends' broadcasts, the rounds, the block's inclusion and the host's end, apart."""
        return {'sends': self.sends, 'rounds': self.planned, 'mined': self.mined, 'end': self.ended}


def beat_path(cell: dict, seat: Hc05Seat, source: tuple[str, int, int], mine, observe_turn) -> None:
    """The first BEAT in `Cohort.beat`'s order (block B + 1, the fund stage, set_observe at C, round 0's charge and
    sign), then REFUSAL's inject, refused send, undo, block, observe and resend, or TIMEOUT's send; then a block and an
    observe turn per tip until the seat ends, a replacement round at each round tip. `mine(txids=())`: one block, once
    `txids` are at the miner. Fix round 2 (P2-2): the block after each send waits for its BEAT, as item 3 waits for
    what it sends (item3 `BeatSeat.fund`, `Cohort.setup`, `Cohort.synthetic`), so E + 1 cannot take the round before."""
    mine()
    seat.fund(source, mine)
    observe_turn()
    seat.charge(0)
    seat.sign()
    if cell['variant'] == 'REFUSAL':
        seat.inject('APPLY', -oe.FEE_DELTA)
        seat.send_refused()
        seat.inject('UNDO', oe.FEE_DELTA)
        mine()
        seat.observe()
        seat.resend()
    else:
        seat.send()
    sent = [seat.signed['txid']]
    while seat.ended is None:
        mine(txids=sent)
        got, sent = seat.observe(), []
        if not got['done'] and got['tip'] in cell['rounds']:
            seat.replace_round(plan_round(seat.rates, len(seat.rounds)))
            sent = [seat.signed['txid']]


def block(run: I3.Cohort, seat: Hc05Seat, cell: dict, txids=()) -> dict:
    """One block from B + 1 on under `censor_context` through item 4's `mine4` (TEMPLATE, BLOCK, MINER_FILTER,
    BLOCK_ACCEPTED), once `txids` are at the miner, kept as the item-3 run keeps its blocks; then `mined`."""
    if txids:
        D.wait_until(lambda: set(txids) <= set(run.nodes['miner'].call('getrawmempool')),
                     'the transactions at the miner', D.ACCEPT_SECONDS, I3.I2.POLL)
    got = I4.mine4(run.log, run.unit(0), run.nodes, run.miner, run.held, run.last, run.timing,
                   context=censor_context(cell, run.top['height'] + 1, seat.heart))
    run.top, run.hexes[got['height']] = got, got['block_hex']
    mined(cell, seat, got)
    return got


def hc05_run(cell: dict, work: Path, log: D.RawLog, topology, cargo: str, l0, seat=None) -> dict:
    """The cell on a not yet started item-3 `topology` with the L0 seat `l0`: HC05_REGISTRATION for a plan that is
    not EXPLORATORY before any node; RUN_START; the nodes (ITEM3_NOT_REGTEST), the miner under ITEM3_CENSOR_144, item
    3's setup and gate 0, `beat_path`, HEART_EVENTS to the tip, RUN_END DONE. A failure is RUN_END FAILED, raised; the
    L0 seat stops before the miner and the nodes; its failure never replaces the run's (L0_STOP_FAILED, item 3's)."""
    cohort = cell['cohort']
    if cohort['mode'] != 'EXPLORATORY':
        raise invalid('HC05_REGISTRATION')
    p2p_arguments = I3.I2.check_topology(topology)
    rates = I3.b6000fz_rates(D.read_input(I3.B6000FZ, oe.RAW_TEXT_LIMIT))
    worker_dir = work / 'worker'
    worker_dir.mkdir()
    run, failed = I3.Cohort(cohort, log, None), []
    try:
        try:
            run.write('RUN_START', observation_start={'source': 'LOCAL_EXPLORATORY', 'utc': None},
                      miner_policy=D.ITEM3_CENSOR, node_versions=D.ROLE_VERSIONS, params=cohort['params'], gates=[0],
                      cohort=cohort['cohort'], cohort_kind=cohort['kind'], h0=cohort['H0'], b=cohort['b'], l0_seat=0,
                      b6000fz_result_sha256=rates['sha256'], p2p_arguments=p2p_arguments,
                      hc05={k: v for k, v in cell.items() if k != 'cohort'})
            topology.start()
            run.nodes = topology.nodes
            I3.require_regtest([run.nodes['A'], run.nodes['B']])
            run.miner = D.MinerProcess(run.nodes['miner'], D.ITEM3_CENSOR)
            run.worker = I3.B.Worker(cargo, SEED, cohort['cohort'], cohort['H0'], worker_dir)
            run.setup(l0)
            run.timing['setup_ns'] = D.CLOCK() - run.t_start
            heart = run.gate0(l0)
            run.phase, start = 'BEAT', D.CLOCK()
            beat = (seat or Hc05Seat)(cell=cell, plan=cohort, log=log, pair=l0.pair, relay=l0.relay, root=l0.root,
                                      descriptor=l0.descriptor, heart=heart, cargo=l0.cargo, offline_env=l0.offline_env,
                                      host_env=l0.online, secrets_=l0.secrets, send_user=l0.send, rates=rates)
            beat_path(cell, beat, run.source, lambda txids=(): block(run, beat, cell, txids),
                      lambda: l0.observe_turn(log, run.unit(0), 'set_observe'))
            run.timing['beat_ns'], run.timing['compare_ns'] = D.CLOCK() - start, beat.compare_ns
            run.gate = None
            if run.top['height'] > run.replayed:
                run.events(None)   # the HEART_EVENTS lines tile H0 ... the tip
            run.phase = 'END'
            run.timing['total_ns'] = D.CLOCK() - run.t_start
            summary = {'variant': cell['variant'], 'tip': run.top['height'], 'timing': dict(run.timing),
                       'beat': beat.summary()}
            run.write('RUN_END', status='DONE', **summary)
            run.ended = True
            return {'status': 'DONE', **summary}
        except BaseException as error:
            failed.append(error)
            if isinstance(error, Exception) and not run.ended:
                try:
                    run.write('RUN_END', status='FAILED', code=I3.C.failure_code(error), phase=run.phase,
                              failed_gate=run.gate, variant=cell['variant'],
                              tip=run.top['height'] if run.top else None)
                except Exception:   # noqa: BLE001 - the original error is the one reported
                    pass
            raise
    finally:
        try:
            try:
                l0.stop()   # its thread ends before the nodes stop
            except Exception as stop_error:
                if not failed:
                    raise
                try:   # fix round 4 (A's P3-3): written as `item3_run` writes it (item3 `item3_run`'s `finally`, RV-329)
                    log.write('L0_STOP_FAILED', run.unit(), code=I3.C.failure_code(stop_error),
                              failure=I3.C.failure_code(failed[0]))
                except Exception:   # noqa: BLE001 - the original error is the one reported
                    pass
                failed[0].add_note(f'L0 stop: {I3.C.failure_code(stop_error)}')
                raise failed[0]   # implicit chaining: its __context__ is the stop failure
        finally:
            if run.miner is not None:
                run.miner.stop()
            topology.stop()
            shutil.rmtree(worker_dir, ignore_errors=True)


def header() -> dict:
    """Every line's header: EXPLORATORY, no policy or registration, the driver's labels and LABEL."""
    return {**D.log_header({'mode': 'EXPLORATORY', 'evidence_status': 'EXPLORATORY', 'policy_sha256': None,
                            'registration_sha256': None}), 'labels': [*D.LABELS, LABEL]}


def hc05_l0_run(variant: str, c: int, work: Path, log_path: Path, node_a: Path, node_b: Path, cargo: str,
                offline_target: Path, online_target: Path, clock=None) -> dict:
    """The cell on fresh nodes under `work` (`item3_l0_run`'s topology and L0 seat): the plan before any node."""
    cell = plan_hc05(variant, c)
    offline_env, online_env = L.T.envs(offline_target, online_target)
    oe.check_ancestors(work)
    work = oe.private(work)
    topology = L.L0Topology(node_a, node_b, work / 'nodes')
    l0_work = oe.private(work / 'l0w')
    secrets_ = oe.run_secrets(l0_work, (topology.pair,), topology.send, topology.admin)
    secrets_ = oe.Secrets(secrets_.needles + topology.needles(), secrets_.ports + topology.ports())
    l0 = L.L0Seat(topology.pair, topology.send, l0_work, cargo, offline_env, online_env, secrets_,
                  relay=topology.nodes['relay'], clock=clock)
    log = D.RawLog(log_path, header(), topology.needles() + (str(work), str(work.resolve())))
    try:
        return hc05_run(cell, work, log, topology, cargo, l0)
    finally:
        log.close()


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    sub = top.add_subparsers(dest='variant', required=True)
    for name in ('refusal', 'timeout'):   # variant (a), the registration's cell; variant (b), the hosted job's
        p = sub.add_parser(name, allow_abbrev=False)
        p.add_argument('--run-index', type=int, default=1, help='the cohort c, 0 ... 29 (default 1)')
        p.add_argument('--node-a', required=True, type=Path, help='Core 31.1 bin dir (miner, relay, Node A)')
        p.add_argument('--node-b', required=True, type=Path, help='Core 30.3 bin dir (Node B)')
        p.add_argument('--work', required=True, type=Path, help='new directory for the nodes and the stages')
        p.add_argument('--out', required=True, type=Path, help='new raw-log file')
    return top


def main(argv: list[str] | None = None) -> int:
    if not __debug__:
        print(json.dumps({'result': 'FAIL', 'code': 'OPTIMIZED_PYTHON', 'exit': D.EXIT_REFUSAL}))
        return D.EXIT_REFUSAL
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        try:
            if any(t == f or t.startswith(f + '=') for t in argv for f in REGISTRATION_ARGUMENTS):
                raise invalid('HC05_REGISTRATION')   # before the parser and any node: EXPLORATORY only
            args = parser().parse_args(argv)
            if args.work.exists() or args.out.exists():
                raise Refusal('OUTPUT_EXISTS', D.EXIT_PREREQUISITE)
            result = hc05_l0_run(args.variant.upper(), args.run_index, args.work, args.out, args.node_a, args.node_b,
                                 os.environ.get('CARGO', 'cargo'), oe.ROOT / 'target/offline-build', oe.ROOT / 'target')
        except Refusal:
            raise
        except oe.Prerequisite as error:   # the message can hold a node's stderr or a path: codes only
            raise Refusal(D.error_code('PREREQUISITE', error), D.EXIT_PREREQUISITE) from None
        except oe.Mismatch as error:
            raise Refusal(D.error_code('MISMATCH', error), D.EXIT_VALIDATION) from None
    except Refusal as refusal:
        print(json.dumps({'result': 'FAIL', 'code': refusal.code, 'exit': refusal.exit_code}, sort_keys=True))
        return refusal.exit_code
    print(json.dumps({'result': 'DONE', 'variant': result['variant'], 'beat': result['beat']['end']['status'],
                      'exit': D.EXIT_DONE}, sort_keys=True))
    return D.EXIT_DONE


if __name__ == '__main__':
    import claude_track_exit
    claude_track_exit.run(main)
