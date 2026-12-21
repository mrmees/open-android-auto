from __future__ import annotations

from analysis.tools.proto_stream_validator.message_map import (
    AV_PROTO_MESSAGE_IDS,
    LEGACY_AV_CHANNEL_IDS,
    resolve_message_type,
)
from analysis.tools.proto_stream_validator.models import Frame


_AV_SERVICE_TYPES = {"media_sink"}
_AV_MEDIA_MESSAGE_IDS = {0x0000, 0x0001}
_NON_PROTO_CONTROL_IDS = {0x0000, 0x0001, 0x0002, 0x0003}
_IGNORED_NOISE_MESSAGE_NAMES = {"AV_MEDIA_ACK"}


def _is_av_channel(frame: Frame) -> bool:
    """Check if frame is on an AV channel (by service_type or legacy channel_id)."""
    if frame.service_type:
        return frame.service_type in _AV_SERVICE_TYPES
    return frame.channel_id in LEGACY_AV_CHANNEL_IDS


def is_phase1_non_media(frame: Frame) -> bool:
    """Return True when the frame is in scope for phase-1 validation."""
    # Skip version exchange, SSL handshake, padding on control channel
    if frame.channel_id == 0 and frame.message_id in _NON_PROTO_CONTROL_IDS:
        return False
    # On AV channels: skip raw media data AND only allow known proto msg IDs
    if _is_av_channel(frame):
        if frame.message_id in _AV_MEDIA_MESSAGE_IDS:
            return False
        if frame.message_id not in AV_PROTO_MESSAGE_IDS:
            return False
    # Skip AV_MEDIA_ACK noise
    if frame.message_name in _IGNORED_NOISE_MESSAGE_NAMES:
        return False
    # Some recorders use hex labels even when the service and ID are known.
    if frame.message_name.startswith("0x"):
        try:
            resolve_message_type(
                frame.direction, frame.channel_id, frame.message_id,
                service_type=frame.service_type,
            )
        except KeyError:
            return False
    return True
