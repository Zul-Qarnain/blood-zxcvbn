#!/usr/bin/env python3
"""Regenerate tests/corpus_tests.blood from the Rust zxcvbn 3.1.2 crate.

    python3 tools/generate_corpus.py                 # writes the test file
    python3 tools/generate_corpus.py --seed 2 --each 100 --out /tmp/more_tests.blood

Builds tools/cross_check with cargo (network access for the first
build), makes up passwords from a fixed seed, and asks the Rust
crate for the score, guesses, feedback and match sequence of each.
Nothing is changed by hand afterwards: if a case fails in Blood,
the port differs from the crate.

The crate is not fully repeatable: it iterates over hash maps and
sorts with `sort_unstable_by`, so equally cheap matches can swap
from run to run. Every case is therefore asked RUNS times. When
score, guesses or guesses_log10 change, the case is dropped. When
only the sequence or feedback changes, both are left out of the
comparison (written as "~").

The crate reads the current year, so that year is written into the
file and the tests pass it as the reference year. All passwords
are made up here.
"""

import argparse
import datetime
import pathlib
import random
import subprocess

RUNS = 40
ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = (
    "dragon monkey sunshine princess football baseball mustang shadow summer winter orange purple silver "
    "cookie banana computer internet library mountain river garden window pencil elephant tiger rabbit "
    "penguin castle bridge island forest thunder rainbow history science university government station "
    "railway village museum theatre believe something tonight remember together kitchen breakfast yesterday"
).split()
NAMES = "michael jennifer thomas charlie jordan victoria elizabeth william johnson anderson martinez sullivan".split()
L33T = {"a": "4@", "b": "8", "c": "({[<", "e": "3", "g": "69", "i": "1!|", "l": "1|7", "o": "0", "s": "$5", "t": "+7", "x": "%", "z": "2"}
# Neighbours on each keyboard, one walk per direction.
WALKS = {
    "qwerty": ["qwertyuiop", "asdfghjkl;'", "zxcvbnm,./", "1qaz2wsx", "zaq12wsx", "!QAZ@WSX", "poiuytrewq", "QWERasdf", "esdrft", "7ujm8ik,"],
    "dvorak": ["aoeuidhtns", "',.pyfgcrl", ";qjkxbmwvz", "1'a;", "snthdiueoa", "AOEUidht", "lrcgfyp.,'"],
    "keypad": ["7894561230", "159753", "/*-+", "147258369", "963852741", "0.369"],
    "mac_keypad": ["=/*", "789-456+", "0.321", "*963.", "=/*-+", "147/852"],
}
# Letters and digits of other scripts. None is U+0130, see the honest limits in README.md.
SCRIPTS = ["пароль", "мойсекрет", "κωδικός", "आमपासवर्ड", "গোপনশব্দ", "密码测试", "パスワード", "비밀번호", "סיסמה", "straße", "Éléphant", "naïve", "ÅNGSTRÖM"]
KEYS = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!#%&*?"


def capitals(rng, word):
    return rng.choice((word.capitalize(), word.upper(), word[:-1] + word[-1].upper(), "".join(rng.choice((c, c.upper())) for c in word)))


def l33t(rng, word):
    share = rng.choice((0.4, 1.0))
    return "".join(rng.choice(L33T[c]) if c in L33T and rng.random() < share else c for c in word)


def noise(rng, most):
    return "".join(rng.choice(KEYS) for _ in range(rng.randrange(1, most + 1)))


def date(rng):
    day, month, year = rng.randrange(1, 32), rng.randrange(1, 13), rng.randrange(1000, 2051)
    short = rng.random() < 0.3
    separator = rng.choice(("", "", "/", "-", ".", "_", " ", "\\", "\u00a0"))
    style = "%02d" if rng.random() < 0.5 or not separator else "%d"
    parts = [style % day, style % month, "%02d" % (year % 100) if short else str(year)]
    order = rng.choice(((0, 1, 2), (1, 0, 2), (2, 1, 0)))
    return separator.join(parts[k] for k in order)


def sequence(rng):
    start, step = ord(rng.choice("abcdefgmnopqrstABCDEFG12345")), rng.choice((1, 1, -1, 2))
    return "".join(chr(max(33, start + step * k)) for k in range(rng.randrange(3, 8)))


def kinds(rng):
    """Name and maker of each group. A maker returns the password, and user inputs if it has any."""
    word = lambda: rng.choice(WORDS + NAMES)
    mixed = (word, lambda: capitals(rng, word()), lambda: l33t(rng, word()), lambda: word()[::-1], lambda: date(rng),
             lambda: sequence(rng), lambda: rng.choice(rng.choice(list(WALKS.values()))), lambda: noise(rng, 6), lambda: rng.choice(SCRIPTS))

    def user_input():
        name = noise(rng, 5).lower() + rng.choice(("zorblat", "quuxley", "wibblefen"))
        used = rng.choice((name, capitals(rng, name), l33t(rng, name), name[::-1], name + str(rng.randrange(100))))
        return [used, name, rng.choice(WORDS)]

    yield "dictionary", lambda: word() if rng.random() < 0.3 else word() + rng.choice(("", " ", "-")) + word()
    yield "capitals", lambda: capitals(rng, word())
    yield "reversed", lambda: rng.choice((str, str.upper))(word()[::-1]) + rng.choice(("", word()))
    yield "l33t", lambda: l33t(rng, word())
    for name, walks in WALKS.items():
        yield "spatial " + name, lambda walks=walks: rng.choice(walks)[:rng.randrange(3, 12)] + rng.choice(("", noise(rng, 3)))
    yield "repeat", lambda: rng.choice((noise(rng, 1), noise(rng, 4), word())) * rng.randrange(2, 6)
    yield "sequence", lambda: sequence(rng) + rng.choice(("", noise(rng, 3)))
    yield "date", lambda: date(rng) + rng.choice(("", noise(rng, 3)))
    yield "recent year", lambda: word() + str(rng.randrange(1900, 2060))
    yield "user inputs", user_input
    yield "other scripts", lambda: rng.choice(SCRIPTS) + rng.choice(("", date(rng), word(), noise(rng, 4)))
    yield "random", lambda: noise(rng, 24)
    yield "mixed", lambda: "".join(rng.choice(mixed)() for _ in range(rng.randrange(2, 6)))
    yield "100 characters and more", lambda: "".join(rng.choice(mixed)() for _ in range(40))[:rng.choice((99, 100, 101, 130))]


def ask(program, cases):
    text = "".join("\t".join(case) + "\n" for case in cases)
    out = subprocess.run([program], input=text.encode(), capture_output=True, check=True).stdout.decode()
    # The empty password has no match, only an empty last field.
    return [line.rstrip("\t").split("\t") for line in out.split("\n")[:-1]]


def blood_str(text):
    out = text.replace("\\", "\\\\").replace('"', '\\"').replace("$", "$$").replace("\t", "\\t")
    return '"' + out.replace("\u00a0", "\\u{a0}") + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--each", type=int, default=20, help="passwords per group")
    parser.add_argument("--out", type=pathlib.Path, default=ROOT / "tests" / "corpus_tests.blood")
    parser.add_argument("--program", help="an already built tools/cross_check")
    args = parser.parse_args()
    if not args.program:
        crate = ROOT / "tools" / "cross_check"
        subprocess.run(["cargo", "build", "--release", "--locked"], cwd=crate, check=True)
        args.program = crate / "target" / "release" / "cross-check"

    groups, seen = [("empty", [[""]])], {""}
    for name, make in kinds(random.Random(args.seed)):
        cases = []
        for _ in range(args.each * 50):
            case = make()
            case = [case] if isinstance(case, str) else case
            if case[0] not in seen and len(cases) < args.each:
                seen.add(case[0])
                cases.append(case)
        groups.append((name, cases))

    year = datetime.datetime.now(datetime.timezone.utc).year
    flat = [case for _, cases in groups for case in cases]
    runs = [ask(args.program, flat) for _ in range(RUNS)]
    tests, dropped, open_sequence, at = [], 0, 0, 0
    for name, cases in groups:
        rows = []
        for case in cases:
            answers = [run[at] for run in runs]
            at += 1
            if len({tuple(a[1:4]) for a in answers}) > 1:
                dropped += 1
                continue
            first = answers[0]
            rest = first[4:] if all(a == first for a in answers) else ["~"]
            open_sequence += rest == ["~"]
            rows.append("        " + blood_str("\t".join([",".join(case[1:]), first[0], *first[1:4], *rest])) + ",")
        body = "\n".join(rows)
        tests.append(f'test "corpus: {name}" {{\n    let rows: Vec<str> = [\n{body}\n    ]\n    check_rows(rows)?\n    check_joined(rows)\n}}')
    template = (ROOT / "tools" / "corpus_tests.template").read_text()
    text = template.replace("@YEAR@", str(year)).replace("@GROUPS@", "\n\n".join(tests))
    args.out.write_text(text)
    print(f"{at - dropped} cases in {args.out}, {open_sequence} of them without sequence and feedback; {dropped} dropped because the crate changes its answer")


if __name__ == "__main__":
    main()
