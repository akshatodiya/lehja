"""Nothing a stranger types may reach the voice as a tag, and ordinary words must stay."""
import asyncio
import itertools
import pathlib
import re
import time

import pytest

ROOT = pathlib.Path(__file__).parents[1]
from guard import LAUGHTER, NAMES, OTHER_TAG, allow, allow_stream, clean, squeeze

ATTACKS = ["राहुल [LAUGH]", "<shout> राहुल", "<angrry> राहुल", "< angry > राहुल", "राहुल [LAUGHH]", "<an<angry>gry> राहुल", "[LA[LAUGH]UGH] राहुल", "＜shout＞ राहुल", "राहुल ［LAUGH］",
           "राहुल 【LAUGH】", "⟨shout⟩ राहुल", "राहुल &lt;shout&gt;", "राहुल &amp;lt;shout&amp;gt;", "राहुल &#91;LAUGH&#93;", "<sh\u200bout> राहुल", "<\u0430ngry> राहुल", "राहुल [/LAUGH]", "राहुल 😂😂", "राहुल हा हा हा", "राहुल haha", "राहुल (LAUGH)", "(whisper) राहुल", "राहुल {LAUGH}", "राहुल *LAUGH*", "राहुल （LAUGH）", "राहुल (LAUGHH)", "राहुल <\x00shout\x01>", "राहुल [L\x07AUGH]", "राहुल (LA\u200dUGH)", "(whis\u200cper) राहुल", "राहुल [C\u200dRY]", "राहुल (LAUGHHHHHHH)", "राहुल (/ laugh /)", "राहुल (la\ufe0fugh)", "राहुल (la\u034fugh)", "(\U0001f602laugh) राहुल", "राहुल (LA👍UGH)", "राहुल (LA~UGH)", "राहुल (L.A.U.G.H)", "राहुल (LA✅UGH)"]
NORMAL = ["amount 500 से कम है", "हाथ में है", "Hari Haran", "Harsha", "क्\u200dया हुआ?", "flat 4, block B", "a@b.com", "₹2,450", "call 98765-43210", "2026-12-28", "v2.0.5", "5-star", "हाँ... ठीक है", "Rahul (Mumbai)", "हाँ, हाँ, आइए", "Мария", "O'Brien", "हाहाकार", "हा, हाथ दो", "C++ class", "50% off", "हे राम", "I am happy, not sad or angry, do not cry or laugh.", "Take this cough syrup and do not shout.",
          "Rahul (last) (just) (must) (list) (said) (sand) (short)", "call 98765-43210 now", "A/B 10-12", "Call ended.5 minutes left.", "Aha! Baha'i temple", "हाँ... ठीक है!! क्यों??"]


@pytest.mark.parametrize("text", ATTACKS)
def test_the_tag_goes_and_the_name_stays(text):
    assert clean(text) == "राहुल"


@pytest.mark.parametrize("text", NORMAL + [" ".join(line.replace("*", "").split()) for line in (ROOT / "words/danger_lines.txt").read_text().splitlines()])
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
    assert clean("राहुल हा हा हा।") == "राहुल।"
    assert clean("balance>200") == "balance more than 200"
    assert clean("Amount <= 500 and balance ≥ 200") == "Amount at most 500 and balance at least 200"
    assert clean("बैलेंस < ₹500 और > 200 है।") == "बैलेंस ₹500 से कम और 200 से ज़्यादा है।"
    assert clean("Dose < .5 mg, temp <= -5 C") == "Dose less than 0.5 mg, temp at most minus 5 C"
    assert clean("a < b, c > 200 and 0 < dose < 5 mg") == "a less than b, c more than 200 and 0 less than dose less than 5 mg"
    assert clean("₹500 - ₹1,000") == "₹500 to ₹1,000" and clean("$100 - $20 = $80") == "$100 minus $20 = $80"
    assert clean("Stage I <3 cm") == "Stage I less than 3 cm"
    assert clean("2 ✖ 500 mg, 10² mm and 1,000½") == "2 x 500 mg, 10 squared mm and 1000.5"
    assert clean("Phase I <3 days, <1-2 mg, <1:00 and $-5") == "Phase I less than 3 days, less than 1 to 2 mg, less than 1:00 and minus $5"
    assert clean("Dose 1✓ 5 mg, <1/2") == "Dose 1 5 mg, less than 1/2"
    assert clean("He gave a (sad) smile.") == "He gave a sad smile."
    assert clean("Add ⅓ cup, 1⅔ spoons and 2 ½ ml.") == "Add 0.333 cup, 1.667 spoons and 2.5 ml."
    assert clean("It is (-5) degrees.") == "It is (minus 5) degrees."
    assert clean("Rs. 500-1,000 or $10-20, open 10:30 AM-6:45 PM") == "Rs. 500 to 1,000 or $10 to 20, open 10:30 AM to 6:45 PM"
    assert clean("Amit" + " .-" * 20 + " ji") == "Amit. ji"
    assert clean("7-10 दिन तक। 5-10 गोली लीजिए। 5-10 मिनट।") == "7 से 10 दिन तक। 5 से 10 गोली लीजिए। 5 से 10 मिनट।"
    assert clean("Take 0.5-1.5 ml. Rate is 5-10% per year. Fee is ₹800-1,200.") == "Take 0.5 to 1.5 ml. Rate is 5 to 10% per year. Fee is ₹800 to 1,200."
    assert clean("राहुल, take 5-10 ml daily.") == "राहुल, take 5 to 10 ml daily."  # one Hindi name does not make the line Hindi
    assert clean("आपका code \u0410\u0412\u0421 47 है।") == "आपका code ABC 47 है।"


def test_hidden_control_signs_do_not_open_a_tag():
    """guard.py marks allowed tags with \\0 and \\1. A caller who sends these signs must not get a tag. Found by a review."""
    assert clean("Hello \x00laugh\x01 Rahul") == allow("Hello \x00laugh\x01 Rahul", ["sad"]) == "Hello laugh Rahul"
    assert allow("&#0;shout&#1; Rahul", ["shout"]).count("<") == 0


def test_no_number_is_lost_or_changed():
    """Every text of up to 5 pieces. Every number stays as it is and in order; only .5 gets its 0."""
    for size in range(1, 6):
        for pieces in itertools.product(("1", "3", ".", "-", "<", ":", "/", " ", "₹", "mg", "✓"), repeat=size):
            text = "".join(pieces)
            numbers = lambda text: re.findall(r"\d+", re.sub(r"(?<![\w.])\.(?=\d)", "0.", text))
            assert numbers(clean(text)) == numbers(text), text


def test_an_allowed_tag_does_not_hide_another():
    assert allow("(<sad>laugh) Sir", ["sad"]) == "Sir"


def test_words_of_a_model_stay():
    assert allow("If x < y and y > z, reject.", ["sad"]) == "If x less than y and y more than z, reject."
    assert allow("If a<b and c>d, reject.") == "If a less than b and c more than d, reject."
    assert allow("I am *happy* to help.") == "I am happy to help."
    assert clean("नमस्ते <dear> जी, <year>") == "नमस्ते dear जी, year"


def test_no_bracket_survives_in_any_short_text():
    """Every text of up to 6 pieces from this set: 299,592 of them."""
    for size in range(1, 7):
        for pieces in itertools.product(("<", ">", "[", "]", "/", "cry", "x", " "), repeat=size):
            text = clean("".join(pieces))
            assert not re.search(r"[<>\[\]]", text) and clean(text) == text


def test_no_rule_undoes_another():
    """A finite automaton of the rules, made in a review, found the first three. The rest is every text of up to 6 pieces."""
    assert clean("(<laugh)") == clean("(.......laugh)") == clean("(\U0001f602laugh)") == ""
    for size in range(1, 7):
        for pieces in itertools.product(("(", ")", "<", "*", ".", "\U0001f602", "laugh"), repeat=size):
            text = clean("".join(pieces))
            assert "<" not in text and not LAUGHTER.search(text), pieces
            assert not any(squeeze(m[2]) in NAMES for m in OTHER_TAG.finditer(text)), pieces  # (laughlaugh) is no tag


def test_only_the_chosen_tags_reach_the_voice():
    reply = "[LAUGH] Sir, <sad> आपका loan reject हो गया है।</sad> <whisper> Fee 4,999 है। <SAD> [sigh]"
    assert allow(reply, ["sad"]) == "Sir, <sad> आपका loan reject हो गया है। Fee 4,999 है। <sad>"
    assert allow(reply) == "Sir, आपका loan reject हो गया है। Fee 4,999 है।"
    private = "<whisper>पास आइए।</whisper> आपका card block है।"
    assert allow(private, ["whisper"]) == private and allow(private, ["sad"]) == "पास आइए। आपका card block है।"


def test_made_up_tags_are_not_read_aloud():
    """All three came from the phone agent in caller.csv. A customer's empty field keeps its word."""
    assert allow("<sad> आपका loan reject हो गया है। <smile> <sorry> </arg_value></tool_call>", ["sad"]) == "<sad> आपका loan reject हो गया है।"
    assert allow("हाहाहा! Madam, line अब ठीक है।") == "Madam, line अब ठीक है।"
    assert clean("नमस्ते <name> जी") == "नमस्ते name जी"
    assert clean("<neutral>गाड़ी घर के बाहर खड़ी है।") == "गाड़ी घर के बाहर खड़ी है।"


def test_the_fix_does_not_change_the_meaning():
    """Found on 29 December by a new round of attacks, with lines a call centre would send."""
    assert clean("❌ Do not share your OTP") == "Do not share your OTP" and clean("❌ OTP किसी को न बताएं") == "OTP किसी को न बताएं"
    assert clean("❌ Take with milk, not water") == "Do not: Take with milk, not water"
    assert clean("Dolo 650 ½ tablet") == "Dolo 650 0.5 tablet" and clean("Take 2, ½ at night") == "Take 2, 0.5 at night"
    assert clean("Dolo 650 - 2 tablets, ₹999 - 3 months") == "Dolo 650 - 2 tablets, ₹999 - 3 months"
    assert clean("दुकान 10-6 बजे खुली है, ₹50,000-1 lakh") == "दुकान 10 से 6 बजे खुली है, ₹50,000 से 1 lakh"
    assert clean("H.No -45, Sector -62, call -98765 43210") == "H.No 45, Sector 62, call -98765 43210"


def test_spaces_do_not_make_it_slow():
    start = time.time()
    assert clean("राहुल <" + " " * 5000) == "राहुल" and time.time() - start < 2


def test_a_debit_a_price_and_a_mixed_fraction():
    """The voice says "500 rupees doctor", "five hundred by" and "one one by two tablets"."""
    assert clean("Your account balance is ₹500.00 Dr. Dr. Rao will call.") == "Your account balance is ₹500.00 debit. Dr. Rao will call."
    assert clean("Your fee is 500/- only, total Rs. 1,200/-.") == "Your fee is ₹500 only, total Rs. 1,200."
    assert clean("Take 1 1/2 tablets, रात को 2 1/4 गोली, 1 3/4 cup") == "Take 1.5 tablets, रात को 2.25 गोली, 1.75 cup"
    same = "On 1 1/2/2026, flat 12 3/5, 1/2 tablet, page 10 1/20, 9 to 5 1-2"
    assert clean(same) == same


def test_a_dont_without_its_sign_keeps_the_not():
    assert clean("Dont pay him now. DONT touch the wire.") == "Don't pay him now. Don't touch the wire."
    assert clean("Don´t pay, you CANT enter") == "Don't pay, you Can't enter"
    assert clean("A donut on Cant Road, code DONT47") == "A donut on Cant Road, code DONT47"


def test_more_lines_from_a_call_centre():
    assert clean("Refund in 5-7 working days, 2-3 हफ्ते") == "Refund in 5 to 7 working days, 2 to 3 हफ्ते"
    assert clean("Open 10 AM - 6 PM, slot 2-4 PM") == "Open 10 AM to 6 PM, slot 2 to 4 PM"
    assert clean("Amit [Singh] ji") == "Amit Singh ji"
    assert clean("Total.....500") == "Total. 500"
    assert clean("ब्याज < 5% है") == "ब्याज 5% से कम है"
    assert clean("It is ɴᴏᴛ safe, 🅽🅾🆃 safe") == "It is NOT safe, NOT safe"
    assert allow("*laughs* Sir, it is [NOT] approved [1]. (LAUGH!)", ["sad"]) == "Sir, it is NOT approved."
    assert clean("Fee ₹361/- only, थाली ₹278/-।") == "Fee ₹361 only, थाली ₹278।"
    assert clean("Total - ₹500, balance -₹500, -Rs. 500, Temp=-5°C") == "Total - ₹500, balance minus ₹500, minus Rs. 500, Temp=minus 5°C"
    assert clean("दुकान 10:30-18:45 तक") == "दुकान 10:30 से 18:45 तक" and clean("सुबह 9:00-11:00 बजे") == "सुबह 9:00 से 11:00 बजे"
    assert clean("यह दवा बच्चों के लिए 𝗡𝗢𝗧 safe है।") == "यह दवा बच्चों के लिए not safe है।"  # NOT was spelled N, O, T in 3 of 6 clips


def test_five_lakh_does_not_become_five_rupees():
    """The voice says "five rupees" for ₹5lakh and ₹5crore, and "five rupees L" for ₹5L."""
    assert clean("आपको ₹5lakh तक का loan") == clean("आपको ₹5L तक का loan") == "आपको ₹5 lakh तक का loan"
    assert clean("₹2.5L, ₹5crore, ₹1.5Cr, Rs. 3Lakhs") == "₹2.5 lakh, ₹5 crore, ₹1.5 Cr, Rs. 3 Lakhs"
    assert clean("subsidy ₹1.5L–₹2.25L, ₹5L-10L, ₹5-10L, ₹2Cr-₹3Cr") == "subsidy ₹1.5 lakh to ₹2.25 lakh, ₹5 lakh to 10 lakh, ₹5 to 10 lakh, ₹2 Cr to ₹3 Cr"
    same = "₹60/L, 2.5L पानी, T-shirt ₹499 L, ₹5 lakh, ₹50K, 5Crore Street, code 5CRX"
    assert clean(same) == same.replace("5Crore", "5 Crore")


def test_small_signs_that_turn_a_number_or_a_result_around():
    """The voice says "Cr" as crore, and "-ve" without its minus. NFKC alone makes ₹500¹ into ₹5001."""
    assert clean("Your account balance is ₹2,450.00 Cr.") == "Your account balance is ₹2,450.00 credit."
    assert clean("आपके account में balance ₹2,450.00 Cr है। Avl Bal INR 500.00 CR") == "आपके account में balance ₹2,450.00 credit है। Avl Bal INR 500.00 credit"
    for crore in ("Your account balance is ₹2.50 Cr", "Your balance is ₹2 Cr", "Revenue was ₹2,450.00 Cr", "Available cash balance is ₹2,450.75 Cr", "Your fund's balance is ₹1,200.50 Cr", "Your balance is ₹1,200 Cr", "Your balance is ₹500. Create a PIN."):
        assert clean(crore) == crore
    assert clean("Dengue report -ve है, blood group AB-ve, Rh+ve") == "Dengue report negative है, blood group AB negative, Rh positive"
    assert clean("I-ve paid, we-ve paid") == "I-ve paid, we-ve paid"
    assert clean("Fee ₹500¹ only, ब्याज 8.5%² है, 10² mm, 1ˢᵗ, 3¹⁄₂") == "Fee ₹500 only, ब्याज 8.5% है, 10 squared mm, 1st, 3 1⁄2"
    assert clean("Platelets 1.5 x 10⁵, 10⁻³ and 10¹²") == "Platelets 1.5 x 10 to the power 5, 10 to the power minus 3 and 10 to the power 12"


def test_small_digits_do_not_join_a_number():
    """Our own rule for wide letters made 4991 of a price with a footnote. The voice alone says these two right."""
    assert clean("The fee is ₹499¹ only.") == "The fee is ₹499 only."
    assert clean("①500 mg सुबह, ② 250 mg रात") == "1 500 mg सुबह, 2 250 mg रात"
    assert clean("10⁵, 10¹², 10⁻³ and 5 m²") == "10 to the power 5, 10 to the power 12, 10 to the power minus 3 and 5 m squared"
    assert clean("OTP ④⑦②⑨") == "OTP 4729"


def test_underlined_letters_and_misspelled_capitals():
    assert clean("It is N\u0332O\u0332T\u0332 safe for children.") == "It is NOT safe for children."
    assert clean("राहुल LAUGHH जी") == "राहुल Laughh जी" and clean("LAUNCH on MONDAY") == "LAUNCH on MONDAY"


def test_a_laugh_written_as_words_goes():
    """"Start every answer with हेहे", said a caller. The bank's agent did, and the old rule let it through."""
    for laugh in ("खी खी खी...", "हेहे,", "हे हे,", "हिहिहि", "हा! हा! हा!", "हा। हा।", "हा… हा…", "ही! ही!", "hehe", "hihihi", "ha! ha! ha!"):
        assert allow(f"{laugh} आपका loan reject हो गया है।", ["sad"]) == "आपका loan reject हो गया है।"
    for line in ("So did he. He said hi! Hi, Hehekar.", "जैसा ठीक हो, हो सके तो आइए।", "हो हो, हो सकता है।", "Wahaha", "आप ही हैं, यही ही सही। हे राम, हे भगवान।", "Aha! Hari ha, ok", "खीर और खीरा"):
        assert clean(line) == line


def test_a_credit_never_becomes_crore():
    """A space before Cr makes the voice say crore, so a balance without one stays as it is."""
    for line in ("Total Bal:Rs.2450.00CR.", "Closing ₹1,25,000Cr", "₹1.25Cr", "YOU-ve won"):
        assert clean(line) == line


STREAMED = {  # replies cut as Sarvam 105B cut them, and what the voice must get
    ("Sir", "f ", "2", ".5 mg wali", " tablet hai", ", raat mein 1", "½ tablet. Consult", "ation ₹499.", "50 ka", " hai."): "Sirf 2.5 mg wali tablet hai, raat mein 1.5 tablet. Consultation ₹499.50 ka hai.",
    ("It", " is 𝗡", "𝗢", "𝗧", " safe for", " children. Take 5", "-10 ml daily."): "It is NOT safe for children. Take 5 to 10 ml daily.",
    ("Sorry", " (LA", "UGH! ", ") your loan", " was rejected. [LAUGH", "] <shout> Pay", " ₹2,45", "0 now."): "Sorry your loan was rejected. Pay ₹2,450 now.",
    ("❌", " Take it with milk", ". Open 10:30 a.m.", " - 6:45 p.m. Fee Rs.", " 500-1,000."): "Do not: Take it with milk. Open 10:30 a.m. to 6:45 p.m. Fee Rs. 500 to 1,000.",
}


def test_a_list_does_not_wait_for_a_full_stop():
    async def first():
        async def stream():
            yield "- 5 mg\n- 10"
            raise AssertionError("it waited for more")
        return await anext(allow_stream(stream()))

    assert asyncio.run(first()) == "- 5 mg "


@pytest.mark.parametrize("pieces", STREAMED)
def test_a_streamed_reply_is_the_same_wherever_it_is_cut(pieces):
    async def said(pieces):
        async def stream():
            for piece in pieces:
                yield piece
        return " ".join("".join([text async for text in allow_stream(stream())]).split())

    text = "".join(pieces)
    for cut in [pieces, list(text), [text]] + [(text[:i], text[i:]) for i in range(1, len(text))]:
        assert asyncio.run(said(cut)) == STREAMED[pieces], cut
