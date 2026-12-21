"""Walker idempotency test (Phase 11 Plan 02)."""
from __future__ import annotations

import shutil
from pathlib import Path

from analysis.tools.arch_link_walker.walker import WALKER_TARGETS, insert_cross_link, walk


def test_double_run_byte_identical(tmp_path: Path, fixtures_dir: Path) -> None:
    """Running the walker twice on a clean fixture produces byte-identical output."""
    target = tmp_path / "doc.md"
    shutil.copy(fixtures_dir / "channel_doc_clean.md", target)

    # First run inserts.
    assert insert_cross_link(target, "channels") is True
    after_first = target.read_text()

    # Second run no-ops.
    assert insert_cross_link(target, "channels") is False
    after_second = target.read_text()

    assert after_first == after_second


def test_checked_in_docs_need_no_changes(repo_root: Path, tmp_path: Path) -> None:
    for rel in WALKER_TARGETS:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo_root / rel, target)

    results = walk(tmp_path)
    assert not [rel for rel, modified in results.items() if modified]
    for rel in WALKER_TARGETS:
        assert (tmp_path / rel).read_bytes() == (repo_root / rel).read_bytes()
