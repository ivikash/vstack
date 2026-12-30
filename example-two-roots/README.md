# The two-root example: a pack beside a private folder

[example/](../example/README.md) is an instance in one folder. This example is the same idea in two
folders, for a group of managers who share their workflows and keep their people files apart. Every
name in it is invented.

```
example-two-roots/
  pack/                                    shared by every manager, no people data
    workflows/weekly-note.json             the one workflow
    workflows/weekly-note.sample.json      made-up evidence for a dry run
    context/weekly-note/rules.md           the rules every manager gets
    connectors.json, glossary.md           the tool bindings and the words of the organisation
    setup.json                             the questions of `vstack setup` and one declared check of `vstack doctor`
    templates/person/person.json           the file made once per direct report
  private/                                 one manager's own folder
    team.json                              the pack pointer and the team values
    vstack.lock                            the engine commit and the pack commit
    context/weekly-note/rules.md           the override: replaces the pack file of the same path
    people/mira/person.json                one invented person
```

## The three files of a private folder

| # | File | Holds | Form |
|---|---|---|---|
| 1 | `team.json` | The pack pointer and the team values | A JSON object. `"pack"` is a directory: absolute, starting with `~`, or relative to the private folder. Every other key is a team value |
| 2 | `vstack.lock` | The commits the workflows were last dry-run against | `vstack <commit>` on one line and `pack <commit>` on another |
| 3 | Any file of the pack, at the same relative path | An override | The private file replaces the pack file. Nothing is merged |

`team.json` of this example:

```
{
  "pack": "../pack",
  "name": "Harbor Telemetry",
  "timezone": "UTC"
}
```

## What a workflow of the pack writes

| # | Reference | Expands to |
|---|---|---|
| 1 | `${instance}/<path>` | The private file when it exists, else the pack file, else the private path |
| 2 | `${data}/<path>` | The path in the private folder, always. Use it for people files and run-time state |
| 3 | `${team.<key>}` | A value of `team.json`. A nested value is `${team.<key>.<key>}` |
| 4 | `${config.<key>}` | A value of the workflow's own `config` block, as in every instance |

`weekly-note.json` uses the first three. Its gate reads `${instance}/context/weekly-note/rules.md`,
which is the private file here. Its writer reads `${data}/people/mira/person.json` and `${team.name}`.

## Try it

```
vstack check --instance example-two-roots/private
```

It prints the workflow count, the pack, one line per override and the verdict:

```
workflows: 1
pack: <checkout>/example-two-roots/pack
  override context/weekly-note/rules.md
invariants: PASS
```

```
vstack render weekly-note --dry-run --instance example-two-roots/private --skills-dir skills
```

It prints the prompt of the pack workflow, found by its id. A workflow that neither folder holds
gives one line that names the id and the two `workflows/` folders searched.

`check` also prints two warnings here, because `vstack.lock` pins an earlier commit of this
repository for the engine and for the pack. In your own setup the pack is its own checkout. Move
each pin after a dry run of every workflow.

`scripts/check.sh` runs both commands in its group `two-roots`.

## Set up a private folder from the pack

`pack/setup.json` holds four invented questions and one declared check. `answers.json` answers them.
This makes a private folder in a scratch place, with no prompt, and checks it:

```
vstack setup --pack example-two-roots/pack --instance /tmp/harbor-private --answers example-two-roots/answers.json
vstack doctor --instance /tmp/harbor-private
```

Doctor exits 0. Remove the key `name` from `/tmp/harbor-private/team.json` and run it again.
It exits 1 and prints `FAIL team-keys` with the key and the question. `scripts/check.sh` runs this in its group `setup`.
The format of `setup.json` is in [docs/SETUP-JSON.md](../docs/SETUP-JSON.md).
