# Roadmap (Current)

## v1.0 Milestone — Complete (2026-03-04)

- APK v16.1 and v16.2 protobuf catalogs finalized with reproducible indexing workflow.
- GAL gap coverage complete — all 14 channel handler types have proto definitions and documentation.
- GAL proto verification complete — 194 Gold protos across all 14 channels, 29 retractions, 75 schema fixes.
- SDP proto verification complete — 112 Gold protos, full ChannelDescriptor tree verified.
- 234 `.proto` files across 17 categories in the `oaa/` tree.
- Non-media capture-based protobuf regression validation (`proto_stream_validator`) operational with locked baselines.
- Cross-version comparison tooling (v16.1 vs v16.2) built and producing diff reports.
- Channel documentation written for all major channels (`docs/channels/`).
- Session lifecycle interaction specs completed (`docs/interactions/`).
- Wire capture TLS decryption pipeline working (Frida-based master secret extraction).
- Verification framework with confidence tiers and audit trail (`docs/verification/`).

## v1.5 Protocol Distribution (2026-07-26)

- The `v1.5` tag publishes the reviewed Android Auto 17.3 protocol reference
  through the tag-triggered `dist` workflow.
- The consumer snapshot is limited to 248 `oaa/**/*.proto` files, `README.md`,
  and `LICENSE`; research, audit, planning, and analysis material remains on
  `main` only.
- The release includes corrected display identities and AV message IDs,
  multi-display and blended-UI schemas, MediaOptions, modern service markers,
  and the evidence-bounded integrated-overlay payload.

## Now

- Keep the five committed non-media captures in the default verification run.
  Review decoded field changes before updating baselines. Validate new dispatch
  mappings against compiled schemas and keep unsupported AV payloads excluded.

- Issue #8's AV codec enum identity is corrected in both `AVChannel` and
  `AVInputChannel`, with Android Auto 17.3 validator evidence and a compiled-
  descriptor regression contract.
- Publish the reviewed Android Auto 17.3 analysis and recovered aggregate
  `analysis/tools` verification contract to `main`. The clean-checkout gate is
  authoritative and green: ignored APK-index assets are isolated behind an
  explicit integration marker, generated confidence comments match canonical
  audit sidecars, and protobuf 4.21 compatibility is restored.
- Android Auto 17.3 Task 13 evidence-policy reconciliation is complete:
  confidence tiers now derive from one executable policy, MATCH-08-only SDP
  bindings remain central-report evidence rather than message promotions, and
  audits, OEM reports, coverage, and video documentation share that boundary.
- Consolidate remaining session-specific notes into permanent docs.
- Android Auto 17.3 static schema-matching baseline operational: 175 mappings resolved without a live session, including 39 dispatch-backed and 73 graph-resolved mappings, plus 13 unique enum-domain mappings. Every graph-resolved row now records its exact parent/field evidence.
- Six residual conflict families have exact 16.2 → 16.4 → 17.3 class lineages; five unrelated proto files (49 messages and 6 enums) are excluded from the active graph after call sites tied them to Surveys, GoogleAuth, or radio metadata.
- The capture-backed `WifiSecurityResponse` is reduced to fields 1-5; removing its false radio-metadata extension unlocked `RadioSongMetadata -> xla` as a unique structural mapping.
- Trusted-parent propagation recovered 24 additional identities and the 17.3 blended-UI subtree (`xml`/`xfi`/`xgs`/`xir`/`xlh`); the only remaining trusted-parent schema delta is `VideoConfig` field 7, which disappeared in 17.3 but remains in the proto for 16.x compatibility.
- Android Auto 17.3 multi-display analysis now has a durable local APK/JADX
  provenance chain and source-level confirmation of per-display IDs, surfaces,
  video endpoints, focus state, and input binding; findings are preserved in
  `analysis/reports/multi-display/android-auto-17.3.md`.

## Next

- Have downstream consumers pin the exact `v1.5` `dist` commit while keeping
  GAL 4.3, 5.0, 5.1, and 6.0 compatibility rollouts as separate changes.
- Investigate issue #10's Chevrolet cluster-view evidence by testing whether
  CLUSTER video and semantic navigation guidance are simultaneous feeds selected
  locally by the vehicle before acquiring a matching Google Maps APK.
- Do not reopen the reconciled Task 13 evidence boundaries without new direct
  message/field evidence.
- Reconstruct any real protocol-facing capability or connection schemas only from trusted service/channel parents or wire evidence; do not reuse the retracted bundled-library names.
- Trace the remaining 149 structural collisions from cross-version parents or semantic call sites; do not promote globally unique local shapes without contextual evidence.
- Add verifier recovery for enum multiplexers whose switch bodies JADX could not decompile.
- Expand wire capture coverage to underexplored channels (car control, radio, phone).
- VideoConfigData field 11: confirm UiConfig sub-message structure via wire capture.
- Improve evidence coverage for proto definitions — promote Bronze→Silver where wire capture data exists.
- Capture a live MAIN + CLUSTER + AUXILIARY session to confirm concurrent channel
  IDs, AV handshakes, media streams, and independent focus behavior against the
  17.3 static display model.

## Later

- Protocol change tracking for catalog-level semantic updates across future Android Auto versions.
- Automated stale path/reference detection in docs.
- Community contribution workflow for new implementations and proto discoveries.

## Focus Guardrails

- This repo is not an app runtime project; avoid UI/runtime feature work here.
- Prioritize protocol definitions, protocol docs, and analysis tooling only.
- Defer cross-repo product planning to the primary application repository.

Last Updated: 2026-12-20
