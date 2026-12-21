import json
from pathlib import Path

from analysis.tools.proto_schema_validator.layer2_wire import run_layer2
from analysis.tools.proto_schema_validator.models import IssueKind
from analysis.tools.proto_stream_validator.descriptors import build_descriptor_bundle


def test_layer2_uses_service_and_validates_empty_and_wrapped_payloads(tmp_path):
    bundle = build_descriptor_bundle(Path.cwd(), tmp_path)
    capture = tmp_path / "frames.jsonl"
    frames = [
        ("control", 0, 0x000B, ""),  # Missing required timestamp.
        ("control", 0, 0x0010, ""),  # Valid empty acknowledgment.
        ("nav_status", 3, 0x8008, "0a021801"),
        ("nav_status", 3, 0x8008, "0a0118"),  # Malformed inner message.
        ("media_sink", 9, 0x8014, "1001"),
    ]
    capture.write_text("".join(
        json.dumps(dict(ts_ms=0, direction="Phone->HU", service_type=service,
                        channel_id=channel, message_id=mid, message_name="", payload_hex=body))
        + "\n"
        for service, channel, mid, body in frames
    ))
    issues, stats = run_layer2(bundle, capture)
    assert stats == {"decoded": 3, "failed": 2, "unmapped": 0, "total": 5}
    assert {i.proto_message for i in issues if i.kind == IssueKind.PARSE_FAILURE} == {
        "PingRequest", "VehicleEnergyForecastMessage",
    }
