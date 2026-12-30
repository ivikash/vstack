# The setup.json of a pack, and the findings of vstack doctor

`vstack setup` and `vstack doctor` hold no question and no check of any one organisation. A pack
supplies them in a file named `setup.json` in the top folder of the pack. This page is the whole format.
[ADR 0038](adr/0038-setup-and-doctor-read-their-questions-and-company-checks-from-the-pack.md) records why.

## The file

One JSON object. Every key is optional. A pack with no `questions` still gets the generic checks.

| # | Key | Type | Holds |
|---|---|---|---|
| 1 | `version` | number | `1`. Any other value is refused |
| 2 | `folder` | object | `ask`, the words of the question about the private folder, and `default`, its default |
| 3 | `questions` | list | The questions asked, in order. The format of one question is below |
| 4 | `skills` | list of strings | Skills that must be present. Doctor verifies each with `verify-skills` |
| 5 | `skill_dirs` | list of strings | Other skill folders where the same skills must be identical. `${home}` and `~` expand |
| 6 | `smoke_test` | object | `workflow`, `harness` (default `claude`, one of `claude`, `codex`, `kiro`) and `timeout` in seconds (default 600) |
| 7 | `checks` | list | The checks the pack declares as commands. The format of one check is below |
| 8 | `next` | list of strings | Lines `setup` prints after its own `next: vstack doctor` line, each as `then: <line>`, with `${folder}` and `${pack}` filled in. A pack uses it for what a manager does after the doctor, such as registering the scheduled jobs |

## A question

| # | Key | Required | Holds |
|---|---|---|---|
| 1 | `id` | yes | Lowercase words joined by hyphens. Unique. `folder` is taken |
| 2 | `ask` | yes | The words of the question, as the terminal prints them |
| 3 | `type` | no | `text` (default), `list` (words separated by spaces or commas, stored as a list), or `path` (a file that must exist) |
| 4 | `default` | no | A string, or a list for `type` list. May use the generic sources below |
| 5 | `required` | no | `true` makes an empty answer an error. Default `false`. An empty answer to a question that is not required stores nothing: the key stays out of `team.json`, a workflow reads `${team.<key>}` as `(not set)`, the prompt then carries one rule that says to skip what needs the value, and doctor names the key as a warning |
| 6 | `pattern` | no | A regular expression. The answer, or each item of a list, must match it |
| 7 | `actions` | yes | What the answer does. At least one action |

### The generic sources of a default

A default and a `to` path may use these names. A name that is not listed stays as written.

| # | Name | Value |
|---|---|---|
| 1 | `${login}` | The login name of the user running setup |
| 2 | `${timezone}` | The time zone of the host: `$TZ`, `/etc/timezone`, or the target of `/etc/localtime`, else `UTC` |
| 3 | `${home}` | The home directory |
| 4 | `${folder}` | The private folder |
| 5 | `${pack}` | The pack folder |
| 6 | `${answers.<id>}` | The answer of an earlier question. A list is its items joined by one space |
| 7 | `${team.<key>}` | A value stored by an earlier question |

A path pattern is a default that holds a path, such as `~/workspace/${login}-team-data`.

### The four actions

Each action is an object with `do` and the keys below.

| # | `do` | Keys | Does |
|---|---|---|---|
| 1 | `store` | `key`, optional `value` | Stores the answer under the dotted key of `team.json`. With `value`, stores that text instead, in which `${answer}` and `${slug}` (the answer as a file name word) are filled. `pack` is the pointer and cannot be a key |
| 2 | `folder_per_item` | `template`, `to` | For a `list` question. Copies the folder `template` of the pack once per item to `to`, which must hold `${item}`. The question needs a `store` action with no `value` so that doctor can read the list back |
| 3 | `copy` | `to` | For a `path` question. Copies the named file to `to` |
| 4 | `write` | `template`, `to` | Writes the file `template` of the pack, with its names filled, to `to` |

In a template file and in a `to` path, `${item}`, `${slug}`, `${answer}`, `${answers.<id>}` and `${team.<key>}` are filled.
`${json.<id>}` is the answer as JSON, for a generated JSON file. Any other `${...}`, such as `${instance}` or `${data}`, stays as written, so a template can hold the reference a workflow expands later.
Every `to` must stay inside the private folder and every `template` inside the pack. A path that leaves them stops setup before any write.

### The time zone of a schedule

A question whose default is `${timezone}` and that stores its answer says that the pack asks every manager for a time zone.
`vstack check` then refuses a workflow file of the pack that has a `trigger.cron` and a `trigger.timezone` other than `${team.<that key>}`.
`vstack gen-cron` expands the key, so each manager's job runs on that manager's clock ([ADR 0039](adr/0039-a-pack-workflow-takes-its-post-record-step-and-its-time-zone-from-the-private-folder.md)).

### The two reserved keys of `team.json`

`pack` is the pointer to the pack. `post_record` is a command the engine runs after the record of a workflow that has no `record.post_record` of its own.
Neither is a team value and no question may store under either.

## A check the pack declares

Doctor runs each one as a shell command line. The command runs in the private folder.
These variables are set: `VSTACK_INSTANCE` and `VSTACK_DATA` (the private folder), `VSTACK_PACK`, and one `VSTACK_TEAM_<KEY>` per value of `team.json`.
The key `bot.name` is `VSTACK_TEAM_BOT_NAME`. A list is its items joined by one space.

| # | Key | Required | Holds |
|---|---|---|---|
| 1 | `id` | yes | Lowercase words joined by hyphens. Not an id of the engine and not used twice |
| 2 | `severity` | yes | `required` makes a failure a `FAIL` line and exit 1. `warning` makes it a `warn` line |
| 3 | `command` | yes | One shell command line. Exit 0 is a pass |
| 4 | `on_fail` | yes | The words printed when the check fails. Doctor adds the reason in brackets |
| 5 | `timeout` | no | Seconds, default 20. A command that runs longer is stopped with its children and is a finding |
| 6 | `ok` | no | The words printed on a pass. Default `passes` |

A command that does not exist ends with exit 127. It is a finding, never a crash.
Doctor runs the commands of the pack, so read a pack before you trust it. `--no-run` runs none of them.

## A worked example

```
{
  "version": 1,
  "folder": { "ask": "Where should your private folder live?", "default": "~/workspace/${login}-team-data" },
  "questions": [
    { "id": "team", "ask": "What is your team called?", "required": true,
      "actions": [ { "do": "store", "key": "name" }, { "do": "store", "key": "slug", "value": "${slug}" } ] },
    { "id": "reports", "ask": "Who reports to you? Separate the names with spaces.", "type": "list", "required": true,
      "pattern": "^[a-z][a-z0-9-]*$",
      "actions": [ { "do": "store", "key": "reports" },
                   { "do": "folder_per_item", "template": "templates/person", "to": "people/${item}" } ] },
    { "id": "scope", "ask": "Path of a text file with your team scope, or Enter to add it later.", "type": "path",
      "actions": [ { "do": "copy", "to": "context/scope/${team.slug}.md" } ] }
  ],
  "skills": ["write-exec-update"],
  "smoke_test": { "workflow": "weekly-note", "harness": "claude" },
  "checks": [
    { "id": "harness-on-path", "severity": "required", "command": "command -v claude",
      "on_fail": "Install the harness and put it on the path." }
  ]
}
```

An answers file for it is a JSON object of question ids. It may also hold `folder`, the private folder.

```
{ "team": "Harbor Telemetry", "reports": ["mira", "joss"], "folder": "~/workspace/tessa-team-data" }
```

## What setup writes

| # | File | Holds |
|---|---|---|
| 1 | `team.json` | The `pack` pointer first, then every stored answer. A rerun keeps a key it already holds unless `--force` is given |
| 2 | `vstack.lock` | `vstack <commit>` and `pack <commit>`, the short commits of the two checkouts |
| 3 | The files of the actions | One folder per list item, the copied file, the written files |

Setup never writes outside the private folder. A file that exists and differs is kept unless `--force` is given.

## The findings of doctor

A line is `<status> <id>: <words>`. The status is `ok`, `warn`, `FAIL` or `skip`. The ids of the engine are fixed.
A pack check adds its own id. Doctor exits 1 when any line is `FAIL`.

| # | Id | Fails (`FAIL`) when | Warns (`warn`) when |
|---|---|---|---|
| 1 | `pack` | The private folder or `team.json` is missing, `team.json` has no `pack` key, or the pack folder is gone | Never |
| 2 | `setup-file` | `setup.json` is missing, is not JSON or breaks the format above | Never |
| 3 | `engine-commit` | Never | `vstack.lock` is missing or has no `vstack` line, the engine is not a git checkout, or the pin differs from the checkout |
| 4 | `pack-commit` | Never | The same three cases for the pack |
| 5 | `team-keys` | A key stored by a required question is missing or empty in `team.json` | A key stored by a question that is not required is missing. The line names the key and the question. A workflow reads such a value as `(not set)` |
| 6 | `setup-files` | A file that a required `copy` or `write` question makes is missing | Never |
| 7 | `workflow-keys` | A workflow of either root names a `${team.<key>}` that `team.json` does not hold and that no question stores as an optional value. The line names the workflow | Never |
| 8 | `list-folders` | A list item has no folder. The line names the item | Never |
| 9 | `invariants` | `vstack check` reports a failure. One of them: the `pack` key of `team.json` names a folder with no `setup.json` and no `workflows` folder, or the private folder itself | Never |
| 10 | `overrides` | Never | The private folder replaces a pack file and `overrides.json` gives no reason for it |
| 11 | `home-paths` | A file of the private folder or the pack holds another user's `/home/<name>/` or `/Users/<name>/` path. The line names `file:line` | Never |
| 12 | `public-remote` | The private folder has a remote on a public code host | Never |
| 13 | `skills` | A skill the pack names is missing, differs between folders or has a bad frontmatter. After the missing skills, one more line holds the `vstack link-skills` command that links them from the engine | Never |
| 14 | `smoke-test` | The program of the harness is not installed (the line names the program), or the dry run of the smoke-test workflow leaves the contract unmet, times out or prints no result. `skip` when the pack names none | Never |

`overrides.json` is a small file in the private folder. It maps the relative path of a pack file you replaced to the reason, one sentence:

```
{ "context/weekly-note/rules.md": "One extra rule for the harbor team." }
```

Doctor allows your own login name and your own home directory name in a home path. Write `~` in a file where you can.
The smoke test is a dry run through `vstack run --dry-run`. Its run, cache and ledger folders are a scratch folder that is removed afterwards.
