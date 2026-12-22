//! `bitagi monitor tick` (CT-P5-004-2c-1, B3-04, Claude track): one
//! read-only observation of the two loopback nodes and, when the request
//! names them, of a context-bound replay store and one Heart, with the
//! monitor's alarm states (FBO §7.4, §7.10, §7.11; A #258
//! issuecomment-6894736990). It is one-shot: the loop, the log file, the
//! edges (alarm start and clear) and the acknowledgement are CT-P5-004-2c-2's.
//! The result is one JSON object on stdout.
//!
//! What the tick reads, and in what order:
//!
//! 1. Each node's `getblockchaininfo` (chain label, Signet challenge, tip
//!    height and hash, `mediantime`) and its block at height 0. A node on
//!    another chain label, challenge or genesis than the substrate is
//!    `CONTEXT_MISMATCH`; a node that does not answer is `UNAVAILABLE`.
//!    Both are AL-0 (a), never a refusal: the monitor keeps observing. Such
//!    a node is not read again, and nothing of it is compared (no lag, no
//!    S14 reading).
//! 2. When both nodes are `READ`, each node's block at the S14 heights
//!    (`monitor_alarms::s14_heights`: genesis, H0 − 1, H0, the lower tip
//!    and the request's `critical_heights`, those both nodes reached), then
//!    each node's tip again. A tip that moved is read again, up to
//!    [`MAX_ATTEMPTS`] in all; after that the tick reports
//!    `TIP_RACE_NOT_SETTLED` and compares nothing.
//! 3. The host's UTC wall clock, once, after the node reads; the tip age is
//!    555-a's rule over both MTPs (`monitor_alarms::tip_age`).
//! 4. With a store: the store opened read-only and its snapshot read, and
//!    the request's own checks (a store of another context, an H0 other than
//!    the store's) made first, so they never depend on the nodes. Then,
//!    unless a node is on another context, the store judged as
//!    `replay status` judges it (`store_commands::established_or_unavailable_for`,
//!    under the entry's generation);
//!    anything but SYNCED is AL-0 (a) `STORE_NOT_SYNCED`. That judge reads
//!    both nodes again, after the clock read, so its agreed tip (and the
//!    Heart position on it) can be a later tip than step 1's: the result
//!    gives the judge's tip and attempts (`store.judge_tip`) and whether it
//!    is the tip both nodes gave in step 1 (`store.same_tip_as_node_reads`).
//!    Without a store: "store 없음" (`NONE`), not a failure, and no store is
//!    opened.
//! 5. With a `heart_ref`: the Heart's record in the CURRENT index of the
//!    SYNCED state and its countdown, as `heart countdown` computes it. A
//!    Heart named but not CURRENT (or not readable) is AL-0 (a)
//!    `HEART_NAMED_NOT_CURRENT`. With no `heart_ref` the store is never
//!    asked for a Heart, and AL-1 to AL-7, the countdown, READY and the W/L
//!    window are each `HEART_NOT_CURRENT` with `heart.failure` false.
//!
//! AL-8, AL-9 and AL-10 are `NOT_MEASURED` (`NO_CANDIDATE`,
//! `NO_CORE_REPORT`); AL-7 with a CURRENT Heart is `NOT_MEASURED`
//! (`NO_LEDGER_COUNTS`): this build reads no candidate, no core report and
//! no ledger. Their decision functions are `monitor_alarms`'. READY with a
//! CURRENT Heart is never `MEASURED` true (finding #1031 M4): it also needs
//! no open Rust/Python MISMATCH or divergence-family refusal (FBO :201
//! cause (c), :327; TDS :1655), and without a core report the tick cannot
//! see one. Where the Heart and AL-0 allow READY it is `NOT_MEASURED`
//! (`NO_CORE_REPORT`); where they do not it is `MEASURED` false. The W/L
//! table is the first BEAT's while the CURRENT Anchor is the REGISTER's own
//! Anchor, by outpoint as the launch host decides, never by height
//! (finding #1031 M6). Every alarm
//! carries the two `B_detect` fields of FBO :282 (fault start to emission,
//! emission to acknowledgement), null here: the loop fills them on the host
//! UTC clock; `mono_ns` (the caller's monotonic reading, echoed) only
//! orders lines. No alarm holds anything; the tick writes nothing.
//!
//! Request (`BITAGI_CT_MONITOR_TICK_REQUEST_V1`, strict JSON, no unknown
//! member): `context_mode`, `substrate`, `deployment_id_internal`,
//! `loopback_ports` as the store commands take them; `store_path`, an
//! absolute path or null; `heart_ref`, as `heart get` takes it, or null
//! (a `heart_ref` needs a store); `first_effective_height` (H0, at least
//! 1); `critical_heights`, at most [`MAX_CRITICAL_HEIGHTS`] ascending
//! heights; `mono_ns`, an unsigned integer.
//!
//! Exit codes (A Q2c-13): 0 whenever there is an observation, whatever the
//! alarms; 2 an invalid request, a store bound to another context or one
//! the store open refuses as a request error (unreadable, too large, not a
//! regular file); 3 the request file missing; 4 an I/O failure (reading
//! the request file or the store path's entry, writing stdout); 5
//! credential material; 6 a Bitcoin mainnet substrate, before any node is
//! contacted. A store the open finds missing, in use or awaiting WAL
//! recovery, diverged, failing validation, written during the read, or
//! judged while a node names another genesis, is an observation (AL-0
//! (a)). Exit 0 means "observation made", never "no alarm": a consumer
//! reads `alarms[].raised`. TDS 21.1
//! (`specs/BITAGI_SEM1_TDS_D3_5_FINAL_EN.md:2205-2207`) gives exit 3 to an
//! unavailable, UNKNOWN or unsynchronized context; the tick keeps exit 0
//! there by A's ruling (finding #1031 M8, work-table row B5-11). Node
//! settings are not verified (`CONTEXT_MODE`). Class T, release
//! authorization NONE.
//!
//! K1 (CT-P3-044a-3 contract set 13, row K1; 2026-12-18): a second entry,
//! `run_class_e`, visible in this crate only, ticks a Bitcoin mainnet
//! substrate under the CLI's Class E witness (A-0's bound value), carried
//! in a `ClassEMonitorAdmission` with the descriptor and Profile it was
//! bound to. In order: the witness is checked against that descriptor and
//! Profile, before the request is parsed or any node is read (exit 6
//! otherwise); the request names context mode
//! `CLASS_E_LOOPBACK_SETTINGS_UNVERIFIED`, network `MAINNET` and the
//! admitted descriptor's genesis (`store_commands::class_e_context_members`,
//! the `monitor tick` share of the store choke point); its deployment id is
//! the admitted Profile's (exit 2 `PROFILE_DEPLOYMENT` otherwise), and the
//! store is judged under the generation that Profile names (2026-12-21; A
//! #1138 issuecomment-7828162356 section 2), never one taken from the
//! request; the Class T entry judges under D3.5; a node is `READ`
//! only on chain `main` with no Signet challenge and the mainnet genesis;
//! the result is Class E (`release_class` "E" and `release_label`, release
//! authorization NONE), which `main.rs` writes with the Class E banner
//! first. Both entries share the node reads, the one clock read, the store
//! and Heart reads and the alarms, READY's #1031 M4 rule included. Neither
//! reads a node version or calls the node settings checks (N1, N2).
//! [`run`] is always Class T: a mainnet substrate is exit 6 there, before
//! any node is contacted. `run_class_e` can be called only by a holder of
//! this crate's Class E witness; this file does not know which callers
//! exist, and the note of the unit that adds one names it (2026-12-21; A
//! #1138 issuecomment-7929744657).

use std::time::{Duration, SystemTime, UNIX_EPOCH};

use bitagi_bitcoin::BitcoinRpcRead;
use bitagi_bitcoin::preflight_rpc::{LocalChain, PreflightRpcError, PreflightRpcRead};
use bitagi_core::{AnchorRuleGeneration, CurrentHeartRecord, HeartRef};
use bitagi_profile::{NetworkProfile, deployment_id};
use bitagi_types::{CoreHeight, OutPoint, SubstrateContext, SubstrateNetwork};
use serde_json::{Map, Value, json};

use crate::class_e_witness::ClassEWitness;
use crate::command_io::{CommandError, NON_CLAIMS, lower_hex};
use crate::heart_countdown::heart_countdown;
use crate::heart_countdown_command::{countdown_json, heart_ref_json};
use crate::monitor_alarms::{
    AGING_SECS, CLOCK_AHEAD_SECS, HeartPosition, HeightRole, STALE_SECS, TipAge, TipState,
    al1_beat_due, al2_ready_lost, al3_escalation, al4_late, al5_brink, al6_no_timely_block, ready,
    s14, s14_heights, tip_age, window, window_label,
};
use crate::request::{array, decode_request, member, object, only_members, refuse};
use crate::store_commands::{
    CLASS_E_CONTEXT_MODE, SessionOpener, Standing, StoreRequest, absolute_path,
    class_e_context_members, class_t_session, confirm_unchanged, context_json, context_members,
    established_or_unavailable_for, heart_ref, loopback_ports, open_store, snapshot_json,
};

pub const COMMAND_NAME: &str = "monitor tick";
pub const REQUEST_SCHEMA: &str = "BITAGI_CT_MONITOR_TICK_REQUEST_V1";
pub const RESULT_SCHEMA: &str = "BITAGI_CT_MONITOR_TICK_RESULT_V1";
/// The largest request [`run`] parses: the CLI's input-file bound.
pub const MAX_REQUEST_BYTES: usize = bitagi_wallet::MAX_COMMAND_ARTIFACT_BYTES;
/// The most critical heights one request names.
pub const MAX_CRITICAL_HEIGHTS: usize = 16;
/// Node read attempts while a tip moves, the first included.
pub const MAX_ATTEMPTS: u32 = 3;
const RETRY_PAUSE: Duration = Duration::from_millis(200);
const MEMBERS: [&str; 10] = [
    "schema",
    "context_mode",
    "substrate",
    "deployment_id_internal",
    "store_path",
    "loopback_ports",
    "heart_ref",
    "first_effective_height",
    "critical_heights",
    "mono_ns",
];

/// One tick against the nodes, store and Heart the request names, at the
/// host's UTC wall clock.
pub fn run(payload: &[u8]) -> Result<Value, CommandError> {
    tick(payload, host_clock)
}

/// K1 (contract set 13, row K1): one Class E tick of a Bitcoin mainnet
/// request under `admission`, against the request's two loopback nodes
/// (and its store and Heart), at the host's UTC wall clock. See the module
/// doc for the order; a witness that is not bound to the admission's
/// descriptor and Profile, or a descriptor that is not mainnet's, is exit 6
/// before anything is parsed or read.
#[allow(
    dead_code,
    reason = "K1: this file does not know its callers; only a holder of this crate's Class E witness can call it"
)]
pub(crate) fn run_class_e(
    payload: &[u8],
    admission: &ClassEMonitorAdmission<'_>,
) -> Result<Value, CommandError> {
    class_e_tick(payload, admission, on_loopback, host_clock)
}

/// The host's UTC wall clock in whole seconds since the UNIX epoch; none
/// when it is before the epoch. The only clock this command reads.
fn host_clock() -> Option<u64> {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .ok()
        .map(|since| since.as_secs())
}

/// K1: what the Class E entry needs, as row L1c's `ClassERootAdmission`
/// has it: this crate's witness (from A-0's `BoundAdmission` only, outside
/// test builds), the descriptor A-0 was bound to (a v2 mainnet descriptor,
/// which binds its node-configuration record) and the Profile. The Profile
/// itself, not its SHA-256 (2026-12-21; A #1138 issuecomment-7828162356
/// section 2): the witness is checked against the hash of these bytes, and
/// the request's deployment and the store judgement's generation come from
/// the same Profile. And the opener of the entry's node sessions
/// (2026-12-22; A #1323 issuecomment-7931030313): a mainnet node takes its
/// own cookie, never the public Class T login, so the caller must give the
/// opener and there is no default. Built only from a `&ClassEWitness`; only
/// this crate can name it.
pub(crate) struct ClassEMonitorAdmission<'a> {
    witness: &'a ClassEWitness,
    descriptor: &'a SubstrateContext,
    profile: &'a NetworkProfile,
    open: SessionOpener<'a>,
}

impl<'a> ClassEMonitorAdmission<'a> {
    #[allow(
        dead_code,
        reason = "K1: this file does not know its callers; only a holder of this crate's Class E witness can call it"
    )]
    pub(crate) const fn new(
        witness: &'a ClassEWitness,
        descriptor: &'a SubstrateContext,
        profile: &'a NetworkProfile,
        open: SessionOpener<'a>,
    ) -> Self {
        Self {
            witness,
            descriptor,
            profile,
            open,
        }
    }
}

/// K1: the mark that the Class E entry checked its witness against the
/// admitted mainnet descriptor and Profile. Only [`admitted`] makes one,
/// and only the Class E entry calls it; the Class T entry passes none, so
/// its node reads keep refusing a mainnet substrate.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct AdmittedClassEMainnet(());

/// The one refusal of an admission that does not hold (exit 6).
const NOT_ADMITTED: &str =
    "the Class E monitor entry is not admitted for this descriptor and Profile";

/// K1: the admission's check, first: its descriptor is Bitcoin mainnet's
/// and its witness is bound to that descriptor and its Profile.
fn admitted(admission: &ClassEMonitorAdmission<'_>) -> Result<AdmittedClassEMainnet, CommandError> {
    if admission.descriptor.network() != SubstrateNetwork::Mainnet
        || admission
            .witness
            .check(
                admission.descriptor,
                *admission.profile.profile_sha256().as_array(),
            )
            .is_err()
    {
        return Err(CommandError::ReleasePolicy(NOT_ADMITTED));
    }
    Ok(AdmittedClassEMainnet(()))
}

/// The checked request.
struct Request<'a> {
    /// Opens the entry's node sessions, the tick's reads' and the store
    /// judgement's: the public Class T login for Class T, the admission's
    /// opener for Class E.
    open: SessionOpener<'a>,
    /// The Anchor rule generation the store is judged under. Each entry's
    /// parse sets it: D3.5 for Class T, the admitted Profile's for Class E.
    generation: AnchorRuleGeneration,
    substrate: SubstrateContext,
    context: Value,
    ports: [u16; 2],
    store: Option<StoreRequest>,
    heart: Option<HeartRef>,
    h0: u64,
    critical: Vec<u64>,
    mono_ns: u64,
}

fn unsigned(value: &Value, path: &'static str) -> Result<u64, CommandError> {
    value
        .as_u64()
        .ok_or(refuse("NOT_AN_UNSIGNED_INTEGER", path))
}

fn parse(payload: &[u8]) -> Result<Request<'static>, CommandError> {
    if payload.len() > MAX_REQUEST_BYTES {
        return Err(refuse("INPUT_BYTES_LIMIT", "payload"));
    }
    let request = decode_request(payload, REQUEST_SCHEMA)?;
    let top = object(&request, "payload")?;
    only_members(top, &MEMBERS, "payload")?;
    // A mainnet substrate is exit 6 here, before any node is reached.
    let (substrate, binding) = context_members(top)?;
    let store_path = match member(top, "store_path", "store_path")? {
        Value::Null => None,
        Value::String(path) => Some(absolute_path(path)?),
        _ => return Err(refuse("NOT_A_STRING", "store_path")),
    };
    let ports = loopback_ports(top)?;
    let store = store_path.map(|path| StoreRequest::from_parts(substrate, binding, path, ports));
    let heart = match (member(top, "heart_ref", "heart_ref")?, &store) {
        (Value::Null, _) => None,
        (_, None) => return Err(refuse("HEART_REF_NEEDS_STORE", "heart_ref")),
        (_, Some(store)) => Some(heart_ref(top, store)?),
    };
    let h0 = unsigned(
        member(top, "first_effective_height", "first_effective_height")?,
        "first_effective_height",
    )?;
    if h0 == 0 {
        return Err(refuse("RANGE", "first_effective_height"));
    }
    let critical = critical_heights(top)?;
    let mono_ns = unsigned(member(top, "mono_ns", "mono_ns")?, "mono_ns")?;
    Ok(Request {
        open: &class_t_session,
        generation: AnchorRuleGeneration::D3_5,
        substrate,
        context: context_json(substrate, binding),
        ports,
        store,
        heart,
        h0,
        critical,
        mono_ns,
    })
}

fn critical_heights(top: &Map<String, Value>) -> Result<Vec<u64>, CommandError> {
    const PATH: &str = "critical_heights";
    let heights = array(member(top, PATH, PATH)?, PATH)?;
    if heights.len() > MAX_CRITICAL_HEIGHTS {
        return Err(refuse("TOO_MANY", PATH));
    }
    let heights = heights
        .iter()
        .map(|height| unsigned(height, PATH))
        .collect::<Result<Vec<_>, _>>()?;
    if heights.windows(2).any(|pair| pair[0] >= pair[1]) {
        return Err(refuse("NOT_ASCENDING", PATH));
    }
    Ok(heights)
}

/// K1: the Class E entry's request. [`parse`]'s members and checks, but the
/// context members are checked against the admitted descriptor
/// (`class_e_context_members`: mode `CLASS_E_LOOPBACK_SETTINGS_UNVERIFIED`,
/// network `MAINNET`, the admitted genesis, no challenge) and the result's
/// `context` names the Class E context mode. The request's deployment id
/// must be `profile`'s, the admitted Profile (exit 2 `PROFILE_DEPLOYMENT`),
/// its first effective height that Profile's too (exit 2
/// `FIRST_EFFECTIVE_HEIGHT_MISMATCH`), and the store is judged under that
/// Profile's generation. `open` is the admission's opener. A unit cell
/// holds the two parses to the same members and refusals after the context.
fn parse_class_e<'a>(
    payload: &[u8],
    admitted: &SubstrateContext,
    profile: &NetworkProfile,
    open: SessionOpener<'a>,
) -> Result<Request<'a>, CommandError> {
    if payload.len() > MAX_REQUEST_BYTES {
        return Err(refuse("INPUT_BYTES_LIMIT", "payload"));
    }
    let request = decode_request(payload, REQUEST_SCHEMA)?;
    let top = object(&request, "payload")?;
    only_members(top, &MEMBERS, "payload")?;
    // Any network but mainnet is exit 6 here, before any node is reached.
    let (substrate, binding) = class_e_context_members(top, admitted)?;
    if binding.deployment_id() != deployment_id(profile) {
        return Err(refuse("PROFILE_DEPLOYMENT", "deployment_id_internal"));
    }
    let store_path = match member(top, "store_path", "store_path")? {
        Value::Null => None,
        Value::String(path) => Some(absolute_path(path)?),
        _ => return Err(refuse("NOT_A_STRING", "store_path")),
    };
    let ports = loopback_ports(top)?;
    let store = store_path.map(|path| StoreRequest::from_parts(substrate, binding, path, ports));
    let heart = match (member(top, "heart_ref", "heart_ref")?, &store) {
        (Value::Null, _) => None,
        (_, None) => return Err(refuse("HEART_REF_NEEDS_STORE", "heart_ref")),
        (_, Some(store)) => Some(heart_ref(top, store)?),
    };
    let h0 = unsigned(
        member(top, "first_effective_height", "first_effective_height")?,
        "first_effective_height",
    )?;
    if h0 == 0 {
        return Err(refuse("RANGE", "first_effective_height"));
    }
    if h0 != profile.first_effective_height().value() {
        return Err(refuse(
            "FIRST_EFFECTIVE_HEIGHT_MISMATCH",
            "first_effective_height",
        ));
    }
    let critical = critical_heights(top)?;
    let mono_ns = unsigned(member(top, "mono_ns", "mono_ns")?, "mono_ns")?;
    let mut context = context_json(substrate, binding);
    context["context_mode"] = json!(CLASS_E_CONTEXT_MODE);
    Ok(Request {
        open,
        generation: profile.anchor_rule_generation(),
        substrate,
        context,
        ports,
        store,
        heart,
        h0,
        critical,
        mono_ns,
    })
}

// ------------------------------------------------------------ node reads

/// How one node answered.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum NodeStatus {
    Read,
    Unavailable,
    ContextMismatch,
}

impl NodeStatus {
    const fn label(self) -> &'static str {
        match self {
            Self::Read => "READ",
            Self::Unavailable => "UNAVAILABLE",
            Self::ContextMismatch => "CONTEXT_MISMATCH",
        }
    }
}

/// One node's tip read.
#[derive(Debug, Clone, PartialEq, Eq)]
struct NodeTip {
    height: u64,
    hash: [u8; 32],
    mtp: Option<u64>,
    chain: LocalChain,
    challenge: Option<Vec<u8>>,
    genesis: [u8; 32],
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct NodeRead {
    status: NodeStatus,
    tip: Option<NodeTip>,
}

const UNAVAILABLE: NodeRead = NodeRead {
    status: NodeStatus::Unavailable,
    tip: None,
};

fn read_tip<N: PreflightRpcRead + ?Sized>(
    node: &N,
    substrate: SubstrateContext,
    admitted: Option<AdmittedClassEMainnet>,
) -> NodeRead {
    let info = match node.blockchain_info() {
        Ok(info) => info,
        // A chain label this build does not know, or a Signet without its
        // challenge.
        Err(PreflightRpcError::ContextMismatch) => {
            return NodeRead {
                status: NodeStatus::ContextMismatch,
                tip: None,
            };
        }
        Err(_) => return UNAVAILABLE,
    };
    let Ok(genesis) = node.get_block_hash(0) else {
        return UNAVAILABLE;
    };
    let challenge = info
        .signet_challenge
        .map(|challenge| challenge.as_bytes().to_vec());
    let chain_matches = match substrate.network() {
        SubstrateNetwork::Regtest => info.chain == LocalChain::Regtest,
        SubstrateNetwork::PrivateSignet => {
            info.chain == LocalChain::Signet
                && challenge.as_deref() == substrate.signet_challenge_bytes()
        }
        // K1: only the Class E entry's mark admits a mainnet substrate, and
        // then only a node on chain "main" with no Signet challenge; the
        // genesis is checked below. Without the mark this stays false.
        SubstrateNetwork::Mainnet => {
            admitted.is_some() && info.chain == LocalChain::Main && challenge.is_none()
        }
    };
    let status = if chain_matches && genesis == *substrate.genesis_hash().as_internal_bytes() {
        NodeStatus::Read
    } else {
        NodeStatus::ContextMismatch
    };
    NodeRead {
        status,
        tip: Some(NodeTip {
            height: info.height_u64,
            hash: info.best_block_hash_internal,
            mtp: info.median_time_u64,
            chain: info.chain,
            challenge,
            genesis,
        }),
    }
}

/// One node's block at `height`, from its tip read where it is the tip.
fn hash_at<N: BitcoinRpcRead + ?Sized>(node: &N, tip: &NodeTip, height: u64) -> Option<[u8; 32]> {
    match height {
        0 => Some(tip.genesis),
        _ if height == tip.height => Some(tip.hash),
        _ => node.get_block_hash(height).ok(),
    }
}

/// One compared height: its roles and Node A's and Node B's block there.
#[derive(Debug, Clone, PartialEq, Eq)]
struct Compared {
    height: u64,
    roles: Vec<HeightRole>,
    a: [u8; 32],
    b: [u8; 32],
}

/// What the node reads gave.
#[derive(Debug, Clone, PartialEq, Eq)]
struct Observed {
    nodes: [NodeRead; 2],
    compared: Vec<Compared>,
    race: bool,
    attempts: u32,
}

enum Attempt {
    Done(Observed),
    Moved([NodeRead; 2]),
}

fn observe_nodes<A: PreflightRpcRead + ?Sized, B: PreflightRpcRead + ?Sized>(
    node_a: &A,
    node_b: &B,
    substrate: SubstrateContext,
    h0: u64,
    critical: &[u64],
    pause: Duration,
    admitted: Option<AdmittedClassEMainnet>,
) -> Observed {
    let mut last = [UNAVAILABLE, UNAVAILABLE];
    for attempt in 1..=MAX_ATTEMPTS {
        if attempt > 1 {
            std::thread::sleep(pause);
        }
        match observe_once(node_a, node_b, substrate, h0, critical, admitted) {
            Attempt::Done(observed) => {
                return Observed {
                    attempts: attempt,
                    ..observed
                };
            }
            Attempt::Moved(nodes) => last = nodes,
        }
    }
    Observed {
        nodes: last,
        compared: Vec::new(),
        race: true,
        attempts: MAX_ATTEMPTS,
    }
}

fn observe_once<A: PreflightRpcRead + ?Sized, B: PreflightRpcRead + ?Sized>(
    node_a: &A,
    node_b: &B,
    substrate: SubstrateContext,
    h0: u64,
    critical: &[u64],
    admitted: Option<AdmittedClassEMainnet>,
) -> Attempt {
    let mut nodes = [
        read_tip(node_a, substrate, admitted),
        read_tip(node_b, substrate, admitted),
    ];
    // A node that is not READ (unavailable, or on another context) is not
    // read again: nothing of it is compared.
    let (Some(tip_a), Some(tip_b), [NodeStatus::Read, NodeStatus::Read]) = (
        nodes[0].tip.clone(),
        nodes[1].tip.clone(),
        [nodes[0].status, nodes[1].status],
    ) else {
        return Attempt::Done(Observed {
            nodes,
            compared: Vec::new(),
            race: false,
            attempts: 0,
        });
    };
    let mut compared = Vec::new();
    let mut failed = [false, false];
    for (height, roles) in s14_heights(h0, tip_a.height.min(tip_b.height), critical) {
        let a = hash_at(node_a, &tip_a, height);
        let b = hash_at(node_b, &tip_b, height);
        failed[0] |= a.is_none();
        failed[1] |= b.is_none();
        if let (Some(a), Some(b)) = (a, b) {
            compared.push(Compared {
                height,
                roles,
                a,
                b,
            });
        }
    }
    // Each tip once more: no comparison outlives a tip change.
    let mut moved = false;
    for (index, (tip, read)) in [
        (&tip_a, node_a.get_best_block_hash()),
        (&tip_b, node_b.get_best_block_hash()),
    ]
    .into_iter()
    .enumerate()
    {
        match read {
            Ok(hash) if hash == tip.hash && !failed[index] => {}
            Ok(hash) if hash != tip.hash => moved = true,
            // The same tip, and a height read it should have answered
            // failed; or no answer to the tip read.
            _ => nodes[index] = UNAVAILABLE,
        }
    }
    if moved {
        return Attempt::Moved(nodes);
    }
    if nodes.iter().any(|node| node.tip.is_none()) {
        compared.clear();
    }
    Attempt::Done(Observed {
        nodes,
        compared,
        race: false,
        attempts: 0,
    })
}

// ------------------------------------------------------------ the store

/// How the store stands, when one is named.
#[derive(Debug, Clone, PartialEq, Eq)]
enum StoreState {
    None,
    Synced,
    Syncing(u64),
    /// No standing: why (an open, node or judgement outcome).
    Unavailable(&'static str),
}

impl StoreState {
    const fn label(&self) -> &'static str {
        match self {
            Self::None => "NONE",
            Self::Synced => "SYNCED",
            Self::Syncing(_) => "SYNCING",
            Self::Unavailable(_) => "UNAVAILABLE",
        }
    }
}

/// The store's reading and, for a Heart, its CURRENT position.
struct StoreReading {
    state: StoreState,
    snapshot: Option<Value>,
    /// The store judge's own agreed tip (height, hash) and attempts.
    judge_tip: Option<(u64, [u8; 32], u32)>,
    heart: HeartReading,
}

#[derive(Debug, Clone, PartialEq, Eq)]
enum HeartReading {
    NotConfigured,
    NotCurrent(&'static str),
    Current {
        position: HeartPosition,
        countdown: Value,
    },
}

/// An outcome of the store open or judgement that is an observation, not a
/// refusal: its reason. A refusal of the request itself stays one.
fn observed_store_failure(error: CommandError) -> Option<&'static str> {
    match error {
        CommandError::ChainUnavailable(reason) => Some(reason),
        CommandError::InputMissing(_) => Some("STORE_MISSING"),
        CommandError::ReplayStateError => Some("REPLAY_STATE_ERROR"),
        CommandError::Request { code, .. } if code == "NODE_CONTEXT_MISMATCH" => Some(code),
        _ => None,
    }
}

fn read_store(
    generation: AnchorRuleGeneration,
    open: SessionOpener<'_>,
    store_request: &StoreRequest,
    heart: Option<HeartRef>,
    h0: u64,
    nodes_usable: bool,
) -> Result<StoreReading, CommandError> {
    let unavailable = |reason, snapshot| StoreReading {
        state: StoreState::Unavailable(reason),
        snapshot,
        judge_tip: None,
        heart: match heart {
            Some(_) => HeartReading::NotCurrent("STORE_NOT_SYNCED"),
            None => HeartReading::NotConfigured,
        },
    };
    let store = match open_store(store_request) {
        Ok(store) => store,
        Err(error) => {
            return observed_store_failure(error)
                .map(|reason| unavailable(reason, None))
                .ok_or(error);
        }
    };
    // The request's own checks come before anything that depends on the
    // nodes, so a bad request is exit 2 on every tick.
    let Ok(snapshot) = store.snapshot_for_context(store_request.binding()) else {
        return Ok(unavailable("REPLAY_STATE_ERROR", None));
    };
    if snapshot.first_effective_height().value() != h0 {
        return Err(refuse(
            "FIRST_EFFECTIVE_HEIGHT_MISMATCH",
            "first_effective_height",
        ));
    }
    // A node on another context would make the store judge refuse.
    if !nodes_usable {
        return Ok(unavailable(
            "NODE_CONTEXT_MISMATCH",
            Some(snapshot_json(&snapshot)),
        ));
    }
    let judged = match established_or_unavailable_for(generation, open, store_request, &store) {
        Ok(judged) => judged,
        Err(error) => {
            return observed_store_failure(error)
                .map(|reason| unavailable(reason, Some(snapshot_json(&snapshot))))
                .ok_or(error);
        }
    };
    let state = match judged.standing {
        Standing::Synced => StoreState::Synced,
        Standing::Behind(blocks) => StoreState::Syncing(blocks),
        // Not reached: `established_or_unavailable_for` returns a diverged store as an `Err`.
        Standing::Diverged => StoreState::Unavailable("STORE_DIVERGED"),
    };
    let heart = match heart {
        None => HeartReading::NotConfigured,
        Some(_) if state != StoreState::Synced => HeartReading::NotCurrent("STORE_NOT_SYNCED"),
        Some(heart) => current_heart(store_request, &judged, heart),
    };
    // No reading outlives a writer that appeared meanwhile.
    if confirm_unchanged(&store).is_err() {
        return Ok(unavailable("STORE_CHANGED_DURING_READ", None));
    }
    Ok(StoreReading {
        state,
        snapshot: Some(snapshot_json(&judged.snapshot)),
        judge_tip: Some((
            judged.view.tip.height_u64,
            judged.view.tip.block_hash_internal,
            judged.view.attempts,
        )),
        heart,
    })
}

/// The Heart's CURRENT record and countdown at the SYNCED state, as
/// `heart countdown` reads them.
fn current_heart(
    store_request: &StoreRequest,
    judged: &crate::store_commands::Judged,
    heart: HeartRef,
) -> HeartReading {
    let Some(state) = judged.state.as_ref() else {
        return HeartReading::NotCurrent("REPLAY_STATE_ERROR");
    };
    let as_of_height = state.identity().as_of_height();
    if as_of_height.value() != judged.view.tip.height_u64 {
        return HeartReading::NotCurrent("REPLAY_STATE_ERROR");
    }
    let deployment = store_request.deployment();
    let Some((anchor, record)) = state
        .state()
        .current_anchor_index()
        .iter()
        .find(|(_, record)| record.heart_ref(deployment) == heart)
    else {
        return HeartReading::NotCurrent("HEART_NOT_CURRENT");
    };
    current_reading(*anchor, record, as_of_height)
}

/// [`current_heart`]'s reading of the CURRENT `record` keyed by `anchor` at
/// `as_of_height`: its countdown and position. Its own function so that its
/// unit cell (M9-4) can give it a record at an age a live store reaches only
/// after about 3.02 million committed blocks.
fn current_reading(
    anchor: OutPoint,
    record: &CurrentHeartRecord,
    as_of_height: CoreHeight,
) -> HeartReading {
    let Ok(countdown) = heart_countdown(record, as_of_height) else {
        return HeartReading::NotCurrent("REPLAY_STATE_ERROR");
    };
    HeartReading::Current {
        position: HeartPosition {
            // Finding #1031 M6: the REGISTER's own Anchor and the CURRENT
            // index's key, so the first BEAT is decided by outpoint.
            birth_anchor: OutPoint::new(record.register_txid(), record.birth_vout()),
            current_anchor: anchor,
            anchor_height: countdown.current_anchor_height().value(),
            last_valid_beat_height: countdown.last_valid_beat_height().value(),
            last_timely_beat_height: countdown.last_timely_beat_height().value(),
            tip: as_of_height.value(),
        },
        countdown: countdown_json(countdown),
    }
}

// ------------------------------------------------------------ the tick

/// The Class T tick: [`parse`], then the shared tick on the loopback
/// nodes, with no Class E mark.
fn tick(payload: &[u8], clock: impl FnOnce() -> Option<u64>) -> Result<Value, CommandError> {
    let request = parse(payload)?;
    tick_on(&request, on_loopback, clock, None)
}

/// K1: the Class E tick: the admission's check first, then
/// [`parse_class_e`], then the shared tick on `nodes` with the Class E
/// mark. `nodes` is [`on_loopback`] in the product; the unit cells give
/// in-memory nodes.
fn class_e_tick(
    payload: &[u8],
    admission: &ClassEMonitorAdmission<'_>,
    nodes: impl FnOnce(&Request<'_>, Option<AdmittedClassEMainnet>) -> Result<Observed, CommandError>,
    clock: impl FnOnce() -> Option<u64>,
) -> Result<Value, CommandError> {
    let admitted = admitted(admission)?;
    let request = parse_class_e(
        payload,
        admission.descriptor,
        admission.profile,
        admission.open,
    )?;
    tick_on(&request, nodes, clock, Some(admitted))
}

/// The node reads of a tick on the request's two loopback nodes, through
/// one session of the entry's opener, closed before the clock is read.
fn on_loopback(
    request: &Request<'_>,
    admitted: Option<AdmittedClassEMainnet>,
) -> Result<Observed, CommandError> {
    let session = (request.open)(request.ports)?;
    let (node_a, node_b) = session.nodes();
    Ok(observe_nodes(
        &node_a,
        &node_b,
        request.substrate,
        request.h0,
        &request.critical,
        RETRY_PAUSE,
        admitted,
    ))
}

/// The tick both entries share: the node reads from `nodes`, then the host
/// clock, once, then the store and Heart, then the result of the class
/// `admitted` names (Class T without it).
fn tick_on(
    request: &Request<'_>,
    nodes: impl FnOnce(&Request<'_>, Option<AdmittedClassEMainnet>) -> Result<Observed, CommandError>,
    clock: impl FnOnce() -> Option<u64>,
    admitted: Option<AdmittedClassEMainnet>,
) -> Result<Value, CommandError> {
    let observed = nodes(request, admitted)?;
    let now = clock();
    let mtp = observed.nodes.clone().map(|node| match node.status {
        NodeStatus::Read => node.tip.and_then(|tip| tip.mtp),
        _ => None,
    });
    let age = tip_age(mtp, now);
    let nodes_usable = !observed
        .nodes
        .iter()
        .any(|node| node.status == NodeStatus::ContextMismatch);
    let store = match &request.store {
        None => StoreReading {
            state: StoreState::None,
            snapshot: None,
            judge_tip: None,
            heart: HeartReading::NotConfigured,
        },
        Some(store_request) => read_store(
            request.generation,
            request.open,
            store_request,
            request.heart,
            request.h0,
            nodes_usable,
        )?,
    };
    Ok(document(request, &observed, now, age, &store, admitted))
}

/// A hash in display order.
fn display(hash: &[u8; 32]) -> String {
    let mut bytes = *hash;
    bytes.reverse();
    lower_hex(&bytes)
}

/// RFC 3339 UTC, whole seconds, of `secs` since the UNIX epoch (the civil
/// calendar of days since 1970-01-01).
fn rfc3339(secs: u64) -> String {
    let days = secs / 86_400;
    let rest = secs % 86_400;
    // Shifted to a year that starts on 1 March, 0000-03-01 = day 0.
    let shifted = days + 719_468;
    let era = shifted / 146_097;
    let day_of_era = shifted % 146_097;
    let year_of_era =
        (day_of_era - day_of_era / 1_460 + day_of_era / 36_524 - day_of_era / 146_096) / 365;
    let day_of_year = day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let month_index = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * month_index + 2) / 5 + 1;
    let month = if month_index < 10 {
        month_index + 3
    } else {
        month_index - 9
    };
    let year = year_of_era + era * 400 + u64::from(month <= 2);
    format!(
        "{year:04}-{month:02}-{day:02}T{:02}:{:02}:{:02}Z",
        rest / 3_600,
        rest % 3_600 / 60,
        rest % 60
    )
}

/// A value the Heart decides, or why there is none.
fn valued(heart: &HeartReading, value: impl FnOnce(&HeartPosition) -> Value) -> Value {
    match heart {
        HeartReading::Current { position, .. } => {
            json!({"status": "MEASURED", "value": value(position)})
        }
        _ => json!({"status": "HEART_NOT_CURRENT", "value": null}),
    }
}

/// The two `B_detect` fields of FBO :282, for the loop to fill on the
/// host UTC clock.
fn b_detect() -> Value {
    json!({
        "clock": "HOST_UTC_WALL_CLOCK",
        "fault_start_utc": null,
        "emission_utc": null,
        "acknowledgment_utc": null,
        "fault_to_emission_s": null,
        "emission_to_acknowledgment_s": null,
        "status": "UNMEASURED",
    })
}

fn alarm(id: &str, name: &str, raised: bool, sub_kinds: Vec<Value>) -> Value {
    json!({
        "id": id,
        "name": name,
        "status": "MEASURED",
        "raised": raised,
        "reason": null,
        "sub_kinds": sub_kinds,
        "b_detect": b_detect(),
    })
}

fn unmeasured(id: &str, name: &str, status: &str, reason: &str) -> Value {
    json!({
        "id": id,
        "name": name,
        "status": status,
        "raised": null,
        "reason": reason,
        "sub_kinds": [],
        "b_detect": b_detect(),
    })
}

/// AL-0 (a)'s sub-kinds: nodes, S14, store and a named Heart.
fn al0a_sub_kinds(observed: &Observed, store: &StoreReading) -> Vec<Value> {
    let mut kinds = Vec::new();
    for (name, node) in ["A", "B"].into_iter().zip(&observed.nodes) {
        match node.status {
            NodeStatus::Read => {}
            NodeStatus::Unavailable => {
                kinds.push(json!({"kind": "NODE_UNAVAILABLE", "node": name}));
            }
            NodeStatus::ContextMismatch => {
                kinds.push(json!({"kind": "NODE_CONTEXT_MISMATCH", "node": name}));
            }
        }
    }
    if observed.race {
        kinds.push(json!({"kind": "TIP_RACE_NOT_SETTLED", "attempts": observed.attempts}));
    } else if observed
        .nodes
        .iter()
        .all(|node| node.status == NodeStatus::Read)
        && let (Some(a), Some(b)) = (&observed.nodes[0].tip, &observed.nodes[1].tip)
    {
        let pairs: Vec<_> = observed
            .compared
            .iter()
            .map(|compared| (compared.height, compared.a, compared.b))
            .collect();
        let reading = s14([a.height, b.height], &pairs);
        if reading.lag > 0 {
            kinds.push(json!({
                "kind": "NODES_LAG",
                "lag": reading.lag,
                "behind": if a.height < b.height { "A" } else { "B" },
            }));
        }
        if !reading.mismatches.is_empty() {
            kinds.push(json!({"kind": "S14_HASH_MISMATCH", "heights": reading.mismatches}));
        }
    }
    match &store.state {
        StoreState::None | StoreState::Synced => {}
        state => kinds.push(json!({
            "kind": "STORE_NOT_SYNCED",
            "standing": state.label(),
            "reason": match state {
                StoreState::Unavailable(reason) => Some(*reason),
                _ => None,
            },
        })),
    }
    if let HeartReading::NotCurrent(reason) = store.heart {
        kinds.push(json!({"kind": "HEART_NAMED_NOT_CURRENT", "reason": reason}));
    }
    kinds
}

/// AL-0 (b) (B's default): judged on node agreement; a store that is not
/// synced is AL-0 (a) and does not hide a stale tip. Its one sub-kind is
/// the tip age state's name as it stands (`TIP_STALE`, `TIP_TIMES_UNREAD`
/// and so on), so a stale tip and an unread one differ (A, fix round 2).
fn al0b_alarm(nodes_agree: bool, age: TipAge) -> Value {
    if !nodes_agree {
        return unmeasured("AL-0b", "UNKNOWN_TIP", "NOT_MEASURED", "NODES_NOT_AGREED");
    }
    let raised = age.state.raises_al0b();
    alarm(
        "AL-0b",
        "UNKNOWN_TIP",
        raised,
        if raised {
            vec![json!({"kind": age.state.code()})]
        } else {
            Vec::new()
        },
    )
}

fn heart_alarms(heart: &HeartReading, agreed_tip_clear: bool) -> (Vec<Value>, Value) {
    const NAMES: [(&str, &str); 7] = [
        ("AL-1", "BEAT_DUE"),
        ("AL-2", "READY_LOST"),
        ("AL-3", "ESCALATION"),
        ("AL-4", "LATE"),
        ("AL-5", "BRINK"),
        ("AL-6", "NO_TIMELY_BLOCK"),
        ("AL-7", "CAP_HEADROOM"),
    ];
    let HeartReading::Current { position, .. } = heart else {
        let alarms = NAMES
            .iter()
            .map(|(id, name)| unmeasured(id, name, "HEART_NOT_CURRENT", "HEART_NOT_CURRENT"))
            .collect();
        return (
            alarms,
            json!({"status": "HEART_NOT_CURRENT", "value": null}),
        );
    };
    let Some(d) = position.d() else {
        let alarms = NAMES
            .iter()
            .map(|(id, name)| unmeasured(id, name, "NOT_MEASURED", "HEIGHT_RANGE"))
            .collect();
        return (alarms, json!({"status": "NOT_MEASURED", "value": null}));
    };
    let raised = [
        al1_beat_due(position),
        al2_ready_lost(d),
        al3_escalation(position),
        al4_late(d),
        al5_brink(d),
        al6_no_timely_block(d),
    ];
    let mut alarms: Vec<Value> = NAMES
        .iter()
        .zip(raised)
        .map(|((id, name), raised)| alarm(id, name, raised, Vec::new()))
        .collect();
    alarms.push(unmeasured(
        NAMES[6].0,
        NAMES[6].1,
        "NOT_MEASURED",
        "NO_LEDGER_COUNTS",
    ));
    // Finding #1031 M4: no Rust/Python comparison input in this build, so
    // READY is never measured true; a false of its Heart and AL-0 half is
    // still a measured false.
    let ready = if ready(agreed_tip_clear, d) {
        json!({"status": "NOT_MEASURED", "value": null, "reason": "NO_CORE_REPORT"})
    } else {
        json!({"status": "MEASURED", "value": false})
    };
    (alarms, ready)
}

fn node_json(name: &str, node: &NodeRead) -> Value {
    let tip = node.tip.as_ref();
    json!({
        "node": name,
        "status": node.status.label(),
        "chain": tip.map(|tip| match tip.chain {
            LocalChain::Regtest => "regtest",
            LocalChain::Signet => "signet",
            LocalChain::Main => "main",
        }),
        "signet_challenge_hex": tip.and_then(|tip| tip.challenge.as_deref().map(lower_hex)),
        "genesis_hash_display": tip.map(|tip| display(&tip.genesis)),
        "tip_height": tip.map(|tip| tip.height),
        "tip_hash_display": tip.map(|tip| display(&tip.hash)),
        "median_time_past_s": tip.and_then(|tip| tip.mtp),
    })
}

fn document(
    request: &Request<'_>,
    observed: &Observed,
    now: Option<u64>,
    age: TipAge,
    store: &StoreReading,
    admitted: Option<AdmittedClassEMainnet>,
) -> Value {
    let al0a = al0a_sub_kinds(observed, store);
    let nodes_agree = !al0a.iter().any(|kind| {
        matches!(
            kind["kind"].as_str(),
            Some(
                "NODE_UNAVAILABLE"
                    | "NODE_CONTEXT_MISMATCH"
                    | "TIP_RACE_NOT_SETTLED"
                    | "NODES_LAG"
                    | "S14_HASH_MISMATCH"
            )
        )
    });
    let al0b = al0b_alarm(nodes_agree, age);
    let al0b_raised = al0b["raised"] == json!(true);
    let mut alarms = vec![alarm(
        "AL-0a",
        "UNKNOWN_NODES_OR_STORE",
        !al0a.is_empty(),
        al0a.clone(),
    )];
    alarms.push(al0b);
    let (heart_alarms, ready) = heart_alarms(&store.heart, al0a.is_empty() && !al0b_raised);
    alarms.extend(heart_alarms);
    alarms.push(unmeasured(
        "AL-8",
        "FEE_CAP",
        "NOT_MEASURED",
        "NO_CANDIDATE",
    ));
    alarms.push(unmeasured(
        "AL-9",
        "COMPARISON_LAG",
        "NOT_MEASURED",
        "NO_CORE_REPORT",
    ));
    alarms.push(unmeasured(
        "AL-10",
        "COMPARISON_LAG_WIDE",
        "NOT_MEASURED",
        "NO_CORE_REPORT",
    ));
    let reached: Vec<Value> = observed
        .compared
        .iter()
        .filter(|compared| compared.roles.contains(&HeightRole::Critical))
        .map(|compared| {
            json!({
                "height": compared.height,
                "hash_a_display": display(&compared.a),
                "hash_b_display": display(&compared.b),
                "equal": compared.a == compared.b,
            })
        })
        .collect();
    let pending: Vec<u64> = request
        .critical
        .iter()
        .copied()
        .filter(|height| {
            !observed.compared.iter().any(|compared| {
                compared.height == *height && compared.roles.contains(&HeightRole::Critical)
            })
        })
        .collect();
    let heart = match (&request.heart, &store.heart) {
        (None, _) => json!({
            "configured": false,
            "heart_ref": null,
            "status": "HEART_NOT_CURRENT",
            "reason": "NO_HEART_NAMED",
            "failure": false,
        }),
        (Some(heart), HeartReading::Current { .. }) => json!({
            "configured": true,
            "heart_ref": heart_ref_json(*heart),
            "status": "CURRENT",
            "reason": null,
            "failure": false,
        }),
        (Some(heart), reading) => json!({
            "configured": true,
            "heart_ref": heart_ref_json(*heart),
            "status": "HEART_NOT_CURRENT",
            "reason": match reading {
                HeartReading::NotCurrent(reason) => Some(*reason),
                _ => None,
            },
            "failure": true,
        }),
    };
    let notices: Vec<&str> = if age.state == TipState::Aging {
        vec![TipState::Aging.code()]
    } else {
        Vec::new()
    };
    let mut document = json!({
        "schema": RESULT_SCHEMA,
        "command": COMMAND_NAME,
        "release_class": "T",
        "release_authorization": "NONE",
        "result": "MONITOR_TICK",
        "context": request.context,
        "clock": {
            "source": "HOST_UTC_WALL_CLOCK",
            "utc": now.map(rfc3339),
            "utc_unix_s": now,
            "mono_ns": request.mono_ns,
            "mono_ns_use": "ORDERING_ONLY",
        },
        "first_effective_height": request.h0,
        "nodes": [node_json("A", &observed.nodes[0]), node_json("B", &observed.nodes[1])],
        "observation_attempts": observed.attempts,
        "compared_heights": observed.compared.iter().map(|compared| json!({
            "height": compared.height,
            "roles": compared.roles.iter().map(|role| role.label()).collect::<Vec<_>>(),
            "hash_a_display": display(&compared.a),
            "hash_b_display": display(&compared.b),
            "equal": compared.a == compared.b,
        })).collect::<Vec<_>>(),
        "critical_heights": {"reached": reached, "pending": pending},
        "tip_age": {
            "rule": "555-a",
            "state": age.state.code(),
            "age_s": age.age_s,
            "aging_secs": AGING_SECS,
            "stale_secs": STALE_SECS,
            "clock_ahead_secs": CLOCK_AHEAD_SECS,
        },
        "store": {
            "configured": request.store.is_some(),
            "standing": store.state.label(),
            "reason": match store.state {
                StoreState::None => Some("NO_STORE_NAMED"),
                StoreState::Unavailable(reason) => Some(reason),
                _ => None,
            },
            "behind_blocks": match store.state {
                StoreState::Synced => Some(0),
                StoreState::Syncing(blocks) => Some(blocks),
                _ => None,
            },
            "snapshot": store.snapshot,
            "judge_tip": store.judge_tip.map(|(height, hash, attempts)| json!({
                "tip_height": height,
                "tip_hash_display": display(&hash),
                "observation_attempts": attempts,
            })),
            "same_tip_as_node_reads": store.judge_tip.map(|(height, hash, _)| {
                observed.nodes.iter().all(|node| {
                    node.status == NodeStatus::Read
                        && node.tip.as_ref().is_some_and(|tip| (tip.height, tip.hash) == (height, hash))
                })
            }),
        },
        "heart": heart,
        "countdown": match &store.heart {
            HeartReading::Current { countdown, .. } => json!({"status": "MEASURED", "value": countdown}),
            _ => json!({"status": "HEART_NOT_CURRENT", "value": null}),
        },
        "window": valued(&store.heart, |position| {
            json!(window(position).map(window_label))
        }),
        "ready": ready,
        "alarms": alarms,
        "notices": notices,
        "non_claims": NON_CLAIMS,
    });
    // K1 (row R3, contract section 5 rule 2): the Class E entry's result is
    // Class E, with SSoT `:2734` in `release_label`; release authorization
    // stays NONE, and `main.rs` writes the banner first. The Class T result
    // keeps exactly its members.
    if admitted.is_some() {
        document["release_class"] = json!("E");
        document["release_label"] = json!(crate::release_manifest::RELEASE_LABEL);
    }
    document
}

#[cfg(test)]
mod tests {
    use super::memory_nodes::{MemoryNode, on_memory};
    use super::*;
    use bitagi_types::{BitcoinInternalHash32, Bytes32, MAINNET_GENESIS_HASH_INTERNAL};

    #[test]
    fn rfc3339_of_known_instants() {
        assert_eq!(rfc3339(0), "1970-01-01T00:00:00Z");
        assert_eq!(rfc3339(94_694_399), "1972-12-31T23:59:59Z");
        assert_eq!(rfc3339(951_868_799), "2000-02-29T23:59:59Z");
        assert_eq!(rfc3339(1_794_748_080), "2026-11-15T13:08:00Z");
        assert_eq!(rfc3339(4_107_542_400), "2100-03-01T00:00:00Z");
    }

    /// AL-0 (b) stands for every tip age state but fresh and aging, and its
    /// one sub-kind is the state's name verbatim, so "stale" and "unread"
    /// differ (A, fix round 2, item 7). `TIP_CLOCK_UNREADABLE` (a host clock
    /// before the epoch) has no live cell: this is its cell. Without node
    /// agreement AL-0 (b) is not measured, whatever the age.
    #[test]
    fn al0b_carries_each_tip_state_name_verbatim() {
        let raised = [
            (TipState::Stale, "TIP_STALE"),
            (TipState::TimesDisagree, "TIP_TIMES_DISAGREE"),
            (TipState::TimesUnread, "TIP_TIMES_UNREAD"),
            (TipState::ClockBehind, "TIP_CLOCK_BEHIND"),
            (TipState::ClockUnreadable, "TIP_CLOCK_UNREADABLE"),
        ];
        for (state, name) in raised {
            let al0b = al0b_alarm(true, TipAge { state, age_s: None });
            assert_eq!(al0b["status"], "MEASURED", "{name}");
            assert_eq!(al0b["raised"], true, "{name}");
            assert_eq!(al0b["sub_kinds"], json!([{"kind": name}]), "{name}");
        }
        assert_eq!(
            tip_age([Some(1), Some(1)], None).state,
            TipState::ClockUnreadable
        );
        for state in [TipState::Fresh, TipState::Aging] {
            let al0b = al0b_alarm(
                true,
                TipAge {
                    state,
                    age_s: Some(0),
                },
            );
            assert_eq!(al0b["raised"], false);
            assert_eq!(al0b["sub_kinds"], json!([]));
        }
        let al0b = al0b_alarm(
            false,
            TipAge {
                state: TipState::Stale,
                age_s: None,
            },
        );
        assert_eq!(
            (&al0b["status"], &al0b["raised"], &al0b["reason"]),
            (
                &json!("NOT_MEASURED"),
                &Value::Null,
                &json!("NODES_NOT_AGREED")
            )
        );
    }

    /// Finding #1031 M4: READY is never measured true without a Rust/Python
    /// comparison input. Where its Heart and AL-0 half holds (D 928 or more
    /// at a clear agreed tip) it is `NOT_MEASURED` `NO_CORE_REPORT`; where
    /// that half fails (D 927, or AL-0 standing) it stays a measured false.
    /// The alarm rows do not change with it; without a CURRENT Heart READY
    /// stays `HEART_NOT_CURRENT`.
    #[test]
    fn ready_is_never_measured_true_without_a_comparison_input() {
        let birth = OutPoint::new(
            bitagi_types::BitcoinInternalHash32::from_internal_bytes([0x81; 32]),
            bitagi_types::OutputIndex::new(1),
        );
        let with_d = |d: u64| HeartReading::Current {
            position: HeartPosition {
                birth_anchor: birth,
                current_anchor: birth,
                anchor_height: 1_000,
                last_valid_beat_height: 3_016,
                last_timely_beat_height: 3_016,
                tip: 3_016 - d,
            },
            countdown: Value::Null,
        };
        let not_measured =
            json!({"status": "NOT_MEASURED", "value": null, "reason": "NO_CORE_REPORT"});
        let measured_false = json!({"status": "MEASURED", "value": false});
        assert_eq!(heart_alarms(&with_d(928), true).1, not_measured);
        assert_eq!(heart_alarms(&with_d(2_015), true).1, not_measured);
        assert_eq!(heart_alarms(&with_d(927), true).1, measured_false);
        assert_eq!(heart_alarms(&with_d(928), false).1, measured_false);
        assert_eq!(
            heart_alarms(&with_d(928), true).0,
            heart_alarms(&with_d(928), false).0
        );
        assert_eq!(
            heart_alarms(&HeartReading::NotConfigured, true).1,
            json!({"status": "HEART_NOT_CURRENT", "value": null})
        );
    }

    /// M9-4 (#1031 M9, B3-34 note section D; Reviewer #1155 issuecomment-7575452149
    /// nit-1): `current_heart`'s last-valid and last-timely heights come from
    /// their own countdown fields. They differ only when the anchor is within
    /// 2,016 blocks of the terminal height B + 3,024,000 (heartbeat age
    /// 3,021,984 or more), which no live store fixture reaches, so this cell
    /// gives the reading a record there: B = 1,000, A = B + 3,022,000,
    /// tip = A + 1,072. Last valid A + 2,016 = 3,025,016, last timely
    /// terminal - 1 = 3,024,999, so D = 927 and AL-2 is raised; with the two
    /// sources swapped D would be 944 and AL-2 not raised.
    #[test]
    fn current_reading_takes_d_from_the_last_timely_height_near_the_terminal_age() {
        const B: u64 = 1_000;
        const A: u64 = B + 3_022_000;
        const TIP: u64 = A + 1_072;
        let register = bitagi_types::BitcoinInternalHash32::from_internal_bytes([0x81; 32]);
        let anchor = OutPoint::new(
            bitagi_types::BitcoinInternalHash32::from_internal_bytes([0x83; 32]),
            bitagi_types::OutputIndex::new(1),
        );
        let record = CurrentHeartRecord::new(register, CoreHeight::new(B), CoreHeight::new(A));
        let reading = current_reading(anchor, &record, CoreHeight::new(TIP));
        let HeartReading::Current { position, .. } = &reading else {
            panic!("not CURRENT: {reading:?}");
        };
        let (alarms, ready) = heart_alarms(&reading, true);
        assert_eq!(alarms[1]["id"], "AL-2");
        // D and AL-2 first: the swap shows as (Some(944), false).
        assert_eq!(
            (position.d(), &alarms[1]["raised"]),
            (Some(927), &json!(true))
        );
        assert_eq!(
            (
                position.anchor_height,
                position.last_valid_beat_height,
                position.last_timely_beat_height,
                position.tip,
            ),
            (A, A + 2_016, B + 3_024_000 - 1, TIP)
        );
        assert_eq!(ready, json!({"status": "MEASURED", "value": false}));
    }

    /// Which store open and judgement outcomes are an observation (exit 0,
    /// AL-0 (a) with the reason) and which stay a refusal with their exit
    /// (A, fix round 2, P3-1). The live cells are in `tests/monitor_tick.rs`.
    #[test]
    fn observed_store_failure_splits_observations_from_refusals() {
        for (error, reason) in [
            (CommandError::InputMissing("store_path"), "STORE_MISSING"),
            (
                CommandError::ChainUnavailable("STORE_IN_USE"),
                "STORE_IN_USE",
            ),
            (
                CommandError::ChainUnavailable("STORE_WAL_RECOVERY_REQUIRED"),
                "STORE_WAL_RECOVERY_REQUIRED",
            ),
            (
                CommandError::ChainUnavailable("STORE_DIVERGED"),
                "STORE_DIVERGED",
            ),
            (CommandError::ReplayStateError, "REPLAY_STATE_ERROR"),
            (
                refuse("NODE_CONTEXT_MISMATCH", "loopback_ports"),
                "NODE_CONTEXT_MISMATCH",
            ),
        ] {
            assert_eq!(observed_store_failure(error), Some(reason), "{reason}");
        }
        for (error, exit) in [
            (refuse("STORE_CONTEXT_MISMATCH", "store_path"), 2),
            (refuse("STORE_UNREADABLE", "store_path"), 2),
            (refuse("STORE_TOO_LARGE", "store_path"), 2),
            (refuse("INPUT_NOT_A_REGULAR_FILE", "store_path"), 2),
            (refuse("LOOPBACK_SESSION", "loopback_ports"), 2),
            (CommandError::InputIo("store_path"), 4),
        ] {
            assert_eq!(observed_store_failure(error), None, "{error}");
            assert_eq!(error.exit_code(), exit, "{error}");
        }
    }

    /// The tick reads the OS clock once, in `host_clock`, after the node
    /// reads; no other clock seam exists. Read at run time.
    /// K1 (C9): both entries pass `host_clock` (`run` through `tick`,
    /// `run_class_e` through `class_e_tick`) to the one shared `tick_on`,
    /// which reads the clock once, after the node reads (`on_loopback`'s,
    /// whose session is closed by then).
    #[test]
    fn the_host_clock_is_read_once_after_the_node_reads() {
        let source =
            std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/src/monitor_tick.rs"))
                .unwrap();
        let code = source.split("#[cfg(test)]").next().unwrap();
        let code: String = code
            .lines()
            .filter(|line| !line.trim_start().starts_with("//"))
            .map(|line| format!("{line}\n"))
            .collect();
        assert_eq!(code.matches("SystemTime::now()").count(), 1);
        assert_eq!(code.matches("tick(payload, host_clock)").count(), 1);
        assert_eq!(
            code.matches("class_e_tick(payload, admission, on_loopback, host_clock)")
                .count(),
            1
        );
        assert_eq!(code.matches("host_clock").count(), 3);
        assert_eq!(code.matches("tick_on(").count(), 3);
        assert_eq!(
            code.matches("tick_on(&request, on_loopback, clock, None)")
                .count(),
            1
        );
        assert_eq!(
            code.matches("tick_on(&request, nodes, clock, Some(admitted))")
                .count(),
            1
        );
        assert_eq!(
            code.matches("clock()").count(),
            2,
            "host_clock() and one call"
        );
        let body = &code[code.find("fn tick_on(").unwrap()..];
        let observe = body.find("nodes(request, admitted)?").unwrap();
        let clock = body.find("clock()").unwrap();
        assert!(observe < clock, "the clock is read before the node reads");
        let loopback =
            &code[code.find("fn on_loopback(").unwrap()..code.find("fn tick_on(").unwrap()];
        assert_eq!(loopback.matches("observe_nodes(").count(), 1);
        // The entry's mark reaches the node reads.
        assert!(loopback.contains("        RETRY_PAUSE,\n        admitted,\n    ))"));
        assert!(!loopback.contains("clock"));
    }

    /// The K1 cells' fixed host clock: 2026-11-15T13:08:00Z.
    const NOW: u64 = 1_794_748_080;

    /// A request of `network` (with `genesis` in display order and
    /// `challenge` hex), no store and no Heart, H0 = 1,000.
    fn k1_request(network: &str, genesis: &str, challenge: &str, critical: &[u64]) -> Vec<u8> {
        serde_json::to_vec(&k1_request_value(network, genesis, challenge, critical)).unwrap()
    }

    /// [`k1_request`] as a value; a `MAINNET` request names the Class E
    /// context mode.
    fn k1_request_value(network: &str, genesis: &str, challenge: &str, critical: &[u64]) -> Value {
        let mode = if network == "MAINNET" {
            CLASS_E_CONTEXT_MODE
        } else {
            crate::store_commands::CONTEXT_MODE
        };
        json!({
            "schema": REQUEST_SCHEMA,
            "context_mode": mode,
            "substrate": {
                "network": network,
                "genesis_hash_display": genesis,
                "signet_challenge_hex": challenge,
            },
            "deployment_id_internal": "d7".repeat(32),
            "store_path": null,
            "loopback_ports": [18_443, 18_444],
            "heart_ref": null,
            "first_effective_height": 1_000,
            "critical_heights": critical,
            "mono_ns": 123_456_789,
        })
    }

    /// A TEST_ONLY Profile on the mainnet genesis with H0 1,000, as
    /// `generation` builds it; it is published nowhere.
    fn k1_profile(generation: AnchorRuleGeneration) -> NetworkProfile {
        NetworkProfile::build_for_generation(
            generation,
            bitagi_profile::MAINNET_GENESIS_HASH,
            CoreHeight::new(1_000),
        )
        .unwrap()
    }

    /// A Class E request ([`k1_request_value`]) for `profile`'s deployment.
    fn k1_class_e_request(profile: &NetworkProfile, critical: &[u64]) -> Value {
        let mut request = k1_request_value("MAINNET", &mainnet_genesis_display(), "", critical);
        request["deployment_id_internal"] = json!(lower_hex(deployment_id(profile).as_array()));
        request
    }

    /// The Regtest genesis in display order.
    fn regtest_genesis_display() -> String {
        crate::store_commands::display_hex(bitagi_profile::REGTEST_GENESIS_HASH)
    }

    /// One Class T tick of `payload` on two in-memory nodes at [`NOW`],
    /// as `main.rs` prints it: compact JSON and one LF.
    /// (K1, after the split of `tick`: the Class T entry's own path, `parse`
    /// and `tick_on` with no Class E mark, on in-memory nodes.)
    fn class_t_tick_bytes(payload: &[u8], a: &MemoryNode, b: &MemoryNode) -> Vec<u8> {
        let request = parse(payload).unwrap();
        let document = tick_on(&request, on_memory(a, b), || Some(NOW), None).unwrap();
        let mut bytes = serde_json::to_vec(&document).unwrap();
        bytes.push(b'\n');
        bytes
    }

    /// K1 (contract set 13; A #1138 issuecomment-7828150717 section 4
    /// (iv)): the Class T `monitor tick` stdout bytes are unchanged. Three
    /// Class T ticks of a parsed request on in-memory nodes at a fixed
    /// clock, with no store: Regtest with one critical height reached and
    /// one pending; private Signet (TEST_ONLY challenge `51`) with Node B
    /// one block behind; Regtest with Node B on chain "main" and the
    /// mainnet genesis (`CONTEXT_MISMATCH`). Each document's bytes as
    /// `main.rs` prints them (compact `serde_json::to_vec` and one LF) are
    /// pinned by length and SHA-256, computed on the product code before
    /// K1 changed any of it (base d986e9a43e13a4d794e8e056cd07b5a21a866741).
    /// The nodes panic on every read a tick never makes, the version read
    /// first (K1 C7 (b)).
    #[test]
    fn k1_the_class_t_tick_bytes_are_unchanged() {
        let regtest = *bitagi_profile::REGTEST_GENESIS_HASH.as_internal_bytes();
        let fresh = Some(NOW - 600);
        let node = |chain, genesis, tip| MemoryNode::new(chain, genesis, tip, fresh);
        let signet = |tip| MemoryNode {
            challenge: Some(vec![0x51]),
            ..node(LocalChain::Signet, regtest, tip)
        };
        let cases: [(&str, Vec<u8>, MemoryNode, MemoryNode); 3] = [
            (
                "regtest",
                k1_request("REGTEST", &regtest_genesis_display(), "", &[1_002, 1_009]),
                node(LocalChain::Regtest, regtest, 1_005),
                node(LocalChain::Regtest, regtest, 1_005),
            ),
            (
                "private signet, B behind",
                k1_request("PRIVATE_SIGNET", &regtest_genesis_display(), "51", &[]),
                signet(1_005),
                signet(1_004),
            ),
            (
                "regtest, B on main",
                k1_request("REGTEST", &regtest_genesis_display(), "", &[]),
                node(LocalChain::Regtest, regtest, 1_005),
                node(LocalChain::Main, MAINNET_GENESIS_HASH_INTERNAL, 1_005),
            ),
        ];
        const PINNED: [(usize, &str); 3] = [
            (
                7_207,
                "2820cb2142092ba746595104e5c44caceb2947e0e1fb997e67cfdf2bb4cad45d",
            ),
            (
                6_851,
                "f610f3060b43778d88fbf41ccdcb8988d76a84da7735060be92d197993236b49",
            ),
            (
                6_002,
                "76dffbc9ab222d8542fb8f794baf399a7a87f829150278c0c6840798174fed14",
            ),
        ];
        for ((name, payload, a, b), (length, sha256)) in cases.iter().zip(PINNED) {
            let bytes = class_t_tick_bytes(payload, a, b);
            let text = String::from_utf8_lossy(&bytes);
            assert_eq!(
                (bytes.len(), lower_hex(&bitagi_hash::sha256(&bytes))),
                (length, sha256.to_owned()),
                "{name}: {text}"
            );
            assert_eq!(text.lines().count(), 1, "{name}");
        }
    }

    /// A TEST_ONLY v2 mainnet descriptor (the record hash is a fixture
    /// value, not a node identity).
    fn mainnet_descriptor() -> SubstrateContext {
        SubstrateContext::mainnet(
            BitcoinInternalHash32::from_internal_bytes(MAINNET_GENESIS_HASH_INTERNAL),
            Bytes32::from_array([0x4d; 32]),
        )
        .unwrap()
    }

    fn mainnet_genesis_display() -> String {
        crate::store_commands::display_hex(BitcoinInternalHash32::from_internal_bytes(
            MAINNET_GENESIS_HASH_INTERNAL,
        ))
    }

    /// K1 (C2, the N-P form of set 13): without the Class E mark a mainnet
    /// substrate's node reads stay refused, `CONTEXT_MISMATCH` with nothing
    /// compared, even for a mainnet node, so a lift of the choke point alone
    /// still ends at this site. With the mark, only a node on chain "main"
    /// with no Signet challenge and the mainnet genesis is `READ`.
    #[test]
    fn k1_a_mainnet_node_read_without_the_class_e_mark_is_context_mismatch() {
        let descriptor = mainnet_descriptor();
        let mark = Some(AdmittedClassEMainnet(()));
        let main = MemoryNode::new(
            LocalChain::Main,
            MAINNET_GENESIS_HASH_INTERNAL,
            1_005,
            Some(NOW - 600),
        );
        assert_eq!(
            read_tip(&main, descriptor, None).status,
            NodeStatus::ContextMismatch
        );
        assert_eq!(read_tip(&main, descriptor, mark).status, NodeStatus::Read);
        let observed = observe_nodes(&main, &main, descriptor, 1_000, &[], Duration::ZERO, None);
        assert_eq!(
            observed.nodes.clone().map(|node| node.status),
            [NodeStatus::ContextMismatch; 2]
        );
        assert!(observed.compared.is_empty());
        let regtest = *bitagi_profile::REGTEST_GENESIS_HASH.as_internal_bytes();
        for (name, node) in [
            (
                "regtest chain",
                MemoryNode {
                    chain: LocalChain::Regtest,
                    ..main.clone()
                },
            ),
            (
                "signet chain",
                MemoryNode {
                    chain: LocalChain::Signet,
                    challenge: Some(vec![0x51]),
                    ..main.clone()
                },
            ),
            (
                "a challenge",
                MemoryNode {
                    challenge: Some(vec![0x51]),
                    ..main.clone()
                },
            ),
            (
                "another genesis",
                MemoryNode {
                    genesis: regtest,
                    ..main.clone()
                },
            ),
        ] {
            assert_eq!(
                read_tip(&node, descriptor, mark).status,
                NodeStatus::ContextMismatch,
                "{name}"
            );
        }
    }

    /// K1 C8 (#1031 M4 on the Class E arm; P17, CON:123, CON:339): a Class E
    /// document never reports READY as `MEASURED` true. With the Class E
    /// mark, a CURRENT Heart at D 928 and at D 2,015 and a clear agreed tip
    /// (both mainnet nodes `READ`, a fresh tip), READY is `NOT_MEASURED`
    /// `NO_CORE_REPORT`; at D 927 it is a measured false. The Class T
    /// document of the same reading has the same READY: one gate, both arms.
    #[test]
    fn k1_m4_a_class_e_document_never_reports_ready_measured_true() {
        let descriptor = mainnet_descriptor();
        let profile = k1_profile(AnchorRuleGeneration::D3_5);
        let payload = serde_json::to_vec(&k1_class_e_request(&profile, &[])).unwrap();
        let request = parse_class_e(&payload, &descriptor, &profile, &class_t_session).unwrap();
        let mark = Some(AdmittedClassEMainnet(()));
        let main = MemoryNode::new(
            LocalChain::Main,
            MAINNET_GENESIS_HASH_INTERNAL,
            1_005,
            Some(NOW - 600),
        );
        let observed = observe_nodes(&main, &main, descriptor, 1_000, &[], Duration::ZERO, mark);
        assert_eq!(
            observed.nodes.clone().map(|node| node.status),
            [NodeStatus::Read; 2]
        );
        let age = tip_age([Some(NOW - 600); 2], Some(NOW));
        let birth = OutPoint::new(
            BitcoinInternalHash32::from_internal_bytes([0x81; 32]),
            bitagi_types::OutputIndex::new(1),
        );
        let not_measured =
            json!({"status": "NOT_MEASURED", "value": null, "reason": "NO_CORE_REPORT"});
        let measured_false = json!({"status": "MEASURED", "value": false});
        for (d, expected) in [
            (928, &not_measured),
            (2_015, &not_measured),
            (927, &measured_false),
        ] {
            let store = StoreReading {
                state: StoreState::Synced,
                snapshot: None,
                judge_tip: None,
                heart: HeartReading::Current {
                    position: HeartPosition {
                        birth_anchor: birth,
                        current_anchor: birth,
                        anchor_height: 1_000,
                        last_valid_beat_height: 3_016,
                        last_timely_beat_height: 3_016,
                        tip: 3_016 - d,
                    },
                    countdown: Value::Null,
                },
            };
            let class_e = document(&request, &observed, Some(NOW), age, &store, mark);
            assert_eq!(class_e["release_class"], "E");
            assert_eq!(class_e["alarms"][0]["raised"], false, "AL-0a, D {d}");
            assert_eq!(class_e["alarms"][1]["raised"], false, "AL-0b, D {d}");
            assert_eq!(&class_e["ready"], expected, "D {d}");
            let class_t = document(&request, &observed, Some(NOW), age, &store, None);
            assert_eq!(class_t["ready"], class_e["ready"], "D {d}");
        }
    }

    /// K1: the Class E parse takes the Class T parse's members after the
    /// context, with the same values and the same refusals; only the
    /// context differs (its mode, network and descriptor), so the two
    /// parses cannot drift apart unseen.
    #[test]
    fn k1_the_class_e_parse_takes_the_class_t_members_after_the_context() {
        let descriptor = mainnet_descriptor();
        let class_t = k1_request_value("REGTEST", &regtest_genesis_display(), "", &[1_002]);
        let profile = k1_profile(AnchorRuleGeneration::D3_5);
        let class_e = k1_class_e_request(&profile, &[1_002]);
        let parsed = |value: &Value| {
            let bytes = serde_json::to_vec(value).unwrap();
            (
                parse(&bytes),
                parse_class_e(&bytes, &descriptor, &profile, &class_t_session),
            )
        };
        let (t, e) = (parsed(&class_t).0.unwrap(), parsed(&class_e).1.unwrap());
        assert_eq!(
            (
                t.ports,
                t.h0,
                &t.critical,
                t.mono_ns,
                t.store.is_some(),
                t.heart
            ),
            (
                e.ports,
                e.h0,
                &e.critical,
                e.mono_ns,
                e.store.is_some(),
                e.heart
            )
        );
        assert_eq!(e.substrate, descriptor);
        assert_eq!(e.context["context_mode"], CLASS_E_CONTEXT_MODE);
        assert_eq!(e.context["substrate_network"], "MAINNET");
        assert_eq!(
            t.context["context_mode"],
            crate::store_commands::CONTEXT_MODE
        );
        let heart = json!({
            "deployment_id_internal": "d7".repeat(32),
            "register_txid_display": "81".repeat(32),
        });
        let sixteen_and_one: Vec<u64> = (1..=17).collect();
        for (member, value) in [
            ("schema", json!("BITAGI_OTHER")),
            ("store_path", json!("relative/store.sqlite3")),
            ("store_path", json!(7)),
            ("loopback_ports", json!([18_443, 18_443])),
            ("loopback_ports", json!([18_443])),
            ("heart_ref", heart),
            ("first_effective_height", json!(0)),
            ("first_effective_height", json!(-1)),
            ("critical_heights", json!([1_003, 1_002])),
            ("critical_heights", json!(sixteen_and_one)),
            ("mono_ns", json!("1")),
            ("unknown_member", json!(1)),
        ] {
            let (mut t, mut e) = (class_t.clone(), class_e.clone());
            t[member] = value.clone();
            e[member] = value;
            let (t, e) = (parsed(&t).0.err().unwrap(), parsed(&e).1.err().unwrap());
            assert_eq!(t, e, "{member}");
        }
        let big = vec![b' '; MAX_REQUEST_BYTES + 1];
        let (t, e) = (
            parse(&big).err().unwrap(),
            parse_class_e(&big, &descriptor, &profile, &class_t_session)
                .err()
                .unwrap(),
        );
        assert_eq!(t, e);
    }

    /// K1 (2026-12-21; A #1138 issuecomment-7828162356 section 2,
    /// issuecomment-7828205506): the store is judged under the generation of
    /// the entry. A Class E request takes its admitted Profile's, D3.5 or
    /// D3.6, and only that Profile's deployment id; the other generation's
    /// deployment, or any other, is exit 2 `PROFILE_DEPLOYMENT` and is not
    /// tried under it. A Class T request is D3.5.
    #[test]
    fn k1_a_class_e_request_takes_its_generation_and_deployment_from_the_profile() {
        let descriptor = mainnet_descriptor();
        let (d3_5, d3_6) = (
            k1_profile(AnchorRuleGeneration::D3_5),
            k1_profile(AnchorRuleGeneration::D3_6),
        );
        assert_ne!(deployment_id(&d3_5), deployment_id(&d3_6));
        let refused = CommandError::Request {
            code: "PROFILE_DEPLOYMENT",
            path: "deployment_id_internal",
        };
        assert_eq!(refused.exit_code(), 2);
        for (own, other, generation) in [
            (&d3_5, &d3_6, AnchorRuleGeneration::D3_5),
            (&d3_6, &d3_5, AnchorRuleGeneration::D3_6),
        ] {
            let bytes = serde_json::to_vec(&k1_class_e_request(own, &[])).unwrap();
            let request = parse_class_e(&bytes, &descriptor, own, &class_t_session).unwrap();
            assert_eq!(request.generation, generation);
            assert_eq!(
                parse_class_e(&bytes, &descriptor, other, &class_t_session)
                    .err()
                    .unwrap(),
                refused
            );
            let mut unnamed = k1_class_e_request(own, &[]);
            unnamed["deployment_id_internal"] = json!("d7".repeat(32));
            let bytes = serde_json::to_vec(&unnamed).unwrap();
            assert_eq!(
                parse_class_e(&bytes, &descriptor, own, &class_t_session)
                    .err()
                    .unwrap(),
                refused
            );
        }
        let class_t = k1_request("REGTEST", &regtest_genesis_display(), "", &[]);
        assert_eq!(
            parse(&class_t).unwrap().generation,
            AnchorRuleGeneration::D3_5
        );
    }
}

/// K1 (contract set 13): in-memory nodes for the unit cells that tick with
/// no loopback port, here and in `class_e_witness/tests.rs`. A node answers
/// only the three reads a tick makes (`getblockchaininfo`, `getblockhash`,
/// `getbestblockhash`); every other call panics, the version read
/// (`network_info`) included, so a cell that passes made no other read
/// (K1 C7 (b)).
#[cfg(test)]
pub(crate) mod memory_nodes {
    use super::{AdmittedClassEMainnet, ClassEMonitorAdmission, Observed, Request};
    use crate::command_io::CommandError;
    use bitagi_bitcoin::preflight_rpc::{
        BlockFeePercentiles, BlockchainInfo, DeploymentInfo, FeeEstimate, LocalChain,
        MempoolAcceptance, MempoolEntry, NetworkInfo, ObservedSignetChallenge, PreflightRpcError,
        PreflightRpcRead, PrevoutView, RpcTxOut,
    };
    use bitagi_bitcoin::{BitcoinRpcRead, RpcBlockHeader, RpcReadError};
    use serde_json::Value;

    /// The node reads of a tick on two memory nodes, as `on_loopback`
    /// makes them on the loopback nodes (no pause between attempts).
    pub(super) fn on_memory<'n>(
        a: &'n MemoryNode,
        b: &'n MemoryNode,
    ) -> impl FnOnce(&Request<'_>, Option<AdmittedClassEMainnet>) -> Result<Observed, CommandError> + 'n
    {
        move |request: &Request<'_>, admitted: Option<AdmittedClassEMainnet>| {
            Ok(super::observe_nodes(
                a,
                b,
                request.substrate,
                request.h0,
                &request.critical,
                std::time::Duration::ZERO,
                admitted,
            ))
        }
    }

    /// K1: the Class E entry (`class_e_tick`) on `payload` under
    /// `admission`, on two memory nodes at the clock `now`, or, with
    /// `nodes` none, with a node read or a clock read that panics (the
    /// refusal cells: nothing is read before them).
    pub(crate) fn class_e_tick_on(
        payload: &[u8],
        admission: &ClassEMonitorAdmission<'_>,
        nodes: Option<(&MemoryNode, &MemoryNode)>,
        now: u64,
    ) -> Result<Value, CommandError> {
        match nodes {
            Some((a, b)) => super::class_e_tick(payload, admission, on_memory(a, b), || Some(now)),
            None => super::class_e_tick(
                payload,
                admission,
                |_: &Request<'_>, _| -> Result<Observed, CommandError> {
                    panic!("a node was read")
                },
                || -> Option<u64> { panic!("the clock was read") },
            ),
        }
    }

    /// One node: its chain label and Signet challenge, its genesis, its
    /// tip height and the tip's MTP. Its block at a height above 0 is
    /// [`block`]; it has none above its tip.
    #[derive(Debug, Clone)]
    pub(crate) struct MemoryNode {
        pub(crate) chain: LocalChain,
        pub(crate) challenge: Option<Vec<u8>>,
        pub(crate) genesis: [u8; 32],
        pub(crate) tip: u64,
        pub(crate) mtp: Option<u64>,
    }

    /// Every memory node's block at `height` (above 0).
    pub(crate) fn block(height: u64) -> [u8; 32] {
        let mut hash = [0xb7; 32];
        hash[..8].copy_from_slice(&height.to_be_bytes());
        hash
    }

    impl MemoryNode {
        pub(crate) const fn new(
            chain: LocalChain,
            genesis: [u8; 32],
            tip: u64,
            mtp: Option<u64>,
        ) -> Self {
            Self {
                chain,
                challenge: None,
                genesis,
                tip,
                mtp,
            }
        }

        fn hash(&self, height: u64) -> Option<[u8; 32]> {
            match height {
                0 => Some(self.genesis),
                _ if height <= self.tip => Some(block(height)),
                _ => None,
            }
        }
    }

    fn never(call: &str) -> ! {
        panic!("a tick never calls {call}")
    }

    impl BitcoinRpcRead for MemoryNode {
        fn get_block_count(&self) -> Result<u64, RpcReadError> {
            never("getblockcount")
        }
        fn get_best_block_hash(&self) -> Result<[u8; 32], RpcReadError> {
            self.hash(self.tip).ok_or(RpcReadError::Unsupported)
        }
        fn get_block_hash(&self, height: u64) -> Result<[u8; 32], RpcReadError> {
            self.hash(height).ok_or(RpcReadError::Unsupported)
        }
        fn get_block_header(&self, _: [u8; 32]) -> Result<RpcBlockHeader, RpcReadError> {
            never("getblockheader")
        }
        fn get_block_hex(&self, _: [u8; 32]) -> Result<String, RpcReadError> {
            never("getblock")
        }
    }

    impl PreflightRpcRead for MemoryNode {
        fn network_info(&self) -> Result<NetworkInfo, PreflightRpcError> {
            never("getnetworkinfo (a version read)")
        }
        fn blockchain_info(&self) -> Result<BlockchainInfo, PreflightRpcError> {
            Ok(BlockchainInfo {
                chain: self.chain,
                height_u64: self.tip,
                headers_u64: self.tip,
                best_block_hash_internal: self.hash(self.tip).unwrap(),
                initial_block_download: false,
                pruned: false,
                signet_challenge: self
                    .challenge
                    .as_deref()
                    .map(|bytes| ObservedSignetChallenge::from_bytes(bytes).unwrap()),
                median_time_u64: self.mtp,
            })
        }
        fn deployment_info(&self, _: [u8; 32]) -> Result<DeploymentInfo, PreflightRpcError> {
            never("getdeploymentinfo")
        }
        fn txout(
            &self,
            _: [u8; 32],
            _: u32,
            _: PrevoutView,
        ) -> Result<Option<RpcTxOut>, PreflightRpcError> {
            never("gettxout")
        }
        fn test_mempool_accept(
            &self,
            _: &[u8],
            _: u64,
        ) -> Result<MempoolAcceptance, PreflightRpcError> {
            never("testmempoolaccept")
        }
        fn estimate_smart_fee(&self) -> Result<FeeEstimate, PreflightRpcError> {
            never("estimatesmartfee")
        }
        fn block_fee_percentiles(
            &self,
            _: [u8; 32],
        ) -> Result<BlockFeePercentiles, PreflightRpcError> {
            never("getblockstats")
        }
        fn mempool_entry(&self, _: [u8; 32]) -> Result<MempoolEntry, PreflightRpcError> {
            never("getmempoolentry")
        }
        fn raw_transaction_in_block(
            &self,
            _: [u8; 32],
            _: [u8; 32],
        ) -> Result<Vec<u8>, PreflightRpcError> {
            never("getrawtransaction")
        }
    }
}
