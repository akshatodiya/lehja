"""The blind test cannot give the answer away on screen.

We run every listening script many times with a fake player and keyboard. Each run plays
the hidden answers in another order. If the screen ever showed a hint, two runs would
look different. The pair test names the feeling to look for, so there we swap the two
clips and the screen must stay the same.
"""
import builtins
import contextlib
import csv
import importlib
import io
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).parents[1]
TYPED = ["1", "r", "21", "2 a note", "0", "x", "5"]  # answers, a replay and slips


def run(script, args, folder, monkeypatch, seed=0):
    """Return what the listener sees and the clips in the order they were played."""
    screen, played, typed = io.StringIO(), [], iter(TYPED * 200)
    shutil.copytree(ROOT / "data", folder / "data", dirs_exist_ok=True)
    for old in (folder / "data").glob("answers*.csv"):
        if script not in ("listen_normal", "listen_again"):  # these two pick their clips from the earlier answers
            old.unlink()
        elif script == "listen_again":  # it needs earlier answers from the same person
            old.write_text(old.read_text().replace("L1,", f"{args[0]},"))
    (folder / "data/answers_normal.csv").unlink(missing_ok=True)
    (folder / "data/answers_again.csv").unlink(missing_ok=True)
    monkeypatch.chdir(folder)
    monkeypatch.setattr(sys, "argv", [script, *args])
    monkeypatch.setattr(builtins, "input", lambda prompt="": (screen.write(prompt + "\n"), next(typed))[1])
    exists = os.path.exists  # the clips are not in the repo
    monkeypatch.setattr(os.path, "exists", lambda path: str(path).startswith("clips/") or exists(path))
    monkeypatch.setattr(shutil, "which", lambda name: name)  # no player is needed
    monkeypatch.setattr(subprocess, "run", lambda command, check: played.append(command[-1]))
    random.seed(seed)
    with contextlib.redirect_stdout(screen):
        importlib.import_module(script).main()
    return screen.getvalue(), tuple(played)


@pytest.mark.parametrize("script, args", [
    ("listen", ["16"]), ("listen_same", []), ("listen_normal", []), ("listen_people", []), ("listen_faults", []), ("listen_again", []), ("listen_changed", []), ("listen_news", []), ("listen_sounds", []), ("listen_word", []), ("listen_caller", []),
    ("listen_scenes", ["scenes"]), ("listen_scenes", ["pieces"]), ("listen_scenes", ["fixes"]), ("listen_scenes", ["voices"]),
])
def test_other_answers_same_screen(script, args, tmp_path, monkeypatch):
    runs = [run(script, [f"P{n}", *args], tmp_path / str(n), monkeypatch, n) for n in range(20)]
    assert len({played for _, played in runs}) == 20, "the hidden order never changed, so this proves nothing"
    assert len({screen for screen, _ in runs}) == 1


def test_check_listen_same_screen(tmp_path, monkeypatch):
    import check

    monkeypatch.setattr(check, "sound_id", lambda clip: "")
    monkeypatch.setattr(check, "main", lambda: check.listen(check.rows_for("some_voice", "hi-IN"), sys.argv[1]), raising=True)
    runs = []
    for n in range(20):
        (tmp_path / str(n)).mkdir()
        shutil.copy(ROOT / "lines.txt", tmp_path / str(n))
        runs.append(run("check", [f"P{n}"], tmp_path / str(n), monkeypatch, n))
    assert len({played for _, played in runs}) == 20
    assert len({screen for screen, _ in runs}) == 1


def test_customer_pairs_same_screen(tmp_path, monkeypatch):
    runs = [run("listen_customer", [f"P{n}"], tmp_path / str(n), monkeypatch, n) for n in range(20)]
    assert len({played for _, played in runs}) == 20
    assert len({screen for screen, _ in runs}) == 1


def test_pair_screen_does_not_say_which_clip(tmp_path, monkeypatch):
    import listen_pairs

    real = listen_pairs.pairs
    before = run("listen_pairs", ["P"], tmp_path / "a", monkeypatch)
    monkeypatch.setattr(listen_pairs, "pairs", lambda who: [(f, other, b, a) for f, other, a, b in real(who)])
    after = run("listen_pairs", ["P"], tmp_path / "b", monkeypatch)
    assert before[0] == after[0] and before[1] != after[1]


def test_a_line_and_its_opposite_show_the_same_choices():
    from listen_opposite import shown

    seen = {}
    for row in csv.DictReader(open(ROOT / "data/opposite.csv")):
        seen.setdefault(re.sub(r"[^\w\s\u0900-\u0963]", "", row["text"]), set()).add((row["means"], shown(row)))
    assert len(seen) == 6 and all(len({means for means, _ in v}) == 2 and len({choice for _, choice in v}) == 1 for v in seen.values())


def test_a_missing_clip_does_not_print_its_name():
    import listen

    with pytest.raises(SystemExit) as stopped:
        listen.ask("1/1", ["clips/by_voice/ashok_04_angry_1_gone.wav"], listen.CHOICES)
    assert "angry" not in str(stopped.value)
