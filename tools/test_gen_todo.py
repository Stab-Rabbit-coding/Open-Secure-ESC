"""Tests for tools/gen_todo.py (WBS.md -> TODO.md)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_todo

SAMPLE = """\
# WBS

intro

## 1. Alpha

- [x] 1.1 closed leaf
      closed note
- [x] 1.2 closed parent
      parent note
  - [ ] 1.2.a open child
        child note
  - [x] 1.2.b closed child
- [~] 1.3 in progress
  - plain sub-bullet note
- [!] 1.4 blocked

> section prose kept in WBS only

## 2. Beta

- [x] 2.1 all done
"""


def todo(text: str) -> str:
    return gen_todo.emit_todo(gen_todo.parse(text)[1])


def test_parse_is_lossless_on_sample_and_on_wbs():
    for text in (SAMPLE, gen_todo.SOURCE.read_text(encoding="utf-8")):
        pre, secs = gen_todo.parse(text)
        assert gen_todo.emit_all(pre, secs) == text


def test_open_items_kept_with_notes():
    out = todo(SAMPLE)
    assert "- [ ] 1.2.a open child" in out and "child note" in out
    assert "- [~] 1.3 in progress" in out and "plain sub-bullet note" in out
    assert "- [!] 1.4 blocked" in out


def test_closed_work_and_prose_dropped():
    out = todo(SAMPLE)
    for gone in (
        "1.1 closed leaf",
        "closed note",
        "1.2.b",
        "parent note",
        "section prose",
        "## 2. Beta",
        "2.1 all done",
        "intro",
    ):
        assert gone not in out, gone


def test_closed_parent_of_open_child_keeps_first_line_only():
    out = todo(SAMPLE)
    assert "- [x] 1.2 closed parent" in out
    assert out.index("1.2 closed parent") < out.index("1.2.a open child")


def test_every_open_item_in_wbs_reaches_todo():
    wbs = gen_todo.SOURCE.read_text(encoding="utf-8")
    out = todo(wbs)
    ids = [
        line.split("] ", 1)[1].split()[0]
        for line in wbs.splitlines()
        if (m := gen_todo.ITEM.match(line)) and m.group("state") in gen_todo.OPEN_STATES
    ]
    assert ids
    for item_id in ids:
        assert f"] {item_id} " in out or f"] {item_id}\n" in out, item_id


def test_committed_todo_is_current():
    assert gen_todo.OUTPUT.read_text(encoding="utf-8") == gen_todo.build()
