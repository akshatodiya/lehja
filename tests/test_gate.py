"""The release gate stops a voice that got worse. The checks are the saved ones in data/."""
import pathlib
import shutil

import pandas as pd
import pytest

import check
from check import gate


def saved(name):
    return pd.read_csv(f"data/check_{name}.csv")


def test_the_same_voice_passes():
    assert gate(saved("kavya_hi_conversational_hi"), saved("kavya_hi_conversational_hi")) == []


def test_a_flat_voice_does_not_pass():
    """The Mac voice keeps every rule and has no feelings at all."""
    flat = saved("mac_lekha_hi")
    assert gate(flat) == []
    assert [reason.split(":")[0] for reason in gate(flat, saved("kavya_hi_conversational_hi"))] == ["happy", "angry"]


def test_a_stuck_voice_does_not_pass():
    assert any("stuck" in reason for reason in gate(saved("ashok_hi_character_hi"), saved("kavya_hi_conversational_hi")))


def test_checking_the_same_name_again_still_sees_the_old_result(tmp_path, monkeypatch):
    """Today's check replaces yesterday's file, so the old one must be read first."""
    flat = saved("mac_lekha_hi").assign(line_options="")
    (tmp_path / "data").mkdir()
    shutil.copy("data/check_kavya_hi_conversational_hi.csv", tmp_path / "data/check_nightly_hi.csv")
    monkeypatch.chdir(tmp_path)
    for name, fake in {"rows_for": [], "speaker": (None, ""), "judge": flat, "report": None}.items():
        monkeypatch.setattr(check, name, lambda *_, fake=fake: fake)
    monkeypatch.setattr("sys.argv", ["check.py", "nightly", "--gate", "--against", "nightly"])
    for _ in range(2):  # trying again must not pass either
        with pytest.raises(SystemExit) as stopped:
            check.main()
        assert stopped.value.code == 1


@pytest.mark.parametrize("report", sorted(pathlib.Path("reports").glob("*.md")), ids=lambda path: path.stem)
def test_a_saved_report_says_what_its_numbers_say(report):
    clips, text = saved(report.stem), report.read_text()
    for feeling, other in (("angry", "neutral"), ("angry", "happy"), ("happy", "neutral"), ("sad", "neutral")):
        first, second = (check.compare(clips, judge, feeling, other)[0] for judge in ("e_", "u_"))
        assert f"| {feeling} | {other} | {first} of 20 | {second} of 20 |" in text
