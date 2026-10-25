from __future__ import annotations

import itertools
from pathlib import Path

from aurum_video import story
from aurum_video.subtitles import MAX_CUE_CHARS, build_cues, chunk, write_srt
from support import evidence, spec


def test_numbers_are_not_stranded_at_the_end_of_a_cue() -> None:
    cues = chunk("This strategy aims for 10 times its risk on every single trade.")
    assert not any(c.split()[-1].isdigit() for c in cues[:-1])


def test_cues_are_short() -> None:
    for c in chunk(
        "one two three four five six seven eight nine ten eleven twelve thirteen fourteen"
    ):
        assert len(c) <= MAX_CUE_CHARS + 12


def test_cues_are_ordered_and_stay_inside_their_scene(tmp_path: Path) -> None:
    board = story.build(evidence(), spec(), "standard")
    cues = build_cues(board)
    for a, b in itertools.pairwise(cues):
        assert b.start >= a.end - 1e-9
    for s in board.scenes:
        for c in cues:
            if s.start <= c.start < s.end:
                assert c.end <= s.end + 1e-6
    narrated = " ".join(s.narration for s in board.scenes if s.narration)
    assert " ".join(c.text for c in cues) == " ".join(narrated.split())
    write_srt(cues, tmp_path / "s.srt")
    text = (tmp_path / "s.srt").read_text()
    assert text.startswith("1\n00:00:00,250 --> ")


def test_spoken_lengths_drive_the_timing() -> None:
    board = story.build(evidence(), spec(), "standard", narration_seconds={"res": 6.0})
    cues = build_cues(board, {"res": 6.0})
    res = next(s for s in board.scenes if s.spec.id == "res")
    inside = [c for c in cues if res.start <= c.start < res.end]
    assert abs((inside[-1].end - inside[0].start) - 6.0) < 1e-3


def test_tts_silence_is_trimmed_so_captions_do_not_run_late() -> None:
    import numpy as np

    from aurum_video.audio import SR, trim

    tone = np.sin(np.linspace(0, 200 * np.pi, SR))  # 1 s of "speech"
    clip = np.concatenate([np.zeros(SR // 2), tone, np.zeros(SR // 3)])
    out = trim(clip)
    assert abs(len(out) / SR - 1.06) < 0.01  # the tone plus 30 ms either side
