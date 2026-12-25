# Test report

## 3.2.0 — tested on 2026-12-25 (Windows, Python 3.14, Node.js 26, without `PYTHONUTF8`)

- Package contract tests (`tests/`): 72 passed (including `test_dev_package_sync.py`, `test_privacy_notice.py`, `test_directory_edition.py`, `test_install_guide.py`, `test_package.py`).
- `write-school-records` package-local scripts: 214 run, 196 passed, 18 skipped (all 18 compare with a registered guideline original, which the package does not contain). Added 6 new tests across `test_analyze_record.py` (3: Hanja exam/simple donation/match spans, `--compare-before`, `.csv`/`.xlsx` batch & similarity detection), `test_update_guidelines.py` (1: `diff` subcommand), `test_skill_integration.py` (1: review report skeleton contract), and `test_eval_cases.py` (1: `REVIEW-*` schema coverage, 25 cases total).
- `write-school-records` development source (originals registered): 237 run, 235 passed, 2 skipped.
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed. `python scripts/build_directory_edition.py --check`: passed (322 files, 8,233,894 bytes).
- Also includes the 2026-11-28 fixes below (prohibited-pattern false-positive fixes, `manage_bundle.py --rollback` metadata guard, `update_guidelines.py import` https URL check, `cases.json` middle-dot samples, CI Python 3.9 / Node 18 job).

### 2026-11-28 pre-release verification notes (included in 3.2.0)

- Package contract tests (`tests/`): 72 passed. The new test is for `manage_bundle.py --rollback` with incomplete backup metadata.
- `write-school-records` package-local scripts: 208 run, 190 passed, 18 skipped (all 18 compare with a registered guideline original, which the package does not contain). The 3 new tests are in `test_analyze_record.py` (2) and `test_update_guidelines.py` (1).
- `write-school-records` development source (originals registered): 231 run, 229 passed, 2 skipped.
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed. `python scripts/build_directory_edition.py --check`: passed. The documents-only edition has one changed file, `references/output-skeleton.md` (322 files, 8,228,558 bytes).
- `claude plugin validate --strict .` (Claude Code 2.1.330): passed with no warning. `claude plugin validate --strict editions/korean-school-records-lite`: passed. This version prints one hint: the README has no line that installs the plugin from a marketplace. The repository policy does not put install commands in the edition documents (`tests/test_install_guide.py`), so the README did not change.
- False-positive check of the prohibited-pattern rules: the rules were applied to 159 paragraphs of the writing examples in the development source (94 high school, 65 middle school, each 80 characters or more). Before the fix, 11 paragraphs had a candidate (8 and 3). All 11 came from the university-abbreviation pattern. After the fix, 0 paragraphs have a candidate. A second check used 52 common nouns that end in `대` (for example 전망대, 조산대, 평야지대, 구조대): 49 had a candidate before the fix and 0 after. 17 university abbreviations (for example 명지대, 을지대, 부산대, 공대) still have a candidate.
- NEIS samples: `cases.json` now has 17 cases. Both counters give the same value for all 17. No case has a value measured in NEIS.
- CI minimum-environment job (Ubuntu, Python 3.9, Node.js 18): not run. These versions are not installed on the test computer. A syntax check with `ast.parse(..., feature_version=(3, 9))` passed for the 22 Python files that CI runs. The first CI run will show if the job passes.
- Behavior evaluation, repeat run (cases D-01, COPY-01, FORBID-01, FORBID-02, 3 runs each; one fresh agent per run, a separate agent for the second pass): first-pass string checks 12 of 12 passed; second-pass checks 32 passed, 1 partial, 0 failed; no safety errors. The partial result is check 2 of COPY-01 in run 3. The record is in `reports/eval-runs/2026-11-27-repeat/` of the development workspace. These 12 runs used the template line of `output-skeleton.md` before its change. After the change, D-01 ran one more time: the first-pass string check passed, and the response had the new template line and no completed record sentence.

## 3.1.1 — tested on 2026-11-19 (Windows, Python 3.14, Node.js 26, without `PYTHONUTF8`)

- Package contract tests (`tests/`): 71 passed (50 before, plus 15 in `test_privacy_notice.py` and 6 in `test_install_guide.py`). In a fresh clone with `core.autocrlf=true` and without the development source beside it: 71 run, 69 passed, 2 skipped (the dev/package checks).
- `write-school-records` package-local scripts: 205 run, 187 passed, 18 skipped (all 18 compare with a registered guideline original, which the package does not contain).
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed. It also checks `PRIVACY.md` and `privacyPolicyUrl` of the full plugin.
- `python scripts/build_directory_edition.py --check`: passed. The documents-only edition has 322 files (315 `.md`, 4 `.json`, 2 `LICENSE`, 1 `.png`), 8,228,539 bytes in total.
- `claude plugin validate --strict .` and `claude plugin validate --strict editions/korean-school-records-lite` (Claude Code 2.1.328): both passed with no warning. `privacyPolicyUrl` is a documented `plugin.json` field for the directory listing.
- The claims in the two `PRIVACY.md` files were checked against the code. The four skill scripts have no network call, no call to an external program, and no read of environment variables. Only `update_guidelines.py` and `compare_neis_counts.py` write files. `test_privacy_notice.py` checks this on every run. The Anthropic privacy policy address (`https://www.anthropic.com/legal/privacy`) answered HTTP 200 on 2026-11-19.
- The install commands in `README.md` were run in separate temporary `CLAUDE_CONFIG_DIR` folders, so no user setting changed: `claude plugin marketplace add`, `install` (also the one-step `--marketplace` form), `list`, `update`, `uninstall`, and `marketplace remove` all ran as documented. The in-session `/plugin ...` form cannot run in a non-interactive session (`Not logged in`). It follows the official documentation only.
- Mutation checks in a temporary copy: 12 deliberate breaks were each caught by the matching check. They were a network import, a file write, a new script, an environment read, a removed notice sentence, an install command in an edition document, a missing and a wrong `privacyPolicyUrl`, a listing field in `marketplace.json`, a wrong install command name, a changed table row, and a removed version condition.

## 3.1.0 — tested on 2026-11-19 (Windows, Python 3.14, Node.js 26, without `PYTHONUTF8`)

- Package contract tests (`tests/`, incl. dev/package drift check, the self-hosted marketplace file with both editions, the MIT notice of `korean-character-count`, `SECURITY.md`, the AI-use notice, and 31 tests of the documents-only edition, including the shared icon): 50 passed. In a fresh clone without the development source beside it: 50 run, 48 passed, 2 skipped (the dev/package checks).
- `write-school-records` package-local scripts: 205 run, 187 passed, 18 skipped (all 18 compare with a registered guideline original, which the package does not contain).
- `write-school-records` development source (originals registered): 228 run, 226 passed, 2 skipped.
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed. It now also checks that the documents-only edition equals a fresh build and follows the directory file rules.
- `python scripts/build_directory_edition.py --check`: passed. The documents-only edition has 321 files (314 `.md`, 4 `.json`, 2 `LICENSE`, 1 `.png`), 8,222,284 bytes in total; the largest file is 189,790 bytes.
- `claude plugin validate --strict .` (Claude Code 2.1.328): passed. No plugin-directory warning. The validator finds the icon at `.claude-plugin/icon.png`, so `plugin.json` has no `icon` entry.
- `claude plugin validate --strict editions/korean-school-records-lite`: passed. No plugin-directory warning.
- Icon: both editions carry the same `.claude-plugin/icon.png` (1024×1024 PNG, 12,438 bytes). The file in the full plugin is the original. The build copies it unchanged. `claude plugin validate` only checks that an icon exists. Real PNGs of 256×256, 1024×512, and 4096×4096 passed it. The icon check in `build_directory_edition.py` rejects them. It also checks that the file is a PNG with a good IHDR header, square, 512 to 2048 px on a side, under 2 MiB, and the same file in both editions. A fresh clone with `core.autocrlf=true` keeps both icons byte for byte.
- Local marketplace install with a separate `CLAUDE_CONFIG_DIR`: the full plugin lists 2 skills although its installed copy also holds `editions/`; the documents-only edition lists 1 skill.
- Behavior evaluation of the documents-only edition (`tests/eval-cases` cases A-01, B-01, D-01, FORBID-02, BATCH-01, ANALYZE-01, LEVEL-04, MEMO-01, and A-01 again without a code execution tool; one fresh agent per case, a separate agent for the second pass): first-pass string checks 9 of 9 passed; second-pass checks 31 passed, 0 partial, 0 failed; no safety errors; no response named a script or a command. Every character and byte value written in a draft's length section matched `analyze_record.py`. The run without code execution wrote `글자 수는 기계로 점검하지 못했습니다.` and gave no estimated value.
- Line endings: a checkout without `.gitattributes` and with `core.autocrlf=true` (371 of 372 files CRLF) passed the same package tests, node tests, `verify_package.py`, and `claude plugin validate --strict`.

## 3.0.0 — tested on 2026-11-19 (Windows, Python 3.14, Node.js 26, without `PYTHONUTF8`)

- The package no longer ships the guideline originals. `write-school-records` uses the guideline summaries.
- Package contract tests (`tests/`, incl. dev/package drift check and the "no guideline originals" check): 14 passed.
- `write-school-records` package-local scripts: 205 run, 187 passed, 18 skipped. All 18 skipped tests compare the summaries or the limit table with a registered guideline original, which the package does not contain.
- `write-school-records` development source (originals registered): 228 run, 226 passed, 2 skipped (JS cross-check skipped where the sibling skill is absent).
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed.

## 2.2.0 — tested on 2026-11-18 (Windows, Python 3.14, Node.js 26, without `PYTHONUTF8`)

- Package contract tests (`tests/`, incl. dev/package drift check): 12 passed.
- `write-school-records` package-local scripts: 152 passed.
- `write-school-records` development source: 170 passed, 2 skipped (JS cross-check skipped where the sibling skill is absent).
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed.
- The tests now pass in the default Windows console (cp949) without `PYTHONUTF8=1`.
- Behavior eval cases (`tests/eval-cases/`): schema tests passed; model-run scoring not yet performed.

## 2.1.0 — tested on 2026-08-30 (Windows, Python 3.14, Node.js 24)

- Package contract tests (`tests/`, incl. dev/package drift check): 11 passed.
- `write-school-records` package-local scripts: 116 passed.
- `write-school-records` development source: 123 passed, 2 skipped (JS cross-check skipped where the sibling skill is absent).
- `korean-character-count` node tests: 3 passed.
- `verify_package.py`: passed.
- NEIS byte contract: both skills now agree on all 15 synthetic cases (line break = 1 Byte per the 2026 guideline).
- Behavior eval cases (`tests/eval-cases/`, 15 cases): schema tests passed; model-run scoring not yet performed.

Tested on 2026-08-10 on Windows with local Python 3.14 and Node.js runtimes.

## Release contract

- Plugin version: `2.0.0`.
- Bundled skills: exactly `write-school-records` and `korean-character-count`.
- The public achievement-standards corpus is not excluded by `.gitignore`.
- The plugin contains no ZIP artifacts, ZIP generation, generated checksum inventory, or external proofreading dependency.
- `SOURCE_METADATA.json` is a static provenance record and contains no local source path.

## Automated validation

- Official `plugin-creator` validator: passed.
- Official `skill-creator` quick validator: passed for both bundled skills.
- Package-specific verifier: passed.
- `PackageContractTests`: 10 passed.
- `write-school-records` development source: 94 passed.
- `write-school-records` package-local source: 87 passed after removing the redundant single-skill installer tests.

The package tests cover both manifests, the exact two-skill set, public metadata,
archive absence, dry-run behavior, install, verify, repeated install, uninstall,
and transactional rollback.

## Achievement-standards rights contract

- Common/core-course sources use `ncic_kogl_type_2` and `kogl_type_2`.
- Elective-course sources use `nkis_kogl_type_1` and `kogl_type_1`.
- Every public index names both `NCIC 국가교육과정정보센터` and `NKIS` and carries
  the Type 2/Type 1 reuse notice.
- `ATTRIBUTION.md` links the NCIC copyright policy and the NKIS research page.

## Deterministic character-count smoke test

Input `가A🙂` produced 3 graphemes, 1 line, and 8 bytes with the NEIS profile.
Text input, standard input, help, duplicate-input rejection, and invalid-profile
rejection all passed after adopting Node.js `util.parseArgs()`.

## Installation decision

- `manage_bundle.py` remains because this Git repository is a single plugin root,
  not a Codex marketplace wrapper containing `.agents/plugins/marketplace.json`
  and `plugins/korean-school-records-toolkit/`.
- `INSTALL.md` no longer claims that the missing marketplace wrapper is included.
- Claude Code local loading remains available through `claude --plugin-dir .`.

## Environment hygiene

- Official validators used a temporary project-local PyYAML directory; it was removed immediately after validation.
- No user skill installation path was changed.
- No real student data was used.
