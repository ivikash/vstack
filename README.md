<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/vstack-logo-dark.svg">
    <img src="assets/logo/vstack-logo.svg" alt="vstack" width="560">
  </picture>
</p>

## Define: install and write your first workflow

### Install in ten minutes

You need Python 3.9 or newer, git, and at least one of: Claude Code, Codex CLI, Kiro CLI, Kiro Crew.

**1. Clone and make every harness read the same skills.**

```bash
git clone https://github.com/ivikash/vstack ~/github/vstack
V=~/github/vstack/bin/vstack

$V link-skills --canonical ~/github/vstack/skills \
   --targets ~/.claude/skills ~/.codex/skills ~/.agents/skills ~/.kiro/skills ~/.kiro/crew/skills \
   --skills leadership-writing write-exec-update write-talent-card write-work-summary write-promo-doc \
            validate-writing rewrite rewrite-and-validate score-gate gather-evidence
```

Each harness directory now holds symlinks into this checkout. A `git pull` here updates all of
them; an existing real copy is moved aside, not deleted (`~/.local/state/vstack/skill-backups`).
Pass only the target directories for the harnesses you have.

**2. Create your instance from the example.** A private repository, committed with your work
e-mail, hosted only on your company's git server.

```bash
cp -r ~/github/vstack/example ~/work/my-instance
cd ~/work/my-instance && git init && git config user.email you@your-company.example
export VSTACK_INSTANCE=~/work/my-instance        # or pass --instance DIR on every command
```

Then edit, in this order:

| File | Change |
|---|---|
| `connectors.json` | bind each **connector** (`docs.read`, `chat.search`, `chat.draft`, ...) to the MCP server and tool your harness has. This is the only file that names real tools |
| `mcp-servers.json` | the servers those tools come from. `vstack gen-mcp --servers mcp-servers.json --target claude` prints the block for each harness's config |
| `glossary.md` | your company's words: what principles are called, the rating scale, level names. Only the keys you change |
| `workflows/program-update.json` | rename, set the `config` values (document id, channel, project), keep the connectors |
| `workflows/program-update.sample.json` | made-up evidence for dry runs. Real section names, invented values |

**3. Prove the definition is sound.** No model call, under a second.

```bash
$V check                      # invariants over workflows/
$V map                        # the estate derived from them: sources, writers, gates, sinks, ledgers, bots
cd ~/github/vstack && scripts/check.sh    # the public repo's own checks, including that your instance is private
```

**4. Dry run.** Sample evidence in, files out, nothing published, on whichever harness you have.

```bash
$V run ~/work/my-instance/workflows/program-update.json --harness claude --dry-run
#                                                    --harness codex | kiro | kirocrew | print
```

Which harness value is which: `claude`, `codex` and `kiro` run the prompt in a subprocess and wait.
`kirocrew` is the cron-worker path: it registers a one-shot scheduled job on the host and returns
`"status": "scheduled"`, so it is for live runs only. A `--dry-run` or `--no-publish` run on
`kirocrew` renders the prompt and registers nothing (`"status": "rendered"`). For a hand-driven
run on any host use `print` (or `vstack render`), follow the prompt yourself, then `vstack record`.

The command prints `meta.json` when the harness returns. Look for `"status": "ok"` or
`"known_gaps"` and `"contract": {"met": true}`. The run directory it names holds every artifact.

### Back up to Obsidian

Every document a workflow lands can have one copy in a notes vault (Obsidian or any folder of
markdown): `<vault>/<folder>/<title>.md`, one file per document in `documents.json`, overwritten in
place. The same inputs give byte-identical files and a second run writes nothing, so the vault is a
deterministic backup anyone can rebuild from the two repositories and the document system. The
decision records of both repositories are mirrored the same way, one file per ADR plus an index note.

```bash
$V vault init --path ~/notes/my-vault --folder "Documents/Landed" --adr-folder "Meta/Decisions"
#   writes <instance>/vault.json, creates the folder, prints the files sync would write (a dry run)
$V vault sync     # writes every configured document and ADR now, idempotent
$V vault check    # exit 1 and one `drift` line per document whose vault copy differs from the document system
```

`vault.json` (written by `vstack vault init`, every field named in `vault_config` in `bin/vstack`) names three things. The read
connector is the same tool the land stages read documents with, started on stdio. The frontmatter
keys are the ones your vault's contract wants, `source` included when the contract names its writers. The exclude list names documents to leave out. When the document system cannot be read, sync
takes the latest landed draft of that document and the copy says `status: landed-from-draft`. After
`vstack record`, the copy of the document that run landed in is refreshed. A full sync also removes
its own orphans: a copy whose source was renamed, renumbered or excluded goes, a note it did not write
stays (ADR 0027).

Per-event documents are covered too (ADR 0028). A one-pager, a talent card or a promotion draft is one
document per event, and nothing in `documents.json` names it. The `vault.json` key `folders` names each
document folder once, as `{chorus_folder_id, vault_subfolder, kind}`, and `docs` may name a single
document as `{id, subfolder, kind, title}`. Sync lists every folder through the same read connector and writes
`<folder>/<subfolder>/<title>.md` per document, `workflow: <kind>` and the sub-folder slug in `tags`.
Two titles that give one note name both take ` (<doc id>)`, so the result never depends on listing
order. A document already mirrored as a rolling document is not written twice. A folder whose listing
fails keeps every copy, since nothing there is known to be an orphan. The record stage finds the
document a run just landed by its id in the configured folders and writes that one copy at once. A
new one-pager reaches the vault without waiting for the next full sync. The engine writes into the
vault clone only: if the clone syncs somewhere (a bucket, a phone), your own batch pulls, runs
`vstack vault sync`, and pushes.

### Write your first workflow

A workflow is one JSON file. This is the example instance's workflow with a comment on each field:

```jsonc
{
  "id": "program-update",                 // lowercase-hyphen; names the run dir and ledger
  "kind": "writer",                       // writer | consumer | collector
  "component": "program",                 // partition; "hr" is the private one by default
  "trigger": {"cron": "29 8 * * 1-5", "timezone": "UTC", "events": []},
  "bot": "ProgramStatus",                 // the Kiro Crew bot that hosts it (bound on the Schedule page)
  "sources": [                            // connectors, never tool names; bound through connectors.json
    {"connector": "docs.read",   "ref": "${config.statusDocId}", "notes": "latest dated entries"},
    {"connector": "tasks.list",  "ref": "${config.taskProject}", "notes": "owner, due, status, last comment"},
    {"connector": "mail.search", "ref": "${config.meetingSummaryQuery}", "notes": "last ${config.lookbackDays} days"},
    {"connector": "chat.search", "ref": "${config.discussChannel}", "notes": "status and blockers"}
  ],
  "coverage": {"min_sources": 3},         // check fails a writer that reads fewer sources
  "cache": {"key": "program/${config.program}", "ttl_hours": 20},
  "writer": {"skill": "write-exec-update"},
  "gate": {"skill": "validate-writing", "doc_type": "exec-update",
           "min_passes": 2, "max_passes": 5, "coverage_bar": 85,
           "second_opinion": "codex"},    // optional independent critic
  "sink": {"connector": "chat.draft", "ref": "${config.postChannel}", "dry_run_path": "update.md"},
  "ledger": {"file": "program-update.jsonl",
             "fields": ["program", "overall_status", "red_sections", "green_by_dates", "open_action_items", "posted_to"]},
                                          // sample evidence: program-update.sample.json beside this file, by default
  "config": {"program": "Project Lantern", "statusDocId": "doc-0000", "taskProject": "project-0000",
             "meetingSummaryQuery": "\"Meeting summary\" Lantern", "discussChannel": "#lantern",
             "postChannel": "#lantern-leadership", "lookbackDays": 14}
}
```

Rules of thumb:

- **Connectors, not tools.** `chat.search` in the workflow, `slack-mcp / search` in `connectors.json`.
  Change the tool once, every workflow follows.
- **`${config.x}`** is substituted anywhere in the workflow, so ids and channels live in one block.
- **Three sources or more.** One source is a copy. Add a corroboration connector when your chat tool
  has an assistant you can ask, and put it in `coverage.require_connectors` so the check insists on it.
- **The sink is always a draft.** `chat.draft`, `docs.write` to a `[Draft]`, `mail.draft`. A connector
  that sends is a bug.
- **A private workflow** (`component: "hr"`) must name a `workspace`, and its ledger fields may not
  carry ratings, candidates or feedback text. `vstack check` refuses otherwise.

Full field reference: `schema/workflow.schema.json`. Validate with `$V check`.

## Commands

| Command | Does |
|---|---|
| `vstack render <workflow> [--harness h]` | print the prompt, run nothing |
| `vstack run <workflow> --harness h [--dry-run] [--no-publish] [--second-opinion h2] [--agent a] [--model m]` | pre-flight, render, execute, contract check, ledger line |
| `vstack check [--instance d]` | invariants over the workflows, including the document budget: a document-writing sink names `document: {kind: rolling, title}` or `{kind: per_event, event}` and the instance's `documents.json` lists it |
| `vstack map [--instance d] [--json]` | the estate derived from the workflows: sources, writers, gates, sinks, ledgers, bots |
| `vstack check-run <run-dir>` | contract check on an existing run directory |
| `vstack verify-skills --dirs ... --skills ...` | every named skill present and identical in every harness dir |
| `vstack link-skills --canonical d --targets ... --skills ...` | symlink the canonical skills into each harness dir |
| `vstack gen-cron --harness h [--instance d]` | crontab lines, or `kirocrew cron add` commands with the bot to bind to |
| `vstack gen-agent --harness kiro [--instance d]` | a Kiro CLI agent template whose tool surface is exactly `connectors.json` |
| `vstack gen-mcp --servers f --target h` | the MCP server block for one harness |
| `vstack new-workflow <id> --instance d [--like w] [--answers f] [--set k=v] [--defaults] [--out d]` | the fixed intake (ADR 0006): seven questions (what document, who reads it, when due, which sources, where it lands, what it must never contain, one example of a good one), each defaulting from the nearest existing workflow, then `workflows/<id>.json`, its `.sample.json`, `context/<id>/mistakes.md`, `context/<id>/example.md`, `adr/<id>/0001-*.md`, a `check` with the new file inside the instance and a dry run. Never overwrites |
| `vstack retro [--days n] [--trend-runs k]` | per-workflow runs, contract misses, gate passes, a scorecard trend table, flags for a field worse two runs in a row, recurring Known Gaps |
| `vstack record <run-dir> [--workflow f]` | stage 6 for any harness path: meta.json, `scorecard.json`, one `runs.jsonl` line (idempotent by run id). The rendered prompt tells the worker to run it, so an asynchronous run is counted too |
| `vstack reflect <run-dir> --age 24h\|7d [--render] [--dry-run]` | stage 7: `--render` prints the worker prompt that reads the landed document back into `landed-<age>.md`, then the engine drops the reader's own lines and escapes from the read-back (ADR 0022), cuts both sides to the span the run wrote (ADR 0020), canonicalises emphasised links, diffs by block, classifies each change (wording, fact, structure, deletion), writes `reflect-<age>.json`, fills `owner_edit_ratio`, and files proposals, mistakes and deletion counts in the instance context. A run whose section a later run re-landed is recorded as superseded and scores nothing, a ratio at or above 0.5 is recorded as suspect and files nothing (ADR 0021). `--dry-run` prints the diff and what would be filed, writes nothing |
| `vstack vault init --path d --folder f [--adr-folder a]` | write `vault.json`, create the folder, print the dry-run list of files `sync` would write |
| `vstack vault sync [--json] [--docs-only]` | one deterministic copy of every configured document (`<folder>/<title>.md`, read through the read connector, else the latest landed draft) and of every ADR (`<adr_folder>/<label>/`), overwritten in place, nothing written when nothing changed, orphans of a renamed or excluded source removed and reported under `removed` |
| `vstack vault check [--json]` | `same`, `drift`, `missing` or `unreadable` per document, exit 1 when any is not `same` |
| `vstack reflect --due` | every landed run 24 h or 7 d old that has no reflect of that age yet, one `<run-dir> --age <age>` per line |

Every command accepts `--instance DIR` or reads `$VSTACK_INSTANCE` and fills `--connectors`,
`--glossary` and `--workflows` from it. State lives under `~/.local/state/vstack`.

## License

MIT.
