---
title: 0038 Setup and doctor read their questions and company checks from the pack
date: 2026-12-30
area: factory
realm: public
kind: note
tags: [meta, decision, factory]
status: accepted
---
# 0038 Setup and doctor read their questions and company checks from the pack

## Context
ADR 0037 let an instance be a private folder beside a pack. A second manager still had to write `team.json`, make one folder per direct report and learn by failing which tool was missing. The questions a company asks its managers and the tools its setup needs are facts of that company. This engine is public and names no company, so neither can live here.

## Decision
- **`vstack setup`.** It reads `<pack>/setup.json` and creates the private folder. A question has an id, the words asked, a default, a required flag, a validation pattern and a list of actions. The engine offers four generic actions. One stores the answer under a `team.json` key. One makes a folder per list item from a template folder of the pack. One copies a named file to a path. One writes a file from a template of the pack. A default may use the login name, the host time zone and a path pattern. The format is written out in `docs/SETUP-JSON.md`.
- **Where answers come from.** The terminal, or `--answers <file.json>` with no prompt at all. An empty line takes the default and a pattern that fails is asked again. A rerun reads the stored answers and asks only what is missing.
- **What it writes.** Only inside the private folder. It prints each file before it writes it. An existing file that differs is kept unless `--force` is given. `team.json` gets the `pack` pointer first, and `vstack.lock` gets the engine and pack commits. A path that leaves the private folder, or a template that leaves the pack, stops setup before the first write. `--dry-run` prints the files and writes none. The last line is the next command, `vstack doctor --instance <folder>`.
- **`vstack doctor --instance <private>`.** One line per finding in the form `<status> <id>: <words>`, with the statuses `ok`, `warn`, `FAIL` and `skip` and a fixed id for each generic check. It writes nothing, exits 1 when a `FAIL` line is present and exits 0 otherwise. Warnings never fail. `--json` prints the findings as data.
- **The generic checks.** The commits against the lock are a warning. The others check the required answers, the files and list folders, and every `${team.<key>}` a workflow names, with the workflow named. They also run `vstack check`, look for another user's home path and a public remote, and verify the skills the pack names. Override reasons in `overrides.json` are a warning. A dry run of the workflow the pack names as its smoke test closes the list.
- **The checks of a company or a harness.** The pack declares them in `setup.json` as commands with an id, a severity, a timeout and the words to print on failure. Doctor runs each one with a timeout and reports it under its id. A command that is missing, fails or times out is a finding and never a crash. A timeout kills the command and its children. The environment of a check carries the private folder, the pack and every team value, so a check needs no path of its own.
- **`--no-run`.** It skips the smoke test and every declared command, so doctor can run where no harness is installed.
- **The smoke test.** `vstack run <workflow> --dry-run` on the harness the pack names, judged by the contract of the run. Its run, cache and ledger folders are a scratch folder that is removed afterwards.

## Rejected
- Questions kept in the engine. That puts one company's words in a public repository.
- A questionnaire language with conditions and loops. Four actions cover the questions a manager is asked. A pack that needs more adds a declared check.
- Tool checks in the engine for a gateway, a bot, a sign-in or a tool server. Each one names a company system. The pack declares them as commands.
- Starting the tool servers of `mcp-servers.json` from doctor. A server is a program of the pack and a declared command starts it.
- A smoke test that renders the prompt only. It could not judge the contract, which needs a harness to run.
- Failing on a lock that differs. After every pull the lock differs until a dry run moves it, so it is a warning, as in `check`.

## Consequences
- A pack that ships no `setup.json` cannot be set up with this command. Doctor prints `FAIL setup-file`.
- Doctor runs the commands of the pack. A pack is trusted code of the same kind as its workflows, and `--no-run` runs none of them.
- The smoke test needs a harness and can take minutes. `--no-run` skips it.
- A required `copy` or `write` target is checked as a file. A file that is required only in some setups is declared as a command check.
- Reversing this means removing the `setup` and `doctor` block of `bin/vstack`, the two subcommands, the 14 behaviours named below and the group `setup` of `scripts/check.sh`.
- Superseding this decision means a new ADR that names this one, never an edit here.

## Enforced by
`scripts/engine-selftest.py`, run by `scripts/check.sh engine`: setup-dry-run, setup-answers, setup-rerun, setup-terminal, doctor-generic, doctor-answers, doctor-folders, doctor-lock, doctor-shadow, doctor-paths, doctor-remote, doctor-smoke, doctor-pack and doctor-commands. Each failed first with `invalid choice: 'setup'`. Every harness, gateway and tool server in them is a stub. `scripts/check.sh setup` runs `vstack setup --answers` on `example-two-roots/`, then `vstack doctor` (exit 0), then removes one required answer and shows that doctor exits 1 and names it.

## Source row
`decisions.md` row dated 2026-12-30 (setup and doctor read the pack).
