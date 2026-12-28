import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from shrink import shrink


def test_keeps_only_the_words_that_matter():
    assert shrink("a b c d e".split(), lambda words: {"b", "e"} <= set(words)) == ["b", "e"]


def test_keeps_the_line_if_every_word_matters():
    assert shrink("a b c".split(), lambda words: len(words) == 3) == ["a", "b", "c"]
