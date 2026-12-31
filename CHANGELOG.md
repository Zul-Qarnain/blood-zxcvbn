# Changelog

All notable changes to this package are documented here.
The format follows Keep a Changelog, and versions follow
semantic versioning.

## [Unreleased]

- Document the yearly `REFERENCE_YEAR` review and Rust vector check.

- Commit the empty-dependency `package.lock` (and stop
  gitignoring it) so `blood pkg fetch` works on a fresh
  checkout without generating a lockfile first.

### Added

- `tests/corpus_tests.blood`: 337 generated cases compared
  with the Rust crate, and invariants. `tools/generate_corpus.py`
  regenerates it with the small Rust program in
  `tools/cross_check`.

### Fixed

- Capitalisation feedback follows the Rust crate again: every
  dictionary token whose first character is uppercase gets
  "Capitalization doesn't help very much.", also `PASSWORD`
  and `PaSSword`. 0.1.1 had changed this to the behaviour of
  the JavaScript original.
- Dates separated by a no-break space or another Unicode white
  space character are found, as with `\s` in the Rust regex.
  `16\u{a0}1\u{a0}2012` scored 2 and now scores 1.
- `\u{17f}`, `\u{b5}` and `\u{3c2}` are already lowercase and are
  no longer replaced. `7053\u{17f}` scored 0 and now scores 1.

## [0.1.1] - 2026-12-29

### Fixed

- CI: `blood pkg fetch` failed on a fresh checkout because
  `package.lock` is gitignored and did not exist, so CI
  never reached check/lint/test. CI now runs
  `blood pkg lock` before `blood pkg fetch`.
- Feedback capitalisation suggestions now match upstream:
  an all-uppercase dictionary token (for example
  `PASSWORD`, or `P@SSW0RD` with l33t) gets the
  all-uppercase suggestion instead of the capitalisation
  one, and a token with a leading capital plus another
  uppercase letter gets neither. Previously any token
  starting with an uppercase letter got the capitalisation
  suggestion and the all-uppercase branch was unreachable.
- `Feedback.display()` no longer leaves a trailing space
  when a warning has no suggestions.
- Docs: SKILL.md install instructions updated for the
  published package; removed claims of a star gate that
  does not exist on this repository.

## [0.1.0] - 2026-12-29

### Added

- Initial Blood port of Rust `zxcvbn` 3.1.2 (itself a port
  of Dropbox's zxcvbn): `zxcvbn(password, user_inputs)`
  returning guesses, guesses log10, score 0–4, crack times
  for four attacker scenarios, feedback warning and
  suggestions, and the optimal match sequence.
- All upstream matchers: dictionary (30,000 common
  passwords, 30,000 English Wikipedia words, female/male
  names, surnames, US TV and film terms, plus caller user
  inputs), reversed words, l33t substitutions, spatial
  keyboard patterns (qwerty, dvorak, keypad, mac keypad),
  repeats, sequences, recent years, dates and brute force.
- Generated data tables (`src/tables.blood`, about 800 KB:
  93,855 dictionary words and 4 keyboard graphs) with a
  reproducible generator in `tools/generate_tables.py`.
- `zxcvbn_with_reference_year` for callers who need the
  date/recent-year reference year pinned differently; the
  default `REFERENCE_YEAR` is 2026 because the package
  declares `caps: []` and cannot read the clock.
- Runnable example scoring fake passwords, and a test suite
  built from Rust/Dropbox vectors.
