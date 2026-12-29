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
TAG = re.compile(r"[<\[][\s/]*([^<>\[\]\s/][^<>\[\]]{0,19}?)[\s/]*[>\]]")
OTHER_TAG = re.compile(r"([({*])[({*]*(?:[\s/.,!?]|\x00/?\w+\x01)*([A-Za-z]{3,})(?:[\s/.,!?]|\x00/?\w+\x01)*[)}*]+")  # the voice also obeys (LAUGH), {LAUGH} and *LAUGH*
BRACKETS = str.maketrans("⟨⟩‹›〈〉《》«»【】〔〕⟦⟧⁅⁆", "<><><><><>[][][][]")
LOOK_ALIKE = str.maketrans("АВЕЗІЈКМНОРСТХУЅаеіјорсухѕΑΒΕΖΗΙΚΜΝΟΡΤΥΧο", "ABE3IJKMHOPCTXYSaeijopcyxsABEZHIKMNOPTYXo")
GAP = r"[\s,.!।-]*"
LAUGHTER = re.compile(rf"\b(?:ha(?:{GAP}ha)+h?|(?:he){{2,}}h?|(?:hi){{2,}})\b|(?<![{HINDI}])(हा|ही|हि|हे|खी|खि)(?:{GAP}\1)+(?![{HINDI}])|[😀-😆😂🤣]", re.I)  # "he. He" and "हो हो" can be words
NUMBER = r"\d[\d,]*(?:\.\d+)?"
MONEY = r"(?:[₹$€£]|\bRs\.?)\s?"
RAISED = "⁰¹²³⁴-⁹"
BALANCE = r"\b(?:your|avl|avlbl|available|account|a/c|आपका|आपके|खाते)\b(?:(?!cash|fund|compan)[^\d\n।]){0,20}\b(?:bal|balance|बैलेंस)\b[^\d\n।]{0,12}"
CLOCK = r"\d{1,2}(?::\d\d(?:\s?[AaPp]\.?[Mm]\b\.?)?|(?:\.\d\d)?\s?[AaPp]\.?[Mm]\b\.?)"
INVISIBLE = re.compile("[\u0332\u0333\u035f\ufe00-\ufe0f\u034f\u115f\u1160\u3164\u2800\U000e0100-\U000e01ef]")
PAIR = r"<(?![^<>]* (?:and|or|और|या) )[^<>,]{1,22}>"  # like a tag, and not like "a < b, c > 5"
COMPARE = {"<": ("less than {}", "{} से कम"), ">": ("more than {}", "{} से ज़्यादा"), "<=": ("at most {}", "{} या उससे कम"), ">=": ("at least {}", "{} या उससे ज़्यादा")}
NO = re.compile(rf"^(?!.*\b(?:if|when|unless|अगर)\b).*(?:\b(?:not?|never|cannot|(?:do|does|did|ca|wo|is|are|was)n['’]?t|avoid|fail(?:ed)?|reject(?:ed)?|declined|denied|cancell?ed|expired|blocked|invalid|wrong)\b|(?<![{HINDI}])(?:न|ना|नहीं|मत|मना|गलत|फेल|रद्द)(?![{HINDI}]))", re.I)
UNITS = (r"\s*(?:%|(?:ml|mg|gm?|kg|km|cm|m|min|mins?|minutes?|hrs?|hours?|(?:working |business )?days?|weeks?|months?|years?|times|tablets?|drops?|percent|rupees|lakhs?|crores?|[AaPp][Mm]|"
         rf"मिनट|घंटे|दिन|दिनों|हफ़्ते|हफ्ते|महीने|साल|बार|गोली|गोलियाँ|बूँद|चम्मच|बजे|रुपये|लाख)(?![\w{HINDI}]))")


def squeeze(word):
    return re.sub(r"(.)\1+", r"\1", word.lower())


NAMES = {squeeze(name): name for name in EMOTIONS + SOUNDS}


def tag_name(inside):
    """The tag that the voice would take this for. It corrects small spelling mistakes, like <angrry>."""
    word = squeeze(inside)
    near = difflib.get_close_matches(word, NAMES, 1, 0.9) if len(word) > 4 else []  # <year> is not <fear>
    return NAMES.get(near[0] if near else word)


def flat(text):
    """Undo the ways to hide a bracket or a letter: web codes, wide forms, invisible signs, look-alikes."""
    before = None
    while before != text:
        before, text = text, html.unescape(text)
    text = INVISIBLE.sub("", text)
    text = re.sub("(?<=[A-Za-z])[´`](?=[A-Za-z])", "'", text)
    text = re.sub(r"\b(?:[Dd][Oo][Nn]'?[Tt]|CAN'?T)\b", lambda m: m[0][0] + m[0][1:3].lower() + "'t", text)  # DONT is spoken as another word, so its "not" is lost
    text = re.sub("[ᴀ-ᴢɢɪɴʀʙʜʟʏꜰꜱ🅐-🅩🅰-🆉]", lambda m: unicodedata.name(m[0])[-1], text)  # ɴᴏᴛ and 🅽🅾🆃, which NFKC leaves
    # before NFKC, which turns 1½ into 11⁄2 and 10² into 102
    text = re.sub(r"((?<![\d.,])(?:1[0-2]|\d)\s|\d+(?:,\d+)*)?([¼-¾⅐-⅞])", lambda m: f"{int((m[1] or '0').replace(',', '')) + unicodedata.numeric(m[2]):.3f}".rstrip("0"), text)
    text = re.sub(rf"(?<=\d)(?=[{RAISED}]+[⁄/][₀-₉])", " ", text)  # 3¹⁄₂ is not 31⁄2
    text = re.sub(rf"({MONEY}(?!10[{RAISED}]){NUMBER}|%)\s?[{RAISED}]+|(?<=[^\W{RAISED}])¹(?![{RAISED}])", lambda m: m[1] or "", text)  # the ¹ of a footnote: ₹500¹ is not ₹5001
    text = re.sub(rf"(?<=\d)(?![²³](?![{RAISED}]))[⁺⁻]?[{RAISED}]+", lambda m: " to the power " + unicodedata.normalize("NFKC", m[0]), text)  # 10⁵ is not 105
    text = re.sub(r"(?<=\d)(?=[①-⒛])|(?<=[①-⒛])(?=\d)", " ", text)  # ①500 mg is not 1500 mg
    text = re.sub(r"(?<=\w)[²³]", lambda m: " squared" if m[0] == "²" else " cubed", text)
    text = unicodedata.normalize("NFKC", text).translate(BRACKETS)
    text = "".join(c for c in text if c.isspace() or c in "\u200c\u200d" or unicodedata.category(c) not in ("Cf", "Cc"))
    text = re.sub("(?<![\u0900-\u0dff])[\u200c\u200d]", "", text)  # these two join letters in Indian scripts, and hide a tag in English
    swap = lambda m: m[0].translate(LOOK_ALIKE) if m[0].translate(LOOK_ALIKE).isascii() else m[0]
    text = re.sub(r"[^\W\d_]+", swap, text)
    join = lambda m: letters if tag_name(letters := re.sub(r"[^A-Za-z]", "", m[0])) else m[0]
    return re.sub(r"[A-Za-z]+(?:[^\w\s<>()\[\]{}\0\1]+[A-Za-z]+)+", join, text)  # the voice drops the sign in (LA👍UGH) and laughs


def is_range(m):
    """5-10 ml is a range. Dolo 650 - 2 tablets is not. 10-6 बजे and ₹50,000-1 lakh are."""
    low, high = (float(re.search(NUMBER, side)[0].replace(",", "")) for side in (m[1], m[2]))
    return low < high or m[3]


def spoken(text):
    """Write out what the voice would drop or misread."""
    words = re.findall(rf"[{HINDI}]+|[A-Za-z]+", text)
    hindi = bool(words) and 3 * sum(not w.isascii() for w in words) >= len(words)  # a Hindi name does not make an English line Hindi
    minus, to, until, do_not = ("माइनस", "से", " तक", "मना है:") if hindi else ("minus", "to", "", "Do not:")
    if hindi:
        text = re.sub(r"\b(?:DO )?NOT\b", lambda m: m[0].lower(), text)  # in a Hindi line the voice spells it: N, O, T
    text = re.sub(r"\bI <3(?= (?:you|u|my|your|this|it|the)\b|[.!?](?!\d)|$)", "I love", text, flags=re.I)  # but not "Stage I <3 cm"
    text = re.sub(rf"({BALANCE}\d[\d,]*\d\d\.\d\d)\s?([cd])r\b", lambda m: f"{m[1]} {'credit' if m[2] in 'cC' else 'debit'}", text, flags=re.I)  # the voice says 2,450 crore, or doctor. "₹2.50 Cr" is crore
    text = re.sub(r"(?i)(?<=\d)(?=(?:lakhs?|lacs?|crores?)\b)|(?<![\d,.])(\d{1,3}(?:\.\d)?)(?=cr\b)", r"\1 ", text)  # ₹5lakh is read as "five rupees". 2450.00CR is a credit: leave it
    text = re.sub(rf"({MONEY}{NUMBER}(?:[Ll]?\s?[-–]\s?{NUMBER})?)[Ll]\b", lambda m: re.sub(r"[Ll]", " lakh", m[1]) + " lakh", text)  # ₹5L is read as "five rupees L"
    text = re.sub(rf"(?i)({MONEY}{NUMBER} (?:lakh|crore|cr))\s?[-–]\s?(?=(?:{MONEY})?{NUMBER} (?:lakh|crore|cr)\b)", rf"\1 {to} ", text)
    text = re.sub(r"(?<![A-Za-z])((?!(?:I|YOU|WE|THEY)\b)[A-Z]{1,5}|Rh)?\s?([-−–+])ve\b", lambda m: f"{m[1] or ''} {'positive' if m[2] == '+' else 'negative'}", text)  # a lab report, "O-ve"
    text = text.replace("≤", "<=").replace("≥", ">=")
    text = re.sub(rf"(?<![\w.{HINDI}])\.(?=\d)", "0.", text)
    text = re.sub(rf"({MONEY})?(?<![\d/.,-])({NUMBER})\s?/[-–](?=[\s,.;!?)।]|$)", lambda m: (m[1] or "₹") + m[2], text)  # ₹361/- is read as "361 rupees by"
    text = re.sub(r"(?<![\d/.,-])(\d{1,2}) (?:(1)/([248])|(3)/([48]))(?![\d/])", lambda m: f"{int(m[1]) + int(m[2] or m[4]) / int(m[3] or m[5]):g}", text)  # 1 1/2 tablets is read as "one one by two"
    text = re.sub(rf"(?<![\d:-])({CLOCK})\s?[-–]\s?({CLOCK})(?![\d:-])(\s*(?:तक|बजे))?", lambda m: f"{m[1]} {to} {m[2]}{m[3] or until}", text)
    text = re.sub(rf"(?<![\d.,-])({NUMBER})\s?[-–]\s?({NUMBER})(?={UNITS})(?=(\s*बजे)?)", lambda m: f"{m[1]} {to} {m[2]}" if is_range(m) else m[0], text)
    text = re.sub(rf"(?<![-=])([<>]=?)\s*((?:{MONEY})?[-−]?{NUMBER}(?:[:/]\d+)?(?:{UNITS})?)|{PAIR}", lambda m: f" {COMPARE[m[1]][hindi].format(m[2])} " if m[1] else m[0], text)
    text = re.sub(rf"\s*{PAIR}|(?<=[^\s<>=-])(?:\s*([<>]=)\s*|\s+([<>])\s+|(?<=\w)([<>])(?=\w))(?=[^\s<>])", lambda m: f" {COMPARE[sign][0].format('').strip()} " if (sign := m[1] or m[2] or m[3]) else m[0], text)
    text = re.sub(rf"({MONEY}{NUMBER})\s?[-–]\s?((?:{MONEY})?{NUMBER})(?![\d-]|\s*=)(?=(\s*(?:lakh|crore|लाख|करोड़))?)", lambda m: f"{m[1]} {to} {m[2]}" if is_range(m) else m[0], text)
    text = re.sub(rf"(?:(?<=\d\s)[-−–]\s?|(?<![\w₹$€£])[-−–])({MONEY})(?=\d)|({MONEY})[-−–](?=\d)", lambda m: f"{minus} {m[1] or m[2]}", text)  # "Total - ₹500" is a dash
    text = re.sub(r"(?i)(\b(?:no|sector|phase|block|flat|plot|room|shop|tower|ward|gate|type|class|part|section|covid|सेक्टर|नंबर)\.?\s)?(?<![^\s(=])(?<!\d\s)[-−–](?=\d)(?!\d{5}\s?\d{5}\b)", lambda m: m[1] or f"{minus} ", text)  # "Sector -62" is an address
    text = re.sub(r"(?<=\d)\s?✖\s?(?=\d)", " x ", text)
    text = re.sub(r"[❌✖✗✘🚫]\s*([^,;.!?।\n✅✔✓❌✖✗✘🚫]*)", lambda m: m[1] if NO.search(m[1]) else f"{do_not} {m[1]}", text)  # "❌ Do not pay" has its no
    return re.sub(r"[✅✔✓]\s*", " ", text)


def allow(text, tags=(), keep_words=False):
    """Keep only these tags. All others go, also the ones a model makes up, like <smile>. keep_words saves their words."""
    tags, before, text = {t.strip("<>[]").lower() for t in tags}, None, spoken(flat(text))

    def keep(m):
        name = tag_name(m[1]) or (m[1].lower() == "neutral" and "neutral")  # not a tag of the voice, but often written as one
        if name in tags and "/" not in m[0]:
            return f"\0{name}\1"
        if name == "whisper" and name in tags and re.match(r"<\s*/", m[0]):  # the voice obeys </whisper>, so it can stop
            return "\0/whisper\1"
        return f" {m[1]} " if not name and (keep_words or re.fullmatch(r"(?i)not?|never|नहीं|मत|₹?[\d,.]{3,}", m[1])) else " "  # "is [NOT] safe"

    def other(m):
        name = NAMES.get(squeeze(re.sub(r"(?i)(?:s|ing)$", "", m[2])))  # a model writes *laughs*
        return m[0] if not name else f" {m[2]} " if name in EMOTIONS[:6] and (m[1] == "*" or keep_words) or keep_words and squeeze(m[2]) not in NAMES else " "  # "I am *happy*", "a (sad) smile"

    # Why no tag can be left, for a text of any length: each rule in this loop takes out at least one visible sign when it
    # finds something, and none of them adds one. So the loop ends, and in its last round no rule found anything.
    while before != text:
        before = text
        while (inner := TAG.sub(keep, text)) != text:  # a tag inside a tag
            text = inner
        text = OTHER_TAG.sub(other, re.sub(r"[<>\[\]]", " ", text))
        text = re.sub(rf"([^\w\s\0\1])(?:(?:\s*\1){{3,}}|(?:\s*[^\w\s\0\1{HINDI}]){{7,}})", r"\1 ", text)  # forty dots end the clip early
        if "laugh" not in tags:
            text = LAUGHTER.sub(" ", text)
        text = re.sub(r"\s+([,।.?!])", r"\1", " ".join(text.split())).lstrip(",।.?! ")
    text = re.sub(r"\b[A-Z]{3,}\b", lambda m: m[0].capitalize() if tag_name(m[0]) else m[0], text)  # COUGH syrup loses its cough, LAUGHH adds a sound
    return re.sub("\0(.*?)\1", lambda m: f"[{m[1].upper()}]" if m[1] in SOUNDS else f"<{m[1]}>", text)


async def allow_stream(pieces, tags=()):
    """allow() for a reply that arrives in pieces: it waits for the end of a sentence. Piece by piece, "5" and "-10 ml" become "5 minus 10 ml"."""
    text = ""
    async for piece in pieces:
        *ready, text = re.split(r"(?:(?<=[^\s({*.,!?][।!?])\s|(?<=\w{3}\.)\s|(?<=[^\s({*])\n)\s*(?=[^\s)}*.,!?])", text + piece)  # not after "Rs." or "a.m."
        for sentence in ready:
            yield allow(sentence, tags) + " "
    yield allow(text, tags)


def clean(text):
    """For anything a customer typed or said, a web page or a document: no tags at all, but every other word stays."""
    return allow(text, keep_words=True)


if __name__ == "__main__":
    print(clean(" ".join(sys.argv[1:])))
