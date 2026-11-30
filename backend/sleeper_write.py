"""sleeper_write.py — adapter for Sleeper's undocumented authenticated write API
("Send in Sleeper").

⚠️ FLAGGED-BETA / ToS-adverse. See docs/plans/sleeper-write-capture-runbook.md §C4:
Sleeper publishes only a *read-only* public API and no sanctioned write API. This
module reproduces the private `propose_trade` GraphQL mutation captured from live
web traffic on 2026-07-02. It is gated everywhere by the `trade.send_in_sleeper`
feature flag (default OFF). The user's Sleeper token is a **full-account
credential** — it is encrypted at rest (Fernet) and must never be logged.

Captured facts (runbook §C1–C3):
  - endpoint : POST https://sleeper.com/graphql   (single endpoint, op per call)
  - headers  : content-type: application/json
               x-sleeper-graphql-op: <operationName>
               authorization: <JWT>               (RAW token, NO "Bearer " prefix —
                                                   365-day HS256; verified 2026-07-08)
               + browser UA/origin/referer to clear Cloudflare (see _BROWSER_HEADERS)
  - propose_trade encodes *every* traded player in BOTH k_adds and k_drops,
    paired positionally with roster_ids:
        v_adds[i]  = roster_id that RECEIVES  k_adds[i]
        v_drops[i] = roster_id that GIVES UP  k_drops[i]
    league_id + draft_picks are inlined into the query string; adds/drops ride
    as variables. draft_picks elements are produced server-side by
    `server._sleeper_encode_ftf_picks` via `encode_draft_pick`; field 1 =
    original-owner roster id (captured, unconfirmed on a multi-owner pick —
    Q-037).
  - ⚠️ FAAB (`waiver_budget`) is UNRESOLVED — treat it as unimplemented, not
    merely untested. The [{sender,receiver,amount}] shape below is an
    INFERENCE: the 2026-07-02 capture only ever showed `waiver_budget: []`, so
    no non-empty value has ever been observed. The public __schema dump says
    the arg is `[String]` — and it is demonstrably right about draft_picks.
    If so the shape is wrong at the TYPE level, which the 2026-08-13
    bare-key encoding fix does not address (it makes the document parseable,
    not acceptable). Get a real FAAB capture first — see living-memory Q-016.

This module has no Flask / DB imports on purpose — it is pure and unit-testable.
The HTTP call is injectable via `_opener` so tests never touch the network.
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import write_outcome as _write_outcome

SLEEPER_GRAPHQL_URL = "https://sleeper.com/graphql"
_HTTP_TIMEOUT = 15
_ENV_KEY = "SLEEPER_TOKEN_KEY"  # Fernet key (base64) — set in secrets.local.env / Render

# Sleeper's GraphQL sits behind Cloudflare, which bans requests whose "browser
# signature" looks like automation (Cloudflare error 1010). Python's default
# urllib User-Agent (`Python-urllib/x.y`) trips that instantly. Presenting a
# real browser UA + the origin/referer/accept headers a sleeper.com fetch
# carries is what gets the server-side call past the 1010 block — the same
# thing the browser (and other trade apps) send for free. Not auth: the
# token rides separately in `authorization` (raw, no "Bearer " — see _post_graphql).
_BROWSER_HEADERS = {
    "user-agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "origin": "https://sleeper.com",
    "referer": "https://sleeper.com/",
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
}


# ---------------------------------------------------------------------------
# Errors — the caller maps these to an HTTP response + deep-link fallback.
# ---------------------------------------------------------------------------

class SleeperWriteError(Exception):
    """A write to Sleeper failed. `kind` steers the caller's handling:
      'auth'    → token missing/expired/rejected → prompt reconnect
      'network' → transport problem → retry / deep-link fallback
      'config'  → server misconfigured (no key / lib) → 503, feature dark
      'error'   → everything else → deep-link fallback
    """

    def __init__(self, message: str, *, kind: str = "error", detail: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.detail = detail


class SleeperAuthError(SleeperWriteError):
    """Token missing / expired / rejected. Caller should drop the stored token
    and prompt the user to reconnect Sleeper."""

    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message, kind="auth", detail=detail)


# ---------------------------------------------------------------------------
# Token encryption at rest (Fernet). Key comes from the environment; if it is
# missing we fail closed (config error) rather than store a plaintext token.
# ---------------------------------------------------------------------------

def _fernet():
    try:
        from cryptography.fernet import Fernet
    except Exception as e:  # pragma: no cover - import guard
        raise SleeperWriteError("cryptography package not installed", kind="config", detail=str(e))
    key = (os.environ.get(_ENV_KEY) or "").strip()
    if not key:
        raise SleeperWriteError(f"{_ENV_KEY} is not set — cannot store/read Sleeper tokens", kind="config")
    try:
        return Fernet(key.encode("ascii"))
    except Exception as e:
        raise SleeperWriteError(f"{_ENV_KEY} is not a valid Fernet key", kind="config", detail=str(e))


def token_encryption_available() -> bool:
    """True if a usable encryption key is configured (feature can operate)."""
    try:
        _fernet()
        return True
    except SleeperWriteError:
        return False


def encrypt_token(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_token(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except SleeperWriteError:
        raise
    except Exception as e:
        raise SleeperWriteError("could not decrypt stored Sleeper token", kind="config", detail=str(e))


# ---------------------------------------------------------------------------
# JWT introspection — read-only, NO signature verification. We only need the
# self-contained claims (sleeper user_id + exp) that C1 confirmed are present.
# ---------------------------------------------------------------------------

def token_claims(jwt: str) -> dict:
    """Return the decoded (unverified) JWT payload, or {} if unparseable."""
    try:
        payload_b64 = jwt.split(".")[1]
        payload_b64 += "=" * (-len(payload_b64) % 4)
        return json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:
        return {}


def token_expiry(jwt: str) -> int | None:
    """The JWT `exp` (unix seconds), or None if absent/unparseable."""
    exp = token_claims(jwt).get("exp")
    try:
        return int(exp) if exp is not None else None
    except (TypeError, ValueError):
        return None


def token_sleeper_user_id(jwt: str) -> str | None:
    uid = token_claims(jwt).get("user_id")
    return str(uid) if uid is not None else None


def is_expired(jwt: str, *, skew: int = 0) -> bool:
    """True if the token is already past (or within `skew`s of) expiry."""
    exp = token_expiry(jwt)
    return exp is not None and exp <= (time.time() + skew)


# ---------------------------------------------------------------------------
# Live-token oracle — the P1 verification probe (account-auth plan §2c).
# ---------------------------------------------------------------------------

def verify_token_live(token: str, *, _opener=None) -> dict:
    """Prove a captured Sleeper JWT is REAL by exercising it once against
    Sleeper's authenticated GraphQL endpoint.

    Why: token_claims() decodes WITHOUT verifying the HS256 signature
    (Sleeper's signing key is private), so a forged token can carry any
    user_id claim. Sleeper itself is the signature oracle: its auth
    middleware rejects an invalid token with 401 "Your token is invalid."
    before the query even executes (verified 2026-07-08 — a well-formed
    propose_trade body 401'd purely on a bad authorization header).

    The probe is a schema-independent no-op query (`__typename` is valid
    against any GraphQL schema), so it reads nothing and writes nothing.

    Returns the parsed `_post_graphql` result dict when the token passed
    auth (the only success condition that matters). Raises:
      SleeperAuthError  → Sleeper rejected the token (forged / dead / revoked)
      SleeperWriteError → transport/config problem — INCONCLUSIVE; callers
                          must treat this as "not proven", never as forged.
    """
    body = {
        "operationName": "ftf_token_probe",
        "variables": {},
        "query": "query ftf_token_probe { __typename }",
    }
    return _post_graphql("ftf_token_probe", token, body, _opener=_opener)


# ---------------------------------------------------------------------------
# propose_trade — payload construction (verbatim structure from the capture).
# ---------------------------------------------------------------------------

# Placeholders are replaced (not .format()'d) to avoid brace-escaping bugs in
# the GraphQL body. league_id + draft_picks + waiver_budget are inlined exactly
# as Sleeper's own web client sends them.
_PROPOSE_TRADE_TEMPLATE = (
    'mutation propose_trade($k_adds: [String], $v_adds: [Int], $k_drops: [String], $v_drops: [Int]) {\n'
    '        propose_trade(league_id: "__LEAGUE_ID__",draft_picks: __DRAFT_PICKS__,'
    'k_adds: $k_adds,v_adds: $v_adds,k_drops: $k_drops,v_drops: $v_drops,waiver_budget: __WAIVER_BUDGET__){\n'
    '          adds\n          consenter_ids\n          created\n          creator\n          drops\n'
    '          league_id\n          leg\n          metadata\n          roster_ids\n          settings\n'
    '          status\n          status_updated\n          transaction_id\n          draft_picks\n'
    '          type\n          player_map\n          waiver_budget\n        }\n      }'
)


@dataclass
class ProposeTradeRequest:
    league_id: str
    my_roster_id: int          # the proposing user's roster
    their_roster_id: int       # the counterparty's roster
    give_player_ids: list      # players I send    (my_roster  -> their_roster)
    receive_player_ids: list   # players I receive (their_roster -> my_roster)
    draft_picks: list | None = None      # "orig,season,round,from,to" strings, server-encoded by encode_draft_pick — never client-supplied
    waiver_budget: list | None = None    # [{sender, receiver, amount}]


def _is_valid_pick_str(p) -> bool:
    parts = str(p).split(",")
    return len(parts) == 5 and all(x.strip().lstrip("-").isdigit() for x in parts)


def encode_draft_pick(orig_roster_id: int, season: int, round_: int,
                      from_roster_id: int, to_roster_id: int) -> str:
    """One Sleeper `draft_picks` element: "<orig>,<season>,<round>,<from>,<to>".

    Captured shape (runbook §C2, 2026-07-02): fields 2-5 and both live examples
    ("11,2026,1,1,2", "1,2027,4,2,1") are OBSERVED. Field 1 is captured as the
    ORIGINAL-owner roster id but has not been confirmed on a pick that has
    changed hands (living-memory Q-037) — if Sleeper wanted the current holder
    there, only acquired picks would fail, visibly (GraphQL error → 502).
    `from` is the roster giving the pick up, `to` the roster receiving it.
    Output always satisfies _is_valid_pick_str.
    """
    return f"{int(orig_roster_id)},{int(season)},{int(round_)},{int(from_roster_id)},{int(to_roster_id)}"


_GRAPHQL_NAME_RE = re.compile(r"^[_A-Za-z][_0-9A-Za-z]*$")


def _graphql_object_literal(v) -> str:
    """Serialize a value as a GraphQL *literal* for inlining into query text.

    GraphQL object literals use BARE keys; json.dumps quotes them, which is
    invalid GraphQL syntax ({"sender": 1} must be {sender:1}). Scalars and
    lists of scalars are unaffected — JSON and GraphQL agree there — which is
    why __DRAFT_PICKS__ (a list of strings) still uses json.dumps unchanged.

    Keys are validated against the GraphQL Name grammar and rejected
    otherwise: a bare key is UNQUOTED in the output, so an unvalidated key
    would be a direct injection into the query text.
    """
    if isinstance(v, dict):
        for k in v:
            if not isinstance(k, str) or not _GRAPHQL_NAME_RE.match(k):
                raise SleeperWriteError(
                    f"invalid GraphQL object key: {k!r}", kind="error")
        return "{" + ",".join(
            f"{k}:{_graphql_object_literal(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ",".join(_graphql_object_literal(x) for x in v) + "]"
    return json.dumps(v)  # scalars: JSON and GraphQL agree


def build_propose_trade_body(req: ProposeTradeRequest) -> dict:
    """Build the exact GraphQL request body for propose_trade.

    Every traded player appears in BOTH k_adds and k_drops; the paired
    v_adds / v_drops carry the receiving / giving roster_ids.
    """
    lid = str(req.league_id)
    if not lid.isdigit():
        raise SleeperWriteError("league_id must be a numeric string", kind="error")
    if req.my_roster_id == req.their_roster_id:
        raise SleeperWriteError("cannot trade with your own roster", kind="error")
    if not req.give_player_ids and not req.receive_player_ids and not (req.draft_picks or []):
        raise SleeperWriteError("trade has no assets on either side", kind="error")

    k_adds: list = []
    v_adds: list = []
    k_drops: list = []
    v_drops: list = []

    # players I receive → added to my roster, dropped from theirs
    for pid in req.receive_player_ids:
        k_adds.append(str(pid)); v_adds.append(int(req.my_roster_id))
        k_drops.append(str(pid)); v_drops.append(int(req.their_roster_id))
    # players I give → added to their roster, dropped from mine
    for pid in req.give_player_ids:
        k_adds.append(str(pid)); v_adds.append(int(req.their_roster_id))
        k_drops.append(str(pid)); v_drops.append(int(req.my_roster_id))

    picks = [str(p) for p in (req.draft_picks or [])]
    for p in picks:
        if not _is_valid_pick_str(p):
            raise SleeperWriteError(f"invalid draft-pick encoding: {p!r}", kind="error")

    query = (
        _PROPOSE_TRADE_TEMPLATE
        .replace("__LEAGUE_ID__", lid)
        .replace("__DRAFT_PICKS__", json.dumps(picks))
        # NOT json.dumps: waiver_budget is a list of OBJECTS, and GraphQL
        # object literals need bare keys ({sender:1}, not {"sender":1}).
        # Dormant until FAAB trades populate this; fixed ahead of the device
        # transport's strict guard (LLD 2026-08-13 §7.0).
        .replace("__WAIVER_BUDGET__", _graphql_object_literal(req.waiver_budget or []))
    )
    return {
        "operationName": "propose_trade",
        "variables": {"k_adds": k_adds, "v_adds": v_adds, "k_drops": k_drops, "v_drops": v_drops},
        "query": query,
    }


# ---------------------------------------------------------------------------
# HTTP issue. `_opener` is injectable so unit tests never hit the network.
# ---------------------------------------------------------------------------

def _post_graphql(op: str, token: str, body: dict, *, _opener=None) -> dict:
    node = _post_graphql_data(op, token, body, _opener=_opener) or {}
    return {"transaction_id": node.get("transaction_id"), "status": node.get("status"), "raw": node}


def _post_graphql_data(op: str, token: str, body: dict, *, _opener=None):
    """POST one GraphQL operation and return its `data[op]` value as Sleeper
    sent it (an object for the mutations, a list for the offers read), with
    the trade path's transport, auth classification and observability."""
    if not token:
        raise SleeperAuthError("no Sleeper token available")

    data = json.dumps(body).encode("utf-8")
    from . import review_world as _rw
    if _rw.text_names_review(data):
        # Review account: a made-up league or manager is never sent to Sleeper.
        raise SleeperWriteError("review account: nothing is sent to Sleeper",
                                kind="error")
    request = urllib.request.Request(SLEEPER_GRAPHQL_URL, data=data, method="POST")
    request.add_header("content-type", "application/json")
    request.add_header("x-sleeper-graphql-op", op)
    # Sleeper's GraphQL wants the RAW token in `authorization` — NOT
    # `Bearer <token>`. Verified 2026-07-08 against the live API by replaying a
    # real request from a logged-in sleeper.com session: bare token → 200,
    # `Bearer `-prefixed → 401 "Your token is invalid." (The 2026-07-02 capture
    # recorded a Bearer prefix; Sleeper has since dropped it, or it was misread.)
    request.add_header("authorization", token)
    # Look like a real sleeper.com fetch so Cloudflare doesn't 1010-ban us.
    for _hk, _hv in _BROWSER_HEADERS.items():
        request.add_header(_hk, _hv)

    opener = _opener or urllib.request.urlopen
    # obs.api_events — instrument the REAL network path only (`_opener` is
    # test-injected). The token/authorization header is NEVER a prop; only
    # the op class, status, latency and SleeperWriteError.kind are captured.
    from . import api_observability as _api_obs
    with _api_obs.observe_call("sleeper", f"graphql.{op}", method="POST",
                               active=_opener is None) as _ob:
        try:
            with opener(request, timeout=_HTTP_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            try:
                raw = e.read().decode("utf-8")
            except Exception:
                raw = ""
            if e.code in (401, 403):
                raise SleeperAuthError(f"Sleeper rejected the token (HTTP {e.code})", detail=raw[:500])
            raise SleeperWriteError(f"Sleeper returned HTTP {e.code}", detail=raw[:500])
        except urllib.error.URLError as e:
            raise SleeperWriteError("network error contacting Sleeper", kind="network", detail=str(e))

        try:
            parsed = json.loads(raw)
        except Exception:
            raise SleeperWriteError("non-JSON response from Sleeper", detail=raw[:500])

        # GraphQL surfaces errors as HTTP 200 with an "errors" array.
        errors = parsed.get("errors") if isinstance(parsed, dict) else None
        if errors:
            dump = json.dumps(errors)[:500]
            # #428 — `detail` is Sleeper's own sentence (the first error's
            # `message`, e.g. "These draft picks cannot be traded.") because
            # the fielded client renders it verbatim; the JSON dump is the
            # fallback when no error carries a message. The auth-word scan
            # still reads the FULL dump so a hint outside `message` (an
            # `extensions.code`, a `path`) keeps classifying as auth.
            first = errors[0] if isinstance(errors, list) and errors else None
            msg = (first.get("message") if isinstance(first, dict) else None)
            detail = str(msg).strip()[:500] if msg else dump
            low = dump.lower()
            if any(w in low for w in ("auth", "unauth", "token", "forbidden", "login")):
                raise SleeperAuthError("Sleeper auth error", detail=detail)
            raise SleeperWriteError("Sleeper GraphQL error", detail=detail)

        _ob.ok(status=200, response_bytes=len(raw))
        return ((parsed.get("data") or {}) if isinstance(parsed, dict) else {}).get(op)


def propose_trade(token: str, req: ProposeTradeRequest, *, _opener=None) -> dict:
    """Issue the captured propose_trade mutation.

    Returns {transaction_id, status, raw}. `status` is "proposed" on success.
    Raises SleeperAuthError on auth failure, SleeperWriteError otherwise.
    """
    return _post_graphql("propose_trade", token, build_propose_trade_body(req), _opener=_opener)


def reject_trade(token: str, league_id, transaction_id, leg: int = 1, *, _opener=None) -> dict:
    """Reject a pending proposal (captured adjacent op). Same auth path."""
    lid, tid = str(league_id), str(transaction_id)
    if not lid.isdigit() or not tid.isdigit():
        raise SleeperWriteError("league_id and transaction_id must be numeric", kind="error")
    query = (
        "mutation reject_trade {\n"
        f'        reject_trade(league_id: "{lid}",transaction_id: "{tid}",leg: {int(leg)}){{\n'
        "          status\n          transaction_id\n          metadata\n        }\n      }"
    )
    body = {"operationName": "reject_trade", "variables": {}, "query": query}
    return _post_graphql("reject_trade", token, body, _opener=_opener)


# ---------------------------------------------------------------------------
# The signed-in user's own trade offers — a READ (offer-learnings WS2b, flag
# `trade.sleeper_offer_import`). Shape: docs/plans/offer-learnings/
# sleeper-offers-read.md. Only `league_id`, `type_filters` and `limit` are
# sent (the arguments the capture exercised); no status filter, so every
# status comes back. The selection set is the trade fields the app reads and
# nothing else: no `player_map`, no message or chat field exists on it.
# `metadata` and `settings` are opaque JSON scalars; the caller reads only
# `metadata.rejecter_id`, `settings.is_counter` and `settings.expires_at`
# from them and never stores either object.
# ---------------------------------------------------------------------------

OFFERS_READ_OP = "league_transactions_filtered"
OFFERS_READ_LIMIT = 200
_OFFERS_READ_QUERY = (
    "query league_transactions_filtered($league_id: String!, $type_filters: [String], "
    "$limit: Int) {\n"
    "        league_transactions_filtered(league_id: $league_id, type_filters: $type_filters, "
    "limit: $limit) {\n"
    "          transaction_id\n          type\n          status\n          created\n"
    "          status_updated\n          creator\n          roster_ids\n          consenter_ids\n"
    "          adds\n          drops\n          draft_picks\n          waiver_budget\n"
    "          metadata\n          settings\n        }\n      }"
)


def build_trade_offers_body(league_id, *, limit: int = OFFERS_READ_LIMIT) -> dict:
    lid = str(league_id)
    if not lid.isdigit():
        raise SleeperWriteError("league_id must be a numeric string", kind="error")
    return {
        "operationName": OFFERS_READ_OP,
        "variables": {"league_id": lid, "type_filters": ["trade"], "limit": int(limit)},
        "query": _OFFERS_READ_QUERY,
    }


def league_trade_offers(token: str, league_id, *, limit: int = OFFERS_READ_LIMIT,
                        _opener=None) -> list:
    """The signed-in user's trade transactions in one league (every status).
    Same transport, auth classification and redaction as Send in Sleeper.
    Raises SleeperAuthError / SleeperWriteError; an answer that is not a
    list raises SleeperWriteError (nothing is read from it)."""
    data = _post_graphql_data(OFFERS_READ_OP, token,
                              build_trade_offers_body(league_id, limit=limit), _opener=_opener)
    if not isinstance(data, list):
        raise SleeperWriteError("unexpected offers answer from Sleeper", kind="error")
    return [t for t in data if isinstance(t, dict)]


# ---------------------------------------------------------------------------
# D1 free-agent moves (docs/plans/sleeper-fa-write/): add, add+drop, and (under
# R15.8 D5) waiver claims, made on the user's behalf.
#
# ⚠️ THE SHAPES ARE NOT CAPTURED YET (capture.md §2, Q1–Q8: operator-driven
# capture pending). Nothing below may guess one. Until the capture commit
# fills `build_fa_move_body` / `read_fa_move_result` and flips the two
# constants below:
#   * `fa_move` refuses before building or sending anything (kind 'config');
#   * the server's capability answers `handoff` and its move route 404s, so
#     `fa_move` is never even reached (server._fa_move_live).
# What IS built: the request type, the outcome-classified transport (the
# backend/write_outcome.py rules, which `_post_graphql` above predates), and
# the timeout table the 76 s worst case is pinned against.
# ---------------------------------------------------------------------------

FA_MOVE_SHAPES_CAPTURED = False   # add / add+drop (capture Q1, Q2)
FA_CLAIM_SHAPE_CAPTURED = False   # waiver claim (capture Q3); claims also need consent v2

# Per-call socket timeouts on the move's write path, in call order. One
# GraphQL write today; the capture commit appends any call it adds. Contract
# §5: the write path's timeouts sum to ≤ 46 s, so with the server's 30 s
# preflight budget the worst case stays 76 s (server.FA_MOVE_SERVER_WORST_CASE_S,
# pinned by test_fa_move_route.py).
FA_MOVE_WRITE_TIMEOUTS_S: tuple[int, ...] = (_HTTP_TIMEOUT,)

# Auth words in a GraphQL error dump, matched as whole words, read as "the
# token is dead" (SleeperAuthError: the credential is deleted and consent
# withdrawn). Deliberately NOT here: "author"/"authority" (no match as whole
# words), "tokens" ("You have no tokens of value left." is a refusal), and
# "authorized" as in "not authorized" (a permission refusal, not a dead
# token; "unauthorized" stays). Settled for real by the capture's error list.
_FA_AUTH_WORDS = re.compile(
    r"\b(?:auth|unauth|unauthori[sz]ed|unauthenticated|authenticat(?:e|ed|ion)|"
    r"authori[sz]ation|token|forbidden|login|log\s+in|jwt)\b", re.IGNORECASE)


@dataclass
class FaMoveRequest:
    league_id: str
    roster_id: int                  # the user's roster, resolved server-side (never the client's)
    add_player_id: str              # Sleeper player id
    drop_player_id: str | None      # None = no drop (an open slot)
    move_kind: str                  # 'add' | 'claim': exactly what the CTA named (D10)
    faab_bid: int | None = None     # claims on FAAB leagues only


def fa_move_captured(move_kind: str) -> bool:
    """True when the shapes this move needs are in the code."""
    if move_kind == "claim":
        return FA_MOVE_SHAPES_CAPTURED and FA_CLAIM_SHAPE_CAPTURED
    return FA_MOVE_SHAPES_CAPTURED


def build_fa_move_body(req: FaMoveRequest) -> tuple[str, dict]:
    """(operationName, GraphQL body) for the move. FILLED BY THE CAPTURE
    (capture.md Q1–Q3, Q6): op name, full mutation string, whether ids are
    inlined or variables, how the drop and the bid ride. Until then there is
    no shape to build, so this refuses."""
    raise SleeperWriteError("free-agent move shapes are not captured", kind="config")


def read_fa_move_result(req: FaMoveRequest, node) -> dict:
    """Read the write's `data[op]` node into
    {status: 'complete'|'pending', result: 'accepted'|'partial',
     transaction_id: str|None, added: [ids], dropped: [ids], raw: node}.
    FILLED BY THE CAPTURE (Q7, Q7a). A 2xx it can't read as success MUST raise
    SleeperWriteError(kind=OUTCOME_UNKNOWN): the move may have landed."""
    raise SleeperWriteError("free-agent move result shape is not captured",
                            kind=_write_outcome.OUTCOME_UNKNOWN)


def _post_graphql_write(op: str, token: str, body: dict, *, timeout: int, _opener=None):
    """POST one GraphQL write and return its `data[op]` node, classifying every
    failure by backend/write_outcome.py's rules (the ESPN/MFL adapters'):

      * 401/403, or an auth-worded GraphQL error → SleeperAuthError;
      * a definite connect-phase failure (`request_never_sent`) → kind
        'network': provably nothing was sent, a retry is safe;
      * a timeout / reset / RemoteDisconnected after the request was written,
        a URLError urllib can't place before the send, an HTTP 5xx, or a 2xx
        that isn't readable JSON with a `data` object → kind OUTCOME_UNKNOWN:
        the move may exist, so the caller must never retry;
      * any other 4xx (a 429 included: Sleeper answered, so something was
        sent), or GraphQL `errors[]` on a 200 → kind 'error': Sleeper refused
        it. Its wording is "nothing changed", never "nothing was sent" (legal
        R28.27: only a code decided before any platform call says that).
    Sleeper's own text rides `detail` for the log only (truncated to 500,
    `docs/integrations/sleeper.md` §6); the token is never logged.
    """
    if not token:
        raise SleeperAuthError("no Sleeper token available")
    data = json.dumps(body).encode("utf-8")
    from . import review_world as _rw
    if _rw.text_names_review(data):
        # Review account: a made-up league or manager is never sent to Sleeper.
        raise SleeperWriteError("review account: nothing is sent to Sleeper",
                                kind="error")
    request = urllib.request.Request(SLEEPER_GRAPHQL_URL, data=data, method="POST")
    request.add_header("content-type", "application/json")
    request.add_header("x-sleeper-graphql-op", op)
    request.add_header("authorization", token)          # raw, no "Bearer " (see _post_graphql)
    for _hk, _hv in _BROWSER_HEADERS.items():
        request.add_header(_hk, _hv)

    opener = _opener or urllib.request.urlopen
    from . import api_observability as _api_obs
    unknown = _write_outcome.OUTCOME_UNKNOWN
    with _api_obs.observe_call("sleeper", f"graphql.{op}", method="POST",
                               active=_opener is None) as _ob:
        try:
            with opener(request, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            try:
                raw = e.read().decode("utf-8")
            except Exception:
                raw = ""
            if e.code in (401, 403):
                raise SleeperAuthError(f"Sleeper rejected the token (HTTP {e.code})",
                                       detail=raw[:500])
            if e.code >= 500:
                raise SleeperWriteError(f"Sleeper returned HTTP {e.code}", kind=unknown,
                                        detail=raw[:500])
            raise SleeperWriteError(f"Sleeper returned HTTP {e.code}", detail=raw[:500])
        except urllib.error.URLError as e:
            if _write_outcome.request_never_sent(e):
                raise SleeperWriteError("network error contacting Sleeper", kind="network",
                                        detail=str(e))
            raise SleeperWriteError("no definitive answer from Sleeper", kind=unknown,
                                    detail=str(e))
        except (OSError, http.client.HTTPException, UnicodeDecodeError) as e:
            raise SleeperWriteError("no definitive answer from Sleeper", kind=unknown,
                                    detail=f"{type(e).__name__}: {e}")

        try:
            parsed = json.loads(raw)
        except Exception:
            raise SleeperWriteError("non-JSON response from Sleeper", kind=unknown,
                                    detail=raw[:500])
        errors = parsed.get("errors") if isinstance(parsed, dict) else None
        if errors:
            dump = json.dumps(errors)[:500]
            first = errors[0] if isinstance(errors, list) and errors else None
            msg = first.get("message") if isinstance(first, dict) else None
            detail = str(msg).strip()[:500] if msg else dump
            # Whole words only (_FA_AUTH_WORDS): "author", "authority", "tokens of
            # value" and "not authorized" are refusals, not a dead token (the
            # trade path's substring scan, above, predates this).
            if _FA_AUTH_WORDS.search(dump):
                raise SleeperAuthError("Sleeper auth error", detail=detail)
            # TODO(capture): GraphQL `errors[]` on a 200 that ALSO carries a
            # non-null `data[op]` may mean the move partly or wholly happened;
            # it must read as OUTCOME_UNKNOWN, never as refused (G13 / G17).
            # The capture shows whether Sleeper ever answers that way.
            # THE CAPTURE maps Sleeper's error strings here (roster full, player
            # taken, locked, ...). Any code produced AFTER the call is a platform
            # refusal and takes platform-refusal wording ("nothing changed"),
            # never "nothing was sent", even where it reuses a pre-call code's
            # name (legal R28.27; pinned by test_fa_move_capability.py).
            raise SleeperWriteError("Sleeper GraphQL error", detail=detail)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("data"), dict):
            raise SleeperWriteError("unreadable response from Sleeper", kind=unknown,
                                    detail=raw[:500])
        _ob.ok(status=200, response_bytes=len(raw))
        return parsed["data"].get(op)


def fa_move(token: str, req: FaMoveRequest, *, _opener=None) -> dict:
    """Make one free-agent move. Returns `read_fa_move_result`'s dict.

    Raises SleeperAuthError (token refused), or SleeperWriteError whose `kind`
    is 'config' (nothing sent: shapes not captured), 'network' (nothing
    sent), 'error' (Sleeper refused) or OUTCOME_UNKNOWN (may have landed;
    never retry). Until the capture lands it refuses BEFORE building or
    sending anything."""
    if not fa_move_captured(req.move_kind):
        raise SleeperWriteError("free-agent move shapes are not captured", kind="config")
    op, body = build_fa_move_body(req)
    node = _post_graphql_write(op, token, body, timeout=FA_MOVE_WRITE_TIMEOUTS_S[0],
                               _opener=_opener)
    return read_fa_move_result(req, node)
