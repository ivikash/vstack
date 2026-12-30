# A new manager's first hour

This page takes a manager from nothing to a first dry run of a workflow, with the exact commands.
It assumes your organisation keeps a pack: a repository of shared workflows with a `setup.json` in
its top folder. You keep your own people files in a private folder that the pack never sees.

You need `git`, `python3` and a harness the pack supports. Every command runs in a terminal on the
machine where you will run the workflows.

## The steps

| # | Step | Minutes | What you get |
|---|---|---|---|
| 1 | Clone the engine and the pack | 5 | Two checkouts under `~/workspace` |
| 2 | Put `vstack` on the path and link the skills | 2 | The `vstack` command, and the skills where a harness finds them |
| 3 | Preview setup, then run it | 10 | A private folder with your team values and one folder per person |
| 4 | Run `vstack doctor` and fix what it names | 20 | A report with no `FAIL` line |
| 5 | Dry run one workflow | 15 | A draft in a scratch run folder, the contract checked |
| 6 | Read the next steps | 5 | Where to go after the first hour |

## 1. Clone the engine and the pack

Your organisation gives you two addresses. Put them in two variables so that the next commands paste as they are.

```
ENGINE_URL=<the address of the engine repository>
PACK_URL=<the address of your organisation's pack>
mkdir -p ~/workspace
git clone "$ENGINE_URL" ~/workspace/vstack
git clone "$PACK_URL" ~/workspace/manager-pack
```

The pack folder name is yours to choose. The commands below use `~/workspace/manager-pack`.

## 2. Put vstack on the path

```
export PATH="$HOME/workspace/vstack/bin:$PATH"
vstack setup --help
```

The second command prints the options of setup, which shows that the command is found.
Add the first line to your shell start file so that it holds in every terminal.

A workflow names skills, and a run reads them from `~/.agents/skills`. Link the skills of the engine into that folder once:

```
vstack link-skills --canonical ~/workspace/vstack/skills --targets ~/.agents/skills --skills $(ls ~/workspace/vstack/skills)
```

Each skill becomes a link to its folder in the engine checkout, so a later pull of the engine updates it.
Your pack may name more skill folders. Step 4 prints the command for those.

## 3. Create your private folder

`vstack setup` reads the questions of the pack from `setup.json` and writes only inside your private folder.
First preview it. A dry run asks the same questions, prints every file it would write and writes none.

```
vstack setup --pack ~/workspace/manager-pack --dry-run
```

It asks the questions on the terminal. Press Enter to take the default shown in brackets.
When the preview looks right, run it for real:

```
vstack setup --pack ~/workspace/manager-pack
```

Setup prints each file before it writes it and never replaces a file you edited. It ends with two lines:
an `export VSTACK_INSTANCE=...` line and the next command. Run the export line, and add it to your shell start file.

To answer from a file instead, write a JSON object of question ids and answers, then pass it with `--answers`.
No question is asked in that mode. The format is in [SETUP-JSON.md](SETUP-JSON.md).

```
vstack setup --pack ~/workspace/manager-pack --answers ~/answers.json
```

You can run setup again at any time. It asks only for what is missing.

## 4. Check the setup

```
vstack doctor --instance "$VSTACK_INSTANCE"
```

Doctor writes nothing. It prints one line per finding. A line starts with `ok`, `warn`, `FAIL` or `skip`, then a fixed id, then the words to act on.
It exits 1 when a `FAIL` line is present and 0 otherwise. A `warn` line never fails the run.

| # | Status | Meaning |
|---|---|---|
| 1 | `ok` | The check passed |
| 2 | `warn` | Worth fixing, and the run continues |
| 3 | `FAIL` | A required item is missing. Fix it and run doctor again |
| 4 | `skip` | The check does not apply, or you passed `--no-run` |

Fix the `FAIL` lines from the top. The id tells you which file or tool is meant. Doctor can run again as often as you like.

| # | Line | What to run |
|---|---|---|
| 1 | `FAIL skills: <name>: missing in <folder>` | The last `FAIL skills` line holds the whole command, `vstack link-skills ...`. Paste it, then run doctor again |
| 2 | `warn team-keys: team.json has no <key>, an optional value` | Nothing has to run. Set the value in `team.json` when your team has one. Until then a workflow reads it as `(not set)` |
| 3 | A `FAIL` line with an id of your pack | The words after the id are the pack's own and say what to install or where to sign in |
To see the findings as data, add `--json`. To run no program at all, add `--no-run`.
The finding ids are listed in [SETUP-JSON.md](SETUP-JSON.md).

## 5. Dry run one workflow

A dry run uses the sample evidence of the workflow, lands the draft as a file and posts nothing.
First print the prompt, which needs no harness and no model:

```
vstack render <workflow id> --dry-run --instance "$VSTACK_INSTANCE" --skills-dir ~/.agents/skills
```

When it stops with `pre-flight failed (skills)`, a skill is not linked yet. Run the link command of step 2, or the one doctor printed.

Then run it on your harness. The harness name is one of `claude`, `codex` or `kiro`:

```
vstack run <workflow id> --dry-run --harness claude --instance "$VSTACK_INSTANCE" --skills-dir ~/.agents/skills
```

The last lines show whether the contract was met. Your pack may name a smoke test, and doctor then runs this same dry run for you.

## 6. After the first hour

| # | When | Do |
|---|---|---|
| 1 | The pack changed | `git -C ~/workspace/manager-pack pull`, dry run each workflow you use, then write the new short commit on the `pack` line of `vstack.lock` |
| 2 | The engine changed | `git -C ~/workspace/vstack pull`, then the same dry runs, then the `vstack` line of `vstack.lock` |
| 3 | You want a rule of your own | Put a file at the same relative path as the pack file in your private folder, and give the reason in `overrides.json` |
| 4 | You see `warn overrides` | Add the missing reason to `overrides.json`. The form of `overrides.json` is in [SETUP-JSON.md](SETUP-JSON.md) |

Never commit your private folder to a public remote. Doctor fails when it finds one.
