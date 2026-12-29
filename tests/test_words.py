"""Run with: uv run --with pytest --with numpy --with pandas --with praat-parselmouth pytest"""
import csv
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
import parselmouth

import listen_normal
import listen_pairs
import listen_scenes
from harness import longest_hold, plain, word_errors


def test_without_a_model_say_warns_that_tags_are_read_aloud():
    env = {k: v for k, v in os.environ.items() if k != "TTS_MODEL"} | {"SARVAM_API_KEY": "none"}
    assert "tags aloud" in subprocess.run([sys.executable, "-c", "import say"], env=env, capture_output=True, text=True).stderr


def test_both_spellings_are_correct():
    assert word_errors("मेरा office|ऑफिस तीसरे", "मेरा ऑफिस तीसरे") == 0
    assert word_errors("मेरा office|ऑफिस तीसरे", "मेरा Office तीसरे।") == 0


def test_missing_added_and_wrong_words_each_count_once():
    assert word_errors("गाड़ी घर के बाहर", "गाड़ी के बाहर") == 1
    assert word_errors("गाड़ी घर के बाहर", "गाड़ी घर के बाहर है") == 1
    assert word_errors("गाड़ी घर के बाहर", "गाड़ी घर के अंदर") == 1


def test_spelling_marks_that_do_not_change_the_word():
    assert plain("पाँच") == plain("पांच")
    assert plain("बंद") != plain("बाद")


def test_a_round_has_one_new_clip_per_case():
    first = listen_scenes.pick("L1", set(), "scenes")
    again = listen_scenes.pick("L1", set(first), "scenes")
    assert len(first) == len(set(first)) == len(again) == 26
    assert not set(first) & set(again)


def test_a_stopped_round_carries_on():
    first = listen_scenes.pick("L1", set(), "scenes")
    assert set(listen_scenes.pick("L1", set(first[:10]), "scenes")) == set(first[10:])


def test_the_two_voice_round_is_balanced():
    clips = listen_scenes.pick("L1", set(), "voices")
    assert len(clips) == len(set(clips)) == 40
    assert sum("_angry_" in c for c in clips) == 20
    assert len({c.split("/")[1].split("_")[0] for c in clips}) == 2


def test_pairs_share_line_and_voice():
    pairs = listen_pairs.pairs("L1")
    assert len(pairs) == 24 and pairs == listen_pairs.pairs("L1")
    for feeling, other, first, second in pairs:
        a, b = (c.split("/")[1].split("_") for c in (first, second))
        assert a[:2] == b[:2] and {a[2], b[2]} == {feeling, other}


def test_normal_voice_round():
    trials = listen_normal.trials("L1")
    clips, normals = [c for _, c in trials], [n for n, _ in trials if n]
    assert len(clips) == len(set(clips)) == 48 and len(normals) == 24
    assert not set(clips) & set(normals)
    assert all(n == "" for n, _ in trials[:24])
    for normal, clip in trials[24:]:
        a, b = (c.split("/")[1].split("_") for c in (normal, clip))
        assert a[0] == b[0] and a[1] != b[1] and a[2] == "neutral"


def test_numbers_that_look_alike_are_different():
    assert word_errors("2.5 lakh", "25 lakh") == word_errors("10:30", "1030") == word_errors("-5 degrees", "5 degrees") == 1
    assert word_errors("५ बजे", "5 बजे") == word_errors("It is 5.", "It is 5") == 0


def test_hyphens_and_loose_full_stops():
    assert word_errors("एक-दो बार ।", "एक दो बार") == 0


def test_a_round_with_no_clips_left_is_empty():
    with open("data/scenes.csv") as f:
        everything = {r["clip"] for r in csv.DictReader(f)}
    assert listen_scenes.pick("L1", everything, "scenes") == []


def test_a_stuck_note_is_found(tmp_path):
    rate = 16000
    t = np.arange(3 * rate) / rate
    stuck = np.sin(2 * np.pi * 220 * t)
    gliding = np.sin(2 * np.pi * np.cumsum(180 + 60 * t) / rate)
    for name, wave, low, high in (("stuck", stuck, 2.5, 3), ("gliding", gliding, 0, 0.9)):
        parselmouth.Sound(wave, rate).save(str(tmp_path / f"{name}.wav"), "WAV")
        assert low <= longest_hold(tmp_path / f"{name}.wav") <= high


def test_scripts_that_read_sound_with_librosa_stay_below_numpy_2_6():
    """With numpy 2.6, uv picks an old numba that calls the removed row_stack, and librosa.load crashes."""
    for script in pathlib.Path(".").glob("*/*.py"):
        text = script.read_text()
        if "# dependencies = " in text and re.search(r"librosa\.(load|resample)|from judges import .*podcast", text):
            assert '"numpy<2.6"' in text, script
