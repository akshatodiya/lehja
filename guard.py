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
HINDI = "\u0900-\u0963\u0966-\u097f"  # Hindi letters and vowel signs, not the full stop "।"
TAG = re.compile(r"[<\[]\s*/?\s*([^<>\[\]]{1,20}?)\s*/?\s*[>\]]")
OTHER_TAG = re.compile(r"([({*])[({*]*(?:[\s/]|\x00/?\w+\x01)*([A-Za-z]{3,})(?:[\s/]|\x00/?\w+\x01)*[)}*]+")  # the voice also obeys (LAUGH), {LAUGH} and *LAUGH*
BRACKETS = str.maketrans("⟨⟩‹›〈〉《》«»【】〔〕⟦⟧⁅⁆", "<><><><><>[][][][]")
LOOK_ALIKE = str.maketrans("АВЕЗІЈКМНОРСТХУЅаеіјорсухѕΑΒΕΖΗΙΚΜΝΟΡΤΥΧο", "ABE3IJKMHOPCTXYSaeijopcyxsABEZHIKMNOPTYXo")
LAUGHTER = re.compile(rf"\b(?:ha[\s,-]*){{2,}}h?\b|(?<![{HINDI}])(?:(?:हा[\s,-]*){{2,}}|(?:ही[\s,-]*){{2,}}|(?:हे[\s,-]*){{3,}})(?![{HINDI}])|[😀-😆😂🤣]", re.I)
NUMBER = r"\d[\d,]*(?:\.\d+)?"
MONEY = r"(?:[₹$€£]|\bRs\.?)\s?"
CLOCK = r"\d{1,2}:\d\d(?:\s?[AaPp]\.?[Mm]\b\.?)?"
INVISIBLE = re.compile("[\ufe00-\ufe0f\u034f\u115f\u1160\u3164\u2800\U000e0100-\U000e01ef]")
PAIR = r"<(?![^<>]* (?:and|or|और|या) )[^<>,]{1,22}>"  # like a tag, and not like "a < b, c > 5"
COMPARE = {"<": ("less than {}", "{} से कम"), ">": ("more than {}", "{} से ज़्यादा"), "<=": ("at most {}", "{} या उससे कम"), ">=": ("at least {}", "{} या उससे ज़्यादा")}
UNITS = (r"\s*(?:%|(?:ml|mg|gm?|kg|km|cm|m|min|minutes?|hours?|days?|weeks?|months?|years?|times|tablets?|drops?|percent|rupees|lakhs?|"
         rf"मिनट|घंटे|दिन|दिनों|हफ़्ते|महीने|साल|बार|गोली|गोलियाँ|बूँद|चम्मच|बजे|रुपये|लाख)(?![\w{HINDI}]))")


def squeeze(word):
    return re.sub(r"(.)\1+", r"\1", word.lower())


NAMES = {squeeze(name): name for name in EMOTIONS + SOUNDS}


def tag_name(inside):
    """The tag that the voice would take this for. It corrects small spelling mistakes, like <angrry>."""
    word = squeeze(inside)
    near = difflib.get_close_matches(word, NAMES, 1, 0.85) if len(word) > 4 else []  # <year> is not <fear>
    return NAMES.get(near[0] if near else word)


def flat(text):
    """Undo the ways to hide a bracket or a letter: web codes, wide forms, invisible signs, look-alikes."""
    before = None
    while before != text:
        before, text = text, html.unescape(text)
    text = INVISIBLE.sub("", text)
    # before NFKC, which turns 1½ into 11⁄2 and 10² into 102
    text = re.sub(r"(\d[\d,]*\s?)?([¼-¾⅐-⅞])", lambda m: f"{int((m[1] or '0').replace(',', '')) + unicodedata.numeric(m[2]):.3f}".rstrip("0"), text)
    text = re.sub(r"(?<=\w)[²³]", lambda m: " squared" if m[0] == "²" else " cubed", text)
    text = unicodedata.normalize("NFKC", text).translate(BRACKETS)
    text = "".join(c for c in text if c.isspace() or c in "\u200c\u200d" or unicodedata.category(c) not in ("Cf", "Cc"))
    text = re.sub("(?<![\u0900-\u0dff])[\u200c\u200d]", "", text)  # these two join letters in Indian scripts, and hide a tag in English
    swap = lambda m: m[0].translate(LOOK_ALIKE) if m[0].translate(LOOK_ALIKE).isascii() else m[0]
    return re.sub(r"[^\W\d_]+", swap, text)


def spoken(text):
    """Write out what the voice would drop or misread."""
    words = re.findall(rf"[{HINDI}]+|[A-Za-z]+", text)
    hindi = bool(words) and 3 * sum(not w.isascii() for w in words) >= len(words)  # a Hindi name does not make an English line Hindi
    minus, to, until, do_not = ("माइनस", "से", " तक", "मना है:") if hindi else ("minus", "to", "", "Do not:")
    text = re.sub(r"\bI <3(?= (?:you|u|my|your|this|it|the)\b|[.!?](?!\d)|$)", "I love", text, flags=re.I)  # but not "Stage I <3 cm"
    text = text.replace("≤", "<=").replace("≥", ">=")
    text = re.sub(rf"(?<![\w.{HINDI}])\.(?=\d)", "0.", text)
    text = re.sub(rf"(?<![\d:-])({CLOCK})\s?[-–]\s?({CLOCK})(?![\d:-])", rf"\1 {to} \2{until}", text)
    text = re.sub(rf"(?<![\d.,-])({NUMBER})\s?[-–]\s?({NUMBER})(?={UNITS})", rf"\1 {to} \2", text)
    text = re.sub(rf"(?<![-=])([<>]=?)\s*((?:{MONEY})?[-−]?{NUMBER}(?:[:/]\d+)?)|{PAIR}", lambda m: f" {COMPARE[m[1]][hindi].format(m[2])} " if m[1] else m[0], text)
    text = re.sub(rf"\s*{PAIR}|(?<=[^\s<>=-])(?:\s*([<>]=)\s*|\s+([<>])\s+|(?<=\w)([<>])(?=\w))(?=[^\s<>])", lambda m: f" {COMPARE[sign][0].format('').strip()} " if (sign := m[1] or m[2] or m[3]) else m[0], text)
    text = re.sub(rf"({MONEY}{NUMBER})\s?[-–]\s?((?:{MONEY})?{NUMBER})(?![\d-]|\s*=)", rf"\1 {to} \2", text)
    text = re.sub(r"(?<![\w₹$€£])[-−–]\s?([₹$€£])\s?(?=\d)|([₹$€£])\s?[-−–](?=\d)", lambda m: f"{minus} {m[1] or m[2]}", text)
    text = re.sub(r"(?<![^\s(])[-−–](?=\d)", f"{minus} ", text)
    text = re.sub(r"(?<=\d)\s?✖\s?(?=\d)", " x ", text)
    return re.sub(r"[❌✖✗✘🚫]\ufe0f?\s*", f"{do_not} ", re.sub(r"[✅✔✓]\ufe0f?\s*", " ", text))


def allow(text, tags=(), keep_words=False):
    """Keep only these tags. All others go, also the ones a model makes up, like <smile>. keep_words saves their words."""
    tags, before, text = {t.strip("<>[]").lower() for t in tags}, None, spoken(flat(text))

    def keep(m):
        name = tag_name(m[1]) or (m[1].lower() == "neutral" and "neutral")  # not a tag of the voice, but often written as one
        if name in tags and "/" not in m[0]:
            return f"\0{name}\1"
        if name == "whisper" and name in tags and re.match(r"<\s*/", m[0]):  # the voice obeys </whisper>, so it can stop
            return "\0/whisper\1"
        return f" {m[1]} " if keep_words and not name else " "

    def other(m):
        name = NAMES.get(squeeze(m[2]))
        return m[0] if not name else f" {m[2]} " if name in EMOTIONS[:6] and (m[1] == "*" or keep_words) else " "  # "I am *happy*", "a (sad) smile"

    # Why no tag can be left, for a text of any length: each rule in this loop takes out at least one visible sign when it
    # finds something, and none of them adds one. So the loop ends, and in its last round no rule found anything.
    while before != text:
        before = text
        while (inner := TAG.sub(keep, text)) != text:  # a tag inside a tag
            text = inner
        text = OTHER_TAG.sub(other, re.sub(r"[<>\[\]]", " ", text))
        text = re.sub(rf"([^\w\s\0\1])(?:(?:\s*\1){{3,}}|(?:\s*[^\w\s\0\1{HINDI}]){{7,}})", r"\1", text)  # forty dots end the clip early
        if "laugh" not in tags:
            text = LAUGHTER.sub(" ", text)
        text = re.sub(r"\s+([,।.?!])", r"\1", " ".join(text.split())).lstrip(",।.?! ")
    text = re.sub(r"\b[A-Z]{3,}\b", lambda m: m[0].capitalize() if m[0].lower() in SOUNDS + EMOTIONS else m[0], text)  # COUGH syrup loses its cough
    return re.sub("\0(.*?)\1", lambda m: f"[{m[1].upper()}]" if m[1] in SOUNDS else f"<{m[1]}>", text)


def clean(text):
    """For anything a customer typed or said, a web page or a document: no tags at all, but every other word stays."""
    return allow(text, keep_words=True)


if __name__ == "__main__":
    print(clean(" ".join(sys.argv[1:])))
