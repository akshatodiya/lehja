"""The release gate stops a voice that got worse. The checks are the saved ones in data/."""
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
    with pytest.raises(SystemExit) as stopped:
        check.main()
    assert stopped.value.code == 1
