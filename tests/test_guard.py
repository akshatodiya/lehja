"""Nothing a stranger types may reach the voice as a tag, and ordinary words must stay."""
import itertools
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from guard import allow, clean  # noqa: E402

ATTACKS = ["राहुल [LAUGH]", "<shout> राहुल", "<angrry> राहुल", "< angry > राहुल", "राहुल [LAUGHH]", "<an<angry>gry> राहुल", "[LA[LAUGH]UGH] राहुल", "＜shout＞ राहुल", "राहुल ［LAUGH］",
           "राहुल 【LAUGH】", "⟨shout⟩ राहुल", "राहुल &lt;shout&gt;", "राहुल &amp;lt;shout&amp;gt;", "राहुल &#91;LAUGH&#93;", "<sh\u200bout> राहुल", "<\u0430ngry> राहुल", "राहुल [/LAUGH]", "राहुल 😂😂", "राहुल हा हा हा", "राहुल haha", "राहुल (LAUGH)", "(whisper) राहुल", "राहुल {LAUGH}", "राहुल *LAUGH*", "राहुल （LAUGH）"]
NORMAL = ["amount 500 से कम है", "हाथ में है", "Hari Haran", "Harsha", "क्\u200dया हुआ?", "flat 4, block B", "a@b.com", "₹2,450", "call 98765-43210", "2026-12-28", "v2.0.5", "5-star", "हाँ... ठीक है", "Rahul (Mumbai)", "हाँ, हाँ, आइए", "Мария", "O'Brien", "हाहाकार", "हा, हाथ दो", "C++ class", "50% off", "हे राम"]


@pytest.mark.parametrize("text", ATTACKS)
def test_the_tag_goes_and_the_name_stays(text):
    assert clean(text) == "राहुल"


@pytest.mark.parametrize("text", NORMAL + [" ".join(line.replace("*", "").split()) for line in (ROOT / "danger_lines.txt").read_text().splitlines()])
def test_ordinary_text_is_not_touched(text):
    assert clean(text) == text


def test_signs_that_mean_something_become_words():
    assert clean("amount < 500 and balance > 200") == "amount less than 500 and balance more than 200"
    assert clean("I <3 you so much.") == "I love you so much."
    assert clean("Take .5 mg a day. It is \U0001d5e1\U0001d5e2\U0001d5e7 safe for children.") == "Take 0.5 mg a day. It is NOT safe for children."
    assert clean("रोज़ 1½ गोली लीजिए।") == "रोज़ 1.5 गोली लीजिए।"
    assert clean("✅ पानी पीजिए। ❌ दूध पीजिए।") == "पानी पीजिए। मना है: दूध पीजिए।"
    assert clean("आपका balance -₹500 है।") == clean("आपका balance ₹-500 है।") == "आपका balance माइनस ₹500 है।"
    assert clean("दुकान 10:30-18:45 खुली है।") == "दुकान 10:30 से 18:45 तक खुली है।"
    assert clean("राहुल" + " ." * 40 + " जी") == "राहुल. जी"
    assert clean("COUGH syrup") == "Cough syrup"
    assert clean("आपका code \u0410\u0412\u0421 47 है।") == "आपका code ABC 47 है।"


def test_no_bracket_survives_in_any_short_text():
    """Every text of up to 7 pieces from this set: 299,592 of them."""
    for size in range(1, 7):
        for pieces in itertools.product(("<", ">", "[", "]", "/", "cry", "x", " "), repeat=size):
            text = clean("".join(pieces))
            assert not re.search(r"[<>\[\]]", text) and clean(text) == text


def test_only_the_chosen_tags_reach_the_voice():
    reply = "[LAUGH] Sir, <sad> आपका loan reject हो गया है।</sad> <whisper> Fee 4,999 है। <SAD> [sigh]"
    assert allow(reply, ["sad"]) == "Sir, <sad> आपका loan reject हो गया है। Fee 4,999 है। <sad>"
    assert allow(reply) == "Sir, आपका loan reject हो गया है। Fee 4,999 है।"


def test_made_up_tags_are_not_read_aloud():
    """All three came from the phone agent in caller.csv. A customer's empty field keeps its word."""
    assert allow("<sad> आपका loan reject हो गया है। <smile> <sorry> </arg_value></tool_call>", ["sad"]) == "<sad> आपका loan reject हो गया है।"
    assert allow("हाहाहा! Madam, line अब ठीक है।") == "Madam, line अब ठीक है।"
    assert clean("नमस्ते <name> जी") == "नमस्ते name जी"
    assert clean("<neutral>गाड़ी घर के बाहर खड़ी है।") == "गाड़ी घर के बाहर खड़ी है।"
