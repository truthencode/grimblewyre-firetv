# POC Feature Parity — Supported Feature Matrix (DRAFT 2)

> **Status:** DRAFT for review. Edit the `Action` cells and the `Your notes` column
> directly, then hand it back. Nothing here is committed yet.
>
> **Scope:** Phase 1 only — a documentation/tracking artifact. No `src/` or `tests/`
> changes are implied by this file.

## Provenance

| Item                | Value                                                                                                             |
| ------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Target library      | `grimblewyre-firetv` @ `dbb2ef8`, branch `feat/parity`                                                            |
| Import name         | `firetv_client` (dist `grimblewyre-firetv`, v0.1.1)                                                               |
| POC reference model | `ejq17/firetv-remote` → fork `adarro/firetv-remote` @ `258a777` _"Fire TV web remote with local bridge"_, MIT     |
| POC local path      | `/home/geek/projects/playground/firetv-remote` (byte-identical to the `grimblewyre/firetv-remote` submodule copy) |
| POC surface         | `bridge.py` (558 lines), `index.html` (405), `dev/mock_firetv.py` (84)                                            |
| Governing contracts | parent repo `docs/ADR_01`, `ADR_03`, `ADR_04`, `ADR_05`, `ADR_06`, `ADR_07`, `Plan_Architecture.md`               |

### Baseline (measured)

```
59 passed in 2.00s
src/firetv_client/__init__.py    3 stmts  100%
src/firetv_client/client.py    145 stmts  100%   (58 branches)
src/firetv_client/const.py      14 stmts  100%
src/firetv_client/errors.py     17 stmts  100%
TOTAL                          179 stmts  100%
```

Coverage is **measured but not enforced** (no `fail_under`), and 100% is partly
an artifact of a small surface: `ConnectionError` and `NotFoundError` are
"covered" only because importing `errors.py` executes their class bodies.

## Action legend

| Action           | Meaning                                                                                                              |
| ---------------- | -------------------------------------------------------------------------------------------------------------------- |
| **Planned**      | Committed work. Becomes a Phase-2 sub-issue + `docs/Plan_Parity_*.md`.                                               |
| **Defer**        | Real, but deliberately later. Tracked in the Deferred register with a named re-evaluation trigger. No sub-issue yet. |
| **TBD**          | Needs a decision before it can be scheduled. Listed in Open Questions with a recommendation.                         |
| **Out of Scope** | Excluded by an ADR or by the library boundary. Recorded so the exclusion is traceable, not silent.                   |
| **At parity**    | No action. Kept so this is a reference matrix, not just a gap list.                                                  |

Rows whose action changed since draft 1 are marked with a **Δ** in the ID cell.

## How to edit this file

1. Change any `Action` cell to one of the five legend values.
2. Use the `Your notes` column for rationale, objections, or instructions.
3. Answer the numbered **Open questions** at the bottom.
4. Save and hand it back — I will regenerate the final `docs/Plan_POC_Feature_Parity.md`
   from your marked-up copy and derive the Phase-2 issues from it.

---

## Decision register (from your `answers.md`)

| ID      | Your comment                                                                                         | Decision recorded                                                                                                                                                                                                                                                             | Matrix effect                                               |
| ------- | ---------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **D-1** | "Preserve for now"                                                                                   | `ConnectionError` and `NotFoundError` stay defined and exported; **not** wired into call sites yet. Revisit with the taxonomy pass before v1.0.0.                                                                                                                             | **F2, F3, F7 -> Defer**; **A11 -> Defer**                   |
| **D-2** | "Replace hard-coded values where appropriate"                                                        | No literal may duplicate a declared `const.py` name; every declared constant must be used at its call site. Enforced by a test, not by review.                                                                                                                                | **A7, A10, B4, D7** confirmed Planned; **new row G11**      |
| **D-3** | "Create an `ALLOWED_ACTIONS` similar to `ALLOWED_MEDIA`/`ALLOWED_KEYS`"                              | `ALLOWED_ACTIONS = frozenset({"tap","down","up"})`. Same pattern for the inline tuple at `client.py:145` -> `ALLOWED_DIRECTIONS = frozenset({"forward","back"})`.                                                                                                             | **A2** Planned with concrete design; **A4** stays At parity |
| **D-4** | "change to correct path"                                                                             | Mock PIN routes move `/v1/pin/*` -> `/v1/FireTV/pin/*`. Pairing tests unblocked.                                                                                                                                                                                              | **G1** confirmed Planned                                    |
| **D-5** | "assume the POC is correct... our mock was generated to fit our generated client"                    | **The POC is the reference model.** Where the mocks disagree, ours is corrected: `appsV2` returns a **bare list** per `dev/mock_firetv.py:30-31`. A8's normalization is itself POC-sanctioned -- `index.html:373` already handles `list`/`apps`/`applications`/`description`. | **G8** direction settled; **A8** precedent cited            |
| **D-6** | "If there is a significant overhead... we may want to refactor"                                      | **Overhead is significant -- measured, not asserted.** Refactor; the code moves to match ADR-07, which also satisfies "documentation and code must match". Evidence below.                                                                                                    | **D2, D3** confirmed Planned                                |
| **D-7** | "Let's enforce... ~85%?"                                                                             | `fail_under = 85` in `[tool.coverage.report]` (branch coverage already on). Today's 100% leaves 15 pts of headroom for new pairing/discovery code. Ratchet upward as modules stabilise.                                                                                       | **G5** Planned at 85                                        |
| **D-8** | "TBD, we certainly want some sanitization and checks here"                                           | Stays **TBD**, but the _intent_ is recorded: sanitization **will** be implemented. Only the check set is open -- 6 candidates below.                                                                                                                                          | **C10 -> TBD**                                              |
| **D-9** | "fine with matching error strings... if by v1.0.0 we still appear to be a clone, we will address it" | Matching strings accepted. **Review trigger: v1.0.0.** No rewording for semantic-difference's sake. Mapping HA-compatible calls should remove much of the surface similarity naturally.                                                                                       | **new row H8 -> Defer**                                     |

### D-6 evidence -- per-request session overhead

```
aiohttp 3.14.5, N=300 POSTs, 127.0.0.1 loopback, plain HTTP (no TLS)
  per-request session : 2.729 ms/req
  shared session      : 1.279 ms/req
  overhead            : 2.13x   (+1.450 ms/req)
```

That figure is the **floor**, not the estimate -- loopback, no TLS. The real path
is HTTPS to a Fire TV over Wi-Fi, so each per-request session additionally pays a
TCP connect **and a full TLS handshake**, neither of which the loopback number
contains. Four further reasons this is not merely a documentation nit:

- aiohttp _Client Quickstart_: "Don't create a session per request... Anyway making
  a session for every request is a **very bad** idea. A session contains a connection
  pool inside. Connection reusage and keep-alive (both are on by default) may speed
  up total performance."
- aiohttp _ClientSession_ reference: "It encapsulates a connection pool and supports
  keepalives by default. Use a single session for the lifetime of your application."
- Hold-to-scroll (**A12**) repeats a keypress every ~380 ms (`index.html:346`). A TLS
  handshake per repeat is user-visible lag on a remote control.
- ADR-07 LIB.3 / `Plan_Architecture` 1.5: Home Assistant must be able to inject
  `async_get_clientsession(hass)`. A library that builds its own session cannot accept
  it -- this blocks integration use **independent of performance**.

### D-8 candidate checks for C10 (select any subset)

| #   | Check                                                                             | Recommend   |
| --- | --------------------------------------------------------------------------------- | ----------- |
| 1   | Scheme allowlist -- accept `http:`/`https:` only; reject anything else            | yes         |
| 2   | Host must equal the SSDP responder's source IP (kills redirect-to-arbitrary-host) | yes         |
| 3   | Reject non-private ranges (RFC 1918 / link-local only); discovery is LAN-only     | yes         |
| 4   | Disable redirects on the LOCATION fetch                                           | yes         |
| 5   | Byte cap + read timeout on the description XML (POC has 2 s timeout, no size cap) | yes (cheap) |
| 6   | Non-resolving XML reader -- no external entities, no DTD fetch                    | yes         |

---

# Supported Feature Matrix

## Domain A -- client command surface

| ID  | Capability                                                                                                                      | POC ref                                   | Library ref                           | Action       | Rationale                                                                                                                     | Your notes |
| --- | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------------------- | ---------- |
| A1  | 15 navigation/media keys (`dpad_*`, `select`, `home`, `back`, `menu`, `sleep`, `power`, `backspace`, `epg`, `volume_*`, `mute`) | `bridge.py:46-50,194-209`                 | `const.py:15-33`; `client.py:116-137` | At parity    | Identical key set and endpoint                                                                                                |            |
| A2  | **Δ** Reject unknown `action` outside `tap`/`down`/`up`                                                                         | `bridge.py:205-206`                       | `client.py:126-129`                   | Planned      | **Regression.** POC raises 400; library silently falls through to `tap`. Per D-3 add `ALLOWED_ACTIONS` + `ALLOWED_DIRECTIONS` |            |
| A3  | Media `play` / `pause`                                                                                                          | `bridge.py:211-224`                       | `client.py:139-164`                   | At parity    |                                                                                                                               |            |
| A4  | Media `scan` + direction validation                                                                                             | `bridge.py:218-221`; `index.html:163,165` | `client.py:145-156`                   | At parity    | Behaviour unchanged; const extraction handled by A2                                                                           |            |
| A5  | Volume/mute HDMI-CEC/IR limitation documented to users                                                                          | POC `README:55`                           | absent from README                    | Planned      | Docs-only. ADR-01 limitation not surfaced                                                                                     |            |
| A6  | Text input with 500-char clamp                                                                                                  | `bridge.py:244-252`                       | `client.py:204-222`, `const.py:51`    | At parity    |                                                                                                                               |            |
| A7  | App launch + package regex guard                                                                                                | `bridge.py:226-234`                       | `client.py:166-186`, `const.py:39`    | Planned      | D-2: use the dead `PACKAGE_NAME_REGEX` instead of the inline literal                                                          |            |
| A8  | `appsV2` listing + response-shape normalization + typed model                                                                   | `bridge.py:236-242`; `index.html:373`     | `client.py:188-202`                   | Planned      | D-5: the POC's own UI normalizes 4 shapes, so normalization _is_ parity                                                       |            |
| A9  | 8 named app shortcuts (Netflix, Prime Video, YouTube, Disney+, Hulu, Max, Apple TV, Spotify)                                    | `index.html:185-192`                      | --                                    | Planned      | Move package IDs to `const.APP_SHORTCUTS` + a `launch()` resolver                                                             |            |
| A10 | DIAL wake `POST :8009/apps/FireTVRemote`                                                                                        | `bridge.py:134-143`                       | `client.py:224-239`                   | Planned      | D-2: use the dead `WAKE_TIMEOUT` (5 is hardcoded)                                                                             |            |
| A11 | **Δ** Wake-then-retry-once on connection failure                                                                                | `bridge.py:145-157`                       | `client.py:89-103`                    | Defer        | Already matches the POC. Only gap was raising `ConnectionError` -- preserved per D-1. Retry _policy_ is tracked at F6         |            |
| A12 | Hold/release (`keyDown` -> wait -> `keyUp`) with cancellation cleanup                                                           | `index.html:340-357`                      | primitives only                       | Planned      | ADR-07 lists hold/release as **library-owned**                                                                                |            |
| A13 | `num_repeats` / `delay_secs` / `hold_secs`                                                                                      | `index.html:346,401` (implicit)           | --                                    | TBD          | `Plan_Architecture` HA.5 puts these on HA's `remote.send_command`. Library or integration? (Q4)                               |            |
| A14 | Per-device command serialization                                                                                                | -- (threaded server)                      | --                                    | Planned      | ADR-07: "concurrent commands from same device are serialized"                                                                 |            |
| A15 | Browser keyboard shortcuts                                                                                                      | `index.html:393-399`                      | --                                    | Out of Scope | UI concern; ADR-07 LIB.5                                                                                                      |            |
| A16 | 15 s status polling                                                                                                             | `index.html:401`                          | --                                    | Out of Scope | UI concern; ADR-01 -- API sends commands, gives no reliable state                                                             |            |

## Domain B -- pairing

| ID  | Capability                                                          | POC ref                                 | Library ref                            | Action       | Rationale                                                                                                                                | Your notes |
| --- | ------------------------------------------------------------------- | --------------------------------------- | -------------------------------------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| B1  | `POST /v1/FireTV/pin/display` `{friendlyName}`                      | `bridge.py:166-173`                     | --                                     | Planned      | Promised by `README.md:10` and `__init__.py:13`; `Plan_Architecture` 1.10                                                                |            |
| B2  | `POST /v1/FireTV/pin/verify` `{pin}` -> token                       | `bridge.py:175-186`                     | --                                     | Planned      | Token arrives in the `description` field                                                                                                 |            |
| B3  | Sentinel rejection (`OK`/`FAILED` are not tokens)                   | `bridge.py:182`                         | --                                     | Planned      | Silent-failure guard                                                                                                                     |            |
| B4  | PIN normalization (strip non-digits, enforce length)                | `bridge.py:498-500`                     | `const.py:48` `PIN_LENGTH` dead        | Planned      | D-2: use the dead `PIN_LENGTH`                                                                                                           |            |
| B5  | Friendly-name clamp (<=40) + default                                | `bridge.py:495`                         | --                                     | Planned      | Default should not be "Web Remote" -- naming decided inside P4                                                                           |            |
| B6  | Auto-wake before starting pairing                                   | `bridge.py:493-494`                     | --                                     | Planned      | Must use `asyncio.sleep`, not `time.sleep`                                                                                               |            |
| B7  | Unpair / forget token                                               | `bridge.py:502-505`                     | --                                     | Planned      | No server-side unpair endpoint exists; local state clearing only                                                                         |            |
| B8  | Query paired state                                                  | `bridge.py:442-448`                     | --                                     | Planned      | `is_paired` property                                                                                                                     |            |
| B9  | Token persistence to `~/.firetv-remote.json`                        | `bridge.py:56-76`                       | --                                     | TBD          | ADR-07 excludes persistence "**within HA**", but `__init__.py:13` promises "token persistence". Contradiction to resolve (Q1)            |            |
| B10 | Token/PIN redaction in errors, `detail`, and logs                   | absent (POC leaks `text` into `detail`) | `errors.py:4` claims it; unimplemented | Planned      | ADR-03, ADR-07, MVP.7. Independent of D-1 -- needs no new class                                                                          |            |
| B11 | **Δ** Typed `PairingError` (wrong PIN vs refused vs expired window) | -- (POC collapses to `TVError(400)`)    | no pairing error class                 | TBD          | **Consequence of D-1.** D-1 freezes the taxonomy; B11 _adds_ to it. Recommend reusing `AuthenticationError` + `ValidationError` now (Q2) |            |
| B12 | Config-flow orchestration / progress steps                          | `index.html:305-322`                    | --                                     | Out of Scope | ADR-07: integration owns pairing _steps_; library owns _primitives_                                                                      |            |
| B13 | PIN never persisted (enforced invariant)                            | incidental in POC                       | --                                     | Planned      | Make it an asserted test, not an accident                                                                                                |            |

## Domain C -- discovery

| ID  | Capability                                                    | POC ref              | Library ref | Action       | Rationale                                                                                                                                | Your notes |
| --- | ------------------------------------------------------------- | -------------------- | ----------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| C1  | Local IP detection (UDP route probe)                          | `bridge.py:257-265`  | --          | Planned      | Sends no traffic; preserve that property                                                                                                 |            |
| C2  | SSDP `M-SEARCH`, ST `urn:dial-multiscreen-org:service:dial:1` | `bridge.py:268-292`  | --          | Planned      | POC blocks sockets + `ThreadPoolExecutor`; LIB.6 needs `create_datagram_endpoint`                                                        |            |
| C3  | Parse `LOCATION` header from responses                        | `bridge.py:286-287`  | --          | Planned      |                                                                                                                                          |            |
| C4  | `friendlyName` / `modelName` from LOCATION XML                | `bridge.py:295-308`  | --          | Planned      |                                                                                                                                          |            |
| C5  | Fire TV detection via DIAL `GET /apps/FireTVRemote`           | `bridge.py:309-318`  | --          | Planned      |                                                                                                                                          |            |
| C6  | Name/model heuristic fallback (`fire ?tv\|amazon\|aft`)       | `bridge.py:319-320`  | --          | Planned      | Keep strictly as a fallback                                                                                                              |            |
| C7  | Aggregate + rank results (`discover()`)                       | `bridge.py:349-359`  | --          | Planned      | Return typed `DiscoveredDevice`                                                                                                          |            |
| C8  | /24 TCP port sweep fallback                                   | `bridge.py:324-346`  | --          | Defer        | `Plan_Architecture` non-goal "Automatically scanning entire subnets"; Sec.6 "Prefer HA discovery helpers over a built-in /24 port sweep" |            |
| C9  | Stable identity extraction (USN / UUID / bootid) per ADR-06   | -- (keys on IP)      | --          | Planned      | Sec.1 "Do not use IP address alone"; POC's `found[addr[0]]` does exactly that                                                            |            |
| C10 | **Δ** Validate/sanitize fetched LOCATION URLs                 | -- (blind `urlopen`) | --          | TBD          | D-8: sanitization **will** be implemented; only the check set is open (Q3). Closes an SSRF hole in the POC                               |            |
| C11 | Host-change reconciliation                                    | --                   | --          | Out of Scope | `Plan_Architecture` 3.2 -- integration concern                                                                                           |            |
| C12 | Passive SSDP listening / advertisement monitoring             | --                   | --          | Defer        | Not in the POC; only needed by a future HA `ssdp` platform                                                                               |            |

## Domain D -- transport, config keys, TLS, lifecycle

| ID  | Capability                                            | POC ref                              | Library ref                                   | Action       | Rationale                                                                                                       | Your notes |
| --- | ----------------------------------------------------- | ------------------------------------ | --------------------------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------- | ---------- |
| D1  | Async transport                                       | sync urllib `bridge.py:112-132`      | aiohttp `client.py:57-87`                     | At parity    | Library ahead of the POC                                                                                        |            |
| D2  | **Δ** Injectable / owned aiohttp session              | n/a                                  | `client.py:78` -- new session per request     | Planned      | D-6: measured 2.13x overhead + a full TLS handshake per call on the real path. Code moves to match ADR-07 LIB.3 |            |
| D3  | **Δ** Lifecycle: `async with FireTV(...)`, `aclose()` | n/a                                  | --                                            | Planned      | Follows from D2                                                                                                 |            |
| D4  | TLS strict by default + explicit self-signed opt-in   | `bridge.py:79-81` global `CERT_NONE` | `client.py:47-52` injectable, no helper       | Planned      | ADR-04 Option C describes HA config options but no library API; ship `build_ssl_context()`                      |            |
| D5  | `firetv_port` config alias                            | `bridge.py:110`                      | `client.py:40` reads only `port`              | Planned      | ADR-07 lists both; existing POC config files in the wild use `firetv_port`                                      |            |
| D6  | `name` config field                                   | `bridge.py:64`                       | --                                            | Planned      | Needed by B5 (friendly name) and C4                                                                             |            |
| D7  | **Δ** Typed timeout constants actually applied        | inline literals                      | `const.py:42-45`; only `DEFAULT_TIMEOUT` used | Planned      | D-2: `WAKE_TIMEOUT`, `MEDIA_TIMEOUT`, `TEXT_TIMEOUT` are dead                                                   |            |
| D8  | `asyncio.wait_for` cancellation safety                | n/a                                  | relies on aiohttp `ClientTimeout`             | TBD          | ADR-07 mandates `wait_for`; decide whether `ClientTimeout` alone satisfies it (Q6)                              |            |
| D9  | CORS / allowed-origins policy                         | `bridge.py:373-397`                  | --                                            | Out of Scope | ADR-07 LIB.5; belongs to the optional App (`Plan_Architecture` Phase 5)                                         |            |

## Domain E -- config store

| ID  | Capability                                                | POC ref                            | Library ref              | Action  | Rationale                                                                                        | Your notes |
| --- | --------------------------------------------------------- | ---------------------------------- | ------------------------ | ------- | ------------------------------------------------------------------------------------------------ | ---------- |
| E1  | `load_config()` from JSON                                 | `bridge.py:56-68`                  | --                       | TBD     | Gated on B9 (Q1)                                                                                 |            |
| E2  | Atomic `save_config()` (tmp + `os.replace`) under a lock  | `bridge.py:71-76`                  | --                       | TBD     | Gated on B9 (Q1)                                                                                 |            |
| E3  | Env override for the config path (`FIRETV_REMOTE_CONFIG`) | `bridge.py:38`                     | --                       | TBD     | Gated on B9 (Q1)                                                                                 |            |
| E4  | Defaulting (ip, token, name, ports)                       | `bridge.py:62-67`                  | partial, in client props | TBD     | Gated on B9 (Q1)                                                                                 |            |
| E5  | Changing IP clears the stale token                        | `bridge.py:482-486`                | --                       | Planned | Correctness invariant regardless of _where_ state lives -- prevents sending TV-A's token to TV-B |            |
| E6  | `0600` file mode for token at rest                        | absent (POC writes world-readable) | --                       | TBD     | New hardening; only meaningful if E1-E3 land                                                     |            |

## Domain F -- error taxonomy & retry

| ID  | Capability                                                     | POC ref                        | Library ref                                                                | Action    | Rationale                                                                                            | Your notes |
| --- | -------------------------------------------------------------- | ------------------------------ | -------------------------------------------------------------------------- | --------- | ---------------------------------------------------------------------------------------------------- | ---------- |
| F1  | Typed hierarchy (base + 5 subclasses)                          | single class `bridge.py:84-88` | `errors.py:14-111`                                                         | At parity | Library ahead of the POC                                                                             |            |
| F2  | **Δ** `ConnectionError` actually raised                        | `bridge.py:132,150`            | `errors.py:32` defined, never raised                                       | Defer     | **D-1 preserve.** Class stays exported; `client.py:101` keeps raising `TVError(502)`. v1.0.0 trigger |            |
| F3  | **Δ** `NotFoundError` actually raised                          | --                             | `errors.py:106` defined, never raised                                      | Defer     | **D-1 preserve.** 404 keeps surfacing as `DeviceError`. v1.0.0 trigger                               |            |
| F4  | Single shared `_check_auth` helper                             | `bridge.py:188-192`            | duplicated inline 5x (`client.py:131-136,158-163,180-185,196-201,216-221`) | Planned   | SonarQube duplication + drift risk. No taxonomy change                                               |            |
| F5  | HTTP-500 "older devices return 500 but still act" policy       | `bridge.py:191`                | copied verbatim, `client.py:135` etc.                                      | TBD       | Sec.5 wants "tested, model-specific behavior" -- needs a real device or an explicit keep (Q5)        |            |
| F6  | Retry budget: <=1 retry after wake, no blind keypress repeat   | `bridge.py:145-157`            | `client.py:89-103`                                                         | Planned   | Sec.4 duplicate-navigation risk on ambiguous timeout. Independent of D-1                             |            |
| F7  | **Δ** `DeviceError` default status (POC 502 vs library `None`) | `bridge.py:85`                 | `errors.py:88-103`                                                         | Defer     | **D-1 preserve.** Affects HA error mapping; revisit alongside F2/F3                                  |            |

## Domain G -- test harness, coverage, CI

| ID  | Capability                                        | POC ref                           | Library ref                                  | Action    | Rationale                                                                                                               | Your notes |
| --- | ------------------------------------------------- | --------------------------------- | -------------------------------------------- | --------- | ----------------------------------------------------------------------------------------------------------------------- | ---------- |
| G1  | **Δ** Mock Fire TV HTTPS API                      | `dev/mock_firetv.py`              | `tests/mock_firetv_simple.py`                | Planned   | **D-4**: PIN routes are registered at `/v1/pin/*`; real API is `/v1/FireTV/pin/*`. Blocks all pairing tests until fixed |            |
| G2  | Mock DIAL endpoint                                | `dev/mock_firetv.py:58-68`        | `mock_firetv_simple.py:176-190`              | At parity |                                                                                                                         |            |
| G3  | Mock SSDP responder + DIAL device-description XML | --                                | --                                           | Planned   | Only way to test C2-C7 without a LAN                                                                                    |            |
| G4  | Session-scoped auto-start fixture                 | n/a                               | `conftest.py:34-51`                          | At parity |                                                                                                                         |            |
| G5  | **Δ** Enforced coverage floor                     | n/a                               | absent                                       | Planned   | **D-7**: `fail_under = 85` in `[tool.coverage.report]`                                                                  |            |
| G6  | Pairing contract tests                            | --                                | --                                           | Planned   | `Plan_Architecture` 1.7 / exit criterion 1.10                                                                           |            |
| G7  | Discovery contract tests                          | --                                | --                                           | Planned   | `Plan_Architecture` 1.7 / exit criterion 1.10                                                                           |            |
| G8  | **Δ** Mock `appsV2` response shape                | bare list `dev/mock_firetv.py:30` | `{"apps": [...]}` `mock_firetv_simple.py:96` | Planned   | **D-5**: POC is authoritative -> correct our mock to a bare list. Keep both shapes as A8 fixtures                       |            |
| G9  | mypy over new modules                             | n/a                               | CI `mypy src`                                | At parity | Extend as modules land                                                                                                  |            |
| G10 | `pylock.toml` drift guard                         | n/a                               | CI `lock-drift`                              | At parity | Discovery must stay stdlib/aiohttp-only to avoid a re-lock                                                              |            |
| G11 | **Δ** No dead constants                           | n/a                               | 5 dead names today                           | Planned   | **D-2** made enforceable: assert every public `const.py` name is referenced in `src/`                                   |            |

## Domain H -- delivery surface (POC-only)

| ID  | Capability                                                          | POC ref                     | Library ref      | Action       | Rationale                                                                                      | Your notes |
| --- | ------------------------------------------------------------------- | --------------------------- | ---------------- | ------------ | ---------------------------------------------------------------------------------------------- | ---------- |
| H1  | Local HTTP bridge server (`ThreadingHTTPServer`, `/api/*` routes)   | `bridge.py:364-518`         | --               | Out of Scope | ADR-07 LIB.5 -- the library must not own a web server                                          |            |
| H2  | Browser remote UI                                                   | `index.html` (405 lines)    | --               | Out of Scope | ADR-07 LIB.5                                                                                   |            |
| H3  | `--port/--bind/--tv` server CLI                                     | `bridge.py:521-554`         | --               | Out of Scope | It is the web server's CLI                                                                     |            |
| H4  | Static file serving (`index.html`, `bridge.py`)                     | `bridge.py:427-440,457-460` | --               | Out of Scope | ADR-07 LIB.5                                                                                   |            |
| H5  | Developer CLI `python -m firetv_client` (discover/pair/key/apps)    | no POC equivalent           | --               | Defer        | Genuinely useful for real-device validation of 1.10, but not POC parity and required by no ADR |            |
| H6  | GitHub Pages hosting of the remote                                  | POC `README:7`              | --               | Out of Scope |                                                                                                |            |
| H7  | Stdlib-only / zero-dependency constraint                            | `bridge.py:19`              | aiohttp required | Out of Scope | Deliberate divergence -- ADR-07 mandates aiohttp session compatibility                         |            |
| H8  | **Δ** Reconcile `README.md:170` "does not copy the POC" with ADR-05 | --                          | `README.md:170`  | Defer        | **D-9**: matching error strings accepted now; **review trigger v1.0.0**                        |            |

--

Revised disposition summary

| Action       | Draft 1 | Draft 2 | Δ   |
| ------------ | ------- | ------- | --- |
| Planned      | 46      | 42      | −4  |
| TBD          | 10      | 11      | +1  |
| Out of Scope | 11      | 11      | —   |
| At parity    | 10      | 10      | —   |
| Defer        | 3       | 8       | +5  |
| Total rows   | 80      | 82      | +2  |

8 action changes: A11→Defer, F2→Defer, F3→Defer, F7→Defer, B11→TBD, C10→TBD, +G11 (new), +H8 (new).

Phase-2 grouping of the 42 Planned rows

| Group | Sub-issue                                                      | Rows                           | n   |
| ----- | -------------------------------------------------------------- | ------------------------------ | --- |
| P1    | Session lifecycle & config-key parity                          | D2 D3 D4 D5 D6 D7              | 6   |
| P2    | Error handling & retry policy                                  | F4 F6 B10                      | 3   |
| P3    | Test harness, coverage gate & constant hygiene                 | G1 G3 G5 G6 G7 G8 G11          | 7   |
| P4    | PIN pairing                                                    | B1 B2 B3 B4 B5 B6 B7 B8 B13 E5 | 10  |
| P5    | Key command contract (validation, hold/release, serialization) | A2 A12 A14                     | 3   |
| P6    | App catalog, shortcuts & typed models                          | A7 A8 A9                       | 3   |
| P7    | Device discovery (SSDP, DIAL, identity)                        | C1 C2 C3 C4 C5 C6 C7 C9        | 8   |
| P8    | Capability & limitation documentation                          | A5 A10                         | 2   |

Conditional: P9 Config store & token persistence (B9 E1 E2 E3 E4 E6) is created only if B9 resolves to library-owned. Promotion targets if a TBD flips: B11→P4, C10→P7, A13→P5, D8→P1, F5→P2. Deferred register (8): A11, C8, C12, F2, F3, F7, H5, H8 — each with a named re-evaluation trigger (F2/F3/F7/H8 → v1.0.0; C8/C12 → HA ssdp platform work; A11 → taxonomy pass; H5 → real-device validation need).

Open items still needing your call

1. **B9** — does the library own a file-backed config store, or only emit tokens for the caller to persist? (Drives whether P9 exists at all — 6 rows.)
2. **B11** — accept my recommendation to reuse AuthenticationError/ValidationError for pairing failures now, consistent with D-1?
3. **C10** — which of the 6 sanitization checks? (My recommendation: all of 1–4 plus 6; #5 is cheap enough to include.)
4. **A13** — num_repeats/delay_secs/hold_secs in the library or left to HA's remote.send_command?
5. **F5** — keep the POC's blanket HTTP-500 acceptance, or gate it behind a real-device test you'd need to run?
6. **D8** — is aiohttp's ClientTimeout sufficient, or do you want explicit asyncio.wait_for wrapping per ADR-07?
