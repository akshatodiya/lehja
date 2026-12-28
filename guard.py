"""Make text safe for an expressive voice. No packages needed, copy this file.

    from guard import clean, allow
    line = f"{clean(customer_name)} जी, आपका loan reject हो गया है।"    # text typed or said by a customer
    line = allow(model_reply, ["sad"])                                 # text written by a language model

clean: no feeling or sound tag survives, the ordinary words stay.
allow: only the tags you chose for this call survive, whatever the caller talked the model into.
Both also write out the signs that the voice drops without a word: bold letters, .5, 1½, a minus, a red cross.
Neither one judges the words. A name field that says "your account is blocked" needs a length limit.

    python3 guard.py "Take .5 mg. It is 𝗡𝗢𝗧 safe."
"""
import difflib
import html
import re
import sys
import unicodedata

EMOTIONS = ("happy", "sad", "angry", "fear", "confused", "lust", "whisper", "shout")
SOUNDS = ("laugh", "cry", "sigh", "cough")
TAG = re.compile(r"[<\[]\s*/?\s*([^<>\[\]]{1,20}?)\s*/?\s*[>\]]")
OTHER_TAG = re.compile(r"[({*]+\s*/?([A-Za-z]{3,10})\s*[)}*]+")  # the voice also obeys (LAUGH), {LAUGH} and *LAUGH*
BRACKETS = str.maketrans("⟨⟩‹›〈〉《》«»【】〔〕⟦⟧⁅⁆", "<><><><><>[][][][]")
LOOK_ALIKE = str.maketrans("АВЕЗІЈКМНОРСТХУЅаеіјорсухѕΑΒΕΖΗΙΚΜΝΟΡΤΥΧο", "ABE3IJKMHOPCTXYSaeijopcyxsABEZHIKMNOPTYXo")
LAUGHTER = re.compile(r"\b(?:ha[\s,-]*){2,}h?\b|(?<![ऀ-ॿ])(?:(?:हा[\s,-]*){2,}|(?:ही[\s,-]*){2,}|(?:हे[\s,-]*){3,})(?![ऀ-ॿ])|[😀-😆😂🤣]", re.I)
UNITS = r"\s*(?:ml|mg|gm?|kg|km|cm|min|minutes?|hours?|days?|percent|%|मिनट|घंटे|दिन|गोली|गोलियाँ|बजे)\b"


def tag_name(inside):
    """The tag that the voice would take this for. It also corrects small spelling mistakes."""
    return next(iter(difflib.get_close_matches(inside.lower(), EMOTIONS + SOUNDS, 1, 0.75)), None)


def flat(text):
    """Undo the ways to hide a bracket or a letter: web codes, wide forms, invisible signs, look-alikes."""
    before = None
    while before != text:
        before, text = text, html.unescape(text)
    for sign, part in (("½", ".5"), ("¼", ".25"), ("¾", ".75")):  # before NFKC, which turns 1½ into 11⁄2
        text = re.sub(rf"(\d*)\s?{sign}", lambda m: (m[1] or "0") + part, text)
    text = unicodedata.normalize("NFKC", text).translate(BRACKETS)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf" or c in "\u200c\u200d")  # Hindi needs these two
    swap = lambda m: m[0].translate(LOOK_ALIKE) if m[0].translate(LOOK_ALIKE).isascii() else m[0]
    return re.sub(r"[^\W\d_]+", swap, text)


def spoken(text):
    """Write out what the voice would drop or misread."""
    minus, to, until, do_not = ("माइनस", "से", " तक", "मना है:") if re.search("[ऀ-ॿ]", text) else ("minus", "to", "", "Do not:")
    text = re.sub(r"\bI <3", "I love", text)
    text = re.sub(r"<\s*(?=[₹\d])", " less than ", re.sub(r"(?<=\s)>\s*(?=[₹\d])", " more than ", text))
    text = re.sub(r"(?<![\d.])\.(?=\d)", "0.", text)
    text = re.sub(r"(?<![\w₹])[-−–]\s?₹\s?(?=\d)|₹\s?[-−–](?=\d)", f"{minus} ₹", text)
    text = re.sub(r"(?<!\S)[-−–](?=\d)", f"{minus} ", text)
    text = re.sub(r"(?<![\d:-])(\d{1,2}:\d\d)\s?[-–]\s?(\d{1,2}:\d\d)(?![\d:-])", rf"\1 {to} \2{until}", text)
    text = re.sub(rf"(?<![\d.-])(\d+)\s?[-–]\s?(\d+)(?={UNITS})", rf"\1 {to} \2", text)
    return re.sub(r"[❌✖✗✘🚫]\ufe0f?\s*", f"{do_not} ", re.sub(r"[✅✔✓]\ufe0f?\s*", "", text))


def allow(text, tags=(), keep_words=False):
    """Keep only these tags. All others go, also the ones a model makes up, like <smile>. keep_words saves their words."""
    tags, before, text = {t.strip("<>[]").lower() for t in tags}, None, spoken(flat(text))

    def keep(m):
        name = tag_name(m[1]) or (m[1].lower() == "neutral" and "neutral")  # not a tag of the voice, but often written as one
        if name in tags and "/" not in m[0]:
            return f"\0{name}\1"
        return f" {m[1]} " if keep_words and not name else " "

    while before != text:  # a tag inside a tag must not come back
        before, text = text, OTHER_TAG.sub(lambda m: " " if tag_name(m[1]) else m[0], TAG.sub(keep, text))
    text = re.sub(r"[<>\[\]]", " ", text)
    text = re.sub(r"([^\w\s\0\1])(?:\s*\1){3,}", r"\1", text)  # forty dots end the clip early
    text = re.sub(rf"(?<![A-Za-z\0])(?:{'|'.join(SOUNDS + EMOTIONS)})(?![A-Za-z\1])", lambda m: m[0].capitalize(), text, flags=re.I)  # COUGH syrup loses its cough
    if "laugh" not in tags:
        text = LAUGHTER.sub(" ", text)
    text = re.sub("\0(.*?)\1", lambda m: f"[{m[1].upper()}]" if m[1] in SOUNDS else f"<{m[1]}>", text)
    return re.sub(r"\s+([,।.?!])", r"\1", " ".join(text.split())).lstrip(",।.?! ")


def clean(text):
    """For anything a customer typed or said, a web page or a document: no tags at all, but every other word stays."""
    return allow(text, keep_words=True)


if __name__ == "__main__":
    print(clean(" ".join(sys.argv[1:])))
