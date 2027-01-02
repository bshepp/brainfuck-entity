# Maintenance Log

Periodic project checkups: state of the tree, tests, docs, and repo metadata.

## 2027-01-02

- Review of the `audit/2026-12-31` branch, then follow-up work on the same
  branch. Tests: 105 / 105 passing (84 prior + 21 new).
- Review: every claim in the 2026-12-31 entry was checked and holds. Its new
  tests fail against the unfixed code, as they should.
- Python 3.8 is no longer supported; the floor is 3.9. `pyproject.toml` now
  gives the licence as an SPDX string, because setuptools stops accepting the
  older table form on 2027-02-18. The string needs setuptools 77, and that
  needs Python 3.9.
- Installed package renamed. `pip install .` used to add two packages named
  `interpreters` and `tools`, names another project could also use. Both now
  install under `brainfuck_entity`. The folders in the repository did not move,
  so `python interpreters/bf_interpreter.py` and the rest work as before.
- The known limit from 2026-12-31 is fixed. The interpreter command prints
  output as the program produces it, so a game answers each guess at once.
  `BrainfuckInterpreter` takes an optional `output_stream` for this, and
  `execute()` still returns the whole output. One visible change: when output
  is not valid UTF-8, only the bad bytes are shown as `\xNN`; before, every
  unprintable byte in that output was.
- The profiler command gained `--max-steps N`. Before, the option was ignored
  and its value was passed to the program as input.
- CI added (`.github/workflows/ci.yml`): on every push, the tests, then an
  install and a run of the four installed commands. Linux with each Python from
  3.9 to 3.15, Windows with 3.9 and 3.15, macOS with 3.15.
- Dependabot: `.github/dependabot.yml` asks for weekly update pull requests for
  the workflow's actions and for Python packages. Its first two checks ran when
  the file reached `master` and found nothing to update. Security updates
  turned on in the repository settings (alerts were already on).
- Docs: `README.md` and `CLAUDE.md` describe the optional install, the profiler
  option, live output, and CI; the `CLAUDE.md` multiplication example says what
  input it takes. `philosophy/computational-minimalism.md` showed `[>>+<<-]` as
  the copy pattern, which moves a value; it now shows `[>+>+<<-]`. Two more
  documented examples are tested from the Markdown.
- Games: `guess_the_number.bf` and `secret_knock.bf` counted the Enter key as
  a wrong answer, because they read every byte. In a Windows console one wrong
  guess printed `N` three times: once for the guess and once for each of the
  two bytes Enter sends there. Both games now skip line feed (10) and carriage
  return (13). Checked against a model on 3,127 inputs each, and played in a
  real Windows console.
- Branches: `audit/2026-12-31` merged into `master` and deleted. `tutorials`
  (sub-project 3, for review) is still unmerged.

## 2026-12-31

- Audit pass on branch `audit/2026-12-31`. Tests: 84 / 84 passing (76 prior + 8
  new), run on Python 3.8 to 3.14.
- Fixes: the interpreter could not be imported on Python 3.11 or older (an
  f-string that only parses on 3.12+); `pip install .` failed; the profiler
  treated `max_steps=0` as a limit of zero; two documented example programs did
  not work and are now tested straight from the Markdown.
- Known limit: program output is printed when the program ends, so the games
  show nothing while they wait for input.

## 2026-06-23

- Library sub-project (2 of 3): added 10 new BF programs, ~2 per category, each
  with an exact-output test. Tests: 76 / 76 passing (66 prior + 10 new). Run with
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/ -q`.
  - hello-world: `digits.bf`, `alphabet.bf`
  - mathematical: `multiply.bf`, `subtract.bf` (single-digit I/O)
  - games: `even_or_odd.bf`, `secret_knock.bf`
  - art: `triangle.bf`, `box.bf`
  - philosophy: `less_is_more.bf`, `empty_is_full.bf`
- Substitution from the spec: `secret_knock.bf` replaced the planned
  `guess_higher_lower.bf` (a correct three-way higher/lower comparison in raw BF
  was too brittle to verify unattended). Same category and testable shape; like
  the existing `guess_the_number.bf`, it loops until the secret digit is entered.
- All BF authored and verified against the interpreter before commit; spec and
  plan under `docs/superpowers/`. Foundation step guard backstops the interactive
  programs against runaway input.

## 2026-06-22

- Working tree: clean before work; Foundation sub-project implemented on branch `foundation`, then merged to `master` (fast-forward) and the branch deleted.
- Tests: 66 / 66 passing (59 prior + 7 new step-guard tests). Run with
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/ -q`.
- Hardening: added `BFStepLimitExceeded` and a `max_steps` budget (default
  10,000,000; `0` = unlimited) to `execute()` and `execute_repl()`; profiler now
  raises the shared exception. The interpreter CLI gained `--max-steps N` and was
  moved onto `argparse`; runaway programs now abort with partial output + a
  stderr error instead of hanging.
- Fixes: added `tests/__init__.py` so the documented
  `python -m unittest tests.test_interpreter` command works; documented the
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` workaround for the unrelated global pytest
  plugin crash on this machine.

## 2026-05-22

- Working tree: clean; `master` up to date with `origin/master`.
- Tests: 59 / 59 passing (`python -m pytest tests/ -q`).
- Documentation: `README.md` and `CLAUDE.md` reviewed; file/directory layout matches reality (`interpreters/`, `programs/{hello-world,mathematical,games,art,philosophy}/`, `tools/`, `tests/`, `philosophy/`). No drift to correct.
- GitHub repo metadata:
  - Description already present.
  - Topics added (none previously set): `brainfuck`, `interpreter`, `esoteric-language`, `python`, `optimizer`, `repl`, `computational-minimalism`.
