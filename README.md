# zxcvbn for Blood

Password strength estimation for [Blood](https://blood.supply),
ported from the Rust crate
[`zxcvbn`](https://crates.io/crates/zxcvbn) 3.1.2, which is
itself a port of [Dropbox's zxcvbn](https://github.com/dropbox/zxcvbn).

Instead of composition rules ("one uppercase, one digit"),
zxcvbn models how a cracker would actually guess a password:
it finds the cheapest combination of dictionary words,
keyboard walks, repeats, sequences, dates and brute-force
spans, then reports the number of guesses that combination
implies, a 0–4 score, crack times for four attacker
scenarios, and human feedback.

This package is part of the **Rust to Blood** series:
faithful Blood ports of well-known Rust crates, one at a
time, to grow the Blood ecosystem. Pilot #7 of 10.

## Install

```sh
blood pkg add github:Zul-Qarnain/blood-zxcvbn@v0.1.1 --name zxcvbn
blood pkg lock
```

Or from the [blood.supply registry](https://blood.supply/registry/#/zul-qarnain/zxcvbn):

```sh
blood pkg add zul-qarnain/zxcvbn
blood pkg lock
```

No caps or grants lines are needed: this package asks for nothing.

## Usage

In `package.blood`:

```blood
deps: [
    Dep { name: "zxcvbn", source: .Blood, caps: [] }
]
```

Then:

```blood
let entropy = zxcvbn.zxcvbn("correcthorsebatterystaple", [])
entropy.score          // Score.Four
entropy.guesses        // 273500327700640
entropy.guesses_log10  // 14.4369...
entropy.feedback       // None (strong enough)
```

Pass words related to the user (name, site name, pet) as
the second argument and they are penalised like common
passwords:

```blood
let entropy = zxcvbn.zxcvbn("shihab2026", ["shihab", "dhaka"])
entropy.score  // Score.One — the name gives it away
```

All passwords in this README, the tests and the example are
fake. Never commit a real credential.

## API

- `zxcvbn(password, user_inputs) -> Entropy`
  - `guesses: u64` — estimated guesses to crack; saturates
    at `u64` max for very strong passwords.
  - `guesses_log10: f64` — log10 of guesses; keeps the
    magnitude when `guesses` saturates, `-inf` when empty.
  - `score: Score` — `Zero` to `Four`
    (`score.to_u8()`, `Score.from_u8(n)`, `score.display()`).
    Thresholds mirror upstream exactly, including its +5
    delta: score 0 below 1005 guesses, 1 below 1,000,005,
    2 below 100,000,005, 3 below 10,000,000,005, else 4.
  - `crack_times: CrackTimes` — seconds under four
    scenarios, each with a `display()` string like
    `"5 hours"` or `"centuries"`:
    `online_throttling_100_per_hour()`,
    `online_no_throttling_10_per_second()`,
    `offline_slow_hashing_1e4_per_second()`,
    `offline_fast_hashing_1e10_per_second()`.
  - `feedback: Option<Feedback>` — `warning` (a `Warning`
    enum, `display()` for text) and `suggestions` (a list of
    `Suggestion`); `feedback.display()` joins them the way
    upstream does. `None` for strong passwords.
  - `sequence: Vec<Match>` — the optimal match sequence;
    each match has `i`, `j`, `token`, `guesses`,
    `guesses_log10` and a `pattern` (`Dictionary`, `Spatial`,
    `Repeat`, `Sequence`, `Regex`, `Date`, `BruteForce`)
    with upstream's fields: dictionary rank and name,
    l33t substitution map and display string, keyboard graph
    and turns, repeat base token and count, date parts, and
    so on.
- `zxcvbn_with_reference_year(password, user_inputs, year)`
  — same, with an explicit reference year for date and
  recent-year scoring (see honest limits).
- `REFERENCE_YEAR = 2026`.

Only the first 100 characters of a password are evaluated,
exactly as upstream. An empty password scores zero with
default feedback.

## How it works

Matchers find candidate patterns — dictionary words from
six frequency lists (30,000 common passwords, 30,000
English Wikipedia words, 3,712 female names, 983 male
names, 10,000 surnames, 19,160 US TV and film terms; 93,855
words in total), reversed words, l33t substitutions,
spatial patterns on qwerty/dvorak/keypad/mac-keypad
keyboard graphs, repeats, ascending/descending sequences,
recent years and dates — and a dynamic program picks the
sequence with the fewest guesses, with brute-force spans
filling the gaps. The dictionaries and graphs live in
`src/tables.blood` (about 800 KB of generated Blood),
produced by `tools/generate_tables.py` from the published
Rust crate; see NOTICE for attribution.

## Verification

- `blood check` — ok
- `blood lint` — 0 findings
- `blood test` — 45 tests, all passing, built from
  Rust/Dropbox test vectors (weak and strong passwords,
  l33t, reversed words, spatial rows, repeats, sequences,
  dates, user-input penalty, empty input, Bangla-script
  passwords, long passphrases, score boundaries, crack-time
  displays, overflow saturation).
- Cross-checked against the Rust crate 3.1.2 on a
  deterministic corpus of 139 fake passwords plus 6
  user-input cases: **score, guess count, match sequence
  and feedback string agreed exactly on every case**
  (guesses_log10 differed by at most 5e-11, float noise).
- `tests/corpus_tests.blood` holds 337 generated cases with
  the answers of the Rust crate, in 18 groups, and checks
  rules that must hold for every password. To regenerate it,
  or to try others (needs python3 and cargo):

  ```sh
  python3 tools/generate_corpus.py
  python3 tools/generate_corpus.py --seed 2 --each 100
  ```

- Example: `blood run zxcvbn.examples.score_passwords.main`
  scores eleven fake passwords and prints score, guesses,
  crack times, feedback and the match sequence.

Pins Blood `0.0.26` and declares `caps: []` — no host
capabilities, no network, no clock. That is deliberate: a
password checker should not need any.

## Honest limits

- **Reference year is pinned.** Rust reads the current year
  from the system clock for date/recent-year scoring. This
  package declares `caps: []`, so it cannot read a clock;
  `REFERENCE_YEAR` is 2026 (the port year) and
  `zxcvbn_with_reference_year` lets callers pin their own.
  Scores for date-heavy passwords drift as years pass
  unless the caller updates the year.
- **No `calculation_time`.** Rust reports how long scoring
  took; without a clock capability this port omits it.
- **Case folding is not full Unicode.** Lowercasing and
  upper/lower classification cover ASCII, Latin-1 and Latin
  Extended-A, Greek, Cyrillic, Armenian, Georgian and
  fullwidth forms — enough for the bundled dictionaries —
  but not every script. Passwords in other scripts (for
  example Bangla) still score correctly as brute-force,
  sequence, repeat and date patterns; they just have no
  dictionary or case-variation matching.
- **Deterministic ordering.** Where Rust iterates hash maps
  (dictionary order, l33t substitution order), this port
  uses a fixed order. The l33t `sub` field is therefore a
  sorted list of pairs instead of a map. Results agree with
  Rust on the whole cross-check corpus; a pathological tie
  between equal-cost matches could in principle pick a
  different sequence than a given Rust run.
- **Per-call dictionary build.** Blood has no lazy globals,
  so each call rebuilds the rank maps from the packed
  tables. That costs a few milliseconds per call — fine for
  sign-up forms, worth knowing for bulk audits.

## Attribution

Rust `zxcvbn` 3.1.2 by Joshua Holmer (MIT), porting
Dropbox's zxcvbn by Dan Wheeler and Dropbox, Inc. (MIT).
The dictionaries, keyboard graphs, scoring model and
feedback strings derive from those projects; see NOTICE.
This Blood implementation is MIT licensed; see LICENSE.

## Contributing

Contributions are welcome — see CONTRIBUTING.md.
