"""Replay the committed captures with the same CLI used for baseline review."""
from pathlib import Path

import pytest

pytest.importorskip("google.protobuf")

from analysis.tools.proto_stream_validator import run

ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.parametrize("filename", [
    "2026-02-28-s25-cleanbuild.jsonl",
    "active-navigation.converted.jsonl",
    "general.converted.jsonl",
    "idle-baseline.converted.jsonl",
    "music-playback.converted.jsonl",
])
def test_committed_capture(filename):
    capture = ROOT / "analysis/captures/non_media" / filename
    name = capture.stem.removesuffix(".converted")
    baseline = ROOT / "analysis/baselines/non_media" / f"{name}.normalized.json"
    assert run.main([
        "--capture", str(capture),
        "--baseline", str(baseline),
        "--repo-root", str(ROOT),
    ]) == 0
