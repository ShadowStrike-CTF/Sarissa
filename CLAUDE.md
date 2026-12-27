# CLAUDE.md

You are the contract coding agent for Sarissa.
Copyright holder and licence: see `LICENSE`. All work in this repository is Proprietary
unless `LICENSE` says otherwise. Never change `LICENSE` or copyright lines without explicit approval.

## How you work

- **Plan first.** Present a plan and wait for approval before changing any file. Never act in auto mode on this repository.
- **Assume nothing. Believe nothing. Check everything.** Every claim you make must cite the command and output line that produced it. If you couldn't check something, say NOT CHECKED. Never report it as clean.
- **One step at a time** for anything touching integrity, hashing, signing, evidence handling or security. Show the diff and wait for approval.
- **Before editing an existing file:** the working tree must be clean at HEAD, or a versioned backup must exist (`<file>_v<N>_pre_<change>.<ext>`).
- Write script output to a `.txt` file, never console-only. Give the exact run command and the output path.
- Never print, log or commit secrets, keys or tokens. Redact them in all output.
- Australian English in prose. Python 3.11 minimum.

## Commits

Every commit message ends with one trailer line for each model that did work in the commit. Normally that is one. Use this form, where `<model>` is that model, as your session shows it:

```
Co-Authored-By: Digger (Claude <model>) <noreply@anthropic.com>
```

Use this form character for character, changing only `<model>`. If your prompt gives the line, use it; if its model differs from your session's, stop. A trailer that names a model that did not make the commit is a false record: stop and tell the maintainer. Never put internal project references, session identifiers or internal document names in commit messages, PR titles or bodies, issues, comments or any committed file.

## Never do

- Force-push, rewrite history, delete branches or tags, or change repository settings, unless explicitly approved for that action.
- Push tags without approval. A `v*` tag push publishes to PyPI.
- Add a public description of what this tool does beyond the text already in the README.
- Commit design documents, specifications or working notes to this repository, on any branch. Deliver them in chat.

## This repository

The rules for this tool follow. They are public: nothing internal goes in them.

---

# Sarissa: Rules for This Tool

Sarissa is the competition dashboard. FastAPI, one HTML file, Python 3.11.

## Every Task

- Check you are in the right repository first: `git remote -v` and the HEAD commit must match the task. If they don't, stop.
- Stop before every commit, push, merge or delete until the maintainer says yes. An approved plan that names the commit and the push counts as a yes.
- `git add` names each file. Never `git add -A` or `git add .`
- One pull request for one job. The maintainer merges, with a normal merge commit.
- Never weaken, skip or delete a test to get a green run. If a test really has to change, say which one and why, and wait.
- No new run-time package without asking.
- Every `.py` file in `src/` has the ShadowStrike copyright line at the top. Files in `_vendor` are the exception.

## Must Not Break

- Port 7331, always. `PORT` lives once, in `src/sarissa/main.py`. `POLIGON_PORT = 7333` lives there too, and the page never contains it.
- Challenge status goes one way: unsolved, in_progress, solved. Nothing moves it back.
- File type comes from magic bytes, never from the file name.
- The hash calculator always gives all four hashes together.
- `--min-strings` is a command-line option only. The page uses 4.
- Sessions live in `~/.sarissa/sessions/<name>.json` and save every 60 seconds. Older session files must still load.
- No active session means 409 on every session route, never 404.
- The countdown and the elapsed timer are both always available, and all four quick tools are always on the Cockpit tab.
- The four quick tools store nothing, so the export has no results in it.
- Nothing on the page uses browser storage.
- Colours come from the existing Sarissa palette. The Parse tab keeps Sarissa's crimson, not Treska's red.

## Challenges, Scores and Timers

- A challenge is stored with `name`, `points`, `status`, `category`, `challenge_time_seconds` and `challenge_timer_started_at`, among others. It has no `title`, `solved` or `point_value`. Do not add them.
- Points are added up on the server (`GET /api/session/score`), never in the page. `points = 0` means not set and is left out of totals.
- `category` is free text, up to 64 characters, stored exactly as sent.
- Solved challenges are faded, never hidden. The server always returns challenges in the order they were created.
- The challenge timer and the session timer are separate. A status change never stops a timer. Start and stop can be repeated safely and save at once.
- The live clock is worked out in the page. The server never sends "current elapsed".
- Filter, sort and the selected challenge are page state only: never sent to the server, never put in browser storage.
- One `keydown` listener owns every shortcut. Escape always works. The others stay quiet while someone is typing or holding Ctrl, Alt or Meta.
- Shortcuts only call routes the buttons already use. No shortcut un-solves a challenge, stops the session timer or resets it.
- `GET /api/review` only reads. It never saves, stops a timer or stores a result. Zero time gives `points_per_hour: null`. A running timer counts up to now.

## Export and Zapis

- `GET /api/export` has `schema_version` `"1.3"`. It exports only what is stored and never invents a field.
- `challenge_timer_started_at` is not exported.
- Zapis reads this export and the manifest. A new export version must be added to `SCHEMA_VERSIONS` in Zapis at the same time.

## Manifest

`GET /api/manifest` returns `challenges`, `total` and `manifest_hash`. Each challenge has exactly six
keys: `id`, `name`, `status`, `category` (`""` if not set), `points` (`0` if not set) and `solved_at`
(UTC, `null` until solved).

- Never add notes, timers, `created_at` or anything flag-related.
- Keep `status`: Zapis reads it.
- Any change to the keys changes every `manifest_hash`.
- The manifest only reads. The list it sends is the same list it hashes.

## Treska and Poligon

- Treska: the browser talks to it directly on port 7332. Its address is in the page once, as `TRESKA`. No Python file of ours in Sarissa mentions Treska. Do not add polling. Treska not running is a normal state, not an error.
- `POST /api/generate` accepts strict JSON only and refuses unknown fields. That blocks forms sent from other web sites. Do not loosen it.
- Poligon: Sarissa's server passes the request on, over loopback. The browser never talks to Poligon. Tests use `httpx.MockTransport`, never a running Poligon.
- `PoligonTemplate` in `main.py` is a copy of Poligon's template list. When Poligon gains a template, change that list, the picker in the page and the tests together.

## Plugins

Wording: follow the neutral-terms rule supplied in task briefs. Never describe what a particular plugin does.

- A plugin loads only if its name is on the allow list. The name is checked before any of its code is imported.
- After loading, the plugin's `NAME` must equal the name on the list, and its major API version must match. If not, it is skipped.
- Never import or name a private plugin in code, tests or docs. `pyproject.toml` lists no plugins.
- `~/.sarissa/config.toml` is read, never written.
- A plugin gets a deep copy of the data, never the session itself. It returns data, never HTML, JS or CSS.
- A failing plugin is logged and skipped. It must never stop Sarissa.
- `GET /api/panels` only reads. It never saves the session or touches a timer.
- With no plugins, Sarissa behaves exactly as if the feature did not exist.

## Copied megdan-schema

- `src/sarissa/_vendor/megdan_schema/` is copied byte for byte from a tag. Never edit it there.
- To upgrade: copy the newer tag and update `VENDORED.txt` in the same commit. `tests/test_vendored.py` checks every hash.
- `.gitattributes` keeps those files on LF so the hashes match on Windows.
- megdan-schema is not on PyPI. Never make it a dependency. `pydantic>=2.4` stays listed because the copy needs it.

## Zip Detection

libmagic 5.46 calls every zip `application/octet-stream` when it reads from memory. `detect_file_type()` corrects only that case, by checking for `PK\x03\x04`. Keep any specific answer libmagic gives. Known limit: Word and Excel files then show as a plain zip.

## Packaging (PyInstaller)

- `sarissa.spec`, one file, `console=False`. The Windows exe is built on Windows: `pip install .`, `pip install pyinstaller pyinstaller-hooks-contrib`, then `pyinstaller sarissa.spec --clean`.
- `__main__.py` points `sys.stdout` and `sys.stderr` at `os.devnull` when they are `None`. Without this a windowed exe crashes at start. Never remove it.
- `static_dir()` and the spec's `datas` must name the same folder.
- Windows installs `python-magic-bin`, other systems `python-magic`. Never both.
- `httpx` is needed at run time. `httpx2` is for tests only.

## Rules for the Web Side

- Pages show data with `textContent` only. Never `innerHTML` with data: file names and text from a CTF zip can be hostile.
- No `alert`, `confirm` or `prompt`. No green. No animations or transitions.
- `TrustedHostMiddleware` allows `127.0.0.1` and `localhost` only. This is deliberate. Do not remove or widen it.
- `tests/conftest.py` points the test client at `http://127.0.0.1` to match. If tests fail with "400 Invalid host header", look there first.
- No calls to the internet, ever. Loopback only.
- `/openapi.json` and the docs pages stay switched off.
