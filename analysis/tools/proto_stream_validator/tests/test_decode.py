from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("google.protobuf")

from analysis.tools.proto_stream_validator import message_map
from analysis.tools.proto_stream_validator.decode import decode_payload
from analysis.tools.proto_stream_validator.descriptors import build_descriptor_bundle


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return build_descriptor_bundle(Path.cwd(), tmp_path_factory.mktemp("wire"))


def test_build_descriptor_bundle_writes_descriptor_set(bundle):
    assert bundle.descriptor_set_path.exists()


def test_decode_payload_ping_request(bundle):
    decoded = decode_payload(
        bundle,
        "oaa.proto.messages.PingRequest",
        bytes.fromhex("0801"),
    )

    assert decoded == {"timestamp": "1"}


def test_decode_payload_rejects_malformed_wire_bytes(bundle):
    with pytest.raises(ValueError):
        decode_payload(bundle, "oaa.proto.messages.PingRequest", bytes.fromhex("08"))


def test_all_dispatch_targets_exist(bundle):
    for mapping in (
        message_map._MESSAGE_TYPE_BY_SERVICE,
        message_map._UNIVERSAL_MESSAGES,
        message_map._MESSAGE_TYPE_BY_NAME,
    ):
        for name in set(mapping.values()):
            assert bundle.pool.FindMessageTypeByName(name).full_name == name


def test_required_field_missing(bundle):
    with pytest.raises(ValueError, match="PingRequest missing required fields: timestamp"):
        decode_payload(bundle, "oaa.proto.messages.PingRequest", b"")


@pytest.mark.parametrize("service", ["", "control"])
def test_empty_shutdown_ack(bundle, service):
    name = message_map.resolve_message_type("HU->Phone", 0, 0x0010, service_type=service)
    assert name == "oaa.proto.messages.ByeByeResponse"
    assert decode_payload(bundle, name, b"") == {}


@pytest.mark.parametrize("service", ["navigation", "nav_status"])
def test_energy_forecast_wrapper(bundle, service):
    name = message_map.resolve_message_type("Phone->HU", 9, 0x8008, service_type=service)
    assert name == "oaa.proto.messages.VehicleEnergyForecastMessage"
    assert decode_payload(bundle, name, bytes.fromhex("0a021801")) == {
        "vehicle_energy_forecast": {"forecast_quality": "FORECAST_QUALITY_LOW"}
    }
    assert decode_payload(bundle, name, b"") == {}
    assert decode_payload(bundle, name, bytes.fromhex("0a00")) == {"vehicle_energy_forecast": {}}
    with pytest.raises(ValueError, match="failed to decode .*VehicleEnergyForecast:"):
        decode_payload(bundle, name, bytes.fromhex("0a0118"))
