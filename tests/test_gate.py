"""The release gate stops a voice that got worse. The checks are the saved ones in data/."""
import pandas as pd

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
