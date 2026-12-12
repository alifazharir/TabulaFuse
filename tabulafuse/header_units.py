"""Recognize whole unit symbols in column headers, independently of cell values."""
from functools import lru_cache
import re


# SI prefixes attach to a symbol. The two cases of m/M share a lookup key,
# but the key is used only to recognize a symbol, never to compare its case.
_SI_PREFIXES = ("", *"q r y z a f p n µ u m c d da h k M G T P E Z Y R Q".split())
_PREFIXABLE = (
    "m g s A K mol cd rad sr Hz N Pa J W C V F Ω S Wb T H lm lx Bq Gy Sv kat "
    "L t eV Da bar Wh Ah VA var B b bit Bps bps"
).split()
_BINARY_PREFIXES = "Ki Mi Gi Ti Pi Ei Zi Yi Ri Qi".split()
_SYMBOL_KEYS = {symbol.casefold() for symbol in
                "°C °F h min d ha dB Nm mmHg rpm bpm NTU FNU".split()}
_SYMBOL_KEYS.update((prefix + unit).casefold() for prefix in _SI_PREFIXES for unit in _PREFIXABLE)
_SYMBOL_KEYS.update((prefix + unit).casefold() for prefix in _BINARY_PREFIXES
                    for unit in ("B", "b", "bit", "Bps", "bps"))

# Underscores are label separators. Digits and letters inside an identifier
# stay together, so a word such as HAMWAR cannot contain a matched symbol.
_TOKEN = re.compile(r"°?[^\W_]+|[()\[\]]")
_UNIT_GROUP = re.compile(r" ?(?P<group>\([^()\[\]]+\)|\[[^()\[\]]+\])")
_GLYPHS = str.maketrans({"µ": "μ", "Ω": "Ω", "K": "K"})
_OPERATORS = frozenset("/·⋅*^⁻⁺")
_PROSE_WORDS = frozenset({"am", "an", "as", "at"})
# SI spellings that also look like prose after case folding (e.g. as and aS).
_AMBIGUOUS_UNITS = {p + u for p in _SI_PREFIXES for u in _PREFIXABLE
                    if (p + u).casefold() in _PROSE_WORDS}
_PROSE_MODIFIERS = frozenset({"a", "bar", "bit", "min"})


def _symbol_atom(word):
    # Accept a numeric magnitude and common area/volume exponents (cm2, m³).
    atom = word.lstrip("0123456789")
    return atom[:-1] if atom.endswith(("2", "3", "²", "³")) else atom


def _normalize_unit_group(match):
    group = match["group"]
    expression = group[1:-1].strip()
    # Use the spaced spelling as the comparison key for a trailing unit.
    # Keep internal annotations delimited so neighboring words cannot run together.
    if match.end() == len(match.string) and expression.casefold() not in _PROSE_WORDS:
        compact = (" " if match.start() else "") + expression
    else:
        compact = f"({expression})"
    if expression in {"%", "‰", "°"}:
        return compact

    # A rate can include a named denominator, e.g. L/cow/day or breaths/min.
    factors = expression.split("/")
    has_symbol = False
    for factor in factors:
        words = _TOKEN.findall(factor)
        if not words:
            return match[0]
        for word in words:
            if _symbol_atom(word).casefold() in _SYMBOL_KEYS:
                has_symbol = True
            elif not word.isnumeric() and not (len(factors) > 1 and len(words) == 1):
                return match[0]
    return compact if has_symbol else match[0]


@lru_cache(maxsize=512)
def analyze_header(name):
    """Return the comparison key and the ordered symbols used for fuzzy matching."""
    text = " ".join(name.lstrip("\ufeff").split())
    label, gap, suffix = text.rpartition(" ")
    if gap and suffix in _AMBIGUOUS_UNITS:
        text = f"{label}({suffix})"
    symbols = []
    depth = 0

    def fold(match):
        nonlocal depth
        word = match[0]
        if word in "([":
            depth += 1
            return word
        if word in ")]":
            depth = max(0, depth - 1)
            return word

        atom = _symbol_atom(word)
        key = atom.casefold()
        if key not in _SYMBOL_KEYS:
            return word.casefold()

        if key in _PROSE_WORDS or key in _PROSE_MODIFIERS:
            start, end = match.span()
            left = text[max(0, start - 2):start].rstrip()[-1:]
            right = text[end:end + 2].lstrip()[:1]
            explicit = depth or word == text or atom != word or left in _OPERATORS or right in _OPERATORS
            if not explicit and (key in _PROSE_WORDS or end < len(text)):
                return word.casefold()

        symbols.append(atom.translate(_GLYPHS))
        return word.translate(_GLYPHS)

    folded = _TOKEN.sub(fold, text)
    return _UNIT_GROUP.sub(_normalize_unit_group, folded), tuple(symbols)


def conflicting_unit_case(source, target):
    """Catch a case change in a shared symbol, including within compound units."""
    left = analyze_header(source)[1]
    right = analyze_header(target)[1]
    if left == right or not left or not right:
        return False
    shared = {s.casefold() for s in left} & {s.casefold() for s in right}
    for key in shared:
        source_forms = [s for s in left if s.casefold() == key]
        target_forms = [s for s in right if s.casefold() == key]
        if source_forms != target_forms and len(set(source_forms + target_forms)) > 1:
            return True
    return False
