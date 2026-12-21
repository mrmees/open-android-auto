# Contributing

Contributions to expand and improve these protocol buffer definitions are welcome. This document covers the conventions used in the repository.

## Adding New Messages

1. Identify the correct category directory under `oaa/`. See the [README](README.md) for category descriptions.
2. Create your `.proto` file with the appropriate naming convention (see below).
3. Use the correct package namespace based on file type.
4. Add inline comments documenting observed field values and behavior.
5. Create a matching `.audit.yaml` sidecar (see [Verification Framework](#verification-framework) below).
6. Ensure the file compiles cleanly: `protoc --proto_path=. --cpp_out=/tmp oaa/<category>/YourFile.proto`

## File Naming

Files follow a suffix convention that determines their package:

| Suffix | Package | Example |
|--------|---------|---------|
| `*Message.proto` | `oaa.proto.messages` | `PingRequestMessage.proto` |
| `*Data.proto` | `oaa.proto.data` | `VideoConfigData.proto` |
| `*Enum.proto` | `oaa.proto.enums` | `StatusEnum.proto` |
| `*IdsEnum.proto` | `oaa.proto.ids` | `ControlMessageIdsEnum.proto` |

## Import Conventions

Use the `oaa/<category>/File.proto` import path:

```protobuf
import "oaa/common/StatusEnum.proto";
import "oaa/video/VideoConfigData.proto";
```

Do not use relative paths. The proto root is the repository root.

## Package Declarations

Use the suffix convention for new files. For existing files, follow the declared package, including audited exceptions.

```protobuf
syntax = "proto2";

package oaa.proto.messages;

message MyNewRequest {
    // fields
}
```

## Documenting Fields

Inline comments are the primary documentation method. Include:

- **Observed values** from live captures or APK analysis
- **Behavioral notes** (what happens if a field is missing, wrong, etc.)
- **Source references** (APK class names, firmware versions where observed)

Example:

```protobuf
message ServiceDiscoveryRequest {
    // APK class: wbx.java (AA v16.1)
    // Confirmed as PNG images via live capture (Samsung S25 Ultra, 2026-02-24)
    optional bytes phone_icon_small = 1;   // 32x32 PNG
    optional bytes phone_icon_medium = 2;  // 64x64 PNG
    optional bytes phone_icon_large = 3;   // 128x128 PNG

    optional string device_name = 4;
    optional string device_brand = 5;
}
```

## Verification Framework

An `.audit.yaml` sidecar records the evidence for a schema. Some existing schemas lack one and are annotated as unverified. Create or update the matching sidecar whenever you add or modify a proto.

### Confidence Tiers

| Tier | Evidence Required | Meaning |
|------|-------------------|---------|
| **Platinum** | Gold plus qualifying OEM capture evidence | Verified within the recorded OEM scope |
| **Gold** | Primary APK handler trace plus exact class mappings across at least two APK versions | Reproducible handler identity |
| **Silver** | 2+ distinct evidence types | Corroborated independently |
| **Bronze** | Any single evidence source | Directionally correct |
| **Unverified** | No supporting evidence yet | Candidate awaiting verification |
| **Retracted** | Recorded retraction | Historical only, outside the tier ladder |

The [tier policy](analysis/tools/seed_import/tier_policy.py) computes confidence from evidence. See [`docs/verification/01-confidence-tiers.md`](docs/verification/01-confidence-tiers.md).

### Audit Sidecars (`.audit.yaml`)

Use the same basename for the schema and its sidecar.

```
oaa/sensor/NightModeData.proto       ← proto definition
oaa/sensor/NightModeData.audit.yaml  ← evidence + confidence
```

When adding a new proto:
1. Create the `.audit.yaml` alongside it
2. Record at least one evidence entry (APK analysis, DHU observation, etc.)
3. Run `annotate.py` to sync confidence comments into the proto file

Sidecar format and schema: [`docs/verification/02-audit-trail-format.md`](docs/verification/02-audit-trail-format.md)

### Annotation Tool

After editing sidecars, refresh the inline comments for the affected category. This example uses the sensor category.

```bash
.venv/bin/python -m analysis.tools.seed_import.annotate oaa/sensor
```

This reads `.audit.yaml` files and adds/updates confidence comments above each message and on each field line. The cross-version promotion tool (`analysis/tools/cross_version/run.py --promote`) runs this automatically after promoting sidecars.

### Verification Procedures

Step-by-step procedures for gathering each evidence type are documented in [`docs/verification/03-verification-procedures.md`](docs/verification/03-verification-procedures.md).

## Proto Syntax

The tree mixes proto2 and proto3. Preserve the syntax, field numbers,
presence and requiredness supported by the evidence. In proto2, keep
`required` fields when the wire contract requires them. In proto3, use
`optional` for scalar fields whose absence differs from the default value.

## Pull Requests

1. Fork the repository and create a feature branch.
2. Follow the [verification setup](README.md#verify-a-full-repository-checkout) and run `make PYTHON=.venv/bin/python verify`.
3. Include context in your PR description: how were the new fields/messages discovered? Live capture, APK decompilation, binary analysis?
4. One logical change per PR. Adding a new channel's messages is one PR; fixing field comments across multiple files is another.

## Capture-Based Proto Validation

The full suite replays all five committed captures. Run only the capture
checks from the repository root with the following command.

```bash
.venv/bin/python -m pytest -q analysis/tools/proto_stream_validator/tests/test_captures.py
```

If a change is intentional, inspect the diff before updating each affected
baseline. Include the rationale and verification results in the PR. For
example, the auxiliary display keycode was added to the navigation baseline
with this command.

```bash
.venv/bin/python -m analysis.tools.proto_stream_validator.run \
  --capture analysis/captures/non_media/active-navigation.converted.jsonl \
  --baseline analysis/baselines/non_media/active-navigation.normalized.json \
  --bless --reason "AVChannel field 8 now recognizes KEYCODE_NAVIGATION"
```

## License

All contributions must be compatible with **GPLv3**. By submitting a pull request, you agree that your contributions are licensed under GPLv3.

See [LICENSE](LICENSE) for the full text.
