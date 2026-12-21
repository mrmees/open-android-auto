# Session Handoffs

Append-only log for cross-session continuity.

Historical entries (2026-02-27 through 2026-03-04) have been archived to [session-handoffs-archive.md](session-handoffs-archive.md). Key findings from those sessions are now captured in channel docs (`docs/channels/`), MEMORY.md, and the verification framework.

## Template

Date / Session: YYYY-MM-DD / short-session-name

What Changed:
- item

Why:
- rationale

Status:
- current state

Next Steps:
1. step
2. step

Verification:
- `command` -> result

## 2026-03-07 — Doc cleanup, proto compilation, wire capture validation

Date / Session: 2026-03-07 / doc-cleanup-wire-validation

What Changed:
- Completed doc cleanup tasks 4-8 (analysis README, roadmap, sub-READMEs, final sweep)
- Fixed all protoc compilation errors across 234 protos (broken imports, duplicates, missing syntax)
- Created sensor.md (639 lines) and video.md (666 lines) channel docs
- Cleaned up untracked files (temp/, tools.yaml, gitignored android_auto_unknown_unknown/)
- Pushed 35 commits, tagged v1.1
- Re-blessed existing baseline (188 diffs, all expected from proto fixes)
- Converted 4 scenario captures (general, idle-baseline, music-playback, active-navigation) to validator format
- Ran all 4 through proto_stream_validator — 15,242 frames, ~1,302 decoded successfully

Status:
- v1.1 tagged and pushed
- All 234 protos compile cleanly with protoc
- 4 agents independently modified message_map.py, filtering.py, and run.py — changes CONFLICT
- Converter script at analysis/tools/proto_stream_validator/convert_capture.py works but doesn't strip 2-byte msg ID prefix from payload
- 4 new baselines created but not committed yet (general, idle-baseline, music-playback, active-navigation)

Key Findings from Wire Validation:
- All enum values resolve to names — proto schemas confirmed correct
- SDP decodes perfectly across all captures (14-channel descriptor trees)
- Audio focus lifecycle, video focus, bluetooth pairing, nav focus all decode correctly
- MESSAGE MAP TOO NARROW: only maps msgs on specific channel IDs (AV on ch3 only, ChannelOpen on ch0 only). ~78% of frames unmapped because same message types appear on channels 1-14
- PAYLOAD PREFIX: converted captures embed 2-byte BE msg ID in payload_hex — needs stripping in converter or decoder
- InputEventIndication only shows timestamp, no touch/key data (possible proto gap at field 2)
- SensorEventIndication decodes as {} in all captures (may be initial "no data" response)
- 805 mic channel frames misidentified as AVChannelStartIndication (raw audio data, not proto)

Next Steps:
1. DISCARD agent changes to message_map.py, filtering.py, run.py (they conflict)
2. Fix convert_capture.py to strip 2-byte msg ID prefix from payload_hex
3. Expand message_map.py: make ChannelOpen and AV control messages channel-agnostic
4. Update filtering.py: skip raw media data (0x0000/0x0001) on all AV channels, skip high msg IDs on video channels (H.264 NAL units)
5. Add nav channel messages to map: StatusChange (0x8003), DistanceEvent (0x8006), TurnEvent (0x8007)
6. Add phone status (ch11 0x8001), media info (ch12 0x8001) to map
7. Re-run all 5 captures, bless baselines, commit
8. Investigate InputEventIndication field 2 gap (display channel ID?)

Verification:
- `PYTHONPATH=. python3 analysis/tools/proto_stream_validator/run.py --capture analysis/captures/non_media/2026-02-28-s25-cleanbuild.jsonl --baseline analysis/baselines/non_media/2026-02-28-s25-cleanbuild.normalized.json` -> validation passed
- `find oaa -name '*.proto' | sort | xargs protoc --proto_path=. --cpp_out=/tmp/oaa_verify` -> clean (0 errors, 0 warnings)

## 2026-03-13 — Nav image evidence design and execution plan

Date / Session: 2026-03-13 / nav-image-evidence-planning

What Changed:
- Added [docs/plans/2026-03-13-nav-image-evidence-design.md](plans/2026-03-13-nav-image-evidence-design.md), an approved design for a source-first, version-paired investigation of native nav-channel image delivery
- Added [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md), a crash-tolerant execution plan with explicit checkpoints, `Resume Here` state, and per-task handoff requirements
- Captured the crucial evidence-source split in the plan: 16.2 source lives in this repo, while the full 16.1 decompiled source currently lives in the sibling `openauto-prodigy/analysis-projection` tree and must be treated as primary evidence during execution

Why:
- The nav-image investigation is getting interrupted by compaction/session crashes, so chat-only continuity is not reliable enough
- The open question is not "what do our docs say" but "what do the 16.1 and 16.2 APKs actually serialize on the native nav wire", especially around `turnImage`, `lanesImage`, `junctionImage`, and `NEXT_TURN_IMAGE`
- A durable plan is needed so the next recovery session can restart from repo files alone instead of re-deriving context from memory

Status:
- Planning complete; execution has not started yet
- The design explicitly keeps scope limited to protocol/evidence work
- The first execution task is to reconfirm the 16.1 dual-send structure (`32774` semantic + `32772` image-bearing) from source and start recording exact citations in the plan ledger

Next Steps:
1. Execute Task 1 from [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) using `executing-plans`
2. After each meaningful claim closure, update the plan's `Resume Here` block and append a fresh handoff entry before moving on
3. Do not update canonical nav docs/proto comments until the 16.1/16.2 delta matrix closes the relevant evidence questions

Verification:
- `test -f docs/plans/2026-03-13-nav-image-evidence-design.md && echo design_present` -> `design_present`
- `test -f docs/plans/2026-03-13-nav-image-evidence-plan.md && echo plan_present` -> `plan_present`
- `test -d /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources && echo ext_16_1_source_present` -> `ext_16_1_source_present`
- `rg -n "Evidence Ledger|Resume Here|NEXT_TURN_IMAGE|32772|32774" docs/plans/2026-03-13-nav-image-evidence-design.md docs/plans/2026-03-13-nav-image-evidence-plan.md` -> expected investigation/checkpoint markers present
- `git diff --check` -> clean

## 2026-03-13 — 16.1 semantic nav sender checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task1

What Changed:
- Reconfirmed from 16.1 source that `hkx.h(...)` takes the semantic rich-nav branch under `y(r)`, builds `vzu` step entries from maneuver, lane, text, and road-info data, appends destination entries, and emits `this.k.k(32774, (vzo) o.q())`
- Reconfirmed from the 16.1 message classes that `vzo` only contains repeated `vzu` step entries plus repeated `vze` destinations, while `vzu` exposes maneuver/text/lanes/road-info fields and no raw image-bytes field
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 2 and the app-side image-byte origin question

Why:
- The semantic half of the 16.1 dual-send claim needed exact source citations before the investigation could safely talk about whether images are sent separately or embedded in the rich payload

Status:
- Task 1 complete
- `Q1` now has exact citations for the semantic `32774` half of the claim
- The legacy/image-bearing `32772` half is still the next thing to re-verify from source

Next Steps:
1. Verify that 16.1 `NavigationStep` stores app-provided turn-image bytes in `byte[] c` and parcels them as field `5`
2. Verify that the legacy sender path in `hkx.java` passes `navigationStep2.c` into the image-bearing serializer
3. Verify that `vzm` contains the on-wire bytes field before tightening `Q1`/`Q2`

Verification:
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '302,578p'` -> `y(r)` rich-nav gate, `vzu`/`vzo` builders, destination append, and `this.k.k(32774, (vzo) o.q())` at line `578`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/vzo.java | sed -n '7,30p'` -> descriptor only exposes repeated `vzu` (`b`) and repeated `vze` (`c`)
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/vzu.java | sed -n '7,30p'` -> fields are `vzk`, `vzn`, repeated `vzj`, and `vzc`; no bytes field present

## 2026-03-13 — 16.1 legacy image-bearing nav path checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task2

What Changed:
- Reconfirmed from 16.1 source that `NavigationStep` stores app-provided turn-image bytes in `byte[] c` and writes them to parcel field `5`
- Reconfirmed that the legacy path in `hkx.java` reads `navigationStep2.c`, substitutes fallback `bArr` when the step image is null, and passes the resulting bytes into `n(...)`
- Reconfirmed inside `hkx.n(...)` plus `vzm.java` that non-null bytes are serialized into `vzm.f` and the legacy nav payload is emitted on `32772`
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 3 and the fallback-image generation question

Why:
- The dual-send claim needed exact source evidence that the legacy path carries raw image bytes from the app-side model all the way into the wire serializer, not just a vague "image-bearing" label

Status:
- Task 2 complete
- `Q1` now has exact citations for both the semantic `32774` path and the legacy/image-bearing `32772` path
- `Q2` now has the fallback input boundary (`NavigationStep.c` or `bArr`), but the exact local synthesis of `bArr` remains the next source trace

Next Steps:
1. Trace `hkx.n(...)` through the fallback branch to identify the local resource-based turn-image synthesis
2. Update `Q2` with exact fallback-generation citations and refresh `Resume Here`
3. Commit the fallback-image checkpoint from Task 3

Verification:
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/com/google/android/gms/car/navigation/NavigationStep.java | sed -n '4,66p'` -> `byte[] c` at line `8`, assignment at line `24`, parcel write `defpackage.rjc.y(parcel, 5, this.c)` at line `65`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '748,756p'` -> legacy caller prefers `navigationStep2.c` and falls back to `bArr` before calling `n(...)`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '1023,1033p'` -> `n(...)` writes non-null bytes into `vzm.f` and sends `32772`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/vzm.java | sed -n '13,34p'` -> `vzm` exposes `zxq f` as the bytes field in its 6-field descriptor

## 2026-03-13 — 16.1 fallback turn-image generation checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task3

What Changed:
- Reconfirmed from 16.1 source that `hkx.n(...)` clears incoming image bytes when `!this.g.bp()`, then synthesizes fallback bytes locally when `bArr` is null and `this.l` (`hwl`) is available
- Captured the concrete resource-selection logic: `da_turn_depart`, `da_turn_straight`, turn-side variants such as `da_turn_right`/`da_turn_ramp_right`/`da_turn_fork_right`, roundabout assets `da_turn_roundabout_1` through `_8`, `da_turn_uturn`, `da_turn_generic_merge`, `da_turn_ferry`, `da_turn_arrive`, plus generic `hwl.b()` fallback
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 4 and the 16.1 capability-gate question

Why:
- `Q2` needed a source-backed mechanism, not just a claim that some fallback image "must exist"; the exact asset-selection branch is what makes the legacy behavior defensible

Status:
- Task 3 complete
- `Q2` now has exact source citations for local fallback turn-image generation
- The next open 16.1 question is the capability gating that decides when semantic and legacy paths are emitted

Next Steps:
1. Trace the `y(r)` and `z(carInfo)` gates in `hkx.java`
2. Inspect any helper context needed to explain those gates without overstating what they mean
3. Update `Q7`, refresh `Resume Here`, and commit the Task 4 checkpoint

Verification:
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '843,967p'` -> null-image fallback selects concrete `da_turn_*` assets or `hwl.b()` generic bytes
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '1023,1033p'` -> synthesized bytes are serialized into `vzm.f` and sent on `32772`

## 2026-03-13 — 16.1 nav delivery gates checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task4

What Changed:
- Reconfirmed that the 16.1 semantic nav path is gated by `y(carInfo)` while the legacy image-bearing path is gated by `z(carInfo)` inside `hkx.h(...)`
- Closed the 16.1 threshold itself from source: `CarInfo.e` / `f` are the head-unit protocol major/minor version fields, and `hkx.x(carInfo)` treats HU protocol `>= 1.6` as modern
- Traced the non-version override: `hkx` constructor field `this.e` is populated from clustersim vendor-extension bit `poe.b`, so older HUs can still enter the semantic branch when that override is true
- Checked [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) forward so recovery now resumes at Task 5 and the 16.2 semantic sender re-verification

Why:
- The earlier "dual-send structure" evidence was real but incomplete; this task pins down when 16.1 sends semantic only, legacy only, or both, which is necessary before comparing 16.2 behavior without overstating compatibility claims

Status:
- Task 4 complete
- `Q7` is now `Needs better evidence`: the 16.1 gate logic is source-backed, but the exact meaning of clustersim override bit `poe.b` and the 16.2 gate equivalents are still open
- `hzy.java` did not add new gating logic; it handles nav lifecycle/control messages and emits `32773`, so the semantic-vs-legacy decision remains in `hkx.java`

Next Steps:
1. Reconfirm the 16.2 semantic native sender in `hlj.mo18762h(...)`
2. Verify the 16.2 message classes are still image-free on the semantic path
3. Update `Q3`, refresh `Resume Here`, and commit the Task 5 checkpoint

Verification:
- `grep -n "if (y(r))" /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java` -> semantic gate occurrences at lines `159` and `304`
- `grep -n "if (z(carInfo))" /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java` -> legacy gate occurrence at line `586`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '47,60p'` -> `x(carInfo)` encodes HU protocol threshold `>1` or `1.6+`; `y(carInfo)` is `this.e || x(carInfo)`; `z(carInfo)` is `!x(carInfo)`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '304,308p'` -> semantic `32774` path is entered under `if (y(r))`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '586,592p'` -> legacy/image path is entered under `if (z(carInfo))`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/ijk.java | sed -n '59,59p'` -> `CarInfo.e` / `f` are populated from `headUnitProtocolMajorVersionNumber` / `headUnitProtocolMinorVersionNumber`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/iny.java | sed -n '323,333p'` -> `hkx` receives constructor boolean from clustersim vendor-extension field `poeVar.b`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hlw.java | sed -n '8,37p'` -> `hlw` parses clustersim vendor-extension payload into `poe`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hzy.java | sed -n '15,135p'` -> no semantic/legacy gate logic; file handles `32769`/`32770` receive path and emits `32773`

## 2026-03-13 — 16.2 semantic nav sender checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task5

What Changed:
- Reconfirmed from 16.2 source that `hlj.mo18762h(...)` still builds the semantic native nav payload and emits it on `32774`
- Reconfirmed that the semantic payload remains image-free: `vza` only contains repeated step + destination entries, and `vzg` only contains maneuver, text, lane, and road-info fields
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 6 and the 16.2 app-side turn-image question
- Recorded the source-location workaround: this worktree has the 16.2 `apk-index` tree but not the decompiled `apk-source`, so Task 5 used the main checkout's read-only `analysis/.../apk-source` path as evidence

Why:
- `Q3` was already believed to be true, but this investigation only counts what the actual sender and message classes still do in 16.2, with line-backed proof instead of inherited assumptions

Status:
- Task 5 complete
- `Q3` now has exact 16.2 citations for the semantic sender and its image-free wire shape
- The next open question is whether 16.2 still routes `NavigationStep.turnImage` bytes into any native sender path

Next Steps:
1. Verify that 16.2 `NavigationStep` still carries app-side `turnImage` bytes
2. Check whether `hlj`'s semantic path ignores those bytes while any legacy helper still accepts them
3. Update `Q4`, refresh `Resume Here`, and commit the Task 6 checkpoint

Verification:
- `sed -n '360,620p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java` -> semantic builder populates maneuver, text, lanes, road info, destinations, then continues toward `32774`
- `sed -n '1,220p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/vza.java` -> descriptor only exposes repeated `vzg` step entries and repeated `vyq` destinations
- `sed -n '1,220p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/vzg.java` -> fields are `vyw`, `vyz`, repeated `vyv`, and `vyo`; no bytes field present
- `rg -n "32774|m18758y\\(|if \\(m18758y\\(mo19019r\\)\\)" /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java` -> semantic gate occurrences at lines `215` and `361`; `32774` send at line `635`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '96,110p'` -> 16.2 still uses `m18758y(carInfo) = this.f34211e || m18757x(carInfo)` with the same protocol-threshold helper structure
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '375,635p'` -> semantic sender builds `vzg` entries from maneuver/text/lanes/road-info and adds destinations before `m20106k(32774, ...)`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/vza.java | sed -n '12,40p'` -> `vza` is repeated `vzg` + repeated `vyq`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/vzg.java | sed -n '13,45p'` -> `vzg` fields remain maneuver, text, repeated lanes, and road-info only

## 2026-03-13 — 16.2 app-side turn-image path checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task6

What Changed:
- Reconfirmed from 16.2 source that `NavigationStep` still carries app-provided `turnImage` bytes in `byte[] f20729c` and parcels them as field `5`
- Reconfirmed that the semantic `32774` sender path in `hlj.mo18762h(...)` does not read `f20729c`; it only serializes maneuver, text, lane, and road-info data into `vzg`
- Reconfirmed that the legacy branch under `m18759z(carInfo)` still reads `navigationStep2.f20729c`, falls back to `bArr` when null, and passes the bytes into `mo18767n(...)`
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 7 and the explicit `NEXT_TURN_IMAGE` / image-negotiation search

Why:
- This task separates two claims that are easy to blur together: "the app model still has turn-image bytes" versus "16.2 still has a reachable native image-bearing wire sender." The source only proves the first claim cleanly and leaves the second open.

Status:
- Task 6 complete
- `Q4` is now `Needs better evidence`: retained legacy byte plumbing exists, but the image-bearing sender graph is not closed because `mo18767n(...)` is not decompiled in this source dump
- The next open question is whether explicit `NEXT_TURN_IMAGE` / image-negotiation references expose a reachable sender or just dead-end leftovers

Next Steps:
1. Search 16.2 `p000/*.java` for `NEXT_TURN_IMAGE`, `NavigationImageOptions`, `turnImage`, and related image-negotiation symbols
2. Search the 16.2 nav stack for message IDs around the old image-bearing path
3. Update `Q4` / `Q5`, refresh `Resume Here`, and commit the Task 7 checkpoint

Verification:
- `sed -n '1,90p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/com/google/android/gms/car/navigation/NavigationStep.java` -> `NavigationStep` still defines `byte[] f20729c` and parcels it as field `5`
- `sed -n '360,545p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java` -> semantic path builds `vzg` from maneuver/text/lanes/road-info only
- `sed -n '790,815p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java` -> legacy branch forwards `navigationStep2.f20729c` or fallback `bArr` into `mo18767n(...)`
- `rg -n "f20729c|mo18767n\\(|m18759z\\(|32772|32773|32774" /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/com/google/android/gms/car/navigation/NavigationStep.java` -> `f20729c` appears only in `NavigationStep` and the legacy `hlj` branch; semantic `32774` send remains separate
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/com/google/android/gms/car/navigation/NavigationStep.java | sed -n '24,88p'` -> `f20729c` assignment, `turnImage` stringification, and parcel field `5`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '361,545p'` -> semantic sender consumes maneuver/text/lanes/road-info fields and never references `f20729c`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '643,815p'` -> legacy branch is gated by `m18759z(carInfo)` and passes `navigationStep2.f20729c` into `mo18767n(...)`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '929,934p'` -> `mo18767n(...)` exists with a `byte[]` parameter, but its body is unavailable in this decompiled source dump

## 2026-03-13 — 16.2 NEXT_TURN_IMAGE search checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task7

What Changed:
- Searched the 16.2 `p000/*.java` tree for `NEXT_TURN_IMAGE`, `NavigationImageOptions`, `colour_depth`, `turnImage`, and `nextTurnImage`, then bounded the hits to the actual nav sender stack
- Reconfirmed that the visible 16.2 nav sender still exposes `32773` from `ian` and `32774` / `32775` / `32776` from `hlj`, with no named image-negotiation message or config path in source
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 8 and the projected-UI image asset question

Why:
- The investigation needed to stop hand-waving around `NEXT_TURN_IMAGE` and either find a real 16.2 sender path or kill that claim with an explicit, source-backed search trail

Status:
- Task 7 complete
- `Q5` is now `Rejected`: no reachable 16.2 `NEXT_TURN_IMAGE` / `NavigationImageOptions` path was found in source
- `Q4` stays `Needs better evidence`: the named successor path is gone, but the undecompiled `mo18767n(...)` body still prevents a full negative proof about any opaque legacy image send

Next Steps:
1. Verify that 16.2 `Maneuver.icon`, `Step.lanesImage`, and `RoutingInfo.junctionImage` exist as projected `CarIcon` fields
2. Verify that `jbl.java` consumes those images in projected UI rendering
3. Update `Q6`, refresh `Resume Here`, and commit the Task 8 checkpoint

Verification:
- `rg -n "NEXT_TURN_IMAGE|NavigationImageOptions|colour_depth|turnImage|nextTurnImage" /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000 -g '*.java'` -> only `turnImage` / `nextTurnImage` hits in `ggf.java`, `ggj.java`, and `ggo.java`; no `NEXT_TURN_IMAGE`, `NavigationImageOptions`, or `colour_depth` references
- `rg -n "32772|32773|32774|32775|32776|0x8004|0x8005|0x8006|0x8007|0x8008" /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000 -g '*.java'` -> nav-stack sender hits remain `hlj.java` and `ian.java`; extra `hlg.java` / `hlb.java` hits were investigated and excluded as input/control channels
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '96,110p;300,322p;635,645p;929,954p'` -> `m18758y(carInfo)` and `m18759z(carInfo)` remain the branch points; `hlj` visibly sends `32775`, `32774`, and `32776`, while `mo18767n(...)` stays undecompiled
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ian.java | sed -n '118,148p'` -> `ian.m20073h(...)` emits `32773`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ggf.java | sed -n '1,60p'` -> `ExpandedTurnCardUiModel` carries `laneImage`, `turnImage`, `junctionImage`, and `nextTurnImage` as UI-model fields
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ggj.java | sed -n '1,64p'` -> `MinimizedTurnCardUiModel` carries `laneImage` / `turnImage` UI-model fields
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ggo.java | sed -n '71,77p'` -> `TurnCardStyle` still refers to `laneImageSize` / `turnImageSize` styling only
- `sed -n '1,220p' oaa/navigation/NavigationTypeEnum.proto` -> repo proto still defines `NEXT_TURN_IMAGE = 2`, but Task 7 found no 16.2 sender usage
- `sed -n '1,220p' oaa/navigation/NavigationImageOptionsData.proto` -> repo proto still defines `NavigationImageOptions`, but Task 7 found no 16.2 sender usage

## 2026-03-13 — Projected UI image assets vs native wire checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task8

What Changed:
- Reconfirmed from the 16.2 AndroidX projected navigation models that maneuver icons, lane images, and junction images exist as `CarIcon` fields on `Maneuver`, `Step`, and `RoutingInfo`
- Reconfirmed from `jbl.java` that those `CarIcon` assets are rendered into projected turn-card UI widgets rather than fed into the native nav sender
- Updated [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) so recovery now resumes at Task 9 and the cross-version delta matrix

Why:
- `Q6` needed a clean split between "image exists in app-side projected UI models" and "image reaches the native nav wire"; without that split, it is too easy to mix projected templates with cluster/native transport claims

Status:
- Task 8 complete
- `Q6` is now `Rejected` for native transport: the source only proves projected-UI `CarIcon` usage for `junctionImage`, `lanesImage`, and maneuver icons
- The next step is to normalize the cross-version story in one matrix before touching canonical docs

Next Steps:
1. Add the 16.1 vs 16.2 matrix to the plan
2. Set final statuses for `Q1` through `Q8` without forcing weak closures
3. Refresh `Resume Here`, append the Task 9 handoff, and commit

Verification:
- `sed -n '55,120p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/Maneuver.java` -> `Maneuver` stores `CarIcon mIcon` and exposes it via `getIcon()`
- `sed -n '1,90p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/Step.java` -> `Step` stores `CarIcon mLanesImage` and exposes it via `getLanesImage()`
- `sed -n '1,80p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/RoutingInfo.java` -> `RoutingInfo` stores `CarIcon mJunctionImage` and exposes it via `getJunctionImage()`
- `sed -n '540,600p' /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/jbl.java` -> projected UI consumes `junctionImage`, maneuver icons, and `lanesImage` when rendering current/next steps
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/Maneuver.java | sed -n '60,101p'` -> exact `mIcon` field and getter lines
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/Step.java | sed -n '15,54p'` -> exact `mLanesImage` field/getter lines
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/androidx/car/app/navigation/model/RoutingInfo.java | sed -n '13,56p'` -> exact `mJunctionImage` field/getter lines
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/jbl.java | sed -n '548,606p'` -> projected renderer reads `getJunctionImage()`, `getIcon()`, and `getLanesImage()`

## 2026-03-13 — Cross-version nav image evidence matrix checkpoint

Date / Session: 2026-03-13 / nav-image-evidence-task9

What Changed:
- Added a 16.1 vs 16.2 matrix to [docs/plans/2026-03-13-nav-image-evidence-plan.md](plans/2026-03-13-nav-image-evidence-plan.md) covering app-side turn-image bytes, semantic senders, legacy image-bearing senders, fallback generation, `NEXT_TURN_IMAGE`, projected-only `CarIcon` assets, and native-wire image payloads
- Normalized the ledger so `Q1`-`Q8` now reflect the current evidence boundary: `Q5`/`Q6` rejected, `Q4`/`Q7` still bounded-but-open, and `Q8` confirmed as a workflow checkpoint
- Moved `Resume Here` forward to Task 10, where canonical docs/proto comments can now be updated minimally from the closed claims

Why:
- By Task 8 the raw evidence was there, but the repo still needed a single cross-version view that makes the remaining uncertainty obvious before any canonical docs are touched

Status:
- Task 9 complete
- The 16.1 vs 16.2 evidence story is now normalized enough for canonical doc updates
- Remaining uncertainty is intentionally narrow: the opaque 16.2 `mo18767n(...)` body and the exact meaning/provenance of the semantic override bit

Next Steps:
1. Search canonical nav docs/proto comments for the now-stale `NEXT_TURN_IMAGE` / image-payload claims
2. Apply only the source-backed claim changes
3. Run Task 10 verification and append the final handoff

Verification:
- `sed -n '34,95p' /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-plan.md` -> ledger, `Resume Here`, and new `Cross-Version Matrix` section are all present and aligned
- `rg -n "Q[1-8] |Cross-Version Matrix|Task 9 - cross-version nav image evidence matrix|Task 10" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-plan.md` -> final statuses, matrix section, and Task 10 recovery target are present
- `rg -n "nav-image-evidence-task9|Q8|Task 10" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/session-handoffs.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-plan.md` -> handoff entry, confirmed `Q8`, and Task 10 `Resume Here` marker are present

## 2026-03-13 — Canonical nav image evidence update

Date / Session: 2026-03-13 / nav-image-evidence-task10

What Changed:
- Updated `docs/channels/nav.md` to bound `turn_icon` to the deprecated 16.1 `0x8004` / `32772` path, mark native `NavigationNotification` / `32774` as semantic-only, and call out `Maneuver.icon`, `Step.lanesImage`, and `RoutingInfo.junctionImage` as projected-UI-only evidence rather than native-wire payloads
- Updated `oaa/navigation/NavigationTurnEventMessage.proto`, `oaa/navigation/NavigationNotificationMessage.proto`, and `oaa/navigation/InstrumentClusterMessages.proto` comments to match the closed claims and stop presenting `NEXT_TURN_IMAGE` / `NavigationImageOptions` as a proven live 16.2 sender path
- Left the placeholder `NEXT_TURN_IMAGE` definitions in `oaa/navigation/NavigationChannelData.proto` and `oaa/navigation/NavigationTypeEnum.proto` untouched because Task 10 closed only the absence of a reachable 16.2 sender path, not the existence of those proto placeholders

Why:
- Task 9 finally bounded the evidence tightly enough to update canonical docs without smuggling in assumptions about the opaque `mo18767n(...)` path or the unresolved semantic override bit

Status:
- Task 10 complete
- Canonical docs now reflect the closed claims: `Q5` rejected, `Q6` rejected, `Q8` confirmed
- Still bounded: `Q4` needs better evidence because `mo18767n(...)` remains opaque; `Q7` needs better evidence because the semantic override bit meaning/provenance is not yet source-closed

Next Steps:
1. Recover or decompile the 16.2 `mo18767n(...)` body if you want to close whether any native legacy image sender survived beyond the visible `byte[]` plumbing
2. Trace the provenance and semantic meaning of 16.2 `f34211e` if you want the cross-version gate story fully closed
3. Revisit the placeholder `NEXT_TURN_IMAGE` proto definitions only if new source evidence shows they are live rather than dead-end config surfaces

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 diff --check` -> clean (no output)
- `rg -n "NEXT_TURN_IMAGE|turn_icon|junctionImage|lanesImage|32772|32774" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/channels/nav.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation` -> updated canonical docs show bounded `turn_icon` / `32772` / `32774` claims plus projected-only `junctionImage` / `lanesImage` notes; remaining `NEXT_TURN_IMAGE` hits are the untouched placeholder definitions in `NavigationChannelData.proto` and `NavigationTypeEnum.proto`
- `mkdir -p /tmp/oaa_nav_task10_verify && protoc --proto_path=. --cpp_out=/tmp/oaa_nav_task10_verify oaa/navigation/NavigationTurnEventMessage.proto oaa/navigation/NavigationNotificationMessage.proto oaa/navigation/InstrumentClusterMessages.proto` -> success

## 2026-03-13 — Nav mapping follow-up cleanup

Date / Session: 2026-03-13 / nav-image-evidence-followup-mappings

What Changed:
- Updated `docs/cross-version/navigation.md` so the 16.2 rows for `NavigationLane` and `NavigationText` now point to `vyv` and `vyz`, matching the semantic `32774` sender evidence
- Added a bounded note to the same cross-version table clarifying that the deprecated 16.2 `vyy` class is only class-shape continuity for `NavigationTurnEvent`, not proof of a reachable native `0x8004` sender path
- Updated `oaa/navigation/NavigationNotificationMessage.audit.yaml` and `oaa/navigation/NavigationTurnEventMessage.audit.yaml` to reflect those class mappings and the bounded 16.2 `vyy` status, and corrected the `TurnSideEnum.proto` header comment to reference NavigationTurnEvent field `3`

Why:
- Task 10 fixed the canonical nav docs, but a follow-up sweep found stale mapping/reference artifacts that now contradicted the source-backed evidence, especially around 16.2 semantic-nav submessages and the deprecated `vyy` class

Status:
- Follow-up reference cleanup complete
- Canonical nav docs, cross-version table, and the touched nav audit sidecars now agree on the bounded 16.2 story
- Still intentionally unresolved: whether undecompiled `mo18767n(...)` hides any native legacy image send, and what the 16.2 semantic override bit exactly means

Next Steps:
1. If you want a wider consistency pass, inspect historical/debug docs such as `docs/phone-side-debug.md` and any generated reference artifacts for pre-Task-10 TurnEvent assumptions
2. If you want to close `Q4`, recover or decompile the 16.2 `mo18767n(...)` body
3. If you want to close `Q7`, trace the provenance and semantic meaning of `f34211e`

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 diff --check` -> clean (no output)
- `rg -n "NavigationLane \\| .*vyv|NavigationText \\| .*vyz|NavigationTurnEvent \\| .*vyy|reachable native .*0x8004|Used in NavigationTurnEvent field 3|v16\\.2:vyv|v16\\.2:vyz" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/cross-version/navigation.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation/NavigationNotificationMessage.audit.yaml /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation/NavigationTurnEventMessage.audit.yaml /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation/TurnSideEnum.proto` -> expected updated mappings, bounded `vyy` note, and corrected field-number comment present
- `mkdir -p /tmp/oaa_nav_followup_verify && protoc --proto_path=. --cpp_out=/tmp/oaa_nav_followup_verify oaa/navigation/TurnSideEnum.proto oaa/navigation/NavigationTurnEventMessage.proto` -> success

## 2026-03-13 — Sony naming bridge cleanup

Date / Session: 2026-03-13 / nav-image-evidence-followup-sony-names

What Changed:
- Updated `docs/protocol-cross-reference.md` to keep the Sony-symbol `NavigationNextTurnEvent` terminology but explicitly bridge it to the canonical repo split between deprecated `NavigationTurnEvent`, `LegacyNavigationTurnEvent`, and `NavigationNextTurnDistanceEvent`
- Updated `docs/channels/coolwalk-layout.md` so the active-navigation inference note no longer implies `NavigationTurnEvent` is the modern default nav signal; it now points at `NavigationNotification` / `NavigationState` plus legacy flat turn-event fallbacks

Why:
- After the Task 10 and mapping follow-up fixes, these docs still mixed older Sony symbol names with canonical repo names in a way that could mislead readers about which modern nav messages are actually primary

Status:
- Naming-bridge cleanup complete
- The touched docs now preserve Sony/source terminology without fighting the bounded canonical nav evidence
- Remaining open questions are still the same bounded technical ones (`mo18767n(...)` and the override bit), not naming drift

Next Steps:
1. If you want a full historical consistency sweep, inspect the remaining Sony/Kenwood/Alpine firmware notes for places where symbol names should be explicitly bridged to canonical repo message names
2. If you want further evidence closure, continue on `Q4` or `Q7` rather than expanding doc cleanup indefinitely

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 diff --check` -> clean (no output)
- `rg -n "Sony-symbol terminology|NavigationNextTurnEvent \\| Sony-symbol family|Navigation status \\(10\\) \\| NavigationNextTurnEvent|Navigation active" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/protocol-cross-reference.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/channels/coolwalk-layout.md` -> bridging note, updated Sony-name row, updated service summary row, and updated coolwalk navigation-activity note present

## 2026-03-13 — 16.2 legacy 0x8004 recovery correction

Date / Session: 2026-03-13 / nav-image-evidence-followup-q4-recovery

What Changed:
- Recovered `hlj.mo18767n(...)` from 16.2 `classes.dex` via fallback JADX and confirmed that the legacy `m18759z(carInfo)` branch still synthesizes `da_turn_*` fallback images, builds deprecated `vyy`, and sends native `32772` / `0x8004`
- Updated canonical/reference docs and proto comments that had been overstated after Task 10: `docs/channels/nav.md`, `oaa/navigation/NavigationTurnEventMessage.proto`, `oaa/navigation/NavigationNotificationMessage.proto`, `oaa/navigation/InstrumentClusterMessages.proto`, `docs/cross-version/navigation.md`, `oaa/navigation/NavigationTurnEventMessage.audit.yaml`, and `docs/protocol-cross-reference.md`
- Updated the nav-image design/plan artifacts so `Q4` is now confirmed, `Q5`/`Q6` stay rejected for the named successor / lane-junction cases, and the remaining live open question is the meaning of 16.2 override bit `f34211e`

Why:
- The previous post-Task-10 cleanup reasonably bounded the opaque `mo18767n(...)` method as unresolved, but once fallback JADX exposed the body, the stronger “0x8004 removed in 16.2” language became wrong and had to be corrected immediately

Status:
- `Q4` is now confirmed: 16.2 still has a native legacy image-bearing path on deprecated `32772` / `0x8004`
- `Q5` remains rejected: no named `NEXT_TURN_IMAGE` / `NavigationImageOptions` sender path was found; the live legacy send stays on deprecated `0x8004`
- `Q6` remains rejected for native lane/junction transport: recovered `mo18767n(...)` still only carries one optional turn-image bytes field
- `Q7` is now the primary remaining gap

Next Steps:
1. Trace the provenance and semantic meaning of `f34211e` to close the cross-version gate story
2. Decide whether any older historical/debug docs need explicit “superseded by fallback JADX recovery” notes, or whether the current canonical/reference corrections are enough

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 diff --check` -> clean (no output)
- `mkdir -p /tmp/oaa_nav_q4_verify && protoc --proto_path=. --cpp_out=/tmp/oaa_nav_q4_verify oaa/navigation/NavigationTurnEventMessage.proto oaa/navigation/NavigationNotificationMessage.proto oaa/navigation/InstrumentClusterMessages.proto` -> success
- `jadx --single-class defpackage.hlj --single-class-output /tmp/jadx_hlj_verify --decompilation-mode fallback --no-res /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes.dex /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes2.dex /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes3.dex /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes4.dex` -> success; wrote `/tmp/jadx_hlj_verify/hlj.java`
- `rg -n "bp\\(\\)|da_turn_|vyy|32772" /tmp/jadx_hlj_verify/hlj.java` -> recovered legacy helper clears bytes when image delivery is disabled, synthesizes concrete `da_turn_*` assets, builds `vyy`, and sends `32772`
- `rg -n "Q4 \\||Q5 \\||Q6 \\||Legacy image-bearing sender|Local fallback image generation|Native-wire lane/junction/turn image payloads|f34211e" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-plan.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-design.md` -> plan/design artifacts now show `Q4` confirmed, `Q5`/`Q6` rejected, updated matrix rows, and `f34211e` as the next unanswered question
- `rg -n "legacy image-bearing|vyy @Deprecated|0x8004 / 32772|legacy image-bearing path still source-backed" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/channels/nav.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation/NavigationTurnEventMessage.proto /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/oaa/navigation/InstrumentClusterMessages.proto /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/cross-version/navigation.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/protocol-cross-reference.md` -> corrected canonical/reference docs now consistently describe deprecated but live legacy `0x8004` / `32772` in 16.2

## 2026-03-13 — Nav image evidence recovery rebaseline

Date / Session: 2026-03-13 / nav-image-evidence-recovery-rebaseline

What Changed:
- Rebased the recovery state after a crash review and confirmed the older "resume Task 10" prompt is stale relative to the branch head
- Verified the isolated worktree already contains Task 10 plus the later corrections through commit `00013e2` (`docs(nav): correct 16.2 legacy turn-event path`)
- Traced the remaining 16.2 override-bit provenance further: `hlj` receives `f34211e` from `pnl.f57495b`, `hmi` parses `pnl` from the `com.google.android.projection.clustersim` vendor extension, and `ilf` writes the same bit on the producer side during service-discovery munging
- Narrowed the remaining open question: `Q7` is no longer "where does the override bit come from?" so much as "what does that bit actually mean?"

Why:
- The previous restart prompt would have sent the next session backward into already-completed Task 10 work and pre-correction assumptions about `Q4`
- A fresh handoff needed to reflect the real branch state so the next session can focus only on the still-live `f34211e` semantics question

Status:
- Worktree is clean on branch `nav-image-evidence-20260313`
- Canonical nav docs and proto comments are already updated and corrected for the recovered 16.2 legacy `0x8004` / `32772` path
- `Q4` is confirmed, `Q5` and `Q6` remain rejected, and `Q7` is the only meaningful remaining investigation target
- Current source-backed provenance chain for `Q7`: `iom.java` -> `new hlj(..., pnlVar.f57495b)`; `hmi.java` parses `pnl`; `pnl.java` exposes a single boolean field; `ilf.java` writes that field from local variable `z5`; 16.1 mirrors the same shape via `iny.java` / `poe.b` / `iks.java`

Next Steps:
1. Trace how `z5` / `z3` are derived in `analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ilf.java` and compare that logic with `openauto-prodigy/.../defpackage/iks.java`
2. Inspect `analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ile.java` and the 16.1 analog `openauto-prodigy/.../defpackage/ikr.java` to see whether the bit maps to a named pass-through/filtering behavior
3. If the producer-side semantics stay opaque, tighten `Q7` to "provenance closed, semantic meaning still unproven" rather than guessing

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 status --short --branch` -> clean branch `nav-image-evidence-20260313`
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 log --oneline --decorate -10` -> head is `00013e2 docs(nav): correct 16.2 legacy turn-event path`; older Task 10 commit `0025f40` is already behind it
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/iom.java | sed -n '360,376p'` -> `hlj` constructed with `pnlVar.f57495b`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hmi.java | sed -n '15,46p'` -> `hmi` parses `pnl` from `com.google.android.projection.clustersim`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/pnl.java | sed -n '4,34p'` -> `pnl` carries boolean field `f57495b`
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/ilf.java | sed -n '377,383p'` -> producer-side service-discovery munger writes `((pnl) ...).f57495b = z5`
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/iks.java | sed -n '364,370p'` -> 16.1 producer-side path writes mirrored `poe.b = z5`

## 2026-03-13 — Q7 capability gate closure

Date / Session: 2026-03-13 / nav-image-evidence-q7-closure

What Changed:
- Closed `Q7` in the nav-image plan/design artifacts with a source-backed meaning for the 16.1 `poe.b` / 16.2 `pnl.f57495b` override bit
- Documented that the override becomes true only when the clustersim SDR munger has to inject a missing instrument-cluster descriptor (`wbw` / `wbm` bit `128` carrying `vzr` / `vzd` image options) and that `hkx` / `hlj` then use that bit to force the rich-semantic nav gate
- Refreshed the plan `Resume Here` block so the evidence ledger no longer points at a dead `f34211e` question

Why:
- `Q7` was the last live investigation target after Task 10 and the later nav-document corrections
- Direct APK source closed provenance but not the hidden branch in `iks` / `ilf`, so simple JADX recovery was needed to prove the bit's runtime meaning without guessing

Status:
- `Q7` is now confirmed
- The cross-version gate story is source-backed end-to-end: protocol `>= 1.6` still drives the default threshold, and the clustersim vendor bit is a synthetic-instrument-cluster override rather than a second HU-version field
- No canonical nav doc changes were needed in this pass; only the plan/design/handoff layer changed

Next Steps:
1. Optional: sweep historical/debug docs for stale text that still says the override-bit meaning is open
2. Otherwise this nav-image evidence track is ready for review

Verification:
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313 diff --check` -> clean (no output)
- `nl -ba /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/sources/p000/hlj.java | sed -n '116,152p'` -> `(wbmVar.f74994b & 128)` marks the instrument-cluster descriptor and `vzd` carries image-option data
- `nl -ba /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/sources/defpackage/hkx.java | sed -n '70,125p'` -> 16.1 mirrors the same `wbw.b & 128` instrument-cluster descriptor and `vzr` image-option handling
- `mkdir -p /tmp/jadx_ilf_verify && jadx --show-bad-code --comments-level debug --decompilation-mode simple --single-class defpackage.ilf --single-class-output /tmp/jadx_ilf_verify /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes.dex` -> success; wrote `/tmp/jadx_ilf_verify/ilf.java`
- `rg -n "if \\(i2 >= 0\\)|wbmVar3\\.b \\|= 128|new ile|z5 = false" /tmp/jadx_ilf_verify/ilf.java` -> recovered branch injects missing `wbm.j` / bit-`128` descriptor, otherwise forces `z5 = false`, then passes `z5` into `new ile(...)`
- `mkdir -p /tmp/jadx_ile_verify && jadx --show-bad-code --comments-level debug --decompilation-mode simple --single-class defpackage.ile --single-class-output /tmp/jadx_ile_verify /home/matt/claude/personal/openautopro/open-android-auto/analysis/android_auto_16.2.660604-release_162660604/apk-source/resources/classes.dex` -> success; wrote `/tmp/jadx_ile_verify/ile.java`
- `rg -n "int\\[\\] iArr = \\{i\\}|iArr = new int\\[0\\]|if \\(this\\.e == false\\)|return null;" /tmp/jadx_ile_verify/ile.java` -> when the override is true, `ile` registers the synthetic channel and swallows returned nav messages (`return null`) instead of passing them through
- `mkdir -p /tmp/jadx_iks_verify && jadx --show-bad-code --comments-level debug --decompilation-mode simple --single-class defpackage.iks --single-class-output /tmp/jadx_iks_verify /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/resources/classes.dex` -> success; wrote `/tmp/jadx_iks_verify/iks.java`
- `rg -n "if \\(i2 >= 0\\)|wbwVar3\\.b \\|= 128|new ikr|z5 = false" /tmp/jadx_iks_verify/iks.java` -> 16.1 recovered branch matches 16.2: inject missing `wbw.j` / bit-`128` descriptor, otherwise force `z5 = false`, then pass `z5` into `new ikr(...)`
- `mkdir -p /tmp/jadx_ikr_verify && jadx --show-bad-code --comments-level debug --decompilation-mode simple --single-class defpackage.ikr --single-class-output /tmp/jadx_ikr_verify /home/matt/claude/personal/openautopro/openauto-prodigy/analysis-projection/android_auto_16.1.660414-release_161660414/apk-source/resources/classes.dex` -> success; wrote `/tmp/jadx_ikr_verify/ikr.java`
- `rg -n "int\\[\\] iArr = \\{i\\}|iArr = new int\\[0\\]|if \\(this\\.e == false\\)|return null;" /tmp/jadx_ikr_verify/ikr.java` -> 16.1 `ikr` uses the same override-controlled synthetic-channel / swallow behavior as 16.2 `ile`
- `rg -n "Q7 \\| .*Confirmed|synthetic instrument-cluster descriptor|rich-nav capability override" /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-plan.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/plans/2026-03-13-nav-image-evidence-design.md /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/nav-image-evidence-20260313/docs/session-handoffs.md` -> plan/design/handoff artifacts now show `Q7` confirmed and describe the override as synthetic instrument-cluster injection

## 2026-03-22 — Dist branch publication workflow

Date / Session: 2026-03-22 / dist-branch-publish

What Changed:
- Created and pushed an orphan `dist` branch containing only `README.md`, `LICENSE`, and `oaa/**/*.proto`
- Added [publish-dist.yml](../.github/workflows/publish-dist.yml) so release tags (`v*`) reconstruct and publish the `dist` branch from `main`
- Added planning docs at [docs/plans/2026-03-22-dist-branch-design.md](plans/2026-03-22-dist-branch-design.md) and [docs/plans/2026-03-22-dist-branch-publish.md](plans/2026-03-22-dist-branch-publish.md)
- Updated [docs/roadmap-current.md](roadmap-current.md) to reflect the downstream-consumer distribution cleanup

Why:
- Downstream consumers only need the canonical proto definitions and should not have to clone research archives and analysis artifacts from `main`
- An orphan `dist` branch provides a small, stable clone target while preserving `main` as the full protocol-reference branch
- Automating publication on release tags keeps `dist` synchronized without manual curation

Status:
- Remote branch `origin/dist` exists with only consumable deliverables
- Remote branch `origin/main` contains the workflow needed to refresh `dist` on future `v*` tags
- No files were removed from `main`

Next Steps:
1. Push the next release tag (`v*`) after proto updates so GitHub Actions republishes `dist`
2. Update downstream consumers to clone `-b dist` when they only need protobuf sources
3. Optionally delete the temporary local feature/dist worktrees after confirming no further edits are needed

Verification:
- `find oaa -name '*.proto' | sort | xargs protoc --proto_path=. --cpp_out=/tmp/oaa_baseline_verify` -> success in clean feature worktree
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/dist-output ls-tree -r --name-only dist | sed -n '1,20p'` -> only root metadata plus `oaa/*.proto` paths listed
- `find /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/dist-output/oaa -type f ! -name '*.proto'` -> no output
- `git -C /home/matt/claude/personal/openautopro/open-android-auto/.worktrees/dist-output push -u origin dist` -> success
- `GIT_TERMINAL_PROMPT=0 git -c credential.helper= ls-remote --heads https://github.com/mrmees/open-android-auto.git main dist` -> both remote heads resolved successfully
- `GIT_TERMINAL_PROMPT=0 timeout 180s git -c credential.helper= -c protocol.version=2 clone --single-branch --no-tags --depth 1 -b main https://github.com/mrmees/open-android-auto.git <tmp>` -> success; `in-pack: 2415`, `.git/objects: 57M`
- `GIT_TERMINAL_PROMPT=0 timeout 60s git -c credential.helper= -c protocol.version=2 clone --single-branch --no-tags --depth 1 -b dist https://github.com/mrmees/open-android-auto.git <tmp>` -> success; `in-pack: 269`, `.git/objects: 196K`

## 2026-03-22 — Presync salvage extraction

Date / Session: 2026-03-22 / salvage-presync-corrections

What Changed:
- Recovered the sensor direction corrections from the preserved `wip/root-main-presync-20260322` branch into current `main` lineage: `SensorRequest` is now documented as Phone -> HU, while `SensorStartResponse`, `SensorEventIndication`, and `SensorError` are documented as HU -> Phone in the canonical protos and docs
- Recovered the nav distance-unit correction slice: `DistanceDisplayUnit` now reflects the 0-7 mapping with `KILOMETERS_P1`, `MILES_P1`, `FEET`, and `YARDS`, and the checked-in non-media baselines no longer label value `6` as `DISTANCE_UNIT_UNKNOWN_6`
- Added [docs/plans/2026-03-22-salvage-presync-corrections.md](plans/2026-03-22-salvage-presync-corrections.md) to document the salvage plan and verification steps

Why:
- The preserved presync branch mixed a few valid corrections with several bad regressions, including deleting the live dist-publish workflow and rewinding later nav-image evidence conclusions
- Pulling that branch wholesale would have damaged current `main`; extracting the two defensible slices preserves the useful work without reintroducing stale conclusions

Status:
- Sensor-direction docs/proto comments are corrected on the salvage branch
- Nav distance-unit enum/docs/baselines are corrected on the salvage branch
- The broader presync branch remains intentionally unmerged because it also reverts current `main` truths

Next Steps:
1. Review the two salvage commits and fast-forward or cherry-pick them onto `main` if they still look right
2. Leave the rest of `wip/root-main-presync-20260322` unmerged unless a future pass identifies another narrowly extractable slice with fresh verification
3. If merged, consider deleting the `wip/root-main-presync-20260322` branch after confirming nothing else in it is needed

Verification:
- `mkdir -p /tmp/oaa_sensor_verify && protoc --proto_path=. --cpp_out=/tmp/oaa_sensor_verify oaa/sensor/SensorRequestMessage.proto oaa/sensor/SensorStartResponseMessage.proto oaa/sensor/SensorEventIndicationMessage.proto oaa/sensor/SensorErrorMessage.proto` -> success
- `rg -n "Sent by the phone to request sensor data|Sent by the head unit to acknowledge a sensor subscription request|Sent by the head unit to deliver sensor data to the phone|Direction: HU -> Phone\\.|SensorRequest \\| Phone -> HU|SensorStartResponse \\| HU -> Phone|SensorEventIndication \\| HU -> Phone|SensorError \\| HU -> Phone" oaa/sensor docs/channels/sensor.md docs/channel-map.md` -> corrected direction markers present
- `mkdir -p /tmp/oaa_nav_verify && protoc --proto_path=. --cpp_out=/tmp/oaa_nav_verify oaa/navigation/NavigationTurnEventMessage.proto oaa/navigation/InstrumentClusterMessages.proto` -> success
- `rg -n "DISTANCE_UNIT_UNKNOWN_6|7 values \\(0-6\\)" oaa/navigation docs/channels/nav.md analysis/baselines/non_media/{active-navigation,general}.normalized.json` -> no matches
- `rg -n "KILOMETERS_P1|MILES_P1|DISTANCE_UNIT_FEET|DISTANCE_UNIT_YARDS" oaa/navigation/NavigationTurnEventMessage.proto docs/channels/nav.md analysis/baselines/non_media/{active-navigation,general}.normalized.json` -> corrected names present

## 2026-03-29 — 16.4 manual JADX salvage checkpoint

Date / Session: 2026-03-29 / manual-jadx-16-4-salvage

What Changed:
- Created `analysis/aa_apk_16.4.661034_apkm/manual-jadx/`
- Copied recovered single-class decompiles for `rcp`, `rco`, `rdt`, `red`, and `rcn` into `analysis/aa_apk_16.4.661034_apkm/manual-jadx/defpackage/`
- Added `analysis/aa_apk_16.4.661034_apkm/manual-jadx/PROVENANCE.md` documenting the source APK tree, the interrupted-session `/tmp/jadx-*` origins, and the current reproduction gap

Why:
- The normal bulk tree under `analysis/aa_apk_16.4.661034_apkm/jadx-output/sources/defpackage/` leaves key methods stubbed or partially lost for these classes
- The stronger recoveries were sitting only in `/tmp`, which is not durable or repo-local
- Preserving them under a version-scoped path makes later protocol analysis reproducible enough to resume from the repo, even though the exact JADX argv is not yet closed

Status:
- Stable repo-local copies now exist for the recovered 16.4 classes
- The preserved files materially improve on the bulk checked-in JADX output for `rcp`, `rcn`, and `red`, and remove the bulk-tree method-dump stubs for `rcp`, `red`, `rcn`, and `rco.write(...)`
- Exact generator provenance is still incomplete: fresh local `jadx --single-class ...` attempts against the correct dex files did not byte-match these preserved copies

Next Steps:
1. If these classes become evidence-bearing for docs or proto work, cite the new `manual-jadx` paths instead of transient `/tmp` paths
2. If exact reproducibility matters, keep investigating which JADX mode/version produced the stronger `goto`-style recoveries
3. Consider whether any analysis notes should explicitly link to this salvage tree now that the paths are stable

Verification:
- `find analysis/aa_apk_16.4.661034_apkm/manual-jadx -maxdepth 2 -type f | sort` -> expected six files present (`PROVENANCE.md` plus five recovered classes)
- `rg -n "UnsupportedOperationException|Method dump skipped" analysis/aa_apk_16.4.661034_apkm/jadx-output/sources/defpackage/{rcp,rco,rdt,red,rcn}.java` -> bulk tree still shows skipped-method / stub evidence for all five classes
- `rg -n "UnsupportedOperationException|Method dump skipped" analysis/aa_apk_16.4.661034_apkm/manual-jadx/defpackage/{rcp,rco,rdt,red,rcn}.java` -> only expected `isOpen()` stub in `rco` plus the domain-level `Non-suspendable service` throw in `rdt`; recovered method-dump stubs are gone
- `git diff --check -- analysis/aa_apk_16.4.661034_apkm/manual-jadx` -> clean
- `jadx --single-class defpackage.red --single-class-output <tmp> analysis/aa_apk_16.4.661034_apkm/jadx-output/resources/classes.dex` -> completed, but output differed from preserved `manual-jadx/defpackage/red.java`
- `jadx --single-class defpackage.rcn --single-class-output <tmp> analysis/aa_apk_16.4.661034_apkm/jadx-output/resources/classes2.dex` -> completed, but output differed from preserved `manual-jadx/defpackage/rcn.java`
- `jadx --single-class defpackage.rdt --single-class-output <tmp> analysis/aa_apk_16.4.661034_apkm/jadx-output/resources/classes.dex` -> completed, but output differed from preserved `manual-jadx/defpackage/rdt.java`
- `jadx --show-bad-code --comments-level debug --decompilation-mode simple --single-class defpackage.red --single-class-output <tmp> analysis/aa_apk_16.4.661034_apkm/jadx-output/resources/classes.dex` -> completed, but output still differed from preserved `manual-jadx/defpackage/red.java`

## 2026-07-15 — Android Auto 17.3 protobuf metadata detection

Date / Session: 2026-07-15 / 17.3-static-protobuf-ingest

What Changed:
- Replaced frequency-only protobuf descriptor-class selection with detection of the stable `RawMessageInfo` constructor call shape: `(default instance, compact schema string, object array)`
- Retained the previous total-constructor-count heuristic only as a best-effort fallback for incomplete decompiles
- Added a regression that reproduces the 17.3 failure mode where an unrelated helper class has more total constructor calls than the real descriptor class
- Updated the roadmap with the 17.3 static-ingest, canonical schema-graph matching, and message-dispatch milestones

Why:
- Android Auto 17.3 instantiates the unrelated `yxw` helper 2,050 times and the real protobuf metadata class `aboi` 2,028 times, so the previous "most instantiated class" heuristic selected the wrong type
- Recognizing the semantic constructor shape recovers protobuf-lite metadata without requiring a running phone/head-unit session or wire capture

Status:
- The detector now identifies the 17.3 obfuscated protobuf runtime as base `abmx`, descriptor `aboi`, and enum interface `abnb`
- A full static scan of the local 17.3 JADX tree recovers 1,961 protobuf classes, 1,957 decoded descriptors, 134 protobuf enums, and 9,500 switch-map entries
- Canonical schema-graph matching and dispatch constraint propagation remain the next implementation increment

Next Steps:
1. Compile `oaa/**/*.proto` into a descriptor set and emit normalized canonical message signatures
2. Emit field-number-labelled APK message/enum reference edges from `RawMessageInfo` object arrays
3. Resolve ambiguous structural matches with channel, message-ID, direction, and cross-version anchors

Verification:
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests/test_extract.py -q` -> 9 passed
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests -q` -> 25 passed
- `_detect_proto_names(Path('/tmp/android-auto-17.3-jadx'))` -> `('defpackage', 'abmx', 'aboi', 'abnb')`
- `extract_signals(Path('/tmp/android-auto-17.3-jadx'), scope='all')` -> 1,961 protobuf classes, 1,957 decoded descriptors, 134 protobuf enums, and 9,500 switch-map entries

## 2026-07-15 — Android Auto 17.3 static schema-graph resolver

Date / Session: 2026-07-15 / 17.3-schema-graph-resolver

What Changed:
- Added `analysis/tools/proto_schema_matcher/`, which compiles the canonical `oaa/` descriptor graph and normalizes it against APK protobuf-lite schema metadata
- Added global structural uniqueness checks so duplicate canonical schemas are not incorrectly promoted as unique mappings
- Added conservative control-channel dispatch observations using the repository's existing message-ID map; observations become mappings only when the APK class is structurally compatible
- Decoded field-number-linked message/enum/map references from the `RawMessageInfo` object-array cursor and added iterative message-edge constraint propagation
- Generated machine-readable and Markdown Android Auto 17.3 reports under `analysis/reports/cross-version/17-3-schema-match.*`

Why:
- Local field tuples cannot distinguish empty, tiny, or deliberately parallel message schemas
- Global message-reference edges and dispatch IDs add independent constraints without requiring a phone, head unit, emulator, or capture session
- Explicit conflict reporting prevents incomplete decompilation or schema drift from being mistaken for a successful name recovery

Status:
- The 17.3 run compares 423 canonical messages with 1,957 decoded APK messages, 274 canonical message edges, and 1,273 recovered APK field-linked edges
- 77 mappings are resolved: 9 high-confidence dispatch-backed mappings and 68 medium-confidence mappings (61 globally unique structures plus 7 graph-resolved collisions)
- Graph resolution recovered `CarProperty`, `NavigationDestination`, `NavigationNotification`, `NavigationRemainingDistance`, `NavigationStepDistance`, `RadioProgramSelector`, and `UiConfigData`
- 13 constraint conflicts are retained in the report for drift/reference-parser triage; 259 messages remain structurally ambiguous and 74 have no exact 17.3 shape match

Next Steps:
1. Identify service/channel context around non-control handlers and reuse the existing service message-ID map for more dispatch anchors
2. Audit the 13 edge conflicts against raw JADX metadata, starting with canonical messages that had one local structural candidate
3. Add enum-domain edges and 16.2/16.4 cross-version anchors, then rerun fixed-point constraint propagation

Verification:
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests -q` -> 34 passed
- Documented `proto_schema_matcher` 17.3 smoke command -> success; 423 canonical messages, 1,957 APK messages, 60 static dispatch observations, 77 resolved mappings
- Generated report summary -> 9 high confidence, 68 medium confidence, 7 graph-resolved, 13 constraint conflicts, 259 ambiguous, 74 not found
- `UiConfigData` graph evidence -> local shape had 3 APK candidates and field targets narrowed it to `xmn`, whose fields 1 and 2 are repeated `xmp`

## 2026-07-15 — Android Auto 17.3 service-aware schema refinement

Date / Session: 2026-07-15 / 17.3-service-aware-schema-refinement

What Changed:
- Extended static dispatch extraction to handlers with an unambiguous `rpq` service token and to validation logs that spell out protobuf message names
- Added field-level schema differences for cases where explicit handler identity and the canonical local schema disagree
- Corrected input message IDs 0x8002/0x8003 to `InputBindingRequest`/`InputBindingResponse` and sensor message ID 0x8001 to the non-retracted `SensorRequest`
- Corrected `BluetoothPairingResponse.status` to the shared Status enum and recorded the 17.3-required `InputEventIndication.timestamp`
- Preserved a dispatch-backed identity when a recovered child edge conflicts, while retaining the disagreement as an explicit report status

Why:
- Service-local IDs are reusable across Android Auto channels, so a service token is required before they can safely identify a message
- The three initial dispatch/schema conflicts proved to be actionable catalog evidence: one stale retracted name, one enum declared as `int32`, and one 17.3 required-field change
- Named handler logs provide identity independently of schema shape and therefore resolve collisions without runtime testing

Status:
- The 17.3 run resolves 88 mappings: 25 high-confidence dispatch-backed mappings and 63 medium-confidence mappings
- Service and named-log extraction contributes input, sensor, video, Wi-Fi, Bluetooth, and radio anchors; radio case IDs are retained from switch branches
- All explicit dispatch/schema conflicts are reconciled; 12 graph-edge conflicts remain for separate reference/drift triage
- `BluetoothPairingResponse -> xfn`, `InputEventIndication -> xhp`, and `SensorRequest -> xlq` are now high-confidence mappings

Next Steps:
1. Audit the 12 remaining graph-edge conflicts against their raw object arrays and field declarations
2. Add canonical/APK enum-domain matching and use enum field references as graph constraints
3. Add 16.2/16.4 cross-version anchors for tiny and empty schemas that remain structurally ambiguous

Verification:
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/proto_schema_matcher/tests analysis/tools/proto_stream_validator/tests/test_message_map.py -q` -> 32 passed
- Documented 17.3 matcher smoke command -> success; 423 canonical messages, 1,957 APK messages, 80 static observations, 88 resolved mappings
- Generated report summary -> 25 high confidence, 63 medium confidence, 7 graph-resolved, 12 constraint conflicts, 251 ambiguous, 72 not found
- Dispatch/schema conflict count -> 0 after catalog corrections

## 2026-07-15 — Android Auto 17.3 conservative static extraction complete

Date / Session: 2026-07-15 / 17.3-conservative-static-extraction

What Changed:
- Added numeric superclass service-ID inference for Bluetooth, navigation, phone status, radio, Wi-Fi projection, car control, and car-local media handlers
- Added conservative canonical-name log anchors, including builder-to-literal-send correlation, while requiring structural compatibility before accepting identity
- Resolved multiplexed protobuf-lite enum verifier members to real enum classes, normalized generated `UNRECOGNIZED` values and proto3 zero sentinels, and matched enum numeric domains
- Added bidirectional field-edge propagation from dispatch-backed or globally unique parents and retained an evidence check so unknown enum targets cannot win by elimination
- Excluded explicitly retracted proto files from the canonical graph and emitted 30 direct parent/child schema differences for the remaining constraint conflicts
- Recovered the Android Auto 17.3 structured `VehicleEnergyModelData` schema from `xeq`/`xer`/`xep` metadata and the diagnostic formatter

Why:
- DEX protobuf-lite metadata contains field numbers, wire types, requiredness, oneofs, and message/enum references even though source names and descriptor strings are removed
- Explicit endpoint service IDs and semantic logs provide the independent identity anchors needed to turn structural candidates into names without a live session
- Parent-to-child propagation extracts otherwise ambiguous one-field and empty messages when their exact field position under a trusted parent is known
- The remaining unresolved set no longer has equivalent low-risk local evidence; it needs schema reconstruction, cross-version identity, stronger decompilation, or runtime traffic

Status:
- Active canonical graph: 421 messages and 117 enums after excluding retracted files
- Android Auto 17.3 graph: 1,957 decoded messages and 134 decoded enums
- 144 message mappings resolved: 39 high-confidence dispatch-backed and 105 medium-confidence mappings, including 50 graph-resolved mappings
- 13 globally unique enum numeric-domain mappings recovered
- 129 static dispatch observations were considered; explicit dispatch/schema conflict count is zero
- 12 parent constraint conflicts remain, described by 30 direct child-schema differences; 196 messages remain structurally ambiguous and 69 have no exact current-catalog shape

Notable 17.3 Catalog Corrections:
- `BluetoothPairingResponse.status`, `BluetoothAuthenticationResult.status`, and car-control response status fields now use the shared Status enum
- `InputEventIndication.timestamp`, `PhoneStatusInput.input_type`, and `PhoneInputType.action` are required in 17.3
- Sensor 0x8001 resolves to active `SensorRequest`, not retracted `SensorStartRequestMessage`
- `VehicleEnergyModelData` now contains battery level/capacity, HVAC status, external temperature, and battery temperature through recovered nested messages

Next Steps:
1. Reconstruct the 12 remaining schema-drift families from the generated direct child-edge table
2. Bring in 16.2/16.4 graph anchors for the 196 locally ambiguous messages
3. Re-decompile the unresolved multiplexed enum verifier switch bodies with a lower-level DEX tool where the extra enum edges justify the effort

Verification:
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests analysis/tools/proto_stream_validator/tests -q` -> 86 passed
- Documented 17.3 matcher smoke command -> success; 421 canonical messages, 117 canonical enums, 1,957 APK messages, 134 APK enums
- Generated report summary -> 144 resolved, 39 high confidence, 105 medium confidence, 50 graph-resolved, 13 unique enum domains
- Generated conflict audit -> 0 dispatch/schema conflicts, 12 parent constraint conflicts, 30 direct child-schema differences

## 2026-07-16 — Android Auto 17.3 protocol-facing schema-drift reconstruction

Date / Session: 2026-07-16 / 17.3-schema-drift-reconstruction

What Changed:
- Reconstructed `NavigationNextTurnDistanceEvent` directly from the 17.3
  `NavigationCurrentPosition` sender: step distance, repeated destination
  distances, and current-road text
- Reconstructed `WifiSetupInfo` from its RFCOMM logger/consumer: protocol
  version, setup token, WPP IP/port endpoint, and access-point info
- Corrected the required 17.3 `SensorTypeEntry` field and removed the duplicate
  `Sensor` child wrapper from `SensorChannel`
- Identified `xlv` as the 18-field 17.3 `ChannelDescriptor`, including required
  channel ID and the CarLocalMedia, BufferedMedia, and CarIntent service markers
- Reconstructed the nested 17.3 navigation and radio SDP configs from their
  service-discovery consumers and updated permanent channel/interaction docs
- Regenerated the 17.3 JSON and Markdown schema-match reports

Why:
- The outer protobuf schemas already matched, but stale nested types prevented
  graph propagation and hid current field semantics
- Direct construction/consumption sites expose semantic names that protobuf-lite
  metadata alone cannot recover
- Several remaining local-shape candidates are demonstrably unrelated telemetry
  or radio messages, so forcing them would reduce catalog accuracy

Status:
- Active canonical graph: 422 messages and 117 enums
- Android Auto 17.3 graph: 1,957 decoded messages and 134 decoded enums
- 155 mappings resolved: 39 high-confidence and 116 medium-confidence, including
  55 graph-resolved mappings
- Constraint-conflict parents fell from 12 to 6; direct child differences fell
  from 30 to 19; explicit dispatch/schema conflicts remain zero
- The six residual families are capability/phone, handwriting, transport
  security, and Wi-Fi Direct shapes without a trustworthy 17.3 identity anchor

Next Steps:
1. Use 16.2/16.4 class lineage or lower-level DEX references to identify the six
   remaining conflict families before changing their canonical schemas
2. Add cross-version anchors for the 194 locally ambiguous messages, prioritizing
   protocol-facing children of the now-resolved ChannelDescriptor tree
3. Treat the current 17.3 conflict candidates as hypotheses, not mappings; `xla`
   is already proven to be radio song metadata rather than Wi-Fi Direct config

Verification:
- `protoc --proto_path=. --descriptor_set_out=/tmp/oaa-proto-check/all.pb $(find oaa -name '*.proto' -print | sort)` -> success
- All `oaa/**/*.audit.yaml` files parse with PyYAML
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests analysis/tools/proto_stream_validator/tests -q` -> 86 passed
- Generated report summary -> 155 resolved, 39 high confidence, 116 medium confidence, 55 graph-resolved, 13 unique enum domains
- Generated conflict audit -> 0 dispatch/schema conflicts, 6 parent constraint conflicts, 19 direct child-schema differences

## 2026-07-16 — Android Auto 17.3 class-lineage invalidation anchors

Date / Session: 2026-07-16 / 17.3-class-lineage-anchors

What Changed:
- Added curated 16.2 → 16.4 → 17.3 lineage evidence for the six residual
  structural-conflict families under `analysis/lineage/`
- Extended `proto_schema_matcher` with confirmed and invalidated lineage anchors;
  invalidated identities quarantine every same-shape candidate instead of
  allowing graph propagation to assign a protocol name
- Regenerated the 17.3 JSON and Markdown reports with a dedicated lineage table
  and explicit invalidation counts

Why:
- Exact protobuf structure and stable obfuscated-class order establish class
  continuity, but they do not establish semantics when Android Auto bundles
  unrelated Google libraries
- Direct call sites identify the six historical mappings as Google Surveys
  request context, GoogleAuth data/telemetry, or radio song metadata
- Quarantining those identities also removes three child mappings that had been
  inferred only from the invalid parent graphs

Status:
- All six former constraint-conflict parents are now `lineage_invalidated`; no
  residual parent or direct-child constraint conflicts remain
- The conservative 17.3 baseline is 152 mappings: 39 high-confidence and 113
  medium-confidence, including 52 graph-resolved mappings
- `CapabilityFlag -> abuf`, `CapabilityPair -> abuq`, and
  `InputModelDescriptor -> abvb` were withdrawn because their only identity
  evidence came from invalidated Surveys parent messages
- The invalidated legacy lineages are:
  `aafl -> aayi -> abud`, `aagb -> aayy -> abut`,
  `aago -> aazl -> abvg`, `aafx -> aayu -> abup`,
  `aajh -> abce -> abxz`, and `was -> wtf -> xla`

Next Steps:
1. Quarantine/retract the affected canonical proto definitions and stale
   `class_mapping.yaml` entries so older tooling cannot consume the invalid names
2. Reconstruct real protocol-facing capability, transport-security, and Wi-Fi
   schemas only from trusted service/channel parents or wire evidence
3. Extend class-lineage anchoring to legitimate tiny/empty protocol collisions

Verification:
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/proto_schema_matcher/tests -q` -> 27 passed
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests analysis/tools/proto_stream_validator/tests -q` -> 91 passed
- New lineage YAML plus all 160 production `oaa/**/*.audit.yaml` files parse with PyYAML
- Documented 17.3 matcher smoke command with `--lineage-yaml` -> success; 422 canonical messages, 1,957 APK messages, 129 dispatch observations, and 6 lineage anchors
- Generated report summary -> 152 resolved, 39 high confidence, 113 medium confidence, 52 graph-resolved, 6 lineage invalidations
- Generated conflict audit -> 0 dispatch/schema conflicts, 0 parent constraint conflicts, 0 direct child-schema differences

## 2026-07-16 — Bundled-library proto quarantine and Wi-Fi correction

Date / Session: 2026-07-16 / bundled-library-proto-quarantine

What Changed:
- Retracted `CapabilityData`, `PhoneCapabilitiesMessage`, `InputModelData`,
  `ConnectionConfigurationData`, and `WifiDirectConfigData` at the audit-file
  boundary while retaining their source as research history
- Made the schema validator omit mappings whose proto audit is retracted
- Removed false fields 6-13 from `WifiSecurityResponse`; fields 1-5 remain
  capture-backed, and the stale `wan`/`waf`/`wss` mapping was cleared
- Corrected service-discovery, ping-maintenance, Wi-Fi, protocol-reference, and
  cross-version documentation that exposed the invalid schemas as protocol data
- Regenerated the 17.3 schema-match and 16.2 validation reports

Why:
- The exact lineages proved that these were stable protobufs, but their call
  sites place them in bundled GoogleAuth/Google Surveys rather than Android Auto
- `WifiSecurityResponse` is a real wire message, so retracting the whole message
  would discard useful data; only its radio-derived extension needed removal
- Keeping retracted mappings in active validation allowed structurally correct
  unrelated classes to continue contaminating reports and graph propagation

Status:
- The active canonical graph fell from 422 messages/117 enums to 373 messages/111
  enums by excluding 49 non-protocol messages and 6 enums
- The conservative 17.3 baseline is 151 mappings: 39 high-confidence and 112
  medium-confidence, including 51 graph-resolved mappings
- `RadioSongMetadata -> xla` is now a unique structural mapping; it had previously
  collided with the false `WifiDirectConfig` alias
- The 16.2 validator now loads 215 active mappings (203 mapped for 16.2) and no
  longer reports the retracted families or false `WifiSecurityResponse` APK class

Next Steps:
1. Trace legitimate unresolved children directly from dispatch-backed Android
   Auto service/channel parents, prioritizing the 166 structural collisions
2. Use captures or trusted RFCOMM handlers to determine whether
   `WifiSecurityResponse` has any real fields beyond the capture-backed 1-5
3. Regenerate the legacy protocol-reference document from active audited protos
   rather than continuing to patch its 16.1 auto-generated snapshot

Verification:
- `protoc --proto_path=. --descriptor_set_out=/tmp/oaa-proto-quarantine-check/all.pb $(find oaa -name '*.proto' -print | sort)` -> success
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/proto_schema_matcher/tests analysis/tools/proto_schema_validator/tests -q` -> 29 passed
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests analysis/tools/proto_schema_validator/tests analysis/tools/proto_stream_validator/tests -q` -> 93 passed
- All 6 changed audit sidecars validate against `docs/verification/audit-schema.json`
- Documented 17.3 matcher smoke command -> success; 373 canonical messages, 111 canonical enums, 1,957 APK messages, and 6 lineage anchors
- Generated 17.3 report -> 151 resolved, 39 high confidence, 112 medium confidence, 51 graph-resolved, and `RadioSongMetadata -> xla`
- 16.2 validator smoke -> 215 active mappings, 203 with a 16.2 class, 24 errors and 12 warnings after excluding retractions

## 2026-07-16 — Trusted-parent frontier and 17.3 blended UI recovery

Date / Session: 2026-07-16 / trusted-parent-class-lineage-frontier

What Changed:
- Fixed schema-matcher fixed-point propagation so a canonical alias with one
  APK candidate can inherit identity from a trusted parent, and graph-resolved
  parents can continue constraining their descendants
- Added machine-readable graph provenance (canonical/APK parent, field number,
  target edge, and relation) to every graph-resolved mapping and a separate
  report of child schema differences rooted in trusted parents
- Corrected `AudioConfig` fields 1-3 to proto2 `required`,
  `PingConfiguration` fields 1-2 to ordinary proto3 scalars, and
  `VendorExtensionChannel.name` to required in 17.3
- Recovered the 17.1/17.3 blended-UI subtree under
  `AdditionalVideoConfig`: display insets, corner radii, native UI elements,
  and their Rect-style positions; removed the false `VideoResolutionRange`
  identity and corrected the historical class mappings
- Recorded the one remaining trusted-parent version delta: 17.3 `VideoConfig`
  (`xmz`) omits field 7, while the optional field remains for 16.x wire
  compatibility

Why:
- Thirteen exact child identities were hidden because the matcher treated an
  already-single candidate as unresolved when its canonical shape had aliases
- Previous reports stated only that a mapping was graph-resolved; they did not
  preserve the edge that justified it, making independent review needlessly
  difficult
- Phone-side Rect construction in both 17.1 and 17.3 directly contradicts the
  old “minimum/maximum/preferred resolution” names for AdditionalVideoConfig
  fields 1-3 and exposes field 8 without a live projection session

Status:
- Active canonical graph: 376 messages and 112 enums; Android Auto 17.3 graph:
  1,957 decoded messages and 134 enums
- 175 mappings resolved: 39 high-confidence and 136 medium-confidence,
  including 73 graph-resolved mappings; 149 ambiguous structural mappings and
  52 not-found schemas remain
- Newly resolved protocol-facing identities include `CarControlChannel -> xgb`,
  `CarActionEntry -> xdx`, `SensorTypeEntry -> xls`, `AudioConfig -> xfb`,
  `AdditionalVideoConfig -> xml`, `BlendedUIConfig -> xfi`,
  `DisplayCornerRadii -> xgs`, `NativeUIElement -> xir`,
  `UIElementPosition -> xlh`, and `PingConfiguration -> abmh`
- No dispatch/schema, hard-edge, or constraint conflicts remain; the trusted
  parent child-delta report contains only the intentional VideoConfig field-7
  compatibility difference

Next Steps:
1. Trace the remaining 149 structural collisions from cross-version parent
   graphs or direct semantic consumers; do not promote context-free unique
   shapes as semantic proof
2. Recover the symbolic names for `NativeUIElementType` values 1-3 from an
   un-obfuscated API surface or wire/callback behavior
3. Decide whether downstream generated APIs need an explicit versioned
   `VideoConfig` view, rather than removing the backward-compatible field 7

Verification:
- `protoc --proto_path=. --descriptor_set_out=/tmp/oaa-proto-frontier-check/all.pb $(find oaa -name '*.proto' -print | sort)` -> success
- `PYTHONPATH=. /tmp/open-android-auto-test-venv/bin/pytest -q analysis/tools/apk_indexer/tests analysis/tools/proto_schema_matcher/tests analysis/tools/proto_schema_validator/tests analysis/tools/proto_stream_validator/tests` -> 94 passed
- All four changed audit sidecars validate against
  `docs/verification/audit-schema.json`
- Documented 17.3 matcher smoke command -> success; 376 canonical messages,
  1,957 APK messages, 129 dispatch observations, and 6 lineage anchors
- Generated report -> 175 resolved, 39 high confidence, 136 medium confidence,
  73 graph-resolved, 13 unique enum domains, and 1 intentional trusted-parent
  child schema delta
- 16.2 Layer-1 validator -> 215 active mappings, 203 with a 16.2 class, 24
  errors and 13 warnings; the added warning is expected because blended UI
  field 8 is new after 16.2

## 2026-07-24 — Android Auto 17.3 durable multi-display analysis

Date / Session: 2026-07-24 / 17.3-multi-display-durable-research

What Changed:
- Recovered the Android Auto `17.3.662804-release` APKM bundle from `/mnt/e/tmp`
  and copied it into the ignored, versioned local analysis directory
  `analysis/aa_apk_17.3.662804_apkm/`
- Extracted and preserved `base.apk`, recorded both SHA-256 identities, and
  generated a durable JADX 1.5.5 tree with 26,115 Java files
- Added local `PROVENANCE.md` covering bundle identity, tool versions,
  decompilation status, source anchors, and reproduction commands
- Added `analysis/reports/multi-display/android-auto-17.3.md` with exact 17.3
  source evidence for per-display `CarDisplayId`, `Surface`, video endpoint,
  configuration, encoder, focus, and input-binding state
- Updated the schema-matcher smoke command to use the durable local tree and to
  write fresh results into the ignored validation directory before promotion
- Updated the roadmap to make live MAIN + CLUSTER + AUXILIARY verification an
  explicit next step

Why:
- The previous 17.3 source lived under `/tmp`, so schema reports survived but
  source-level call-flow research depended on a transient decompile
- Multi-display implementation planning for OpenAuto Prodigy needs a durable,
  independently reviewable answer to whether AA uses separate displays or one
  cropped panoramic canvas
- Fresh 17.3 source proves that AA creates separate logical display/video
  instances; retaining the full ignored tree and a tracked evidence summary
  prevents that conclusion from being trapped in chat history

Status:
- The APKM hash is
  `1db7ce995aa52b2cde47a01abfb0364220fb57fc60217de3ec714e3034795344`,
  matching the existing 17.3 cross-version report; `base.apk` is
  `5557827f259898bdab97b489e1a0aef937fd6ec711d87361cf25d51af6f48619`
- 17.3 `itq` creates an `iti`/`itt` display/video pair for every video-capable
  `ChannelDescriptor`; `itt` owns the display's surface/config/encoder state,
  and `jdc` maps it to VIDEO, VIDEO_CLUSTER, or VIDEO_AUXILIARY
- 17.3 `jnb` enforces unique display IDs, display 0 as MAIN, exactly one MAIN,
  at most one CLUSTER, and exactly one matching input config per display
- The architecture conclusion is separate logical displays and media streams,
  not one HU-cropped mega-canvas; blended UI/insets are intra-display layout
- JADX completed with 57 errors, but all multi-display anchor classes used by
  the report are readable
- A fresh matcher run from the durable tree recovered 1,957 APK messages, 134
  enums, 135 observations, and 176 mappings (39 high, 137 medium). Its outputs
  are preserved under `validation/` and were not promoted because they differ
  from the committed 175/129 baseline at `BluetoothChannel`,
  `PhoneConnectionConfig`, and `WifiInfoResponse`

Next Steps:
1. Capture a live 17.3 MAIN + CLUSTER + AUXILIARY session and correlate distinct
   channel IDs, AV setup handshakes, media streams, focus changes, and logcat
   `CarDisplayId` activity launches
2. Review the three fresh-matcher delta rows before deciding whether the more
   complete JADX evidence should update the canonical 17.3 schema report
3. Translate the proven model into a Prodigy `DisplayRegistry` design with one
   video session/decoder/sink/input route per logical display, beginning with
   native semantic cluster widgets

Verification:
- Android reverse-engineering dependency check -> Java 21 and JADX 1.5.5 OK;
  optional Vineflower, dex2jar, and apktool absent
- Fingerprint of the APKM bundle -> native Android Java/Kotlin, Android Auto
  `17.3.662804-release`, suitable for JADX
- `sha256sum analysis/aa_apk_17.3.662804_apkm/input/android-auto-17.3.662804-release.apkm analysis/aa_apk_17.3.662804_apkm/input/base.apk` -> hashes match the values above
- JADX wrapper against the preserved `base.apk` -> usable partial success,
  26,115 Java files, 57 errors
- Durable-path `proto_schema_matcher` smoke command -> success; 376 canonical
  messages, 112 canonical enums, 1,957 APK messages, 134 APK enums, 135 static
  observations, 6 lineage anchors, and 176 resolved mappings
- Source-anchor existence checks for `jdc.java`, `itt.java`, `itq.java`,
  `iti.java`, `its.java`, and `jnb.java` -> all present
- `git diff --check` -> success

- Path/reference `rg` checks for the new durable path and report -> success; no
  active `/tmp/android-auto-17.3-jadx` smoke path remains

## 2026-07-24 — Prodigy multi-display maintainer handoff

Date / Session: 2026-07-24 / prodigy-multi-display-maintainer-handoff

What Changed:
- Added `analysis/reports/multi-display/prodigy-maintainer-handoff.md`, a
  standalone transfer document for the OpenAuto Prodigy maintainer
- Documented MAIN-only, MAIN + CLUSTER, MAIN + AUXILIARY, combined projected,
  single-display blended-UI, and native semantic-widget configurations
- Separated the multiplexed `ChannelDescriptor.channel_id` from the
  `CarDisplayId` carried in `AVChannel` field 6 and its matching
  `InputChannelConfig.display_id`
- Added a proposed Prodigy `DisplayRegistry`/`DisplaySession` model, archived
  integration seams, staged delivery order, acceptance tests, and failure modes
- Linked the handoff from `analysis/reports/multi-display/README.md`

Why:
- A Prodigy implementation can route and decode multiple streams incorrectly
  if it assumes one panoramic phone canvas or conflates a wire channel ID with
  a logical display ID
- The maintainer needs a self-contained document that preserves both the
  confirmed 17.3 evidence and the boundary between static proof, implementation
  recommendations, and unverified runtime behavior

Status:
- The maintainer handoff confirms separate logical display/video instances,
  surfaces, endpoints, focus state, and input matching in Android Auto 17.3
- Static topology support is distinguished from the still-missing simultaneous
  MAIN + CLUSTER + AUXILIARY wire capture
- No protobuf schema or Prodigy runtime code changed; the historical
  `AVChannel` field-6 name is recorded as a future API/naming decision only
- The current roadmap already prioritizes the required live multi-display
  capture, so this documentation pass did not change sequencing

Next Steps:
1. Give `analysis/reports/multi-display/prodigy-maintainer-handoff.md` to the
   Prodigy maintainer and map its responsibility-level seams to the current
   Prodigy source tree
2. Capture a live 17.3 MAIN + CLUSTER + AUXILIARY session to confirm concurrent
   channel lifecycle, stream separation, focus transitions, and content policy
3. Decide in a compatibility-focused proto/API pass whether `AVChannel` field 6
   should be renamed from `channel_id` to `display_id`

Verification:
- All 14 repository files linked by the maintainer handoff -> present
- Handoff evidence-anchor check -> all 14 cited 17.3 class/line spans present in
  the document
- Fresh JADX semantic check -> `xik.g` and `xik.h` are read before
  `new CarDisplayId(i4)` in `itq.java:213-220`
- Fresh JADX topology-message check -> unique display IDs, MAIN ID 0, MAIN type,
  one MAIN, at most one CLUSTER, and exactly one matched input all present in
  `jnb.java`
- `git diff --check` -> success

## 2026-07-24 — Preserve Android Auto 17.3 display evidence baseline

Date / Session: 2026-07-24 / android-auto-17.3-update-task-1

What Changed:
- Preserved the durable 17.3 APK/JADX provenance and source-cited multi-display
  reports as the committed evidence checkpoint for subsequent update work
- Documented the matcher smoke command against the ignored, version-scoped
  JADX tree and retained its fresh output only under the ignored `validation/`
  directory
- Reviewed the three fresh-matcher deltas without changing any canonical proto
  claims or replacing the committed cross-version report

Why:
- Later 17.3 analysis needs reproducible local source evidence while retaining
  the already reviewed 175-mapping/129-observation report as its stable
  comparison baseline
- The fresh output has more recovered evidence, but its three changed rows need
  deliberate review before it can affect canonical protocol documentation

Status:
- APKM SHA-256:
  `1db7ce995aa52b2cde47a01abfb0364220fb57fc60217de3ec714e3034795344`
- `base.apk` SHA-256:
  `5557827f259898bdab97b489e1a0aef937fd6ec711d87361cf25d51af6f48619`
- Durable JADX tree contains 26,115 Java files; all six required display
  anchors (`jdc`, `itt`, `itq`, `iti`, `its`, and `jnb`) are present
- Fresh matcher result: 1,957 APK messages, 134 APK enums, 135 dispatch
  observations, and 176 resolved mappings (39 high, 137 medium)
- Delta disposition: retain
  `analysis/reports/cross-version/17-3-schema-match.{json,md}` as canonical
  for this task and do not stage the fresh ignored output. Relative to that
  baseline, fresh `oaa.proto.data.BluetoothChannel` changes from
  `unique_structural` / `xfp` / `medium` to `constraint_conflict` / `-` /
  `none`; fresh `oaa.proto.data.PhoneConnectionConfig` changes from
  `ambiguous_structural` / `-` / `none` to `graph_resolved` / `xnm` /
  `medium`; and fresh `oaa.proto.messages.WifiInfoResponse` changes from
  `ambiguous_structural` / `-` / `none` to `graph_resolved` / `xnm` /
  `medium`

Next Steps:
1. Task 2: establish the 17.3 Release Dossier from this preserved evidence
   checkpoint
2. Review the three fresh-matcher delta rows before any report promotion or
   canonical proto claim
3. Capture a live MAIN + CLUSTER + AUXILIARY session to validate the static
   multi-display model at runtime

Verification:
- Durable artifact checksum and source-count commands -> expected two hashes
  and 26,115 Java files; all six anchor-file checks passed
- Documented durable-path matcher smoke command -> exit 0; 176 resolved
  mappings and 135 dispatch observations
- Three-row committed-versus-fresh `jq` comparison -> exact disposition
  recorded above; committed report retained as canonical
- Path/reference `rg` checks -> no active `/tmp/android-auto-17.3-jadx` smoke
  path; durable 17.3 paths and display concepts present
- `git diff --check` -> success

## 2026-07-24 — Establish Android Auto 17.3 release dossier

Date / Session: 2026-07-24 / android-auto-17.3-update-task-2

What Changed:
- Added the Android Auto 17.3 release dossier index at
  `analysis/reports/android-auto-17.3-update/README.md`
- Added stable message, service, and runtime-validation matrix contracts, plus
  an empty canonical change manifest
- Seeded the message matrix with DIR-VID, DIR-CC, DIR-SEN, DIR-RAD, and ID
  claim IDs; seeded the service and runtime matrices with their planned claim
  IDs, all at `open`

Why:
- Subsequent 17.3 tasks need one stable, evidence-gated place to update rows
  without creating competing report formats
- The fixed claim IDs and manifest rule preserve traceability from raw evidence
  through accepted canonical publication decisions

Status:
- Dossier layout established; baseline preservation remains `confirmed-static`
  and all later research/publication gates remain `open`
- Resume pointer is Task 3, video message direction and ID audit

Next Steps:
1. Task 3: trace and close the video-direction rows in `message-matrix.md`
2. Task 4: trace and close the car-control direction rows
3. Task 5: trace and close the sensor and radio direction rows

Verification:
- Dossier non-empty-file loop -> all five required dossier files present
- Required message, service, and runtime claim-ID `rg` checks -> all requested
  IDs present
- `git diff --check` -> success

## 2026-07-24 — Close Android Auto 17.3 video message matrix

Date / Session: 2026-07-24 / android-auto-17.3-update-task-3

What Changed:
- Replaced the nine seeded video placeholders with the complete fifteen-row
  `DIR-VID-8007` through `DIR-VID-8015` matrix, including the previously
  omitted hexadecimal `800A` through `800F` claim rows
- Traced every direct 17.3 phone send/receive branch through its complete
  builder/parser block and recorded the concrete protobuf-lite class,
  descriptor field layout, normalized direction, exact source anchors, 16.x
  conflict, status, and future canonical disposition
- Documented inherited raw-ID normalization through `wru.S(raw)` for received
  AudioUnderflow at raw `32779`/`0x800B` and MediaStats at raw
  `32787`/`0x8013`
- Added a bounded-search ledger for decimal IDs `32779`, `32784`, `32786`,
  `32787`, and `32788`, plus an exact old-versus-17.3 canonical conflict table
- Advanced the release dossier resume pointer to Task 4 without editing any
  canonical video proto or channel documentation

Why:
- The 16.x canonical sources mix raw wire IDs with the inherited AV handler's
  +1 internal dispatch values and repeatedly invert phone endpoint direction
- Android Auto 17.3 directly proves fourteen mappings; preserving those
  findings in the dossier gives Task 10 an evidence-ranked publication input
  while keeping the sole absent endpoint slot explicitly bounded

Status:
- Fourteen video rows are `confirmed-static`; no claim implies framed runtime
  observation
- `0x8007` VideoFocusRequest, `0x800A` UpdateUiConfigRequest, `0x800C`
  ActionTaken, `0x800D` IntegratedOverlayParameters, `0x8011` UiConfigRequest,
  `0x8014` MediaOptions, and `0x8015` CriticalUiNotification are Phone -> HU
- `0x8008` VideoFocusIndication, `0x8009` UpdateUiConfigRequest, `0x800B`
  AudioUnderflow, `0x800E` OverlayStart, `0x800F` OverlayStop, `0x8012`
  UpdateHuUiConfigResponse, and `0x8013` MediaStats are HU -> Phone
- Raw `0x8010`/`32784` is `unresolved-with-bounded-search` with status
  `deferred`: the bounded source search found only `wru.java` enum/offset
  bookkeeping, then `jdc` delegates and `jca` rejects internal `32785`; no
  17.3 send, parser, or payload class was found
- The exact numeric search root was
  `analysis/aa_apk_17.3.662804_apkm/jadx-output/sources/defpackage` with
  `-g '*.java'`. Results were: `32779` only `wru.java:234,292-293`; `32784`
  only `wru.java:244,302-303`; `32786` `jdc.java:278` plus
  `wru.java:248,306-307`; `32787` only `wru.java:250,308-309`; and `32788`
  `jca.java:191,454`, `wru.java:252,310-311`, plus an unrelated negative
  constant substring at `kdv.java:160`

Next Steps:
1. Task 4: trace `ixb` phone receive branches and `iip` phone sends to close
   `DIR-CC-8001` through `DIR-CC-8007`
2. Task 10: publish the accepted video enum/name/direction corrections from
   this matrix; leave `0x8010` unnamed/reserved unless stronger evidence lands
3. Runtime validation: capture framed video-control traffic to supplement, not
   relabel, these static endpoint findings

Verification:
- Exact Task 3 open-row guard -> exit 0 with no `DIR-VID` open rows
- Exact required-decimal `rg` check -> all of `32775`, `32776`, `32777`,
  `32778`, `32780`, `32781`, `32782`, `32783`, `32785`, and `32789` present in
  `message-matrix.md`
- Video row/status count -> 15 rows: 14 `confirmed-static`, 1 `deferred`
- Resume-pointer `rg` -> Task 3 completed, Task 4 next, exact `ixb.java`
  extraction command present
- Source-anchor existence loop -> 15/15 referenced primary payload/endpoint
  files present
- `git diff --check` -> exit 0

## 2026-07-24 — Close Android Auto 17.3 car-control direction matrix

Date / Session: 2026-07-24 / android-auto-17.3-update-task-4

What Changed:
- Closed `DIR-CC-8001` through `DIR-CC-8007` with raw/decimal IDs, canonical
  names, Android Auto 17.3 payload classes, phone endpoint actions, normalized
  directions, exact source anchors, historical conflicts, static status, and
  canonical dispositions
- Traced the `ixb.java` phone receive branches and `iip.java` phone send
  builders through `xlz`, `xma`, `xli`, `xlj`, `xgj`, `xfw`, and `xga`, plus
  their nested protobuf-lite descriptor references
- Added a phone-endpoint normalization note that keeps the unexpected inbound
  `32771` and `32774` cases distinct from the direct phone-side sends
- Added an exact seven-row conflict ledger covering the inverted canonical
  proto comments, channel documentation, and prior Gold verification labels
- Advanced the dossier resume pointer to Task 5 without modifying canonical
  car-control protos/docs or changing roadmap sequencing

Why:
- The historical sources describe direction from the opposite endpoint
  perspective: Android Auto 17.3 directly sends `0x8001`, `0x8003`, and
  `0x8006` from the phone and directly parses `0x8002`, `0x8004`, `0x8005`,
  and `0x8007` on the phone
- Direct 17.3 endpoint and descriptor evidence outranks older comments and
  audit labels, while remaining explicitly static rather than runtime-captured

Status:
- `0x8001` `xlz` SetCarPropertyValueRequest, `0x8003` `xli`
  RegisterCarPropertyListenersRequest, and `0x8006` `xfw`
  CarActionNotification are `confirmed-static`, Phone -> HU
- `0x8002` `xma` SetCarPropertyValueResponse, `0x8004` `xlj`
  RegisterCarPropertyListenersResponse, `0x8005` `xgj`
  CarPropertyChangeEvent, and `0x8007` `xga` CarControlGroupUpdate are
  `confirmed-static`, HU -> Phone
- `ixb.java:95-99` explicitly rejects inbound `32771` and `32774`; those
  unexpected receive branches do not negate the sends at `iip.java:251-268`
  and `iip.java:568-591`
- No runtime traffic was captured or implied, and all canonical edits remain
  deferred to Task 10

Next Steps:
1. Task 5: trace `jal`, `jai`, and `iji` to close the sensor and radio direction
   rows
2. Task 10: publish the accepted car-control direction reversals from this
   conflict ledger without changing the evidence-ranked names or schemas
3. Runtime validation: capture framed car-control traffic to supplement these
   static phone-endpoint findings

Verification:
- Exact Task 4 receive extraction -> direct parsers for `32770`, `32772`,
  `32773`, and `32775`; explicit unexpected cases for `32771` and `32774`
- Exact Task 4 send extraction -> `ixb.k(...)` calls for `32769`, `32771`, and
  `32774` with complete `xlz`, `xli`, and `xfw` builders
- Exact canonical comparison -> all seven active directions are opposite the
  normalized Android Auto 17.3 phone-endpoint directions
- Exact Task 4 open-row guard -> exit 0 with no `DIR-CC` open rows
- Exact Task 4 direction `rg` -> all seven rows present with the required
  `Phone -> HU` or `HU -> Phone` direction
- Descriptor/source-anchor checks -> all referenced endpoint and protobuf-lite
  files and cited descriptor lines present
- Resume-pointer check -> Task 4 completed, Task 5 next, exact `jal.java`
  extraction command present
- `git diff --check` -> exit 0


## 2026-07-24 — Task 4 Fix Round 1: complete conflict-anchor inventory

Date / Session: 2026-07-24 / android-auto-17.3-update-task-4-fix-1

What Changed:
- Expanded every car-control conflict-ledger ID row to inventory the active
  stale direction and endpoint-perspective claims exposed by the bounded
  canonical search and their immediately surrounding narrative blocks
- Added the omitted proto handler comments, channel request/response prose,
  change-mode entries, complete lifecycle workflow, UUID-correlation note, and
  group-replacement note to their affected IDs
- Preserved all seven Android Auto 17.3 directions, payload classes, static
  classifications, canonical dispositions, and the Task 5 resume pointer

Why:
- Task 10 needs a complete stale-anchor inventory; representative table claims
  alone could leave contradictory overview, workflow, and gotcha prose behind

Status:
- The existing seven-row ledger is now exact for the bounded canonical search:
  each stale proto, channel-doc, and verification-report claim is mapped to one
  or more of `0x8001` through `0x8007`
- Canonical files remain unchanged in this evidence task

Next Steps:
1. Continue with Task 5 from the existing dossier resume pointer
2. In Task 10, use the expanded per-ID anchor inventory to update every stale
   car-control direction and endpoint-perspective statement together

Verification:
- Brief canonical-direction `rg` -> inventoried all stale matched claims and
  reviewed each matching narrative block; cross-version hits remain
  direction-free class mappings
- Matrix anchor `rg` -> omitted proto/channel anchors now present in their
  corresponding conflict rows
- Task 4 open-row guard -> exit 0; direction check -> all seven proven rows
  unchanged
- `git diff --check` -> exit 0

## 2026-07-24 — Close Android Auto 17.3 sensor and radio direction matrix

Date / Session: 2026-07-24 / android-auto-17.3-update-task-5

What Changed:
- Closed `DIR-SEN-8001` through `DIR-SEN-8004` and `DIR-RAD-801A` through
  `DIR-RAD-8023` with exact IDs, payload names/classes, phone endpoint actions,
  normalized directions, source anchors, version deltas, static status, and
  canonical dispositions
- Added complete top-level protobuf-lite descriptor inventories for all four
  sensor and ten radio payloads
- Recorded the exact four inverted sensor verification-report directions while
  preserving the already-correct sensor proto comments and channel catalog
- Recorded no canonical mapping change for all ten radio messages because the
  proto mapping, channel catalog, and verification table agree with 17.3; also
  inventoried the later radio channel prose that reverses endpoint ownership
- Advanced the dossier resume pointer and next command to Task 6 and marked the
  direction/video-ID audit gate `confirmed-static`

Why:
- Android Auto 17.3 directly sends SensorRequest plus five radio requests from
  the phone and directly parses the three sensor response/event/error messages
  plus five radio notifications/responses on the phone
- Separating the correct radio protocol mapping from contradictory narrative
  prose prevents Task 10 from reversing correct IDs while still ensuring the
  endpoint-ownership descriptions are repaired

Status:
- All 14 Task 5 rows are `confirmed-static`; no runtime capture is claimed
- Sensor: `0x8001` is Phone -> HU; `0x8002` through `0x8004` are HU -> Phone
- Radio: `0x801A`, `0x801B`, `0x801D`, `0x801F`, and `0x8020` are HU -> Phone;
  `0x801C`, `0x801E`, and `0x8021` through `0x8023` are Phone -> HU
- Radio remains an AA control/status bridge to HU-managed radio functionality;
  the static evidence does not establish phone-owned RF tuner implementation
  details or any backup-camera behavior

Next Steps:
1. Task 6: close display, transport-channel, service-type, input-binding, and
   descriptor fields 16-18 identity rows
2. Task 10: correct the four sensor verification rows and the inventoried radio
   narrative conflicts while preserving all ten radio mappings
3. Runtime validation: supplement these static findings with framed traffic;
   do not relabel the current evidence as runtime-captured

Verification:
- Exact Task 5 sensor extraction -> constants `32769` through `32772`, direct
  `xlq` send, and `xlr`/`xln`/`xlo` phone receive parsers found
- Exact Task 5 radio receive extraction -> phone parsers for `32794`, `32795`,
  `32797`, `32799`, and `32800`; `32796` and `32798` inbound copies unhandled
- Exact Task 5 radio send extraction -> `jai.k(...)` sends for `32796`, `32798`,
  and `32801` through `32803`
- Canonical comparison `rg` -> sensor proto/channel mapping agrees with 17.3,
  sensor verification rows 13-16 are inverted; radio proto/catalog/report
  mapping agrees for all ten, with contradictory channel prose inventoried
- Exact Task 5 open-row guard -> exit 0 with no `DIR-SEN` or `DIR-RAD` open rows
- Row/status counts -> 4 sensor plus 10 radio rows, all `confirmed-static`;
  radio `No canonical change` count 10
- Resume-pointer check -> Task 5 completed, Task 6 next, exact `itq.java`
  extraction command present
- Source-file existence check -> all 22 referenced endpoint/helper/descriptor
  Java files present
- `git diff --check` -> exit 0

## 2026-07-24 — Close Android Auto 17.3 display and descriptor identity matrix

Date / Session: 2026-07-24 / android-auto-17.3-update-task-6

What Changed:
- Closed `ID-AV-F6` by decoding `xik.g` as optional `uint32` field 6 and
  tracing it directly into `new CarDisplayId(...)`, the accepted per-display
  bridge, and the video endpoint construction path
- Closed `ID-INPUT-F5` by decoding `xhs.g` as optional `uint32` field 5 and
  tracing the exact equality match against each accepted AV `CarDisplayId`,
  including the zero/multiple-input topology failures
- Defined separate semantic domains for transport channel ID, GAL service
  type, logical display ID, and input-to-display binding ID
- Closed `ID-CD-F16` through `ID-CD-F18` with direct 17.3 descriptor-member,
  presence-bit, service-factory, and endpoint service-type chains
- Compared the 17.3 fields against the available 16.2 `wbm` index evidence:
  fields 16-17 retain source-proven 17.3 meanings but receive the conservative
  `insufficient evidence` cross-version disposition; optional field 18 is a
  `compatible addition/removal` relative to the 16.2 17-field descriptor
- Advanced the dossier resume pointer and identity gate to Task 7 without
  changing canonical protos, historical reports, or runtime claims

Why:
- `AVChannel` field 6 is a logical display ID, not the
  `ChannelDescriptor.channel_id` transport route, and input field 5 is the
  binding reference that joins an input service to that logical display
- The historical 16.2 `generic_notification` and `voice` labels do not have a
  trustworthy consumer or marker lineage in the preserved evidence, so
  classifying fields 16-17 as semantic reuse would overstate the record
- The 17.3 source directly ties descriptor fields 16-18 to CarLocalMedia,
  BufferedMedia, and CarIntent through bits `32768`, `65536`, and `131072` and
  endpoint service types 20, 21, and 22

Status:
- All five Task 6 ID rows are closed with exact source chains and canonical
  dispositions; the identity/compatibility gate is `confirmed-static`
- Accepted video-capable descriptors receive separate logical display and
  endpoint objects in the static construction path
- No framed simultaneous streams were observed; runtime concurrency remains
  unverified
- Canonical publication of the AV rename and descriptor version notes remains
  deferred to Task 10

Next Steps:
1. Task 7: reconstruct the bounded CarIntent service contract, starting with
   service type 22 and descriptor presence bit `131072`
2. Task 10: rename AV field 6 to `display_id` and publish only the supported
   fields 16-18 compatibility notes
3. Runtime validation: capture framed multi-display traffic before making any
   simultaneous-stream claim

Verification:
- Exact Task 6 source searches -> `xik.g` consumed by `new CarDisplayId`,
  `xhs.g` matched to that ID, and fields 16-18 tied to the three service bits
- Descriptor decoder -> `xik` field 6 and `xhs` field 5 are optional `uint32`;
  `xlv` contains optional message fields 16-18
- 16.2 index comparison -> `wbm` has 17 fields; fields 16-17 are messages;
  `vwf` and `vvp` remain `insufficient_evidence`; no field 18 is present
- Exact Task 6 open-row guard -> exit 0 with no open `ID-*` rows
- Terminology check -> transport channel ID, service type, display ID, and
  input-to-display binding language all present
- Identity table column check -> all five rows have the expected 11 columns
- Resume-pointer check -> Task 6 completed, Task 7 next, exact CarIntent
  extraction command present
- Owned-file and source-anchor checks -> only the three owned files changed;
  all cited 17.3 sources and 16.2 evidence files exist
- `git diff --check` -> exit 0

## 2026-07-24 — Task 6 Fix Round 1: correct descriptor source anchors

Date / Session: 2026-07-24 / android-auto-17.3-update-task-6-fix-1

What Changed:
- Corrected the `xik` RawMessageInfo citation from line 36 to line 38
- Corrected the `xhs` RawMessageInfo citation from line 36 to line 39
- Extended the `xgi`, `xfq`, and `xgd` marker ranges from lines 4-24 to 4-25
  so each range includes its empty RawMessageInfo descriptor call
- Preserved every Task 6 semantic conclusion, status, disposition, and resume
  pointer

Why:
- The former ranges ended immediately before the descriptor calls, making the
  otherwise-correct field and marker claims harder to reproduce exactly

Status:
- All five near-miss anchors in the Task 6 matrix now cite the exact descriptor
  lines
- The Task 6 identity rows remain closed and unchanged apart from citations

Next Steps:
1. Continue with Task 7 from the unchanged dossier resume pointer
2. Preserve the corrected anchors when publishing Task 6 conclusions in Task
   10

Verification:
- `nl -ba .../xik.java | sed -n '34,40p'` -> RawMessageInfo call at line 38
- `nl -ba .../xhs.java | sed -n '35,41p'` -> RawMessageInfo call at line 39
- `nl -ba .../{xgi,xfq,xgd}.java | sed -n '21,27p'` (run as a loop) -> each
  empty-marker RawMessageInfo call at line 25
- Focused anchor `rg` over all three owned files -> only corrected
  `xik.java:38`, `xhs.java:39`, and marker ranges `4-25` remain; the README and
  prior handoff contain no equivalent stale anchor
- Exact Task 6 open-row guard -> exit 0 with no open `ID-*` row
- `git diff --check` -> exit 0

## 2026-07-24 — Task 7: reconstruct the CarIntent service

Date / Session: 2026-07-24 / android-auto-17.3-update-task-7

What Changed:
- Closed all five `SVC-CI-*` rows with the descriptor, endpoint, raw-ID,
  payload-schema, and activation evidence boundaries
- Traced descriptor field 18 and presence bit `0x20000` through service type
  22 endpoint construction to the phone's incoming `xgc` parse and callback
  notification
- Decoded `xgc` as one optional field-2 string (wire type 2/tag `0x12`) and
  separated that wire fact from the consumer log's fixed NAVIGATE label
- Recorded the bounded raw-ID search as deferred and advanced the dossier
  resume pointer to Task 8

Why:
- The 17.3 sources prove a bounded HU -> Phone CarIntent payload contract, but
  no sender enum, dispatch comparison, or resource mapping proves its raw ID
- Publishing conventional `0x8001`, an intent-type enum, field 1 meaning, or
  acknowledgement would go beyond the available wire evidence
- The named `AdasRouteInfoFeature__car_intent_enabled` flag defaults false,
  while the actual decompiled factory path accepts or suppresses the service
  solely through descriptor field-18 presence

Status:
- `SVC-CI-DESCRIPTOR`, `SVC-CI-ENDPOINT`, `SVC-CI-SCHEMA`, and `SVC-CI-GATE`
  are `confirmed-static`
- `SVC-CI-ID` is `deferred`; the raw message ID remains unknown
- No canonical CarIntent proto or channel documentation was created before the
  Task 10 manifest gate
- Static evidence is not a runtime capture; live activation and framed traffic
  remain unverified

Next Steps:
1. Task 8: close CarLocalMedia state/flow and classify BufferedMedia
2. Task 10: publish only CarIntent rows accepted by the change manifest
3. Runtime validation: capture a framed CarIntent message to resolve its raw ID

Verification:
- Required descriptor/service search -> field-18 bit `131072`, service type
  22, and `CarIntentService` construction anchors found
- Required sender/dispatcher/resource searches -> no sender enum or raw-ID
  comparison; `SVC-CI-ID` remains deferred
- RawMessageInfo decoder -> proto2 optional field 2 `string`, wire type 2,
  encoded tag `0x12`
- Required activation search -> flag default false; no feature-name reference
  in `jnb` or `iix`; factory acceptance follows descriptor bit `0x20000`
- Exact Task 7 open-row guard -> exit 0 with no open `SVC-CI-*` rows
- Required contract-term check -> service type 22, field 2, HU -> Phone,
  NAVIGATE, and AdasRouteInfoFeature all present
- Owned-file scope check -> only the three Task 7 owned files changed
- `git diff --check` -> exit 0

## 2026-07-24 — Task 8: close CarLocalMedia and classify BufferedMedia

Date / Session: 2026-07-24 / android-auto-17.3-update-task-8

What Changed:
- Closed `SVC-CLM-STATE5`, `SVC-CLM-FLOW`, and every `SVC-BUF-*` row with
  exact static anchors, runtime status, row status, and publication disposition
- Traced CarLocalMedia service type 20: status `0x8001` and metadata `0x8002`
  parse HU -> Phone, while request `0x8003` is built and sent Phone -> HU
- Kept CarLocalMedia playback-state value 5 numeric and deferred after the
  complete required source search found acceptance/passthrough but no name
- Classified BufferedMedia field 17/service type 21, incoming raw message ID 4,
  its six-field `xkg` schema and `xkf` state enum, and the separate magic-value,
  descriptor-presence, and worker-start lifecycle gates
- Advanced the dossier pointer to Task 9 without modifying canonical media
  protos/docs before the Task 10 manifest gate

Why:
- Android Auto 17.3 contains a field-consuming BufferedMedia ID-4 parser, so a
  universal or current “discard-only stub” characterization is stale
- The static endpoint still proves neither runtime activation nor a complete
  media-transfer protocol; IDs 1-3, outbound builders, URL/transport behavior,
  response pairing, and runtime success remain unobserved
- BufferedMedia's named `xkf` enum is separate from the unnamed CarLocalMedia
  state mapping and cannot resolve CarLocalMedia numeric value 5

Status:
- `SVC-CLM-FLOW`, `SVC-BUF-DESCRIPTOR`, `SVC-BUF-ENDPOINT`,
  `SVC-BUF-SCHEMAS`, and `SVC-BUF-GATE` are `confirmed-static`
- `SVC-CLM-STATE5` is `deferred`; `SVC-BUF-IDS` confirms incoming ID 4 and
  explicitly defers IDs 1-3 and every outbound path
- All runtime claims remain runtime-unverified; no framed traffic was captured
- No canonical file was published or historical CarIntent row modified

Next Steps:
1. Task 9: run the ADB/capture-environment preflight and record runtime limits
2. Task 10: admit only manifest-accepted ID-4/schema and CarLocalMedia facts
3. Runtime validation: capture service type 21 before claiming live activation

Verification:
- Required CarLocalMedia ID search -> `0x8001`/`xgh` and `0x8002`/`xgf`
  incoming parse branches plus the `0x8003`/`xgg` send call found
- Complete playback-state search over focused classes and all 17.3 Java sources
  -> no unobfuscated CarLocalMedia label for numeric value 5
- Required BufferedMedia source reads -> service type 21 directly parses raw
  message ID 4 as `xkg`; `xkf` names state values 0 through 4
- RawMessageInfo decoder -> proto2 optional fields 1 `int32`, 2-3 `uint64`,
  4 enum, and 5-6 `uint64`
- Required activation/ID searches -> magic value `834952858`, descriptor bit
  `0x10000`, and `BUFFERED_MEDIA_WORKER` found; no direct `.k(1..4)` send
- Exact Task 8 open-row guard -> exit 0 with no open `SVC-CLM-*` or
  `SVC-BUF-*` rows
- Required dossier-term check -> message ID 4, `xkg`, service types 20/21,
  runtime-unverified, and deferred boundaries present
- Resume-pointer check -> Task 8 completed, Task 9 next, `adb devices -l`
- Owned-file scope check -> only the three Task 8 owned files changed
- `git diff --check` -> exit 0

## 2026-07-24 — Task 9: attempt focused runtime validation

Date / Session: 2026-07-24 / android-auto-17.3-update-task-9

What Changed:
- Closed all six `RT-*` rows in `runtime-validation.md` as
  `runtime-unverified`; `RT-ENV` is deferred because there was no ADB
  `device` row during execution.
- Recorded each mandatory preflight command with exact stdout, stderr, and
  exit code, including the missing Python module `frida` and the capture tool's
  matching import failure.
- Advanced the dossier pointer to Task 10 and explicitly recorded that no
  logcat clear, scenario capture, artifact copy, converter, or validator was
  attempted under the no-device branch.

Why:
- The Task 9 branch rule prohibits scenario captures and `adb logcat -c` when
  no ADB `device` row exists. The capture environment also cannot start until
  `frida` is installed for the Python interpreter used by the external tool.
- An unavailable runtime service would be an activation result, not protocol
  absence; here, no runtime activation was attempted or observed.

Status:
- `adb devices -l` -> exit 0; stdout exactly `List of devices attached` plus a
  blank line; no `device` row.
- `adb shell dumpsys package com.google.android.projection.gearhead | rg
  'versionName|longVersionCode'` -> exit 1; stdout empty; stderr exactly
  `adb: no devices/emulators found`.
- `python3 -c 'import frida, cryptography; print("capture dependencies present")'`
  -> exit 1; stdout empty; stderr:

  ```text
  Traceback (most recent call last):
    File "<string>", line 1, in <module>
      import frida, cryptography; print("capture dependencies present")
      ^^^^^^^^^^^^^^^^^^^^^^^^^^
  ModuleNotFoundError: No module named 'frida'
  ```
- `python3 /mnt/e/claude/personal/android-auto-dhu/phone_full_capture.py --help`
  -> exit 1; stdout empty; stderr:

  ```text
  Traceback (most recent call last):
    File "/mnt/e/claude/personal/android-auto-dhu/phone_full_capture.py", line 15, in <module>
      import frida
  ModuleNotFoundError: No module named 'frida'
  ```
- No capture artifact directory was created. The prescribed worktree
  `git check-ignore -q analysis/aa_apk_17.3.662804_apkm/runtime-validation`
  exits 128 because that `analysis/aa_apk_17.3.662804_apkm` entry is a symlink
  beyond the worktree; the linked primary checkout check exits 0 under
  `.gitignore:6:analysis/aa_*/`, and both candidate directories are absent.

Next Steps:
1. Task 10: freeze the canonical change manifest, retaining each Task 9 row as
   runtime-unverified and accepting no fabricated runtime evidence.
2. To retry runtime validation, attach a device running exactly
   `17.3.662804-release` and re-run all four Task 9 preflight commands.
3. Install `frida` for the `python3` interpreter used by
   `phone_full_capture.py` before performing any capture step.

Verification:
- Exact Task 9 open-row guard -> exit 0; no `RT-*` row is `open`.
- `git check-ignore -q analysis/aa_apk_17.3.662804_apkm/runtime-validation`
  -> exit 128 with the documented worktree-symlink limitation; the linked
  primary-checkout ignore check -> exit 0, and no runtime artifact exists.
- `git diff --check` -> exit 0.
- Tracked scope check -> exactly the three Task 9 owned reports changed;
  task report is ignored and no ignored capture artifact is staged.

## 2026-07-24 — Task 10: freeze the canonical change manifest

Date / Session: 2026-07-24 / android-auto-17.3-update-task-10

What Changed:
- Froze 59 stable change rows with one dossier evidence ID per row: 15 video,
  7 car-control, 4 sensor, 10 radio-report, 5 identity, 5 CarIntent,
  2 CarLocalMedia, 5 BufferedMedia, and 6 runtime-report rows
- Added exact semantic changes, compatibility boundaries, per-row verification
  commands, and explicit deferred/no-change/runtime-unverified dispositions
- Defined closed exact allowed-file sets for Tasks 11-13, including the audit,
  coverage, proto-verification, Prodigy handoff, and documentation outputs
- Kept the Task 1 matcher baseline verify-only because its three fresh-delta
  rows were not accepted for promotion
- Closed the four research gates, left canonical publication/final verification
  open, and advanced the resume pointer to Task 11

Why:
- Tasks 11-13 need one load-bearing publication contract that prevents closed
  evidence, deferred findings, and runtime limitations from disappearing
- Exact file authorization prevents speculative CarIntent, BufferedMedia,
  CarLocalMedia state-5, descriptor-history, or runtime claims from entering
  the canonical tree
- Radio mappings are already correct, but their contradictory active prose
  must still be corrected without rewriting the mappings

Status:
- The dossier inventory contains 59 claims: the message/identity matrix has
  40 confirmed-static and 1 deferred row; services has 9 confirmed-static,
  2 deferred, and 1 mixed confirmed-ID-4/deferred-ID-1-3 row; runtime has
  6 runtime-unverified rows
- The manifest has 59 unique change IDs and 59 unique evidence IDs; every
  dossier table row maps to exactly one manifest row and every manifest
  evidence ID resolves to exactly one of the three dossier source files
- CarIntent is bounded to optional string field 2 and an unknown raw ID;
  BufferedMedia is bounded to service/descriptor facts and incoming ID 4;
  all runtime behavior remains unverified
- Task 11 authorizes 19 exact paths, Task 12 authorizes 21, and Task 13
  authorizes 35; six authorized paths are intentional future creations

Next Steps:
1. Task 11: apply only the frozen video, car-control, and sensor rows
2. Task 12: publish the bounded identity and new-service rows without expanding
   any deferred schema, ID, flow, or runtime boundary
3. Task 13: synchronize only the exact frozen audit/report/documentation set
   and confirm the committed matcher pair remains unchanged

Verification:
- Open-claim check -> only canonical publication and final verification gates
  remain open; no direction, identity, service, or runtime claim row is open
- Claim inventory -> 59 dossier rows and 59 manifest rows
- Bidirectional set comparison -> symmetric difference 0
- Uniqueness checks -> 0 duplicate change IDs, 0 duplicate manifest evidence
  IDs, and 0 evidence-source errors
- Manifest table-shape check -> all 59 rows have the expected seven columns
- Change-group count -> 15 video, 7 car-control, 4 sensor, 5 identity,
  5 CarIntent, 2 CarLocalMedia, 5 BufferedMedia, and 16 report rows
- Allowed-path existence check -> all current targets exist; the only missing
  paths are the six explicitly authorized Task 11-13 creations
- Gate/resume check -> four research gates closed, publication/final gates
  open, Task 10 completed, and Task 11 next
- Owned-file scope check -> only the manifest, dossier README, and this handoff
  changed
- `git diff --check` -> exit 0

## 2026-07-25 — Task 10 Fix Round 1: make publication staging fail closed

Date / Session: 2026-07-25 / android-auto-17.3-update-task-10-fix-1

What Changed:
- Recorded the user ruling that exact per-file manifest allowlists override all
  broader directory, glob, and conditional staging examples in Tasks 11-13
- Replaced each task allowlist with one authoritative literal-path `git add --`
  command that first aborts when the index is non-empty
- Narrowed Task 12 to 20 intentional publication paths: removed four
  proto-verification reports and the already-correct CLM metadata/request
  protos, and added the five required AV/input/descriptor/CLM/CarIntent audits
- Assigned the numeric-5 wording cleanup to Task 12 and its audit
  synchronization to Task 13 while retaining the unknown/deferred boundary
- Expanded Task 13 to 39 exact paths and added a 15-proto audit coverage table,
  including explicit create authorization for missing changed-proto sidecars
- Replaced all 59 row verification cells with compound, outcome-sensitive
  assertions that check intended semantics and reject known stale forms

Why:
- The original freeze allowed contradictions between row task statuses,
  per-task allowlists, and broader downstream staging examples
- Presence-only ID searches could pass against the stale state they were meant
  to reject, so they were not valid publication gates
- CLM metadata and request already state HU -> Phone and Phone -> HU,
  respectively; changing them or their sidecars would create unnecessary work

Status:
- Task 11 has 19 exact staging paths, Task 12 has 20, and Task 13 has 39
- Task 12 contains no proto-verification report and no CLM metadata/request
  proto; it does contain all five audits its canonical publication requires
- All 15 actually changed protos map to an authorized audit sidecar; ten future
  create paths are explicit and all other authorized paths already exist
- The matcher pair remains verify-only, research gates remain closed,
  publication/final gates remain open, and the resume pointer remains Task 11

Next Steps:
1. Task 11: use the manifest's exact fail-closed staging command instead of the
   brief's broader example
2. Task 12: edit/stage only its 20-path canonical surface and preserve the
   no-change CLM metadata/request protos
3. Task 13: synchronize only its 39 literal paths and abort if any unauthorized
   path is already staged

Verification:
- Bidirectional traceability -> 59 dossier IDs, 59 manifest evidence IDs,
  symmetric difference 0, duplicate change IDs 0, duplicate evidence IDs 0
- Manifest row/command check -> 59 rows, 0 shape/empty/compound-command errors,
  0 mere-ID presence commands, and 0 shell-syntax errors
- Exact staging check -> Task 11: 19 paths, Task 12: 20, Task 13: 39; each has
  exactly one empty-index guard, one literal `git add --`, and no glob
- Row-target coverage -> 48 unique semantic targets, 0 absent from the union of
  exact staging sets; the six staging-only paths are dossier management,
  coverage, roadmap, or handoff outputs
- Task 12 narrowing check -> all four report paths and both no-change CLM protos
  absent; all five required audit paths present
- Audit coverage -> 15 changed protos, 15 mappings, symmetric difference 0,
  authorization errors 0
- Path check -> 10 explicitly authorized creates; every other path exists
- Open-gate/pointer check -> only publication/final gates open; Task 11 next
- Owned-file scope -> only the manifest and this permanent handoff changed
- `git diff --check` -> exit 0

## 2026-07-25 — Task 10 Fix Round 2: executable staging guards and discriminating gates

Date / Session: 2026-07-25 / android-auto-17.3-update-task-10-fix-2

What Changed:
- Replaced each standalone empty-index `test` with a self-contained
  `git diff --cached --quiet` failure branch that prints the task number and
  exits 1 before its literal `git add --` command
- Strengthened the named video gates: 0x8009 now proves the exact field-1
  AdditionalVideoConfig wrapper, 0x800C proves the enum-field-1 unpublished
  boundary, 0x800F counts zero declared fields, and 0x8010 rejects every enum
  assignment while requiring reserved, unknown, and deferred documentation
- Strengthened RadioSearchRequest to require its exact ID/name/direction and
  exactly one string field at tag 1, while proving the radio proto is unchanged
- Restricted CarIntent to proto2 with exactly one declaration, optional string
  tag 2, no tag 1, and no enum
- Restricted BufferedMedia ID 4 to all six exact optional fields and the five
  exact state values 0-4, with exact field/value counts and the IDs 1-3 and
  outbound-unknown boundaries retained
- Replaced the six shared runtime artifact searches with row-specific,
  whole-row-anchored assertions containing each probe's concrete scenario or
  environment limitation and no-device status
- Re-audited adjacent video, all seven car-control, nine radio prose, CLM, and
  BufferedMedia commands so retained schemas, unchanged mappings, negative
  boundaries, and exact directions are discriminating rather than token-only

Why:
- A bare failing `test` does not stop a pasted shell block without `set -e`, so
  a pre-existing staged path could survive and the following add still run
- Shell-syntax validity alone did not prove that a row command rejected extra
  fields, missing enum values, a non-empty canonical message, or a wrong
  runtime row

Status:
- Task 11, 12, and 13 staging blocks each exit 1 before add when the modeled
  index is non-empty; each retains exactly 19, 20, and 39 literal paths
- All 59 manifest rows remain traceable and Markdown-table safe; all row
  commands and complete staging blocks are shell-syntax valid
- The audit coverage, task ownership, evidence boundaries, two open gates,
  Task 11 pointer, and matcher verify-only rule are unchanged

Next Steps:
1. Task 11: paste the complete Task 11 block so its explicit guard and exact
   add execute together
2. Task 12: implement the exact CarIntent and BufferedMedia declarations now
   enforced by their count-sensitive gates
3. Task 13: run every row gate and preserve the row-specific runtime-unverified
   results without promoting unavailable captures

Verification:
- RED guard simulation before edit -> all three old blocks returned 0 and
  called add with a modeled non-empty index
- RED semantic coverage before edit -> 16 required discriminator fragments
  missing across the cited video/radio/CarIntent/BufferedMedia/runtime rows
- Guard GREEN simulation -> Tasks 11/12/13 each returned 1 and `add=not-called`
- Row/staging syntax -> 59 row commands and all three complete blocks pass
  `bash -n -c`; 59 rows have the expected seven columns
- Semantic coverage -> 59 named schema/direction/runtime assertions, 0 missing;
  all six row-specific runtime commands execute successfully against the matrix
- Traceability -> source 59, manifest 59, symmetric difference 0, duplicate
  change/evidence IDs 0, evidence-source errors 0
- Allowlists -> 19/20/39 literal paths, one explicit guard and one add each,
  zero globs; non-empty simulations all exit 1 without reaching add
- Audit/gates/scope -> 15 audit mappings, 0 errors; exactly two open gates;
  Task 11 next; matcher unchanged; only manifest and this handoff changed
- `git diff --check` -> exit 0

## 2026-07-25 — Task 10 Fix Round 3: close mutation escapes

Date / Session: 2026-07-25 / android-auto-17.3-update-task-10-fix-3

What Changed:
- Replaced all 17 whitespace-sensitive message/enum cardinality matchers with
  assignment patterns that accept compact legal formatting, optional signs,
  and arbitrary whitespace around the value and semicolon
- Added a whitespace-tolerant three-value cardinality check to the new
  CriticalUiFocus enum and made the CarLocalMedia value-5 uniqueness check
  whitespace tolerant
- Expanded the deferred 0x8010 gate to reject assignments under any enum name
  when the value is hexadecimal (case/leading-zero insensitive) or decimal
  32784 (leading-zero insensitive)
- Added a fail-closed negative schema search for action-named enum declarations
  across all nine authorized Task 11 proto publication targets; every target
  must exist before the negative search can pass

Why:
- The prior `/= [0-9]+;/` count ignored compact legal declarations such as
  `escape=7;`, so extra fields or enum values could preserve the expected count
- The prior 0x8010 check recognized only lowercase hexadecimal spelling, and
  the 0x800C unpublished-enum boundary existed only as required prose

Status:
- No whitespace-sensitive cardinality matcher remains; 18 message/enum awk
  matchers and the CLM uniqueness matcher accept compact assignments
- Compact extra-field, empty-message, extra-enum-value, decimal/uppercase-hex
  0x8010, and hidden public-action-enum mutations all make their gate exit 1
- Traceability, ownership, exact allowlists, audit coverage, evidence
  boundaries, runtime status, open gates, Task 11 pointer, and matcher rule are
  unchanged

Next Steps:
1. Task 11: use the exact manifest gates, including the all-target 0x800C
   negative enum search and both numeric forms of the 0x8010 reservation
2. Task 12: preserve compact-format-resistant field/value cardinality checks
   when publishing the bounded new-service schemas
3. Task 13: execute all final gates without weakening the mutation-resistant
   count patterns

Verification:
- RED cardinality simulation -> 17 old matchers; compact extra field preserved
  expected-one count 1, compact field preserved expected-empty count 0, and
  compact extra enum value preserved expected-five count 5
- RED 0x8010 simulation -> decimal `32784` and uppercase `0X8010` both missed;
  RED 0x800C check -> no Task 11 action-enum schema negative existed
- GREEN mutation simulation -> old matchers 0, safe awk matchers 18; compact
  mutation counts 2/1/6 and all three expected-count checks exit 1
- GREEN 0x8010/action simulations -> decimal rejection 1, uppercase-hex
  rejection 1, hidden-action-enum rejection 1, Task 11 proto targets 9/9
- Full manifest -> 59 rows, traceability 59/59, symmetric difference 0,
  duplicate counts 0/0, row-shape errors 0, syntax errors 0, semantic checks
  59/59
- Runtime/guards -> runtime gates 6/6; Task 11/12/13 non-empty-index guard
  statuses 1 with add never reached; allowlists remain 19/20/39
- Audit/gates/scope -> 15 audit mappings, exactly two open gates, Task 11 next,
  matcher unchanged, only manifest and handoff changed
- `git diff --check` -> exit 0

## 2026-07-25 — Task 10 Fix Round 4: descriptor-validated manifest

Date / Session: 2026-07-25 / android-auto-17.3-update-task-10-fix-4

What Changed:
- Replaced the source-line cardinality checks in all 18 schema/enum rows with
  compiled `FileDescriptorSet` assertions over exact field inventories
  `(name, number, label, type, type_name)` and exact enum inventories
  `(name, number)`
- Made the future CriticalUi, CarIntent, and BufferedMedia gates compile
  proto2 fixtures and enforce exact file/message/enum identities, field names,
  field types, labels, type names, and enum values
- Replaced the CarLocalMedia value-5 text count with an exact compiled enum
  inventory, so aliases and duplicate numeric value 5 cannot pass
- Replaced the 0x8010 text spellings with a compiled assertion against nested
  `AVChannelMessage.Enum`, making comments and hexadecimal, decimal, or octal
  source spellings converge on numeric value 32784
- Replaced the 0x800C source-layout search with one descriptor compilation of
  all nine exact Task 11 proto targets and recursive, case-insensitive
  inspection of every top-level and nested enum name
- Made every descriptor command fail closed through `protoc` `check=True`, a
  required descriptor file/member lookup, and an immediately registered
  `TemporaryDirectory` cleanup handler; no command cell contains a table pipe

Why:
- The Round 3 claim that whitespace-tolerant line counts were mutation
  resistant was too broad: same-line declarations still preserved the expected
  line count, and legal comments or octal values still escaped the reservation
  matcher
- Case-sensitive, same-line source matching could not reliably enforce the
  unpublished action-enum boundary across legal protobuf formatting
- The manifest needs to validate protobuf meaning after parsing, not one
  particular source spelling or layout

Status:
- All 18 schema/enum rows now validate compiled descriptor inventories; no
  `awk` or `rg -c` source cardinality gate remains in the manifest
- The manifest contains 20 descriptor-backed rows total: the 18 inventory rows
  plus 0x8010 and 0x800C
- Canonical synthetic future-state fixtures pass all 20 descriptor commands;
  24 mutated fixtures are rejected, including every affected structure row
- Traceability, ownership, exact allowlists, audit coverage, runtime status,
  two open gates, Task 11 pointer, and matcher verify-only rule are unchanged

Next Steps:
1. Task 11: publish the exact CriticalUi `focus` field and run the nine-target
   0x800C and compiled 0x8010 gates from the manifest
2. Task 12: publish exact CarIntent `metadata` field 2 and the six-field
   BufferedMedia descriptor inventory without adding messages or enums
3. Task 13: execute the final descriptor-backed gates and retain the six
   runtime-unverified results

Verification:
- RED committed-gate simulation -> same-line extra declarations, comment-
  separated decimal 32784, octal `0100020`, uppercase action enums, and
  split-brace action enums were all accepted by the Round 3 source gates
- GREEN canonical descriptor fixtures -> 20/20 commands pass with exact
  CriticalUi, CarIntent, BufferedMedia, CLM, AV, video, car-control, and radio
  inventories
- GREEN mutations -> 24/24 rejected: extra fields across all 17 message-row
  cases, CriticalUi/BufferedMedia extra enum values, CLM numeric-5 alias,
  comment-separated and octal 32784, and uppercase/split-brace action enums
- Cleanup checks -> descriptor success and missing-target failure both leave
  their dedicated temporary parent empty
- Full manifest -> 59 rows, traceability 59/59, symmetric difference 0,
  duplicate counts 0/0, evidence-source errors 0, row-shape errors 0, shell
  syntax errors 0, descriptor rows 20, and source cardinality gates 0
- Runtime/guards -> runtime gates 6/6; Task 11/12/13 non-empty-index guard
  statuses 1 with add never reached; allowlists remain 19/20/39
- Audit/gates/scope -> 15 audit mappings, exactly two open gates, Task 11 next,
  matcher unchanged, and only the manifest and this handoff changed
- `git diff --check` -> exit 0

## 2026-07-25 — Task 11 initial publication (superseded by Fix Round 1)

Date / Session: 2026-07-25 / android-auto-17.3-update-task-11

What Changed:
- Published the accepted 17.3 video matrix for 0x8007-0x8015, including the
  corrected shifted names, normalized phone/HU directions, exact
  CriticalUiNotification proto2 payload, unpublished ActionTaken enum
  boundary, and reserved/unknown/deferred 0x8010 slot
- Corrected all seven car-control message directions and phone-side ownership
  prose without changing their wire schemas
- Corrected only the four inverted sensor rows in the verification report;
  sensor protos and channel documentation remain untouched
- Marked the Task 11 manifest rows applied and moved the dossier resume pointer
  to Task 12

Why:
- Android Auto 17.3 phone-endpoint send/parser evidence supersedes the older
  shifted video enum and inverted endpoint-perspective claims
- The frozen manifest is the publication contract; no audit YAML, sensor
  canonical file, radio/service/identity file, or other Task 12/13 path was
  edited

Status:
- Reopened after review of `884ff4d`: the 0x8014 proto remained empty while
  the manifest claimed an existing 13-field schema, so the initial publication
  is not the final GREEN state
- Review also found phone-side action-handling prose, an HU-side overlay-stop
  dismissal claim, contradictory 16.2/17.3 report labels, and video confidence
  summary drift; the later Fix Round 1 entry records their resolution
- The broad stale search still reports two Task 13-owned rows in
  `analysis/reports/proto-verification/PROGRESS.md` (car-control line 116 and
  sensor line 201); the Task 11-authorized canonical/report set has no hit
- Four pre-existing video audit links remain pending the Task 13 audit files;
  Task 11 added no missing local reference

Next Steps:
1. Task 12: publish only the manifest-authorized identity, compatibility, and
   new-service changes
2. Task 13: synchronize audit YAML and PROGRESS/report rows, including the two
   scoped stale-direction residuals
3. Preserve 0x8010 as unnamed/reserved until direct endpoint or framed evidence
   resolves it

Verification:
- RED stale-claim command -> found `VIDEO_FOCUS_NOTIFICATION = 0x8009`, the
  old `UPDATE_UI_CONFIG_REQUEST = 0x800A`, and inverted car-control direction
  comments before production edits
- RED manifest gates -> all 26 CHG-VID/CHG-CC/CHG-SEN commands exited 1 for
  missing accepted semantics; the 0x8010 descriptor assertion rejected the
  old assignment, with no shell/protoc syntax failure
- Pre-fix manifest gates -> 26/26 passed, but CHG-VID-8014 only required an
  unchanged empty proto and therefore did not protect the claimed schema
- Authorized targeted stale check -> no matches (expected `rg` exit 1)
- Broad targeted stale check -> only the two Task 13-owned PROGRESS.md rows
  cited above
- Exact changed-proto compile (`protoc --proto_path=.` over the nine changed
  proto targets) -> exit 0
- Complete Task 11 protocol compile (AV/UI config, car control, four sensor
  messages, and every `oaa/video/*.proto`) -> exit 0
- New-reference path sanity -> exit 0; no newly added local link is missing
- Task 11 manifest statuses -> exactly 15 CHG-VID, 7 CHG-CC, and 4 CHG-SEN
  rows record Task 11 application; shared audit/report sync remains Task 13
- `git diff --check` -> exit 0

## 2026-07-25 — Task 11 Fix Round 1: publish MediaOptions schema

Date / Session: 2026-07-25 / android-auto-17.3-update-task-11-fix-1

What Changed:
- Published the exact 13-field proto2 `AVChannelMediaOptions` wire envelope
  recovered from the accepted Android Auto 17.3 `xig` message info: nine
  `PingConfiguration` messages, three booleans, and one uint32 at their proven
  tags, with neutral field names because application semantics remain unknown
- Hardened CHG-VID-8014 to compile and assert the exact descriptor inventory,
  expanded the CHG-VID-800C all-target enum scan to ten protos, and expanded
  the Task 11/13 allowlists and changed-proto audit mapping to authorize the
  MediaOptions proto now and its audit sidecar in Task 13
- Corrected car-action and overlay-stop ownership prose, aligned video
  confidence with the accepted evidence, and separated accepted 17.3 sources
  from the historical 16.2 baseline in the video and car-control reports

Why:
- Review showed that the initial Task 11 commit claimed an existing 13-field
  MediaOptions schema while leaving its proto empty, and that its gate could
  not reject the omission
- The remaining review findings were documentation provenance, direction, and
  confidence errors that could misstate phone/HU behavior despite correct IDs

Status:
- Superseded by Fix Round 2: this round resolved the then-known findings, but
  re-review found that its overlay-stop prose still claimed an unproven
  phone-side state dismissal
- No audit YAML was created or edited
- MediaOptions field meanings intentionally remain unresolved; the publication
  claims only exact tags, labels, and wire types
- The broad stale search still reports the two Task 13-owned PROGRESS.md rows
  recorded by the superseded entry; no new Task 11 stale claim remains

Next Steps:
1. Task 12: publish only the manifest-authorized identity, compatibility, and
   new-service changes
2. Task 13: create/synchronize the 16 authorized audit sidecars, including
   `AVChannelMediaOptionsMessage.audit.yaml`, and clear the two PROGRESS rows
3. Preserve MediaOptions neutral names until direct evidence resolves semantics

Verification:
- RED descriptor test -> the pre-fix MediaOptions descriptor had zero fields,
  and the required exact 13-field inventory assertion failed
- GREEN descriptor test -> the exact inventory passes; mutated fixtures with
  an extra field 14 or field 2 changed from bool to uint32 are both rejected
- All 26 CHG-VID/CHG-CC/CHG-SEN manifest gate commands -> pass
- MediaOptions-only, ten changed-proto, and complete Task 11 protocol compiles
  -> exit 0
- Exact allowlists -> Task 11/12/13 contain 20/20/40 literal paths; all 16
  publication protos map one-to-one to the 16 Task 13 audit sidecars
- Traceability -> 59 source IDs and 59 manifest IDs, symmetric difference 0,
  duplicate counts 0/0
- Scoped stale, report version-label, reference/path, Markdown-table, Task 12
  pointer/gate, matcher verify-only, and `git diff --check` checks -> pass

## 2026-07-25 — Task 11 Fix Round 2: bound overlay-stop behavior

Date / Session: 2026-07-25 / android-auto-17.3-update-task-11-fix-2

What Changed:
- Replaced the 0x800F phone-side overlay-state dismissal claim with the exact
  observed boundary: the phone endpoint queues handler message 9, and its
  handler invokes the registered phone-side stopped callbacks
- Explicitly states that direct evidence does not establish overlay-state
  mutation or dismissal
- Corrected the Fix Round 1 handoff status so it no longer claims that every
  review finding was resolved

Why:
- `jdc.java` maps incoming raw ID 32783/0x800F to handler message 9
- `its.java` case 9 iterates registered callbacks and invokes `rhs.f()`; its
  only list mutation removes callback registrations that threw
  `RemoteException`, not overlay display state

Status:
- GREEN: the sole Fix Round 2 finding is resolved in the two authorized
  documentation paths; no protocol schema, manifest, audit YAML, or other
  tracked file changed
- Task 12 remains the next resume point and was not started

Next Steps:
1. Task 12: publish only the manifest-authorized identity, compatibility, and
   new-service changes
2. Task 13: create/synchronize the 16 authorized audit sidecars and clear the
   two recorded PROGRESS.md direction residuals

Verification:
- RED boundary check -> found the old phone-side overlay-state dismissal claim;
  the desired callback-only wording was absent
- Direct evidence check -> `jdc.java` queues handler message 9 and `its.java`
  case 9 invokes registered stopped callbacks; the bounded source contains no
  overlay-state mutation or dismissal
- GREEN boundary/stale check -> exact callback-only prose present and dismissal
  or state-mutation overclaims absent
- All 26 CHG-VID/CHG-CC/CHG-SEN manifest gates -> pass
- Markdown table/link sanity, traceability 59/59, exact 20/20/40 allowlists,
  16-entry audit mapping, two-file scope, and `git diff --check` -> pass

## 2026-07-25 — Task 12: publish 17.3 service identities

Date / Session: 2026-07-25 / android-auto-17.3-update-task-12

What Changed:
- Renamed `AVChannel` field 6 from `channel_id` to `display_id` while preserving
  tag 6 and optional uint32 wire identity; documented the breaking generated
  API rename and kept `InputChannelConfig.display_id` field 5 as its reference
- Published exact 17.3 `ChannelDescriptor` markers at fields 16-18 for
  CarLocalMedia, BufferedMedia, and CarIntent service types 20-22, preserving
  the insufficient-evidence boundary for 16.2 fields 16-17 and the compatible
  optional field-18 addition relative to the available 16.2 descriptor
- Added the proto2 `CarIntentMessage` with only optional string `metadata = 2`
  and documented field 18/bit `0x20000`, HU-to-Phone parse/log/callback flow,
  false named-flag default versus the actual descriptor-presence factory gate,
  unknown raw ID, and the absence of proven acknowledgement/response/runtime delivery
- Published the 17.3 BufferedMedia incoming raw-ID-4 HU-to-Phone parser with
  its exact six-field proto2 payload and state enum values 0-4; kept IDs 1-3,
  outbound use, responses, completed transfer, downstream operation, and
  runtime activation unknown or unverified
- Kept CarLocalMedia numeric state 5 explicitly `UNKNOWN_5` and deferred while
  publishing the static service-type-20 directions in Task 12 documentation
- Updated the five Task-12-authorized audit sidecars with direct 17.3 anchors,
  hardened shared manifest gates to test each Task 13 report independently,
  and advanced the dossier pointer to Task 13

Why:
- The accepted 17.3 static dossiers resolve logical-display and new-service
  identities precisely enough for canonical proto/documentation publication,
  while runtime captures and several raw-ID/activation boundaries remain absent
- Per-target manifest checks prevent a correct Task 12 document from masking an
  unsynchronized Task 13 report; the CarLocalMedia gate now anchors full message
  names and no longer mistakes unrelated media-info IDs for direction errors

Status:
- Superseded by Fix Round 1: the initial commit was GREEN for its then-frozen
  20-path allowlist, but that allowlist omitted the active service-discovery
  guide; the corrected Task 12 contract contains 21 paths
- Shared full-command residuals are intentionally limited to Task 13-owned
  `sdp.md`, `sdp-progress.md`, `media.md`, and `PROGRESS.md`; the Task 13-owned
  `BufferedMediaSinkMessage.audit.yaml` is intentionally still absent
- Static logical display/endpoint construction remains distinct from runtime
  concurrency; no simultaneous 17.3 streams, live CarIntent delivery, or live
  BufferedMedia activation were observed
- Resolved by Fix Round 1: the broad stale inventory exposed the historical AV
  field-6 spelling in `docs/interactions/03-service-discovery.md`; the guide is
  now an authorized Task 12 canonical target

Next Steps:
1. Task 13: synchronize SDP/media/PROGRESS reports and create the authorized
   BufferedMedia audit sidecar without changing the canonical Task 12 schemas
2. Run the full audit schema suite when `pytest` and `jsonschema` are available;
   no dependency was installed during this task
3. Preserve CarIntent raw-ID, CarLocalMedia state-5, BufferedMedia IDs 1-3 and
   outbound behavior, and all runtime activation/concurrency boundaries until
   direct evidence resolves them

Verification:
- RED identity scan -> found AV `channel_id = 6`, the ambiguous display/channel
  comment, 16.2 descriptor-label ambiguity, BufferedMedia discard-only stub
  text, and the CarLocalMedia `needs wire capture` comment before production edits
- RED descriptors -> AV field 6 was optional uint32 `channel_id`; CarIntent did
  not exist; BufferedMedia was proto3 with no message; the desired assertions
  failed for the intended missing semantics
- Exact descriptor/adversarial suite -> AV wire inventory unchanged except the
  field-6 name, ChannelDescriptor fields 16-18 exact, CarIntent sole field 2,
  BufferedMedia six fields/enum 0-4, and CarLocalMedia `UNKNOWN_5` all pass;
  10/10 extra-field, wrong-field/type, enum, and transferred-meaning mutations rejected
- 16.2 compatibility assertion -> indexed `wbm` has tags 1-17; tag 18 is an
  optional-message addition in 17.3; historical semantics for tags 16-17 remain unresolved
- Exact six changed protos compile -> exit 0; non-empty descriptor set, 5,085 bytes
- Full `oaa/**/*.proto` compile -> exit 0; non-empty descriptor set, 105,152 bytes
- Manifest commands -> all 10 fully Task 12-owned rows pass; all Task 12-owned
  portions of the seven shared rows pass; full shared commands fail only on the
  four named Task 13 reports
- Audit tooling -> canonical pytest command unavailable (`pytest` and
  `jsonschema` not installed); schema-derived PyYAML parse/key/type/date/style
  sanity passes for all five edited Task 12 audits
- Independent review -> corrected one BufferedMedia absence-of-evidence
  overclaim; the final wording says the consumer does not prove a response or
  completed transfer, and the hardened gate rejects the former wording;
  focused re-review returned clean
- Manifest integrity at initial commit -> 59/59 traceability, zero symmetric
  difference or duplicates, 59/59 command syntax, and the superseded exact
  20/20/40 allowlists; Fix Round 1 records the corrected 20/21/40 result
- Documentation sanity -> 87 local links checked, zero missing; 52 Markdown
  table blocks have consistent column counts
- Task 12 scoped stale search -> no matches; new identity/service terminology present
- `git diff --check` -> exit 0

## 2026-07-25 — Task 12 Fix Round 1: align service-discovery display identity

Date / Session: 2026-07-25 / android-auto-17.3-update-task-12-fix-1

What Changed:
- Added `docs/interactions/03-service-discovery.md` to the CHG-ID-AV-F6
  canonical targets and the exact Task 12 staging allowlist, correcting the
  manifest allocation from 20 to 21 paths
- Renamed only the active guide's nested AV field 6 from `channel_id` to
  `display_id`; retained `ChannelDescriptor.channel_id` as the genuine
  transport channel used in frame headers
- Updated the example so transport video channel 3 contains logical MAIN
  `display_id: 0`, and documented the logical identity join with
  `InputChannelConfig.display_id` field 5
- Split troubleshooting guidance between invalid transport channel IDs and
  AV/input logical-display mismatches

Why:
- The initial Task 12 allowlist omitted an active protocol guide, leaving its
  AV field-6 spelling stale and its example liable to conflate transport and
  logical display identity domains

Status:
- GREEN: the guide, manifest target/gate, and corrected 21-path Task 12
  allowlist agree; the original exact-20 completion claim is superseded
- Task 13 still owns the seven shared report residuals and the missing
  BufferedMedia audit sidecar
- Reviewer minor follow-ups remain Task 13 work: add the CLM audit citation
  after report synchronization, and reconcile the AV proto/audit evidence tier

Next Steps:
1. Task 13: synchronize SDP/media/PROGRESS reports and create the authorized
   BufferedMedia audit sidecar
2. After that report sync, add the resolvable CLM audit citation and reconcile
   the AV proto/audit tier without changing the Task 12 wire schema

Verification:
- RED guide identity check -> found nested AV `channel_id = 6` and
  `channel_id: 3`; the required logical-display join was absent
- GREEN CHG-ID-AV-F6 gate -> field 6 is `display_id` in proto and guide,
  transport `ChannelDescriptor.channel_id` remains explicit, the example uses
  transport channel 3 plus logical MAIN display 0, and the AV/input join and
  generated-API break are documented
- Exact changed-proto descriptor set -> exit 0, 5,085 bytes; full proto-tree
  descriptor set -> exit 0, 105,152 bytes
- Manifest commands -> all 10 fully Task 12-owned rows pass; all Task 12-owned
  portions of seven shared rows pass; full shared failures remain limited to
  the four named Task 13 report files
- Manifest integrity -> 59/59 traceability and command syntax, exact
  20/21/40 allowlists, 16 audit mappings, Task 13 pointer, and unchanged
  verify-only matcher pair
- Independent review at Fix Round 1 -> required the qualified transport-channel
  example and rejected its removal; superseded by Fix Round 2 after a later
  review found spacing-dependent stale-line escapes and valid-format rejection
- Scoped and broad stale-identity checks, local-link/path checks, Markdown
  table checks, and `git diff --check` -> pass

## 2026-07-25 — Task 12 Fix Round 2: harden display identity gate

Date / Session: 2026-07-25 / android-auto-17.3-update-task-12-fix-2

What Changed:
- Replaced CHG-ID-AV-F6's formatting-sensitive AV proto source assertion with
  a compiled descriptor assertion for exact field-6 name `display_id`, tag 6,
  optional label, and uint32 type
- Made the guide schema and example assertions whitespace-flexible around
  tokens, colons, values, and the equals sign
- Made the transport example outcome-sensitive: exactly one line may encode
  `channel_id: 3`, and that line must carry the `Transport video channel`
  qualification
- Kept the command cell Markdown-safe without a raw pipe character

Why:
- Review mutations showed that Fix Round 1 accepted spaced stale transport and
  proto spellings while rejecting a semantically valid spaced `display_id: 0`
  example

Status:
- Superseded by Fix Round 3: the canonical files remained unchanged, but later
  review found suffix-dependent escapes in the transport cardinality matcher
- Task 13 ownership and the two recorded audit follow-ups are unchanged

Next Steps:
1. Task 13: synchronize the authorized reports and audit sidecars
2. Preserve the logical-display/transport-channel distinction in later guide
   edits by rerunning CHG-ID-AV-F6

Verification:
- RED mutations -> Fix Round 1 missed spaced `channel_id : 3`, missed proto
  `channel_id    =    6`, and rejected valid spaced `display_id : 0`
- GREEN mutations -> both stale variants are rejected; valid whitespace-only
  reformatting is accepted; removing the sole qualified transport example is
  rejected
- Exact changed/full descriptor sets -> exit 0, 5,085 and 105,152 bytes
- Manifest commands -> all 10 fully Task 12-owned rows pass; all seven shared
  Task 12-owned portions pass; full shared failures remain Task 13 report work
- Manifest integrity -> 59/59 traceability and command syntax, exact
  20/21/40 allowlists, 16 audit mappings, Task 13 pointer, and unchanged
  verify-only matcher pair
- Documentation/stale/scope -> 18 local links with zero missing, two consistent
  Markdown tables, scoped and broad canonical stale scans pass, exact tracked
  scope 2/2, and `git diff --check` passes
- Independent review -> no Critical, Important, or Minor findings

## 2026-07-25 — Task 12 Fix Round 3: close display example comment escape

Date / Session: 2026-07-25 / android-auto-17.3-update-task-12-fix-3

What Changed:
- Strengthened CHG-ID-AV-F6 to count every guide line whose first identifier
  is `channel_id` followed by optional whitespace and a colon, independent of
  value or comment suffix, and require exactly one such line
- Separately requires that sole line to encode numeric value 3 and contain the
  `Transport video channel` qualification anywhere after the value
- Made the logical MAIN `display_id` example tolerant of no-gap and alternate
  comment formatting while still requiring exact numeric value 0
- Retained the compiled AV field-6 descriptor assertion from Fix Round 2 and
  kept the Markdown command cell free of raw pipe characters

Why:
- Review found that suffixes beginning immediately after value 3 could evade
  the prior value-specific count, while valid no-gap comments were rejected

Status:
- GREEN: only the manifest gate and this handoff are tracked changes; no
  canonical protocol file or Task 13-owned surface changed

Next Steps:
1. Task 13: synchronize only its authorized reports and audit sidecars
2. Continue to treat the guide's single transport example and nested logical
   display example as separate identity domains

Verification:
- RED mutations -> appended `channel_id:3//`, `channel_id:3; //`, and
  `channel_id:3/* */` variants escaped the Fix Round 2 count; qualified no-gap
  transport and logical-display comments were rejected
- GREEN matrix -> all appended or duplicate `channel_id` example/value lines,
  removal, and unqualified sole lines are rejected; qualified no-gap transport
  and harmless logical-display spacing/comment variants are accepted
- Independent review -> corrected an overbroad non-digit boundary that accepted
  malformed `3garbage`/`0garbage` values; the final matcher requires a
  whitespace, slash-comment, or semicolon delimiter after the exact value
- Focused re-review -> no remaining Critical or Important findings; the
  expanded matrix accepts the intended formats and rejects 9/9 duplicate,
  removal, unqualified, and malformed variants
- Exact changed/full descriptor sets -> exit 0, 5,085 and 105,152 bytes
- Manifest commands -> all 10 fully Task 12-owned rows pass; all seven shared
  Task 12-owned portions pass; full shared failures remain Task 13 report work
- Manifest integrity -> 59/59 traceability and command syntax, exact
  20/21/40 allowlists, 16 audit mappings, and unchanged Task 13 ownership
- Documentation/stale/scope -> local-link and Markdown-table checks, scoped and
  broad canonical stale scans, exact tracked scope 2/2, and `git diff --check`
  pass

## 2026-07-25 — Task 13: synchronize Android Auto 17.3 publication evidence

Date / Session: 2026-07-25 / android-auto-17.3-update-task-13

What Changed:
- Synchronized all 16 publication sidecars with Android Auto
  `17.3.662804-release`, exact APKM/base hashes, JADX anchors, accepted
  directions or schemas, and explicit static/runtime-unverified boundaries;
  created the seven missing authorized sidecars
- Migrated the exact 21 legacy sidecars to the existing audit schema without
  changing wire claims or expanding `docs/verification/audit-schema.json`
- Retained the conservative committed 17.3 matcher JSON/Markdown byte-for-byte
  because Task 1 rejected the three unreviewed fresh-delta rows; likewise left
  the six-row runtime matrix and runtime artifact set unchanged
- Regenerated the coverage dashboard at a fixed timestamp and updated its
  outcome-sensitive census test. **Superseded by the Task 13 Fix Round 1 entry
  below:** the earlier 3 Platinum / 46 Gold / 93 Silver / 21 pending-Gold
  counts incorrectly treated MATCH-08 service bindings as message evidence.
- Synchronized SDP, media, PROGRESS, video, channel-map, channel architecture,
  radio, car-control, cross-version, roadmap, dossier index, and Prodigy
  handoff surfaces. The radio documentation now describes a phone-side AA
  control/status bridge to an HU-managed tuner, not phone-owned radio hardware
- Recorded the existing 15.9/16.1/16.2/16.4 InputChannelConfig comparison in
  its audit so the Gold label satisfies the published deep-trace plus
  cross-version rule; kept the 17.3-only MediaOptions, CriticalUiNotification,
  CarIntent, and BufferedMedia publications at honest Bronze
- Expanded the exact Task 13 manifest allowlist from 40 to 59 paths for the
  authorized legacy/publication audits and then to 60 for the literal coverage
  snapshot test; Task 11/12 remain exact 20/21-path sets

Why:
- Tasks 11-12 had applied the canonical protocol changes, but audits, shared
  reports, coverage, active documentation, and the downstream implementation
  handoff still needed one evidence-consistent publication view
- The original Task 13 audit precondition exposed 21 legacy sidecars rejected
  by the current schema, and the new publication sidecars necessarily changed
  the locked live-census test values

Status:
- GREEN: Task 13 publication synchronization is complete; Task 14 remains the
  final release gate
- Static evidence is published without inventing runtime confirmation.
  CarLocalMedia state 5, BufferedMedia IDs 1-3/outbound paths, the CarIntent
  raw ID/response, multi-display concurrency, and all six runtime probes remain
  deferred or runtime-unverified as recorded
- The Task 13 fix changes comments in two active AV protos but leaves their
  compiled descriptors byte-identical. The Task 12 generated-API rename remains
  `AVChannel.channel_id` -> `display_id` at wire-stable uint32 tag 6.
- **Superseded:** the tier-consistency suite is now canonical and gating; its
  prior 108 passed / 71 failed characterization is no longer accepted.

Next Steps:
1. Task 14: run the complete proto/tool/baseline release gate and record exact
   Task 1-13 commit lineage
2. Preserve the matcher/runtime verify-only boundaries unless new reviewed
   static evidence or framed target-version captures become available
3. Hand `analysis/reports/multi-display/prodigy-maintainer-handoff.md` to the
   downstream Prodigy implementation after Task 14 closes the release

Verification:
- RED audit baseline -> 149 passed / 21 failed (170 sidecars); failures were
  exactly the manifest-authorized legacy schema migrations
- GREEN audit schema -> 177 passed; `docs/verification/audit-schema.json`
  unchanged
- RED combined audit/dashboard/link-walker suite -> 218 passed / 1 failed at
  the old literal `160` sidecar census; GREEN -> 219 passed
- Coverage snapshot suite -> 26 passed; two fixed-date regenerations
  byte-match the tracked JSON/Markdown
- Publication audit assertions -> 16/16 include exact 17.3 hashes/JADX/static
  boundaries; four Bronze audits are single-source, and 11 Gold plus one
  Platinum audit satisfy deep-trace plus cross-version prerequisites
- Protobuf compilation -> all 16 publication protos and all 247 active protos
  compile successfully with `protoc --proto_path=. --cpp_out=...`
- Manifest integrity -> 59/59 source IDs map uniquely to 59 rows; 59/59 command
  strings pass `bash -n`; all 59 semantic commands pass; exact staging blocks
  are 20/21/133 literal unique paths with one fail-closed index guard each; the
  16 changed-proto audit mappings and 21 legacy migrations are exact/unique
- Matcher/runtime immutability -> committed matcher JSON/Markdown and runtime
  matrix match `HEAD` byte-for-byte; no runtime capture artifacts were added
- Cross-link walker dry-run -> five no-ops; architecture walker -> 0 modified / 14 skipped
- Documentation sanity -> all local link targets in changed Markdown exist,
  all changed Markdown tables have stable columns, and active publication
  stale-claim scans are clean; the required broad scan's remaining 12 hits are
  confined to frozen plan/handoff/manifest verification history
- `git diff --check` -> exit 0

## 2026-07-25 — Task 13 Fix Round 1: reconcile confidence and OEM evidence policy

Date / Session: 2026-07-25 / android-auto-17.3-update-task-13-fix-1

What Changed:
- Made `docs/verification/01-confidence-tiers.md` the canonical confidence
  contract and added an executable derivation shared by repository-wide tests
  and the OEM promotion walker.
- Reconciled all 168 sidecars independently: Bronze requires one evidence
  type, Silver two distinct types, Gold a primary `.java` handler/deep trace
  plus one exact version-to-class `cross_version` entry, and Platinum those
  Gold prerequisites plus scoped message/field OEM evidence.
- Removed MATCH-08-only message Platinum/pending claims. The VW service signal
  remains in the central promotion report as `NOMATCH-02` / service-binding-only,
  producing zero promotions and zero pending-Gold mutations.
- Preserved nine of the 16 Task 13 publication audits at Gold only where exact
  published class mappings and primary handler anchors are both reproducible;
  the remaining publication set is six Bronze and one Silver.
- Corrected AV enum and MediaOptions confidence comments, synchronized video
  current/historical confidence statements, and regenerated the OEM and
  coverage JSON/Markdown artifacts.

Why:
- MATCH-08 proves the enclosing SDP service/channel binding, not the identity
  or fields of every message associated with that service.
- The earlier completion record trusted stated confidence and generic checker
  summaries instead of deriving tiers from independently reproducible evidence.

Status:
- GREEN: Task 13 evidence-policy reconciliation is complete; Task 14 remains
  the next release gate.
- Coverage census: 168 sidecars / 247 protos / 68% coverage, 0 Platinum, 14
  Gold, 128 Silver, 13 Bronze, 13 Retracted, 0 Superseded, 79 missing
  sidecars, and 0 pending-Gold entries.
- Runtime/matcher artifacts remain outside the behavior change; no new capture
  or runtime claim was introduced.

Next Steps:
1. Run Task 14's full release gate against the reconciled policy and exact
   Task 13 manifest.
2. Preserve MATCH-08 as service-level evidence unless a direct message/field
   observation lands.
3. Add future Gold/Platinum claims only with the exact evidence anchors encoded
   by the canonical executable policy.

Verification:
- Canonical tier consistency -> 183 passed.
- Cross-version Silver contract -> 386 passed.
- Promotion walker -> 45 passed; dry-run emitted 34 service-binding-only
  observations, 0 promotions, and 0 pending flags across 43 verdicts.
- Combined audit/tier/coverage/promotion/architecture/cross-link/cross-version
  suite -> 833 passed.
- Coverage live snapshot -> 168/247, tiers 13/128/14/0, pending 0.
- Exact staging allowlists -> Task 11/12/13 contain 20/21/133 literal paths;
  Task 13 equals the 60-path prior set union every Fix Round 1 tracked change.
- Manifest verification -> 59/59 commands parse under `bash -n` and all 59
  semantic commands pass.
- Active proto compilation -> 247/247 protos, 494 generated C++ files, and a
  105,152-byte descriptor set.
- Comment-only AV changes -> parent/current descriptor SHA-256 both
  `6adba02ecf62a8b0e9bbb298c25c96550f617a340ee82b34ddbf518cf0c9ee8e`.
- Coverage and all four OEM artifacts -> fixed-date/dry-run regeneration
  byte-identical to tracked files; matcher and runtime reports unchanged.
- Cross-link dry-run -> five no-ops; `git diff --check` -> exit 0.

## 2026-07-25 — Task 13 Fix Round 2: reject implicit and negative confidence evidence

Date / Session: 2026-07-25 / android-auto-17.3-update-task-13-fix-2

What Changed:
- Restricted reproducible version/class mappings to explicit syntax: colon or
  equals pairs, APK/Android Auto parenthetical forms, or labeled `class`/`jadx`
  markers. Ordinary prose such as `version 16.2 checker...` can no longer be
  parsed as a class mapping, and class tokens are bounded to 1-32 characters.
- Added one shared supportive-evidence predicate for Silver and Gold. Evidence
  is supportive only when `status` is absent or `consistent`; negative and
  unknown statuses remain preserved in the audit trail but cannot satisfy an
  evidence-type or reproducible-cross-version prerequisite.
- Reconciled the ten affected audits from Silver to Bronze:
  `AudioFocusChannelData`, `AudioStreamTypeEnum`, `DriverPositionEnum`,
  `ByeByeResponseMessage`, `ChannelOpenAckMessage`,
  `NotificationChannelData`, `SensorErrorStatusEnum`, `TrailerData`,
  `VehicleEnergyModelData`, and `WifiInfoRequestMessage`.
- Normalized the valid Gold mappings for
  `IntegratedOverlayStartNotification`, `UpdateUiConfigRequestMessage`, and
  `VideoFocusIndicationMessage` to explicit colon-pair syntax.
- Corrected the source-provenance examples to use schema-valid `description`
  fields and documented that MATCH-08/NOMATCH-02 service-only observations
  live solely in the central OEM report, not sidecar `nomatch_rules`.
- Regenerated the coverage dashboard and OEM promotion walk. The Task 13 Fix
  Round 1 census of 13 Bronze / 128 Silver is superseded by this entry; total
  coverage, Gold, Platinum, retracted, superseded, and pending counts do not
  change.

Why:
- The former whitespace pattern accepted arbitrary prose after a version as a
  class token, creating false reproducible-cross-version evidence.
- Silver derivation counted negative evidence types, while Gold's cross-version
  check independently ignored evidence status. Both tiers must use the same
  definition of supportive evidence.
- MATCH-08 identifies an enclosing SDP service binding and NOMATCH-02 records
  the lack of message-level attribution; neither belongs in a message sidecar
  without qualifying attributable evidence.

Status:
- GREEN: all four review findings are resolved within the protocol-reference,
  documentation, analysis-tooling, and audit-sidecar scope.
- Corrected coverage census: 168 sidecars / 247 protos / 68% coverage, 23
  Bronze, 118 Silver, 14 Gold, 0 Platinum, 13 Retracted, 0 Superseded, 79
  missing sidecars, and 0 pending-Gold entries.
- The roadmap sequence is unchanged: Task 14 remains the next release gate.

Next Steps:
1. Run Task 14's full release gate against the stricter shared evidence policy.
2. Express future version/class claims with one of the documented explicit
   forms and use absent/`consistent` status only for supportive evidence.
3. Keep service-only OEM observations in the central promotion report until
   direct message- or field-attributable evidence exists.

Verification:
- Focused TDD RED -> 13 failed / 7 passed; whole-repository tier RED -> 13
  failed / 192 passed; locked coverage RED -> expected 128 Silver, observed
  118. These failures exactly exposed the parser, status, tier, and census gaps.
- Canonical tier consistency -> 205 passed.
- Exact Task 13 combined audit/tier/coverage/promotion/architecture/cross-link/
  cross-version suite -> 825 passed.
- Coverage regeneration at `2026-07-25T21:00:00Z` -> JSON and Markdown both
  byte-identical; live census 168/247 with tiers 23/118/14/0 and pending 0.
- Promotion-walker dry-run -> 34 service-binding-only observations, 3
  out-of-SDP skips, 6 retractions, 0 promotions/pending mutations, 43 total;
  all four generated OEM artifacts byte-identical.
- Manifest verification -> 59/59 commands parse under `bash -n` and all 59
  semantic commands pass.
- Active proto compilation -> 247/247 protos, 494 generated C++ files, and a
  105,152-byte descriptor set.
- Comment-only AV descriptors -> parent/current SHA-256 both
  `6adba02ecf62a8b0e9bbb298c25c96550f617a340ee82b34ddbf518cf0c9ee8e`.
- Changed verification-doc links and five Markdown tables -> clean; provenance
  `detail` scan -> zero; cross-link dry-run -> five no-ops.
- Matcher/runtime reports -> unchanged from `d62bebd`; `git diff --check` ->
  exit 0.

## 2026-07-25 — Task 13 Fix Round 3: validate canonical cross-version classes

Date / Session: 2026-07-25 / android-auto-17.3-update-task-13-fix-3

What Changed:
- Corrected `UpdateUiConfigRequest`'s 16.1 cross-version class from `wcm` to
  canonical `wcs`, preserving the canonical 16.2 `wci` and syntax-validated
  17.3 `xms` mappings. `wcm` belongs to `AdditionalVideoConfig`, not the
  request wrapper.
- Added a bounded repository-wide test that compares parsed cross-version pairs
  with non-null classes in
  `analysis/tools/proto_schema_validator/class_mapping.yaml`. Versions absent
  from the canonical map remain eligible for syntax/evidence validation.
- Made canonical-map indexing deterministic for duplicate message entries and
  fail closed when duplicate entries disagree for the same version, including
  stable contradiction diagnostics regardless of input order.

Why:
- Fix Round 2 proved that a version/class pair was syntactically explicit, but
  explicit syntax alone could not distinguish the wrapper class from its
  nested payload class.
- Confidence must not remain Gold when a parsed class contradicts the existing
  independent canonical mapping source.

Status:
- GREEN: the sole canonical-mapping mismatch is corrected; the generic check
  exposed no unrelated pre-existing audit mismatches.
- Coverage remains 168 sidecars / 247 protos / 68%, with 23 Bronze, 118
  Silver, 14 Gold, 0 Platinum, 13 Retracted, 0 Superseded, 79 missing, and 0
  pending-Gold entries.
- Task ordering is unchanged; Task 14 remains the next release gate.

Next Steps:
1. Run Task 14's full release gate with canonical-class validation enabled.
2. Keep canonical class mappings independent of audit confidence and update
   the mapping source before citing a newly proven historical version.
3. Resolve any future duplicate canonical entry conflict instead of selecting
   one by file or input order.

Verification:
- Canonical-mapping RED -> 1 failed / 376 passed, exactly
  `UpdateUiConfigRequest` 16.1 `wcm` versus canonical `wcs`; no unrelated
  mismatches. Duplicate-order RED -> 1 failed / 1 passed for unstable conflict
  diagnostics before the deterministic sort key.
- Whole canonical tier/mapping suite -> 378 passed.
- Exact Task 13 combined audit/tier/coverage/promotion/architecture/cross-link/
  cross-version suite -> 998 passed.
- Fixed-time coverage regeneration -> JSON and Markdown byte-identical; live
  counts remain 168/247 and 23/118/14/0 with pending 0.
- Promotion-walker dry-run -> all four artifacts byte-identical; 34
  service-binding-only observations, 3 out-of-SDP skips, 6 retractions, 0
  promotions/pending mutations, and 43 total verdicts.
- Manifest verification -> 59/59 command strings parse and 59/59 semantic
  commands pass.
- Active proto compilation -> 247/247 protos, 494 generated C++ files, and a
  105,152-byte descriptor set.
- Comment-only AV descriptors -> parent/current SHA-256 both
  `6adba02ecf62a8b0e9bbb298c25c96550f617a340ee82b34ddbf518cf0c9ee8e`.
- Cross-link dry-run -> five no-ops; matcher/runtime reports unchanged;
  changed-path/reference and `git diff --check` gates clean.

## 2026-07-25 — Task 14: verify the Android Auto 17.3 release

Date / Session: 2026-07-25 / android-auto-17.3-update-task-14

What Changed:
- Closed the dossier's final verification/handoff gate without changing its
  runtime-evidence boundary. The final row-level census is 50 rows containing
  confirmed-static evidence, 0 runtime-confirmed rows, 4 deferred-bearing
  rows, and 6 runtime-unverified probes. `SVC-BUF-IDS` is intentionally counted
  in both static and deferred dimensions because ID 4 is source-confirmed while
  IDs 1-3 and outbound behavior remain deferred.
- Found five stale normalized non-media baselines, generated independent `/tmp`
  candidates, and classified all 383 old-to-current differences into a closed
  nine-group allowlist before using the validator's documented `--bless
  --reason` path. Added seven `CHG-BASELINE-*` rows for historical canonical
  normalization changes; the AV display and active SensorRequest groups map to
  existing `CHG-ID-AV-F6` and `CHG-SEN-8001` rows.
- Preserved every capture input byte. The five SHA-256 values are recorded in
  the manifest, normalized row counts remain 516 / 3,107 / 2,098 / 2,521 /
  3,107, and all five refreshed baselines reproduce independently generated
  candidates byte-for-byte.
- Left `docs/roadmap-current.md` unchanged because execution did not alter the
  planned priority or sequence. The release pointer is exactly: `Release
  complete; next work is downstream Prodigy integration or a future
  capture-confidence pass.`

Why:
- Task 14 must prove the published protocol tree, evidence policy, reports,
  matcher, and regression baselines agree. The baseline RED exposed stale
  generated names from already-reviewed canonical commits, not capture drift;
  accepting them required explicit provenance and a fail-closed signature gate.
- Runtime capture was conditional and unavailable in Task 9. This release gate
  therefore verifies static and regression consistency without claiming live
  Android Auto 17.3 behavior that was not observed.

Exact Task 1-13 commits, including fix rounds:
- Task 1: `8103f15` (`docs(analysis): preserve Android Auto 17.3 display
  evidence`); `aa6c5df` (`docs(analysis): qualify multi-display runtime
  evidence`).
- Task 2: `c08bce5` (`docs(analysis): establish Android Auto 17.3 release
  dossier`).
- Task 3: `a564857` (`docs(video): close Android Auto 17.3 message matrix`);
  `0d41784` (`docs(video): clarify unresolved 0x8010 classification`).
- Task 4: `298828d` (`docs(carcontrol): correct 17.3 endpoint direction
  evidence`); `faa8b17` (`docs(carcontrol): inventory stale direction
  narratives`).
- Task 5: `80ef446` (`docs(protocol): close sensor and radio direction matrix`).
- Task 6: `6fb92a7` (`docs(display): close 17.3 protocol identity matrix`);
  `d0297f7` (`docs(display): correct descriptor source anchors`).
- Task 7: `0cf98ee` (`docs(carintent): reconstruct Android Auto 17.3 service`).
- Task 8: `c48b28d` (`docs(media): classify 17.3 local and buffered media
  services`).
- Task 9: `a560982` (`docs(capture): record 17.3 runtime validation attempt`);
  `45a6929` (`docs(capture): preserve runtime preflight tracebacks`).
- Task 10: `1bb3eaa` (`docs(protocol): freeze Android Auto 17.3 change
  manifest`); `16e7731` (`docs(protocol): tighten Android Auto 17.3 manifest
  gates`); `0776ac6` (`docs(protocol): harden manifest verification gates`);
  `358eacf` (`docs(protocol): close manifest mutation escapes`); `3126ca1`
  (`docs(protocol): validate manifest via descriptors`).
- Task 11: `884ff4d` (`fix(proto): correct Android Auto 17.3 message
  directions`); `0a1a198` (`fix(proto): publish Android Auto 17.3 media options
  schema`); `607e3ef` (`docs(video): bound overlay stop behavior`).
- Task 12: `a4fcef7` (`feat(proto): publish Android Auto 17.3 service
  identities`); `b68cb5b` (`docs(display): align service discovery display
  identity`); `b372467` (`docs(protocol): harden display identity gate`);
  `e11bdd6` (`docs(protocol): close display example comment escape`).
- Task 13: `f115356` (`docs(protocol): synchronize Android Auto 17.3
  evidence`); `d62bebd` (`fix(protocol): reconcile confidence evidence
  policy`); `a074562` (`fix(protocol): reject negative confidence evidence`);
  `0812713` (`fix(protocol): validate canonical audit class mappings`).

Changed protos and generated APIs:
- The 16 publication proto paths were
  `oaa/av/AVChannelMediaOptionsMessage.proto`,
  `oaa/av/AVChannelMessageIdsEnum.proto`, `oaa/av/UiConfigMessages.proto`,
  `oaa/carcontrol/CarControlMessages.proto`,
  `oaa/video/CriticalUiNotification.proto`,
  `oaa/video/IntegratedOverlayStartNotification.proto`,
  `oaa/video/IntegratedOverlayStopNotification.proto`,
  `oaa/video/UpdateUiConfigRequestMessage.proto`,
  `oaa/video/VideoFocusIndicationMessage.proto`,
  `oaa/video/VideoFocusRequestMessage.proto`, `oaa/av/AVChannelData.proto`,
  `oaa/carintent/CarIntentMessage.proto`,
  `oaa/control/ChannelDescriptorData.proto`,
  `oaa/input/InputChannelConfigData.proto`,
  `oaa/media/BufferedMediaSinkMessage.proto`, and
  `oaa/media/CarLocalMediaPlaybackStatusMessage.proto`.
- The breaking generated-API rename is `AVChannel.channel_id` ->
  `AVChannel.display_id` at wire-stable uint32 tag 6.
- `AVChannelMessage.Enum` now publishes `UPDATE_UI_CONFIG_REQUEST` (0x8009),
  `AUDIO_UNDERFLOW` (0x800B), `ACTION_TAKEN` (0x800C),
  `OVERLAY_PARAMETERS` (0x800D), `OVERLAY_START` (0x800E), `OVERLAY_STOP`
  (0x800F), `UI_CONFIG_REQUEST` (0x8011),
  `UPDATE_HU_UI_CONFIG_RESPONSE` (0x8012), `MEDIA_STATS` (0x8013),
  `MEDIA_OPTIONS` (0x8014), and `CRITICAL_UI_NOTIFICATION` (0x8015), while
  0x8010 remains unnamed/reserved.
- Added or completed generated surfaces are
  `AVChannelMediaOptions` with its exact neutral 13-field inventory (nine
  ping-configuration fields, three booleans, and one uint32 field);
  `CriticalUiNotification.focus` / `CriticalUiFocus`;
  `IntegratedOverlayStartNotification.display_session_id` and empty
  `IntegratedOverlayStopNotification`; `UpdateUiConfigRequest.config`;
  `CarIntentMessage.metadata`; `ChannelDescriptor.car_local_media_channel`,
  `.buffered_media_channel`, and `.car_intent_channel` at tags 16-18;
  `BufferedMediaSinkMessage` plus `BufferedMediaState`; and
  `CarLocalMediaPlaybackState.CAR_LOCAL_PLAYBACK_UNKNOWN_5`.
- `UiConfigMessages`, `CarControlMessages`, the two VideoFocus messages, and
  `InputChannelConfig.display_id` received direction/identity/documentation
  synchronization without an additional wire-breaking generated-API rename.

Status:
- Release verification is closed on static evidence. The canonical matcher
  pair remains intentionally verify-only; the ignored Task 14 rerun is
  377 canonical messages / 114 canonical enums against 1,957 APK messages /
  134 APK enums, with 178 resolved matches (39 high / 139 medium), 135
  dispatch observations, 13 unique enum domains, zero dispatch-schema or
  direct-child conflicts, one explicitly unresolved `BluetoothChannel`
  constraint-conflict status, and one already-known resolved parent/child
  `VideoConfig` schema difference. The committed matcher pair remains the
  frozen reviewed release artifact.
- Runtime-confirmed count remains zero. CarLocalMedia state 5, CarIntent raw
  ID/response, BufferedMedia IDs 1-3/outbound behavior, multi-display
  concurrency, and all six runtime probes remain deferred or
  runtime-unverified exactly as published.
- Downstream Prodigy handoff:
  `analysis/reports/multi-display/prodigy-maintainer-handoff.md`.

Next Steps:
1. Integrate the published display/session identities in Prodigy using
   `analysis/reports/multi-display/prodigy-maintainer-handoff.md`.
2. When a target 17.3 device and validated Frida environment are available,
   run the six focused capture probes and promote only directly observed rows.
3. Preserve the conservative committed matcher pair until any fresh delta is
   reviewed row-by-row against direct message/field evidence.

Verification:
- Worktree preflight -> linked worktree
  `/mnt/e/claude/personal/github/open-android-auto-clean/.worktrees/android-auto-17.3-release`,
  branch `dev/android-auto-17.3-release`, clean expected HEAD `0812713`.
- `protoc --proto_path=. --descriptor_set_out=/tmp/oaa-17-3-release/all.pb
  $(find oaa -name '*.proto' -print | sort)` plus `test -s` -> 247/247 protos,
  105,152-byte descriptor set.
- Initial task-venv pytest invocation -> collection stopped with two
  `ModuleNotFoundError: google` errors, confirming the documented environment
  split; no tests ran. The venv has pytest 9.1.1 but no protobuf runtime.
- Expanded pytest command covering every Task 14 directory plus
  `test_audit_yaml_tier_consistency.py` and all promotion-walker tests, using
  task-venv pytest with validated `/usr/lib/python3/dist-packages` protobuf
  4.21.12 on `PYTHONPATH` -> 736 passed, 3 protobuf deprecation warnings.
- Durable matcher command to ignored
  `analysis/aa_apk_17.3.662804_apkm/validation/17-3-schema-match-release.{json,md}`
  -> PASS; fresh counts are 178 resolved (39 high / 139 medium), 135 dispatch
  observations, zero dispatch-schema conflicts, zero direct-child conflicts,
  one unresolved `BluetoothChannel` constraint-conflict status, and one
  resolved parent/child `VideoConfig` schema difference. Relative to the
  frozen committed matcher: canonical inventory +1 message / +2 enums,
  resolved +3 / medium +3, dispatch observations +6; the committed pair was
  not rewritten.
- Initial five baseline validations -> RED at 11 / 111 / 75 / 75 / 111
  diffs, while every mapped proto frame still decoded. Root cause was stale
  normalized identity/enum rendering from five baselines introduced at
  `f494172`, not a capture-byte change.
- Independent `/tmp` candidate regeneration, read-only git provenance, and the
  closed allowlist gate -> exactly 383 issues in nine groups
  (`sensor_type` 110, AdditionalVideoConfig 72, navigation step distance 72,
  SensorRequest 47, input binding 36, AV display 24, input keycodes 16,
  navigation type 5, Bluetooth status 1); no unclassified signature; capture
  hashes 5/5 unchanged; old/current record counts identical.
- Mechanical five-file `--bless --reason` plus candidate `cmp` -> all five
  tracked baselines byte-identical to independent candidates. Final five
  baseline validations -> PASS; decoded mapped-proto counts 516/516,
  3107/3107, 2098/2098, 2521/2521, and 3107/3107.
- Manifest checks -> 66/66 rows have stable shape, 66/66 commands parse under
  `bash -n`, and 66/66 semantic commands pass. Original dossier traceability
  remains 59/59 with zero symmetric difference/duplicates, plus seven unique
  Task 14 baseline extensions; no accepted/pending manifest status remains.
- Fixed-time coverage regeneration -> JSON/Markdown byte-identical; 168
  sidecars / 247 protos / 68%, 23 Bronze / 118 Silver / 14 Gold / 0 Platinum,
  13 Retracted / 0 Superseded / 79 missing / 0 pending.
- Promotion-walker dry-run -> all four JSON/Markdown artifacts byte-identical;
  34 service-binding-only observations, 3 out-of-SDP skips, 6 retractions, 0
  promotions, 0 pending mutations, 43 total verdicts.
- Architecture walker -> 0 modified / 14 skipped; cross-link dry-run -> five
  no-ops. Committed matcher JSON/Markdown and the runtime matrix each match
  `HEAD` byte-for-byte.
- Final open/stale/reference, Markdown link/table, exact tracked-scope,
  `git diff --check`, cached diff, commit, and clean-worktree checks are
  recorded in the Task 14 ignored report and release commit.

## 2026-07-25 — Analysis test-suite recovery design

Date / Session: 2026-07-25 / analysis-test-suite-recovery-design

What Changed:
- Added
  `docs/superpowers/specs/2026-07-25-analysis-test-suite-recovery-design.md`
  with the approved repair-in-place design for the repository-wide analysis
  test contract
- Classified the fresh aggregate baseline into six exact root-cause groups:
  226 confidence-related failures, 9 protobuf-runtime failures, 2 ignored-APK
  database dependencies, 2 grouping-contract failures, 1 stale Platinum
  example, and 1 cross-version documentation gap
- Updated `docs/roadmap-current.md` so aggregate-suite recovery precedes the
  Android Auto 17.3 analysis-to-main merge

Why:
- The scoped 17.3 release gate is green, but the aggregate `analysis/tools`
  collection reported 1,484 passed, 241 failed, and 1 skipped
- Merging while the broader repository gate is ambiguous would preserve stale
  confidence mirrors, environment-specific decoder failures, and untracked
  documentation gaps

Status:
- Design approved; implementation has not started
- `dev/android-auto-17.3-analysis` remains unmerged at `231f932`
- The design forbids proto wire/semantic changes and requires descriptor
  equivalence for any generated confidence-comment synchronization
- A requested read-only Opus review produced no usable verdict: one job stalled
  and bounded retries exhausted their turn limits; no advisor changed files

Next Steps:
1. Review the committed design spec and approve any final corrections
2. Create the executable implementation plan using the writing-plans workflow
3. Implement with test-first failure slices, then run the aggregate and 17.3
   release gates before merging to `main`

Verification:
- `test -f docs/superpowers/specs/2026-07-25-analysis-test-suite-recovery-design.md`
  -> design spec present
- Design marker scan for the six failure groups, descriptor-equivalence gate,
  ignored-asset boundary, implementation order, and stop conditions -> all
  required sections present
- Roadmap path/reference scan -> aggregate-suite recovery is the first `Now`
  item and names the existing analysis branch
- `git diff --check` -> success

## 2026-07-25 — Analysis test-suite recovery implementation

Date / Session: 2026-07-25 / analysis-test-suite-recovery

What Changed:
- Added the root `Makefile` verification contract, pinned test dependency
  manifest, pytest integration marker, and contributor-facing verification
  commands so one `make verify` boundary covers active proto compilation, the
  aggregate maintained tests, and generated annotation drift
- Added a shared protobuf dynamic-message compatibility helper and routed the
  stream validator and Volkswagen SDP decoder through it for protobuf 4.21 and
  current runtimes
- Added check/repair rendering for generated confidence annotations,
  synchronized the active proto comment mirrors from canonical audit sidecars,
  and proved the repair preserved descriptor bytes
- Separated ignored APK-index snapshot checks from fixture-backed unit
  coverage, aligned the current multi-message grouping and immutable Platinum
  fixture contracts, and published the four missing cross-version category
  tables for `carintent`, `mediabrowser`, `mic`, and `verification`
- Added `.github/workflows/verify.yml`, using `actions/checkout@v7`,
  `actions/setup-python@v7`, Python 3.11, `protobuf-compiler`, and the same
  authoritative `make PYTHON=python verify` boundary proven locally

Why:
- The aggregate analysis suite had six classified debt buckets—confidence
  mirrors and policy assumptions, protobuf runtime compatibility, ignored APK
  database dependencies, grouping expectations, a stale Platinum example, and
  missing cross-version documentation—and could not gate the analysis-to-main
  merge

Status:
- Local implementation is green: the aggregate gate reports exactly 1,807
  passed and 3 skipped; the three skips are all caused by absent ignored
  APK-index SQLite snapshots
- The explicit `apk_index_integration` selection reports 3 skipped and 1,807
  deselected. The matcher and live-promotion snapshots both report `missing
  ignored APK-index SQLite snapshot(s): 15.9, 16.1, 16.4`; the canonical-build
  lookup reports `missing ignored APK-index SQLite snapshot: Android Auto
  16.4.661014`
- All three aggregate skips now carry the `apk_index_integration` marker and
  report their exact missing ignored assets
- The historical release selection reports exactly 736 passed; all 247 active
  protos compile; annotation check reports 247 files and `Changed: 0`; and the
  retained 105,152-byte pre/post annotation descriptor sets are byte-identical
- Recovery remains the first `Now` item until GitHub Actions passes and the
  integration branch is merged; no roadmap priority or sequencing changed

Next Steps:
1. Open and review the integration pull request
2. Merge to `main` only after the new Verify GitHub Actions job passes
3. Delete the merged analysis branch after integration is confirmed

Verification:
- `make PYTHON=.venv/bin/python verify` before workflow creation -> exit 0;
  1,807 passed, 3 skipped in 50.42s; annotation totals were 247 files and
  `Changed: 0`
- `make PYTHON=.venv/bin/python test-release` -> exit 0; exactly 736 passed in
  29.39s
- `make PYTHON=.venv/bin/python proto-check` -> exit 0 with its intentionally
  silent descriptor compilation; `find oaa -type f -name '*.proto' -print |
  sort | wc -l` -> 247 active protos
- `descriptor_dir="$(cat /tmp/oaa-annotation-descriptor-dir)"; cmp
  "$descriptor_dir/before.pb" "$descriptor_dir/after.pb"` -> exit 0; both
  retained descriptors are 105,152 bytes
- `make PYTHON=.venv/bin/python test-integration` after the integration-inventory
  correction -> exit 0; 3 skipped and 1,807 deselected in 10.25s
- `PYTHONPATH=. .venv/bin/python -m pytest -q -rs -m
  apk_index_integration analysis/tools` after the correction -> exit 0; 3
  skipped and 1,807 deselected in 10.31s, with all exact missing-snapshot
  reasons recorded above
- `PYTHONPATH=. .venv/bin/python -m analysis.tools.seed_import.annotate
  --check $(find oaa -mindepth 1 -maxdepth 1 -type d -print | sort)` -> exit 0;
  247 files checked and `Changed: 0`
- Pre-workflow `git diff --check` and `git status --short` -> exit 0 and clean
  output, respectively
- `.venv/bin/python` YAML parse/assertion from the Task 8 brief -> exit 0 and
  printed `.github/workflows/verify.yml`; the final workflow step is exactly
  `make PYTHON=python verify`
- `make PYTHON=.venv/bin/python verify` after workflow creation -> exit 0;
  1,807 passed, 3 skipped in 50.20s; annotation totals were 247 files and
  `Changed: 0`
- Post-workflow `git diff --check` -> exit 0

Fix Round 1:
- Root cause: the APK-index integration inventory omitted
  `analysis/tools/cross_version/tests/test_promote.py::test_live_promotion_snapshot`,
  so marker selection collected no test from that file and its default-suite
  skip used generic text
- Added the `apk_index_integration` marker and derived a sorted missing-version
  list before comparison without changing the snapshot assertions or behavior
  when all indexes exist
- RED: `PYTHONPATH=. .venv/bin/python -m pytest --collect-only -q -m
  apk_index_integration analysis/tools/cross_version/tests/test_promote.py` ->
  exit 5; no tests collected and 16 deselected in 1.10s
- GREEN collection: the same command -> exit 0; selected
  `test_live_promotion_snapshot`, with 1/16 collected and 15 deselected in
  1.13s
- GREEN execution: `PYTHONPATH=. .venv/bin/python -m pytest -q -rs -m
  apk_index_integration analysis/tools/cross_version/tests/test_promote.py` ->
  exit 0; 1 skipped and 15 deselected in 1.21s; exact reason `missing ignored
  APK-index SQLite snapshot(s): 15.9, 16.1, 16.4`
- Fresh `make PYTHON=.venv/bin/python verify` -> exit 0; 1,807 passed and 3
  skipped in 50.46s; annotation totals were 247 files and `Changed: 0`
- Fresh `make PYTHON=.venv/bin/python test-integration` -> exit 0; 3 skipped
  and 1,807 deselected in 10.25s
- Fresh `make PYTHON=.venv/bin/python test-release` -> exit 0; 736 passed in
  29.44s

Final Review Fix Wave:
- What changed: added a repository regression that rejects every non-unverified
  `confidence:` label in a proto without an audit sidecar; normalized or
  removed 12 unsupported manual label occurrences across the 11 affected
  no-sidecar protos; enabled pytest skip summaries on both authoritative
  aggregate/integration Make targets; replaced evidence-derived composite
  discovery with an explicit 20-proto inventory and exact-token evidence
  matching; and isolated the live 16.4 matcher test's copied mapping input,
  generated mapping, and candidate report under `tmp_path`
- Why: the final whole-branch review found four false-green/data-safety gaps:
  legacy labels escaped the canonical renderer, Make hid the evidence-boundary
  reasons, substring matching and evidence-derived inventory could hide lost
  grouping coverage, and an asset-rich verification run could overwrite two
  tracked matcher artifacts
- Status: all scoped fixes and repository gates are green. The aggregate gate
  reports 1,810 passed and 3 expected APK-index skips; release selection reports
  736 passed; annotation rendering reports 247 files and `Changed: 0`; all three
  integration skip entries print their exact reasons. No proto schema, audit
  YAML, tier policy, evidence, dist workflow, or production matcher behavior
  changed
- Next steps: (1) run the scoped final re-review, (2) open the integration pull
  request if that review is clean, and (3) merge only after GitHub Actions passes
- RED annotation policy: `PYTHONPATH=. .venv/bin/python -m pytest -q
  analysis/tools/seed_import/tests/test_proto_annotations_match_sidecars.py -k
  without_sidecars` -> 1 failed / 247 deselected and listed all 12 unsupported
  labels across 11 no-sidecar protos
- GREEN annotation policy: the same focused selection -> 1 passed / 247
  deselected; the complete annotation/grouping slice -> 273 passed
- RED Make output: `make PYTHON=.venv/bin/python test-integration` followed by
  a missing-reason scan -> pytest reported 3 skipped / 1,808 deselected but the
  scan found zero exact missing-snapshot reason lines
- GREEN Make output: the final authoritative target -> 3 skipped / 1,810
  deselected and exactly three printed reason lines: two
  `missing ignored APK-index SQLite snapshot(s): 15.9, 16.1, 16.4` entries and
  one `missing ignored APK-index SQLite snapshot: Android Auto 16.4.661014`
- RED grouping: the exact-token regression reported both `CarControl` and
  `CarControlGroup` for evidence containing only `CarControlGroup`; the lost-
  evidence composite fixture disappeared from the old evidence-derived
  inventory
- GREEN grouping: `PYTHONPATH=. .venv/bin/python -m pytest -q
  analysis/tools/seed_import/tests/test_seed_import_grouping.py` -> 25 passed;
  the 20-entry manifest remains stable independently of evidence, and the
  synthetic one-message-evidence composite is inventoried and rejected
- RED matcher isolation: a focused boundary assertion proved the imported
  `MAPPING_YAML` and `CANDIDATES_MD` paths resolved outside a temporary
  directory before monkeypatching
- GREEN matcher isolation: the marked snapshot test skips before copying or
  importing matcher work when indexes are absent; its asset-present branch now
  reads a copied temp input, writes two distinct temp outputs, asserts them,
  retains every matcher-result assertion, and asserts tracked bytes unchanged.
  The local skip run left tracked hashes at
  `04144b9c72afdbdc8b3235ab1c901a47d33ce01889f649fce40bfd156dc2e784`
  (mapping) and
  `997e754385542930fa5c1ba303ff8774865045df341931c00655f4a486d5a4ad`
  (report)
- Final `make PYTHON=.venv/bin/python verify` -> exit 0; 1,810 passed and 3
  expected skips in 47.75s; annotation totals were 247 files, 168 with audit,
  79 without audit, and `Changed: 0`
- Final `make PYTHON=.venv/bin/python test-release` -> exit 0; 736 passed in
  28.36s
- Final `make PYTHON=.venv/bin/python test-integration` plus exact reason-count
  assertion -> exit 0; 3 skipped / 1,810 deselected in 8.96s and three reason
  lines printed
- Final standalone annotation check -> exit 0; 247 files and `Changed: 0`
- Final descriptor comparison -> 247 protos; pre/post files are both 105,152
  bytes, byte-identical, SHA-256
  `50ebb5948d14e543e9d8d24c3d9f61ed57fd4cd76be2593627e8a64bcf38de59`
- Final `git diff --check` -> exit 0

## 2026-07-25 — Android Auto 17.3 publication readiness

What changed:
- Updated `docs/roadmap-current.md` to mark the aggregate analysis verification
  recovery and final Android Auto 17.3 release gate complete
- Replaced the obsolete pending-gate next step with post-merge issue triage and
  investigation, as requested for the next repository work phase

Why:
- The roadmap still described freshly verified work as pending immediately
  before publication to `main`

Status:
- The reviewed publication branch is ready for a pull request to `main`
- No protocol schema, wire descriptor, analysis behavior, or test selection
  changed in this documentation-only update

Next steps:
1. Open the pull request to `main`
2. Merge only after GitHub Actions reports all required checks successful
3. Triage and investigate the repository's open issues against merged `main`

Verification:
- `rg -n "Run Task 14|Recover the aggregate" docs/roadmap-current.md` -> no
  stale pending-gate references
- `git diff --check` -> exit 0

## 2026-07-25 — Fix Verify workflow dependency-cache discovery

What changed:
- Configured `actions/setup-python` with
  `cache-dependency-path: requirements-test.txt`

Why:
- PR #11's push and pull-request runs both failed during Python setup because
  pip caching searched only for the default `requirements.txt` or
  `pyproject.toml`; this repository intentionally keeps its clean-checkout test
  dependencies in `requirements-test.txt`

Status:
- The focused workflow regression and the full local repository gate pass
- The fix is ready for GitHub's clean-runner verification before merge

Next steps:
1. Push the focused workflow fix to PR #11
2. Wait for the replacement GitHub Actions checks to pass
3. Merge the pull request to `main` and delete the merged head branch

Verification:
- RED inline workflow contract check -> exit 1 with `missing setup-python cache
  manifest: cache-dependency-path: requirements-test.txt`
- GREEN inline workflow contract check -> exit 0
- `make PYTHON=.venv/bin/python verify` -> exit 0; 1,810 passed, 3 expected
  APK-index integration skips in 49.28s; all 247 protos compiled; annotation
  check reported 247 files and `Changed: 0`
- `git diff --check` -> exit 0

## 2026-07-25 — Fix issue #8 AV codec enum identity

What changed:
- Changed field 1 of `AVChannel` and `AVInputChannel` from
  `AVStreamType.Enum` to `MediaCodecType.Enum` without changing tag,
  cardinality, package, or wire encoding
- Added a compiled-descriptor regression covering both messages
- Added Android Auto 17.3 semantic validator traces to both audit sidecars
  while retaining `AVInputChannel` at policy-derived Silver confidence
- Re-blessed and revalidated the five tracked non-media baselines whose
  `stream_type` enum labels changed

Why:
- Android Auto uses the MediaCodecType validator for both fields. The old type
  appeared functional only for PCM=1 and H264=3 because those values overlap
  with AVStreamType, while valid codec values 2 and 4-7 had no symbolic type

Status:
- The focused regression, changed-proto compilation, audit policy checks, and
  full repository verification pass
- Issue #10 remains a separate investigation into vehicle-local selection
  between projected CLUSTER video and semantic turn guidance

Next steps:
1. Review and integrate the focused issue #8 branch
2. Report the verified fix on GitHub issue #8 after integration
3. Continue issue #10 with the dual-feed hypothesis before Maps APK acquisition

Verification:
- RED descriptor contract -> 2 failed; both fields resolved to
  `oaa.proto.enums.AVStreamType.Enum`
- GREEN descriptor contract -> 2 passed
- `protoc --proto_path=. --cpp_out="$issue8_cpp_dir"
  oaa/av/AVChannelData.proto oaa/av/AVInputChannelData.proto` -> exit 0 using
  task-scoped temporary output
- Audit schema, tier, and annotation policy slice -> 803 passed
- All five tracked non-media captures -> refreshed with an explicit issue #8
  reason, then validated with no baseline diffs
- `make PYTHON=.venv/bin/python verify` -> exit 0; 1,812 passed, 3 expected
  APK-index integration skips; all 247 protos compiled; annotation check
  reported `Changed: 0`
- `git diff --check` -> exit 0

## 2026-07-25 — Issue #10 runtime CLUSTER policy trace

What changed:
- Added an Android Auto 17.3 source trace covering live service-discovery
  updates, CLUSTER power policy, geometry, and turn-card display features
- Corrected the protocol reference to keep `session_configuration` value 16
  distinct from `AdditionalVideoConfig.UIElement` value 5
- Documented that AA 17.3 gates `hidden_ui_elements` on the GAL version the HU
  requested, not the separately negotiated result; the captured Prodigy
  session requested 1.1 and negotiated 1.7
- Extended the affected audit sidecars with exact 17.3 consumer anchors

Why:
- Issue #10 needs an evidence-backed answer about whether Prodigy can replace
  CLUSTER geometry live and control projected map-versus-turn-card behavior
- Prodigy may need to request GAL 4.3 through the supported maximum 6.1 before
  the phone will consume `hidden_ui_elements` and `hasClusterTurnCard`

Status:
- No field tag, type, cardinality, package, direction, or message ID changed;
  generated descriptors remain byte-identical
- The source branch completed both allowed Opus review passes. All supported
  blockers and majors were corrected; one nonblocking resize/OEM-version
  research item is deferred
- The issue-only publication branch excludes three unrelated local workflow
  commits that are not present on `origin/main`

Next steps:
1. Publish and merge the issue #10 PR
2. Post the conclusions to issue #10, including the Prodigy 1.1 request and
   the need to assess a safe requested-version upgrade
3. Inspect Prodigy's higher-version protocol obligations before changing its
   VersionRequest

Verification:
- Pre-publication source branch `make verify` -> exit 0; 1,812 passed, 3
  expected APK-index snapshot skips; all 247 protos compiled; annotation check
  reported `Changed: 0`
- Targeted `protoc`, base/current descriptor comparison, audit YAML parse, and
  `git diff --check` -> exit 0
- Publication branch patch comparison against the reviewed source branch ->
  identical outside this handoff entry
- Publication branch `make verify PYTHON=/tmp/tmp.MpdHrVDMeU/bin/python` ->
  exit 0; 1,812 passed, 3 expected skips; all 247 protos compiled; annotation
  check reported `Changed: 0`

## 2026-07-26 — Auxiliary display connection-time selector

What changed:
- Added `KEYCODE_NAVIGATION = 65538` to the Android keycode enum
- Documented AVChannel field 8 as the connection-time AUXILIARY selector:
  65538 selects navigation and 65544 selects turn-card content
- Added the complete Android Auto 17.3 source chain from descriptor parsing
  through AUXILIARY provider selection
- Corrected the display-routing guide while preserving the existing GAL 4.3,
  shared bit-16, runtime-update, and CLUSTER-policy findings

Why:
- The previous documentation incorrectly called field 8 dead and left the
  source of AUXILIARY content assignment unresolved
- A fresh 17.3 trace proves head-unit control of initial AUXILIARY content but
  does not prove a live content-switch command or CLUSTER service control

Status:
- UNKNOWN parses but cannot produce a usable AUXILIARY root component
- Other recognized Android keycodes can fail `CarDisplay` construction for any
  display type; CLUSTER ignores field 8 when selecting its activity service
- AUXILIARY is documented as an additional secondary surface, not inherently
  a passenger display

Next steps:
1. Capture a runtime AUXILIARY session for each supported selector value
2. Verify whether reconnecting with a changed descriptor is sufficient for a
   practical head-unit mode toggle

Verification:
- Audit schema and tier tests -> 555 passed
- Focused AVChannel descriptor compilation -> exit 0
- `make verify PYTHON=/tmp/oaa-salvage-verify-2rikKu/bin/python` -> exit 0;
  1,812 passed, 3 expected APK-index skips; all 247 protos compiled;
  annotation check reported `Changed: 0`
- `git diff --check` -> exit 0

## 2026-07-26 — Integrated-overlay schema and stale tombstones

What changed:
- Added the missing 0x800D `IntegratedOverlayParametersNotification` schema:
  repeated options containing content type, signed Rect bounds, and corner radius
- Added aligned Android Auto 16.4/17.3 audit evidence from the concrete builder
  and Phone-to-HU send paths
- Corrected the remaining `ActionTakenNotification` tombstones from 0x800D to
  0x800C and linked the retracted MediaStatusList note to the canonical schema

Why:
- Current `main` already contains the broad 17.3 video direction corrections,
  but it intentionally left the nested overlay payload unpublished and retained
  a few stale historical references
- The old research branch's schema shape was useful, but its original 16.4
  provenance was inconsistent; the sidecar now cites the canonical retained
  16.4.661014 artifact and exact versioned classes

Status:
- The nested wire graph is structurally consistent in 16.4 and 17.3
- Content-type values, coordinate space, corner-radius units, and runtime
  delivery remain unresolved
- No already-merged direction, channel-ID, codec, GAL 4.3, or bit-16 conclusion
  was replayed or changed

Next steps:
1. Capture a real 0x800D exchange and correlate its values with rendered UI
2. Resolve corner-radius units from runtime evidence or a public API contract

Verification:
- Audit schema and tier tests -> 558 passed
- Focused overlay descriptor compilation -> exit 0
- `make verify PYTHON=/tmp/oaa-salvage-verify-2rikKu/bin/python` -> exit 0;
  1,816 passed, 3 expected APK-index skips; all 248 protos compiled;
  annotation check reported `Changed: 0`
- `git diff --check` -> exit 0

## 2026-07-26 — PR #17 semantic and provenance remediation

What changed:
- Renamed field 1 from `overlay_type` to `content_type` and field 3 from
  `scale` to `corner_radius`; renamed the nested wrapper to
  `IntegratedOverlayCornerRadius` without changing tags or wire types
- Replaced the noncanonical 16.4.661034 class mapping with the retained
  16.4.661014 artifact and its `wqb`/`wry`/`wrx`/`wrz` builder graph
- Added manifest and DEX hashes plus exact 16.4/17.3 Parcelable and send anchors

Why:
- Both GMS `OverlayParameters` Parcelables identify the values as
  `contentType`, `bounds`, and `cornerRadius`; treating the float as scale could
  cause a head unit to apply the value incorrectly
- The first PR draft cited a different 16.4 build than the canonical retained
  research artifact

Status:
- Both blocking review findings are addressed in one bounded remediation
- Content-type numeric values, coordinate space, radius units, and runtime
  delivery remain unresolved without weakening the verified wire schema

Next steps:
1. Run the single permitted remediation review after CI is green
2. Capture a real 0x800D exchange to resolve the remaining semantic values

Verification:
- Pre/post descriptor shape comparison -> field numbers, labels, scalar/message
  types, and nested-message positions unchanged
- Audit schema and tier tests -> 558 passed
- `make verify PYTHON=/tmp/oaa-salvage-verify-2rikKu/bin/python` -> exit 0;
  1,816 passed, 3 expected APK-index skips; all 248 protos compiled;
  annotation check reported `Changed: 0`
- `git diff --check` -> exit 0

## 2026-07-26 — Audit GAL feature gates above 4.3

What changed:
- Added a static Android Auto 17.3 audit of requested-version gates from GAL
  4.3 through the supported response ceiling of 6.1
- Recorded the associated HU obligations for display policy, phone-key UX,
  ackless audio, extended AV start indications, MediaOptions,
  VehicleEnergyForecast, and conditional H.265/video paths
- Corrected the central version-negotiation and protocol cross-reference docs
  from the stale 6.0 ceiling to the 17.3 behavior: response 1.7 through a 1.7
  request, otherwise 6.1, while the raw request remains the feature selector

Why:
- Prodigy needs GAL 4.3 for `hidden_ui_elements` and `hasClusterTurnCard`, but
  requesting the maximum would opt it into unrelated behavior it may not yet
  implement
- At the start of the audit, the neighboring `open-android-auto` checkout was
  69 commits behind `origin/main` and obscured by filesystem-mode changes, so
  the initial report was intentionally saved in `open-android-auto-clean`

Status:
- The evidence supports requesting exactly GAL 4.3 for the first cluster
  experiment; 5.0, 5.1, and 6.0 should be separate compatibility increments
- No explicit feature branch at exactly 6.1 was found in the Android Auto 17.3
  source tree; 6.1 is the maximum response
- The audit was committed locally as `5f7530e` before workspace consolidation;
  this handoff is retained while replaying it on current `origin/main`
- Findings are static; a framed runtime capture is still required before a
  higher-version Prodigy path is production-safe

Next steps:
1. Implement and capture an isolated Prodigy request change from 1.1 to 4.3
2. Verify cluster turn-card ownership and check for protocol errors in the
   resulting session
3. Add focused compatibility tests before considering 5.0 or newer

Verification:
- Referenced report, proto, and Android Auto 17.3 source-path existence checks
  -> exit 0
- Threshold/content `rg` checks across the new report and updated reference
  docs -> exit 0
- Stale active-doc claim scan for a 6.0 maximum/negotiation result -> no matches
- `git diff --check` -> exit 0
- Standalone untracked-report whitespace check -> exit 0 after removing two
  Markdown hard-break spaces found by the final gate

## 2026-07-26 — Prepare v1.5 protocol distribution

What changed:
- Audited the complete descriptor delta from `v1.3.1` to current `main` and
  selected `v1.5` from the repository's recorded minor-release policy
- Corrected the consumer README inventory to 248 protos in 20 categories and
  aligned AV start/setup cardinality, direction, GAL 5.0/6.0 start-data notes,
  and AdditionalVideoConfig confidence/semantics with the canonical schemas
- Added the direct Android Auto 17.3 video-start send trace to the
  AVChannelStartIndication audit and refreshed its generated confidence mirrors
- Removed the stale `0x8014` dispatch claim from the nested
  `AVChannelMediaConfig`, clarified the audio/video GAL gate, and documented
  source-API migrations plus confidence/retraction semantics in the README
- Hardened the tag publisher with an all-proto compile gate and mandatory
  README/LICENSE checks; converted main-only README links to stable URLs
- Recorded the minimal tag-generated distribution boundary in the current
  roadmap: `oaa/**/*.proto`, `README.md`, and `LICENSE` only

Why:
- Prodigy temporarily consumed a `main` commit to obtain newer audited schemas;
  the supported boundary is a versioned, minimal `dist` commit
- The release audit found stale consumer-facing counts and documentation but no
  retained field-number change that crosses protobuf wire-type groups

Status:
- The authorized unlimited Opus review found no wire/protocol blocker. Its
  procedural block (uncommitted release-preparation files would not enter a
  tag) is resolved by committing this exact reviewed tree before tagging
- Local release audit and focused release checks are green; the remaining
  external steps are the annotated `v1.5` tag push, workflow completion, and
  remote `dist` payload/SHA verification
- Compatibility is wire-safe for retained tags but not source-API neutral:
  corrected field/message names, requiredness, and descriptor service identities
  require consumers upgrading directly from the `v1.3.1` distribution to
  regenerate bindings and adopt the new generated names
- No speculative GAL schemas were added; unresolved field semantics and all
  runtime-unverified higher-version behavior remain explicitly bounded

Next steps:
1. Commit the reviewed release candidate and push annotated tag `v1.5` at the
   audited `main` commit
2. Wait for the
   publish workflow
3. Verify the exact remote `dist` SHA and hand that immutable commit to Prodigy

Verification:
- Descriptor comparison `v1.3.1` -> candidate -> 245/248 proto files; 0
  retained-tag wire-type incompatibilities, 33 intentional name/type
  corrections, 17 added fields, 9 removed fields, and 14 requiredness
  tightenings
- All-proto C++ generation -> 248/248 protos, 496 generated `.pb.cc`/`.pb.h`
  files, exit 0
- Minimal-dist simulation -> exactly 250 files (248 protos plus README/LICENSE),
  0 forbidden files, and 0 source mismatches
- Release suite -> 741 passed; focused confidence-mirror regression -> 489
  passed; proto descriptor build -> exit 0; annotation check -> 248 files and
  `Changed: 0`
- Clean-clone `make PYTHON=/tmp/tmp.TpcpfZrjQP/bin/python verify` -> 1,816
  passed, 3 expected ignored-APK-index skips; all protos compiled and annotation
  check reported `Changed: 0`
- Optional primary-checkout `make ... test-integration` -> 2 passed / 1 failed:
  the ignored local historical databases produce 72 pass-1 message matches
  against the committed 78-match snapshot; the clean-clone release gate skips
  this asset-dependent integration exactly as designed
- Consumer documentation contract -> 248 protos / 20 categories and all
  cardinality, direction, and AdditionalVideoConfig assertions pass
- Publication contract -> stale `0x8014` claim absent, proto2/proto3 and
  migration notes present, dist links valid, GAL comments aligned, audit date
  current, and publish-time proto/required-file gates present
- Unlimited Opus adversarial review -> no wire/protocol blocker; supported
  consumer-documentation and release-workflow findings applied
- `git diff --check` -> exit 0

## 2026-12-20 — Decoder, capture regression checks and consumer setup

### Changes and rationale

- Fixed control shutdown acknowledgment dispatch, decoded the navigation
  forecast inside its wire wrapper, and derived AV filtering from the published
  payload mappings. Both wire validators now reject missing proto2 required
  fields. The schema validator also uses the negotiated service type.
- Added all five committed capture pairs to pytest. The four converted
  baselines each gained only the AUXILIARY display's field 8 value
  `KEYCODE_NAVIGATION` (65538). The cleanbuild baseline stayed unchanged.
- Ran both link walkers on temporary copies in tests and taught the architecture
  walker to preserve the distribution README link. CI now checks tracked files
  for changes and compiles representative C++ and Python bindings.
- Repaired consumer and contributor instructions, session and navigation
  references, and the repository proto root. Suppressed the generated static
  C++ `descriptor()` accessor on three messages with a field of that name.
  The schema field names, tags, wire types and evidence tiers are unchanged.

### Status and next steps

The clean-copy verification run and all consumer examples passed locally.
AV payloads 0x800B and 0x800C lack published schemas and 0x8010 is reserved.
Three optional integration checks need ignored APK-index databases.

1. Investigate ServiceDiscoveryResponse field 16 using independent evidence
   before assigning a type or meaning. The general capture contains it once.
2. Add live coverage of the forecast wrapper and newer AV messages when
   captures become available. Current coverage of these paths uses synthetic data.

### Verification

- Ran the verification workflow's final three steps in a clean temporary Git
  snapshot with Python 3.12 and protobuf 6.33.6. `make PYTHON=python verify`
  passed 1,852 tests with 3 expected skips, compiled 248 schemas and reported
  zero annotation changes. C++ syntax checks, Python import and
  `git diff --exit-code HEAD --` passed.
- `PYTHONPATH=. pytest analysis/tools/proto_stream_validator/tests -v` passed
  74 tests including all five captures. CLI `--help` and the documented
  active-navigation validation passed. The four affected tool suites also
  passed 92 tests on protobuf 4.21.12 with three runtime deprecation warnings.
- `python -m analysis.tools.proto_schema_validator.run --layers 2 --db /tmp/unused.db --capture analysis/captures/non_media/general.converted.jsonl`
  decoded 3,107 frames with zero failures and the field 16 warning above.
  Layer 2 does not read the required database argument.
- `protoc --proto_path=. --cpp_out=<temporary-directory> oaa/control/InputModelData.proto oaa/control/ServiceDiscoveryUpdateMessage.proto`
  passed. Ran the README C++, Python, Go and CMake examples in a 250-file
  distribution copy. Both Go packages compiled and CMake built the full
  `aa_proto` static library with protoc 3.21.12.
- Local Markdown link and code fence checks and `git diff --check` passed.
