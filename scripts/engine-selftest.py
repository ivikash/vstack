#!/usr/bin/env python3
"""Engine self-test: seven behaviours proven against a throwaway instance, no model call, seconds.

  record-replace   `vstack record` twice on one run id leaves ONE runs.jsonl line and the latest verdict wins
  gather-steps     the rendered prompt carries gather.order and gather.step_0 before the sources
  instance-var     `${instance}` in record.post_record and config expands to the workflow's own instance
  no-schedule      `vstack run --harness kirocrew --no-publish` registers nothing (no command.txt, status rendered)
  extra-checklist  gate.extra_checklists renders into the GATE section, `check` fails a missing file and a writer
                   that lacks a checklist named in <instance>/gate-policy.json required_extra_checklists
  style-rules      scripts/style-check.py self-test passes, gate-policy.json required_style_rules renders the
                   countable-rules line into the GATE section, `check` fails a writer whose gate opts out of them,
                   `check-run` marks a draft with a finding unmet and passes once it is fixed
  new-workflow     the seven intake questions of ADR 0006 in order, defaults from the nearest workflow, the five files plus a
                   dry run, `check` passes on the view, never overwrites, refuses a bad regex, --defaults takes all seven
  reflect-span     `vstack reflect` on a two-section rolling document scores only the span the run wrote: a whole-document
                   read-back (title, status table, the previous run's section, an About edited by the owner) and the
                   draft's own About block give 0 changes, no proposal, no deletion count (ADR 0020)
  reflect-markup   a link read back as `[**x**](u)` for the draft's `**[x](u)**` is not an edit: alone it is 0 changes,
                   beside a real wording edit in the same row the proposed regex names the removed words and carries no
                   emphasis marker, and the filed before and after text agree on the spelling (ADR 0020). `--dry-run`
                   prints the diff and writes nothing
  act-stage        a workflow whose stages.order lists `act` and that has an `actions` block renders stage 4a between the
                   gate and the contract check: the note, then each action with its connector bound, tool, when (every run
                   when the workflow gives none) and every other field as written, a `${config.x}` expanded, a backtick and
                   a brace kept, an object or a list as JSON, the compose_box guard of a guarded connector. A dry run and a
                   no-publish run list the actions and make none. The prompt under --run-root is the rendered prompt. A
                   workflow with no act stage renders without stage 4a and with the one-write rule, the same bytes before
                   and after an act stage came and went. `check` prints one line naming the workflow, and render stops at
                   pre-flight, for `act` with no `actions`, `actions` with no `act`, an `actions` value that is empty, null
                   or a note alone, an action with no connector, an action that is not an object, and `act` placed before
                   the gate (ADR 0032)
  prompt-refs      a `${config.x}` expands wherever render writes it (a source ref, a window text, gather.order,
                   draft_contract, writer.extra_inputs, an action field, a list and an object inside an action) and to
                   any depth (a value that names a value that names `${instance}`). An empty value expands to nothing.
                   A value of the run that `args` declares with `what` and `from` stays as its reference and the prompt
                   names it under `Values of this run`, only in the modes whose prompt holds the reference. `check`
                   prints one line naming the workflow and the name, and render stops at pre-flight, for a typo of a
                   real key, a typo of `instance`, a value that names itself (it ends, it never grows), a key of an
                   object value that is not there, an `args` entry that is a plain string, and a declared value that
                   config also defines. A workflow that holds no such reference renders the same bytes before and
                   after (ADR 0033)
  two-roots        an instance whose team.json names a pack is two roots, the private folder first and the pack second
                   (ADR 0037). A private folder with no workflow of its own passes `check`, renders, lists in `map` and
                   `gen-cron`, and `check-run`, `record` and `new-workflow` find the pack workflow. `${instance}/<path>`
                   is the file of the first root that holds it, and the private path when neither does. The connectors,
                   the glossary, gate-policy.json, documents.json, a `draft_contract.checks` script and the sample twin
                   come from the pack until the private folder holds its own. An instance with no pack prints what it did
  data-var         `${data}` is the private folder even when the pack holds the same path, `${instance}` alone is the
                   private folder too, and in an instance with no pack both are the instance
  team-values      `${team.<key>}` expands from team.json of the private folder, to any depth and through a config value.
                   `check` prints one line naming the workflow and the missing key, and render stops at pre-flight
  shadow-list      `check` prints `pack:` and one `override <path>` line per pack file the private folder replaces
  pack-lock        vstack.lock holds `vstack <commit>` and `pack <commit>` on two lines, the engine pin is read from its
                   own line, and a pack checkout at another commit prints a warning in the form of the engine warning
  render-by-id     `render <id>` finds the workflow through the roots, a path under the private folder finds the pack
                   file, and a missing workflow is one line naming the id and the folders searched, exit 1, no traceback
  setup-dry-run    `vstack setup --dry-run` names every file it would write and writes nothing
  setup-answers    `vstack setup --pack <pack> --answers <file>` reads the questions of the pack's setup.json and writes only
                   inside the private folder: team.json with the `pack` pointer first and the stored answers, vstack.lock
                   with the engine and pack commits, one folder per list item from a template folder, a file from a
                   template, a named file copied. Each file is printed before it is written. A missing answer, an answer
                   that breaks its pattern, an unknown id, a path outside the folder and a broken setup.json each stop
                   setup before any write, in one plain line. The last line is the next command (ADR 0038)
  setup-rerun      a rerun on an existing folder reads the stored answers, asks only what is missing, keeps a file that
                   differs and a stored answer unless --force is given
  setup-terminal   with no --answers the questions come from standard input, an empty line takes the default and a bad
                   answer is asked again
  doctor-generic   `vstack doctor --instance <private>` prints one line per finding with a fixed id, writes nothing and
                   exits 0 on a good folder, --json prints the findings
  doctor-answers   a required answer removed from team.json is exit 1 with the key and the question named, and the
                   workflow that needs the key is named too
  doctor-folders   a list item with no folder is a failure naming the item
  doctor-lock      a lock at another commit, or no lock, is a warning
  doctor-shadow    an override with no reason in overrides.json is a warning
  doctor-paths     another user's home path in the private folder or the pack is a failure with its line
  doctor-remote    a public remote on the private folder is a failure
  doctor-smoke     a missing skill is a failure, a dry run of the smoke-test workflow ends with the contract met or fails
                   naming what is unmet, --no-run runs no program
  doctor-pack      no folder, no team.json, a pack that is gone and a broken setup.json are findings and never a traceback
  doctor-commands  a check the pack declares runs with a timeout, and a missing command, a timeout and a failure are
                   findings with the words of the pack

  override-walk    only a file under workflows/ or context/, or a root file the engine reads, is listed as an override:
                   a README, an ignore file, a tools folder and a people folder that both roots hold are not (ADR 0039)
  private-post-record  `post_record` of the private team.json runs after the record of a workflow that carries no
                   post-record step of its own, a workflow's own step wins, and the line about it goes to standard error
  cron-team-zone   gen-cron expands ${team.<key>} in trigger.cron and trigger.timezone, and check refuses a pack workflow
                   whose schedule time zone is not the key under which the pack's setup.json stores the host time zone
  run-json         a failing post-record step never breaks the JSON `run` prints, doctor reads the result of the
                   smoke test from the last JSON object of the output, and `run` judges a contract pattern that names
                   a config value with that value, as check-run and record do
  optional-team-value  a key that a question which is not required stores, and that team.json lacks, reads as
                   `(not set)` in check and render, is never written to the file, and doctor names it as a warning.
                   A key no question stores still fails. The last skills line of doctor is the link command (ADR 0041)
  pack-marker      check fails when the pack key names a folder with no setup.json and no workflows folder, or the
                   private folder itself (ADR 0041)
  harness-missing  `run` on a harness whose program is not installed prints one line that names the program and what
                   to install, exits 1 and prints no traceback, and the smoke test of doctor says the same (ADR 0042).
                   A prompt that shows a team value as `(not set)` carries one rule: skip what needs it (ADR 0042)
  reflect-image    an image the document store took in reads back under a media path and is the draft's image of the
                   same alt text: 0 changes. An http target, another alt text and an image inside a paragraph stay
                   changes, two images with one alt text pair in order (ADR 0043)
  reflect-learned  a deletion whose key a "do not write section" entry of the workflow names stays in the record as
                   learned, moves no count and never rewrites the workflow file. A workflow with no such entry counts
                   as before, and reflect-<age>.json holds what the reflect filed (ADR 0043)
  reflect-fact-cut a fact row is cut around the first character that differs and goes to reflect-facts.md as open,
                   never to the mistakes log. Two sides that are one text as cells get no row and one line on standard
                   error. `reflect --facts` prints the open rows (ADR 0043)
  reflect-inside   a rolling title has one owner. An inner workflow that writes cells (`inside`, `columns`) is
                   not_compared and the outer run it landed in is compared without its columns. An inner workflow with a
                   section of its own (`own_section`) leaves both compared as before. `check` fails on no owner, two
                   owners, a wrong `inside` and `own_section` beside `columns`. An unreadable workflow file gives
                   not_judged, exit 0 and no file (ADR 0043)

Exit 1 on the first failure. Run by scripts/check.sh (group `engine`).
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent.parent
VSTACK = HERE / "bin" / "vstack"
EXAMPLE = HERE / "example"

def sh(*args, env=None, check=True):
    r = subprocess.run([sys.executable, str(VSTACK), *args], capture_output=True, text=True, env=env)
    if check and r.returncode not in (0, 2):
        sys.exit(f"FAIL {' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r

def main():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vstack-selftest-"))
    try:
        inst = tmp / "inst"
        shutil.copytree(EXAMPLE, inst)
        # the behaviours below mutate one workflow and assert on `check` over the whole copied instance, so the
        # copy keeps program-update only. A second example workflow made this selftest fail in 5 of 6 ablation
        # replicates on 12/06/2026 and three agents edited this file to get past it (second-workflow behaviour)
        wf_path = inst / "workflows" / "program-update.json"
        for p in (inst / "workflows").glob("*.json"):
            if p.name not in ("program-update.json", "program-update.sample.json"):
                p.unlink()
        assert wf_path.exists(), "example/workflows/program-update.json is the selftest fixture"
        wf = json.load(open(wf_path))
        marker = tmp / "post-record-ran.txt"
        wf["gather"] = {"order": "generator first, then ledger", "step_0": "run `echo step-zero` before any source",
                        **({"read_only": wf["gather"]["read_only"]} if isinstance(wf.get("gather"), dict) and wf["gather"].get("read_only") else {})}
        wf["record"] = {"post_record": f"{sys.executable} -c \"import pathlib; pathlib.Path('{marker}').write_text(open('${{instance}}/vstack.lock').read())\""}
        wf.setdefault("config", {})["instanceRoot"] = "${instance}"
        wf_path.write_text(json.dumps(wf, indent=2))
        runs = tmp / "runs"; ledger = tmp / "ledger"; cache = tmp / "cache"
        common = ["--instance", str(inst), "--run-root", str(runs), "--ledger-root", str(ledger), "--cache-root", str(cache),
                  "--skills-dir", str(HERE / "skills")]

        # gather-steps + instance-var in the prompt
        r = sh("render", str(wf_path), *common)
        prompt = r.stdout
        assert "Order: generator first, then ledger" in prompt, "gather.order not rendered"
        assert "Step 0 (before any source below): run `echo step-zero`" in prompt, "gather.step_0 not rendered"
        i_order, i_src = prompt.index("Order: generator"), prompt.index("- connector `")
        assert i_order < i_src, "gather.order rendered after the sources"
        assert "${instance}" not in prompt, "${instance} left unexpanded in the prompt"
        print("gather-steps  ok")

        # cache-clock: a run that reused the cache never refreshes last-evidence.json (ADR 0025)
        diff_stage = prompt[prompt.index("## 2. DIFF"):prompt.index("## 3. WRITE")]
        assert "only when this run fetched fresh evidence, copy" in diff_stage, "DIFF copies the cache on every run"
        assert "leaves\nlast-evidence.json untouched (content and mtime)" in diff_stage, "DIFF does not tell a reusing run to leave the cache alone"
        print("cache-clock   ok")

        # no-schedule: kirocrew harness with --no-publish must not call the host CLI
        r = sh("run", str(wf_path), "--harness", "kirocrew", "--no-publish", *common)
        run_dirs = sorted((runs / wf["id"]).glob("kirocrew-*"))
        assert run_dirs, "no run dir created"
        rd = run_dirs[-1]
        assert not (rd / "command.txt").exists(), "kirocrew no-publish run wrote command.txt (it tried to schedule)"
        meta = json.load(open(rd / "meta.json"))
        assert meta["result"]["status"] == "rendered", meta["result"]
        print("no-schedule   ok")

        # record-replace + instance-var in post_record
        (rd / "draft.md").write_text("# draft\n\nbody\n")
        (rd / "result.json").write_text(json.dumps({"status": "ok", "mode": "no-publish"}))
        sh("record", str(rd), "--instance", str(inst), "--ledger-root", str(ledger))
        lines1 = (ledger / "runs.jsonl").read_text().splitlines()
        first = json.loads(lines1[-1])
        assert marker.exists() and marker.read_text().strip().startswith("vstack"), "post_record did not expand ${instance} to the run's instance"
        # make the run pass the generic contract now (gate.md) and record again
        (rd / "gate.md").write_text("pass 1: fail\npass 2: pass\n")
        sh("record", str(rd), "--instance", str(inst), "--ledger-root", str(ledger))
        lines2 = (ledger / "runs.jsonl").read_text().splitlines()
        ids = [json.loads(l)["run_id"] for l in lines2]
        assert len(lines2) == len(lines1), f"rerun appended a second line ({len(lines1)} -> {len(lines2)})"
        assert ids.count(first["run_id"]) == 1, "run id appears twice"
        second = [json.loads(l) for l in lines2 if json.loads(l)["run_id"] == first["run_id"]][0]
        assert second["recorded_by"] == "vstack record" and second != first, "second record did not replace the line"
        print("record-replace ok")
        print("instance-var  ok")

        # extra-checklist: gate.extra_checklists renders into the GATE section, `check` fails a missing file,
        # and gate-policy.json required_extra_checklists fails a writer whose gate lacks the checklist
        style = inst / "style.md"
        style.write_text("# Style\n\n- **lead-with-outcome**: the first sentence states the result.\n")
        wf = json.load(open(wf_path))
        wf["gate"]["extra_checklists"] = ["${instance}/style.md"]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("render", str(wf_path), *common)
        assert f"further checklist rules, each scored the same way: {inst.resolve()}/style.md" in r.stdout, "extra_checklists not rendered in the GATE section"
        assert "${instance}" not in r.stdout, "${instance} left unexpanded in extra_checklists"
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed with an existing checklist:\n{r.stdout}{r.stderr}"
        wf["gate"]["extra_checklists"] = ["${instance}/missing.md"]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "does not exist" in r.stdout + r.stderr, "check passed a checklist file that does not exist"
        wf["gate"].pop("extra_checklists")
        wf_path.write_text(json.dumps(wf, indent=2))
        (inst / "gate-policy.json").write_text(json.dumps({"required_extra_checklists": ["${instance}/style.md"]}))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "required checklist" in r.stdout + r.stderr, "check passed a writer that lacks the required checklist"
        wf["gate"]["extra_checklists"] = ["${instance}/style.md"]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed a writer that carries the required checklist:\n{r.stdout}{r.stderr}"
        print("extra-checklist ok")

        # style-rules: the countable style checks the instance names apply to every writer, in the prompt, in
        # `check` (no opt-out) and in `check-run` (a finding is unmet)
        r = subprocess.run([sys.executable, str(HERE / "scripts" / "style-check.py"), "--selftest"], capture_output=True, text=True)
        assert r.returncode == 0, f"style-check --selftest failed:\n{r.stdout}{r.stderr}"
        rules = inst / "style-rules.json"
        rules.write_text(json.dumps({"max_words_per_sentence": 40, "weasel_words": ["several"], "date_without_year": True,
                                     "iso_dates": True, "url_as_label": True, "semicolons": True, "em_dashes": True,
                                     "exempt_line_prefixes": ["Sources:"]}))
        (inst / "gate-policy.json").write_text(json.dumps({"required_extra_checklists": ["${instance}/style.md"], "required_style_rules": "${instance}/style-rules.json"}))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed with a valid required_style_rules:\n{r.stdout}{r.stderr}"
        r = sh("render", str(wf_path), *common)
        assert "Countable rules (every finding is a blocker" in r.stdout and "style-check" in r.stdout, "required_style_rules not rendered into the GATE section"
        assert str(rules.resolve()) in r.stdout or str(rules) in r.stdout, "the rules path is not named in the GATE section"
        wf = json.load(open(wf_path)); wf["gate"]["style_rules"] = False; wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "does not run the required style rules" in r.stdout + r.stderr, "check passed a writer whose gate opts out of the style rules"
        wf["gate"].pop("style_rules"); wf_path.write_text(json.dumps(wf, indent=2))
        (inst / "gate-policy.json").write_text(json.dumps({"required_extra_checklists": ["${instance}/style.md"], "required_style_rules": "${instance}/missing-rules.json"}))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "does not exist" in r.stdout + r.stderr, "check passed a required_style_rules file that does not exist"
        (inst / "gate-policy.json").write_text(json.dumps({"required_extra_checklists": ["${instance}/style.md"], "required_style_rules": "${instance}/style-rules.json"}))
        # check-run: a run whose draft carries a date with no year is unmet on the style rule, met once fixed
        (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\nThe worker ran out of memory on 11/20 and several tasks stalled.\n")
        (rd / "gate.md").write_text("passes: 2\n"); (rd / "brief.md").write_text("a\nb\nc\n"); (rd / "diff.md").write_text("first run\n")
        (rd / "evidence.json").write_text(json.dumps({"sources": [], "evidence_hash": "x"}))
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert r.returncode != 0 and "style date-without-year" in out and "style weasel-word" in out, f"check-run did not report the style findings:\n{out}"
        (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\nThe worker ran out of memory on 11/20/2026 and 3 tasks stalled.\n")
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert "style " not in out.replace("style rules:", ""), f"check-run still reports a style finding on the fixed draft:\n{out}"
        print("style-rules   ok")

        # script-checks: draft_contract.checks runs an instance script on draft.md inside check-run, each stdout line
        # of a non-zero exit is one unmet item, a passing script adds none, the script path and args expand ${instance},
        # the rule renders into the Done-means block, and `check` refuses a missing script or a rule with no why (ADR 0023)
        chk = inst / "count-rows.py"
        chk.write_text("import sys\nt = open(sys.argv[1]).read()\nneed = int(sys.argv[2])\nn = t.count('\\n| r')\n"
                       "print('count-rows: PASS') if n >= need else print(f'table has {n} rows, expected {need}')\nsys.exit(0 if n >= need else 1)\n")
        wf = json.load(open(wf_path))
        wf.setdefault("draft_contract", {})["checks"] = [{"script": "${instance}/count-rows.py", "args": ["2"], "why": "every person owns a row (selftest)"}]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed a checks rule whose script exists:\n{r.stdout}{r.stderr}"
        r = sh("render", str(wf_path), *common)
        assert "draft.md script checks" in r.stdout and f"{inst.resolve()}/count-rows.py" in r.stdout, "draft_contract.checks not rendered into the Done-means block"
        (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\n| # | Name |\n|---|---|\n| r1 | a |\n")
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert r.returncode != 0 and "count-rows.py table has 1 rows, expected 2" in out, f"check-run did not report the script finding:\n{out}"
        (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\n| # | Name |\n|---|---|\n| r1 | a |\n| r2 | b |\n")
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert r.returncode == 0 and "count-rows" not in out.replace("count-rows: PASS", ""), f"check-run still reports the script on a passing draft:\n{out}"
        # check-instance-env: a command that is given --instance exports it, so a script the command starts reads the
        # same private folder. A check script that reads $VSTACK_INSTANCE gets the folder of --instance also when the
        # shell that called the engine never set the name (ADR 0040)
        envchk = inst / "env-check.py"
        envchk.write_text("import os, sys\nmine = os.environ.get('VSTACK_INSTANCE', 'unset')\n"
                          "print('env-check: PASS') if mine == sys.argv[2] else print(f'the private folder is {mine}')\nsys.exit(0 if mine == sys.argv[2] else 1)\n")
        saved_checks = json.load(open(wf_path))["draft_contract"]["checks"]
        wf = json.load(open(wf_path))
        wf["draft_contract"]["checks"] = saved_checks + [{"script": "${instance}/env-check.py", "args": [os.path.abspath(str(inst))], "why": "a check script reads the private folder of the command (selftest)"}]
        wf_path.write_text(json.dumps(wf, indent=2))
        bare = {k: v for k, v in os.environ.items() if k != "VSTACK_INSTANCE"}
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), env=bare, check=False)
        out = r.stdout + r.stderr
        assert r.returncode == 0 and "the private folder is" not in out, f"a check script did not get the private folder of --instance:\n{out}"
        wf["draft_contract"]["checks"] = saved_checks
        wf_path.write_text(json.dumps(wf, indent=2))
        print("check-instance-env ok")
        wf["draft_contract"]["checks"] = [{"script": "${instance}/missing.py", "why": "x"}]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "names a script that does not exist" in r.stdout + r.stderr, "check passed a checks rule whose script is missing"
        wf["draft_contract"]["checks"] = [{"script": "${instance}/count-rows.py"}]
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode != 0 and "needs script and why" in r.stdout + r.stderr, "check passed a checks rule with no why"
        wf["draft_contract"].pop("checks"); wf_path.write_text(json.dumps(wf, indent=2))
        print("script-checks ok")

        # compose-box: a sink connector whose connectors.json entry carries `compose_box` renders the read-first rule into
        # LAND, and check-run reads result.json: a live landing with `replaced_existing` or without `compose_box` is unmet,
        # a kept box with no `compose box kept: <words>` line in draft.md is unmet, a recorded box (empty, or kept and echoed)
        # is met, a dry-run landing (a path) is not checked, and a connector with no guard is not checked (ADR 0024)
        conns = json.load(open(inst / "connectors.json"))
        conns["connectors"]["chat.draft"]["compose_box"] = {"read": {"server": "chat-mcp", "tool": "list_drafts", "args": {}, "match": "an entry attached to the target's box"},
                                                            "keep_with": {"location": "drafts"}, "why": "a write replaces the owner's typed text (selftest)"}
        (inst / "connectors.json").write_text(json.dumps(conns, indent=2))
        wf = json.load(open(wf_path)); old_sink = dict(wf["sink"]); wf["sink"]["connector"] = "chat.draft"; wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("render", str(wf_path), *common)
        assert "Compose-box rule" in r.stdout and "`list_drafts`" in r.stdout and 'location: "drafts"' in r.stdout, "compose_box guard not rendered into LAND"
        good_draft = "# draft\n\nSources: used a.b; unavailable none\n\n| # | Name |\n|---|---|\n| r1 | a |\n| r2 | b |\n"
        (rd / "draft.md").write_text(good_draft)
        (rd / "result.json").write_text(json.dumps({"status": "ok", "landed": {"sink": "chat-mcp post_draft", "drafts": {"p1": "D1", "p2": "D2"},
                                                     "replaced_existing": {"p2": "owner text"}}}))
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert r.returncode != 0 and "landed.replaced_existing" in out and "landed.compose_box is missing" in out, f"check-run passed a landing that replaced the owner's text:\n{out}"
        (rd / "result.json").write_text(json.dumps({"status": "ok", "landed": {"sink": "chat-mcp post_draft", "drafts": {"p1": "D1", "p2": "D2"},
                                                     "compose_box": {"p1": {"state": "empty"}, "p2": {"state": "kept", "kept": "can you share the doc", "draft": "D2"}}}}))
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        out = r.stdout + r.stderr
        assert r.returncode != 0 and "compose box kept: can you share the doc" in out, f"check-run passed a kept box with no Known Gaps line:\n{out}"
        (rd / "draft.md").write_text(good_draft + "\n**Known Gaps**\n\n- compose box kept: can you share the doc\n")
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check-run still unmet on a recorded and echoed compose box:\n{r.stdout}{r.stderr}"
        (rd / "result.json").write_text(json.dumps({"status": "ok", "landed": "budget-weekly.md"}))
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check-run checked the compose box on a dry-run landing:\n{r.stdout}{r.stderr}"
        wf["sink"]["connector"] = "docs.write"; wf_path.write_text(json.dumps(wf, indent=2))
        (rd / "result.json").write_text(json.dumps({"status": "ok", "landed": {"sink": "x", "replaced_existing": {"p": "t"}}}))
        r = sh("check-run", str(rd), "--workflow", str(wf_path), "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check-run checked the compose box on a connector with no guard:\n{r.stdout}{r.stderr}"
        wf["sink"] = old_sink; wf_path.write_text(json.dumps(wf, indent=2))
        (rd / "draft.md").write_text(good_draft)
        print("compose-box   ok")

        # act-stage: a workflow whose stages.order lists `act` and that has an `actions` block renders stage 4a between
        # the gate and the contract check with every entry of the block, a workflow without one renders as it did, and
        # `check` refuses the two halves apart (ADR 0032)
        def norm(text):
            m = re.search(r"/print-(\d{8}-\d{6}-[0-9a-f]{6})", text)
            return text.replace(m.group(1), "RUN") if m else text
        saved = wf_path.read_text()
        one_write = "The only write outside\n  the run directory is stage 5, through the one sink connector named there."
        plain = sh("render", str(wf_path), *common).stdout
        assert "4a. ACT" not in plain and one_write in plain, "a workflow with no act stage renders an act stage or lost the one-write rule"
        gate_stage = plain[plain.index("## 4. GATE"):plain.index("## 4b. CONTRACT CHECK")]
        assert "\n## " not in gate_stage[1:] and gate_stage.endswith("\n\n") and not gate_stage.endswith("\n\n\n"), \
            "without an act stage the gate no longer runs straight into the contract check, one blank line between them"
        wf = json.loads(saved)
        wf["config"]["stateFile"] = "${instance}/state.json"
        wf["stages"] = {"order": ["gather", "diff", "write", "gate", "act", "contract-check", "land", "brief", "record"]}
        wf["actions"] = {
            "note": "two side effects, both idempotent through ${config.stateFile}",
            "file_note": {"connector": "docs.write", "tool": "create one private note", "title": "Read `${config.program}` notes {draft}",
                          "fields": {"private": True, "minutes": 30}, "steps": ["read back", "then record"]},
            "ask_owner": {"connector": "chat.draft", "when": "the status document has no entry for ${config.program}",
                          "to": "the owner's own box, never a channel", "text": "one ask, under 40 words"}}
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed a workflow with an act stage and its actions:\n{r.stdout}{r.stderr}"
        before = set((runs / wf["id"]).glob("print-*"))  # the run folders that exist before this render
        r = sh("render", str(wf_path), *common)
        p = r.stdout
        i_gate, i_act, i_cc = p.index("## 4. GATE"), p.index("## 4a. ACT"), p.index("## 4b. CONTRACT CHECK")
        assert i_gate < i_act < i_cc, "the act stage is not between the gate and the contract check"
        act = p[i_act:i_cc]
        assert act.endswith("\n\n") and not act.endswith("\n\n\n"), "the act stage does not end with one blank line before the contract check"
        assert "The gate has passed. Make the side effects this workflow names, and only these." in act, "the live act stage does not order the actions"
        assert f"Note: two side effects, both idempotent through {inst.resolve()}/state.json\n" in act, "actions.note not rendered or its ${config.x} not expanded"
        assert "### Action `note`" not in act, "actions.note rendered as an action"
        assert act.index("### Action `file_note`") < act.index("### Action `ask_owner`"), "actions not rendered in file order"
        assert "- connector `docs.write` -> MCP server `docs-mcp`, tool `write_document`" in act, "an action's connector is not bound to its server and tool"
        assert "- tool: create one private note\n" in act, "an action's tool text not rendered"
        assert act.count("- when: every run (the workflow gives this action no `when`)\n") == 1, "an action with no `when` does not say every run, once"
        assert "- title: Read `Project Lantern` notes {draft}\n" in act, "an action text with a backtick, a brace and a ${config.x} is not rendered as written"
        assert '- fields: {"private": true, "minutes": 30}\n' in act and '- steps: ["read back", "then record"]\n' in act, "an object or list field of an action is not rendered whole"
        assert "- when: the status document has no entry for Project Lantern\n" in act, "an action's `when` not rendered or not expanded"
        assert "- to: the owner's own box, never a channel\n" in act and "- text: one ask, under 40 words\n" in act, "an action's other fields not rendered"
        assert "${" not in act, "a ${...} reference left unexpanded in the act stage"
        i_ask = act.index("### Action `ask_owner`")
        assert "- compose-box rule" in act[i_ask:] and "`list_drafts`" in act[i_ask:] and 'location: "drafts"' in act[i_ask:], "an action connector's compose_box guard not rendered"
        assert "- compose-box rule" not in act[:i_ask], "the compose-box rule rendered on an action whose connector has no guard"
        assert one_write not in p and "The only writes outside\n  the run directory are the actions of stage 4a, each through the connector it names, and stage 5,\n" in p, \
            "the runner contract of an act workflow still allows the stage 5 write only"
        # The run folder of this render is the one that was not there before it. A run id ends in six random hex
        # characters, so the last name in sorted order is not the newest folder when two renders share a second.
        made = set((runs / wf["id"]).glob("print-*")) - before
        assert len(made) == 1, f"one render made {len(made)} run folders under --run-root"
        newest = made.pop()
        assert (newest / "prompt.md").read_text() + "\n" == p, "the prompt written under --run-root is not the rendered prompt"
        for flag, why in (("--dry-run", "Dry run"), ("--no-publish", "No-publish run")):
            q = sh("render", str(wf_path), *common, flag).stdout
            qa = q[q.index("## 4a. ACT"):q.index("## 4b. CONTRACT CHECK")]
            assert f"{why}: make NONE of the actions below and call no tool for them." in qa and "The gate has passed" not in qa, f"{flag} orders the actions"
            assert "### Action `file_note`" in qa and "### Action `ask_owner`" in qa, f"{flag} does not list the actions"

        def refused(mutate, words):
            w = json.loads(json.dumps(wf)); mutate(w); wf_path.write_text(json.dumps(w, indent=2))
            c = sh("check", "--instance", str(inst), check=False)
            lines = [l for l in c.stdout.splitlines() if l.startswith(f"  FAIL {wf['id']}: ") and words in l]
            assert c.returncode != 0 and len(lines) == 1, f"check did not print one line naming the workflow for: {words}\n{c.stdout}{c.stderr}"
            pre = sh("render", str(wf_path), *common, check=False)
            assert pre.returncode != 0 and "4a. ACT" not in pre.stdout and words in pre.stdout, f"render went past pre-flight for: {words}"
        refused(lambda w: w.pop("actions"), "stages.order lists `act` and the workflow has no `actions` block")
        refused(lambda w: w.pop("stages"), "has an `actions` block and stages.order does not list `act`")
        refused(lambda w: w["stages"]["order"].remove("act"), "has an `actions` block and stages.order does not list `act`")
        refused(lambda w: w.update(actions={}), "`actions` names no action")
        refused(lambda w: w.update(actions=None), "`actions` names no action")
        refused(lambda w: w.update(actions={"note": "nothing else"}), "`actions` names no action")
        refused(lambda w: w["actions"]["file_note"].pop("connector"), "action `file_note` has no connector")
        refused(lambda w: w["actions"].update(file_note="create one private note"), "action `file_note` is not an object")
        refused(lambda w: w["stages"].update(order=["gather", "act", "gate", "land"]), "places `act` outside its place")
        wf_path.write_text(saved)
        wf = json.loads(saved)
        again = sh("render", str(wf_path), *common).stdout
        assert norm(again) == norm(plain), "the prompt of a workflow with no act stage changed after an act stage came and went"
        print("act-stage     ok")

        # prompt-refs: every reference render writes is expanded to any depth, a declared value of the run is named
        # in the prompt, and `check` refuses whatever else would reach the prompt as text (ADR 0033)
        assert "${" not in plain and "## Values of this run" not in plain, "the plain workflow holds a reference or a values block"
        wf = json.loads(saved)
        wf["config"].update(stateDir="${instance}/state", slug="lantern", stateFile="${config.stateDir}/${config.slug}.json",
                            window="the week in ${config.stateFile}, read with ${config.statusDocId}", emptyNote="",
                            lists={"files": ["${config.stateFile}"]})
        wf["sources"][0]["ref"] = "${config.statusDocId} for ${config.window}"
        wf["sources"][0]["notes"] = "note[${config.emptyNote}] and ${config.lists}"
        wf["gather"]["order"] = "first ${config.window}"
        wf["draft_contract"] = {"must_not_match": [{"pattern": "TODO", "why": "an open item goes to ${config.stateFile}"}]}
        wf["writer"]["extra_inputs"] = ["the state ${config.stateFile}"]
        wf["stages"] = {"order": ["gather", "diff", "write", "gate", "act", "contract-check", "land", "brief", "record"]}
        wf["actions"] = {"file_note": {"connector": "docs.write", "steps": ["write ${config.stateFile}", {"then": "${config.window}"}]}}
        wf["args"] = {"person": {"what": "the person this run writes about", "from": "the text that started the run, else the first row of ${config.stateFile}"},
                      "span": "a plain line about an argument"}
        wf["sink"]["ref"] = str(wf["sink"].get("ref", "")) + " for ${config.person}"
        wf_path.write_text(json.dumps(wf, indent=2))
        r = sh("check", "--instance", str(inst), check=False)
        assert r.returncode == 0, f"check failed a workflow whose references all expand or are declared:\n{r.stdout}{r.stderr}"
        p = sh("render", str(wf_path), *common).stdout
        state = f"{inst.resolve()}/state/lantern.json"
        week = f"the week in {state}, read with doc-0000"
        assert f"ref: doc-0000 for {week}; note[] and {{'files': ['{state}']}}" in p, "a source ref or note is not expanded to depth, or an empty value is not empty"
        assert f"Order: first {week}\n" in p, "a window text inside gather.order is not expanded to depth"
        assert f"(an open item goes to {state})" in p, "a reference inside draft_contract is not expanded"
        assert f" and the state {state}" in p, "a reference inside writer.extra_inputs is not expanded"
        assert f'- steps: ["write {state}", {{"then": "{week}"}}]\n' in p, "a reference inside a list and an object of an action is not expanded"
        assert set(re.findall(r"\$\{[^}]*\}", p)) == {"${config.person}"}, "the prompt holds a reference other than the declared value of the run"
        block = p[p.index("do what its rebuttal says.\n") + len("do what its rebuttal says.\n"):p.index("## Done means")]
        assert block.startswith("\n## Values of this run\n") and block.endswith("\n\n") and not block.endswith("\n\n\n"), "the values block is not one section before Done means"
        assert f"- `${{config.person}}`: the person this run writes about. Where this run gets it: the text that started the run, else the first row of {state}\n" in block, \
            "a declared value of the run is not named with what it is and where the run gets it"
        assert "span" not in block and block.count("\n- ") == 1, "the values block names a value the prompt does not hold as a reference"
        q = sh("render", str(wf_path), *common, "--dry-run").stdout
        assert "${" not in q and "## Values of this run" not in q, "a dry run, whose prompt does not hold the reference, carries a values block or a reference"
        refused(lambda w: w["sources"][0].update(ref="${config.statusDocID}"), "the run prompt holds `${config.statusDocID}` as text: config does not define `statusDocID`")
        refused(lambda w: w["gather"].update(order="${instnace}/x"), "the run prompt holds `${instnace}` as text: nothing expands that name")
        refused(lambda w: (w["config"].update(a="${config.b}", b="${config.a}"), w["gather"].update(order="${config.a}")),
                "the run prompt holds `${config.a}` as text: config defines `a` through a reference to itself")
        refused(lambda w: (w["config"].update(d="${config.d} ${config.d}"), w["gather"].update(order="${config.d}")),
                "the run prompt holds `${config.d}` as text: config defines `d` through a reference to itself")
        refused(lambda w: w["gather"].update(order="${config.lists.nope}"), "the run prompt holds `${config.lists.nope}` as text: config.lists holds no `nope`")
        refused(lambda w: w["draft_contract"]["must_not_match"][0].update(why="${config.nope}"), "the run prompt holds `${config.nope}` as text")
        refused(lambda w: w["actions"]["file_note"]["steps"][1].update(then="${config.nope}"), "the run prompt holds `${config.nope}` as text")
        refused(lambda w: w["gather"].update(order="for ${config.span}"), "`args.span` names it and does not say where the run gets it")
        refused(lambda w: w["config"].update(person="somebody"), "`args.person` declares a value of the run and config defines `person`")
        wf_path.write_text(saved)
        wf = json.loads(saved)
        again = sh("render", str(wf_path), *common).stdout
        assert norm(again) == norm(plain), "the prompt of a workflow that holds no reference changed after the prompt-refs case"
        print("prompt-refs   ok")

        # new-workflow: the seven intake questions of ADR 0006, in that order, with defaults from the nearest workflow,
        # write the five files plus a dry run, pass `check` inside the instance, never overwrite, and refuse a bad regex
        vm = __import__("types").ModuleType("vstack_mod"); vm.__file__ = str(VSTACK)
        exec(compile(VSTACK.read_text(), str(VSTACK), "exec"), vm.__dict__)
        assert [k for k, _ in vm.INTAKE] == ["document", "audience", "due", "sources", "lands", "never", "example"], "INTAKE is not the seven questions of ADR 0006 in order"
        out = tmp / "nw-out"
        answers = tmp / "answers.json"
        answers.write_text(json.dumps({"document": "Weekly budget note, one rolling file", "audience": "the owner", "due": "1 0 * * MON UTC",
                                       "sources": "docs.read, chat.search", "lands": "files.write reports/budget/<YYYY-MM-DD>.md",
                                       "never": ["\\bforecast\\b :: no forecasts (owner ruling)", "never names a vendor price"],
                                       "example": str(inst / "glossary.md")}))
        r = sh("new-workflow", "budget-weekly", "--instance", str(inst), "--answers", str(answers), "--out", str(out), "--skills-dir", str(HERE / "skills"), check=False)
        assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"new-workflow failed:\n{r.stdout}{r.stderr}"
        assert f"nearest: {wf['id']}" in r.stdout, "nearest workflow not reported"
        for rel in ("workflows/budget-weekly.json", "workflows/budget-weekly.sample.json", "context/budget-weekly/mistakes.md",
                    "context/budget-weekly/example.md", "adr/budget-weekly/0001-why-it-exists-and-what-it-must-never-do.md"):
            assert (out / rel).exists(), f"new-workflow did not write {rel}"
        nw = json.load(open(out / "workflows/budget-weekly.json"))
        assert nw["trigger"]["cron"] == "1 0 * * MON" and nw["trigger"]["timezone"] == "UTC", nw["trigger"]
        assert [s["connector"] for s in nw["sources"]] == ["docs.read", "chat.search"], nw["sources"]
        assert nw["sink"]["connector"] == "files.write" and nw["sink"]["dry_run_path"] == "budget-weekly.md", nw["sink"]
        assert nw["draft_contract"]["must_not_match"] == [{"pattern": "\\bforecast\\b", "why": "no forecasts (owner ruling)"}], nw["draft_contract"]
        assert "Never: never names a vendor price" in nw["writer"]["extra_inputs"], "a plain never sentence did not reach the writer"
        assert "${instance}/style.md" in nw["gate"]["extra_checklists"], "gate-policy required checklist not added to the new gate"
        assert "never names a vendor price" in (out / "adr/budget-weekly/0001-why-it-exists-and-what-it-must-never-do.md").read_text(), "ADR 0001 lacks the never line"
        assert "Weekly budget note" in (out / "adr/budget-weekly/0001-why-it-exists-and-what-it-must-never-do.md").read_text(), "ADR 0001 lacks the document"
        assert (out / "context/budget-weekly/example.md").read_text().count("\n") > 2, "example.md was not copied from the given file"
        prompts = list((out / "runs/budget-weekly").glob("print-*/prompt.md"))
        assert len(prompts) == 1 and "Readers: the owner" in prompts[0].read_text(), "dry run prompt missing or without the audience"
        r = sh("check", "--instance", str(out / ".instance-view"), check=False)
        assert r.returncode == 0, f"check failed on the view with the new workflow:\n{r.stdout}{r.stderr}"
        r = sh("new-workflow", "budget-weekly", "--instance", str(inst), "--defaults", "--out", str(out), check=False)
        assert r.returncode != 0 and "never overwrites" in r.stderr, "new-workflow overwrote an existing workflow"
        r = sh("new-workflow", "budget-bad", "--instance", str(inst), "--defaults", "--set", "never=( :: unclosed", "--out", str(out), check=False)
        assert r.returncode != 0 and "not a valid regex" in r.stderr, "new-workflow accepted a never rule that is not a regex"
        r = sh("new-workflow", "budget-defaults", "--instance", str(inst), "--defaults", "--out", str(out), "--skills-dir", str(HERE / "skills"), check=False)
        assert r.returncode == 0 and r.stdout.count("(default)") == 7, f"--defaults did not take all seven defaults:\n{r.stdout}{r.stderr}"
        print("new-workflow  ok")

        reflect_behaviours(tmp, inst, vm, wf["id"])
        reflect_own_writes(tmp, inst, vm, wf["id"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    two_root_behaviours()
    setup_doctor_behaviours()

DRAFT_TWO_SECTIONS = """# Budget notes

Sources: used docs.read; unavailable none

| Last run | Items |
|---|---|
| 11/28/2026 | 2 |

## 11/28/2026 (covers 11/25/2026 to 11/27/2026)

Two items this run.

## Items
| # | Item | Owner | Note |
|---|---|---|---|
| 1 | **[Cache rebuild](https://example.com/t/1)** | a builder | finished 11/27/2026 |
| 2 | **[Queue split](https://example.com/t/2)** | a builder | in review |

## About
One rolling document, newest run on top.
"""

# the whole document as the store returns it: title and status table (the frame), this run's section with its
# sub-heading demoted and the bold links turned inside out, the previous run's section, and an About the owner edited
LANDED_WHOLE_DOC = """<!-- id=a-0, type=heading, hash=1 -->
# Budget notes

<!-- id=a-1, type=table, hash=2 -->
| Last run | Items |
| --- | --- |
| 11/28/2026 | 2 |

<!-- id=a-2, type=heading, hash=3 -->
## 11/28/2026 (covers 11/25/2026 to 11/27/2026)

<!-- id=a-3, type=paragraph, hash=4 -->
Two items this run.

<!-- id=a-4, type=heading, hash=5 -->
### Items

<!-- id=a-5, type=table, hash=6 -->
| # | Item | Owner | Note |
| --- | --- | --- | --- |
| 1 | [**Cache rebuild**](https://example.com/t/1) | a builder | finished 11/27/2026 |
| 2 | [**Queue split**](https://example.com/t/2) | a builder | in review |

<!-- id=b-0, type=heading, hash=7 -->
## 11/26/2026 (covers 11/23/2026 to 11/25/2026)

<!-- id=b-1, type=paragraph, hash=8 -->
One item this run, and the owner rewrote this sentence by hand.

<!-- id=b-2, type=heading, hash=9 -->
### Items

<!-- id=b-3, type=table, hash=10 -->
| # | Item | Owner | Note |
| --- | --- | --- | --- |
| 1 | [**Index repair**](https://example.com/t/0) | a builder | done |

<!-- id=c-0, type=heading, hash=11 -->
## About

<!-- id=c-1, type=paragraph, hash=12 -->
One rolling document, newest run on top, edited by the owner on 11/28/2026.
"""


def reflect_behaviours(tmp, inst, vm, wf_id):
    """reflect-span and reflect-markup (ADR 0020), end to end through `vstack reflect` plus the module's own functions."""
    runs = tmp / "reflect-runs"; ledger = tmp / "reflect-ledger"
    rd = runs / wf_id / "kirocrew-20261128-000100-abcdef"
    rd.mkdir(parents=True)
    (rd / "draft.md").write_text(DRAFT_TWO_SECTIONS)
    (rd / "landed-24h.md").write_text(LANDED_WHOLE_DOC)
    (rd / "result.json").write_text(json.dumps({"status": "ok", "landed": {"mode": "chorus", "doc_id": "docAAAAAAAAA"}}))
    (rd / "scorecard.json").write_text(json.dumps({"run_id": "20261128-000100-abcdef", "workflow": wf_id}))
    ctx = inst / "context" / wf_id
    props = ctx / "proposals.md"; dels = ctx / "deletions.json"
    before_props = props.read_text() if props.exists() else ""
    # --dry-run writes nothing and prints the diff
    r = sh("reflect", str(rd), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), "--dry-run", check=False)
    assert r.returncode == 0, f"reflect --dry-run failed:\n{r.stdout}{r.stderr}"
    assert not (rd / "reflect-24h.json").exists() and not (ledger / "reflect.jsonl").exists(), "reflect --dry-run wrote a file"
    dry = json.loads(r.stdout)
    assert dry["would_file"] == {"proposals": 0, "facts": 0, "deletions": 0, "proposed_regexes": []}, f"dry run would file from the frame or another section: {dry['would_file']}"
    # the real reflect: only the written span is scored
    r = sh("reflect", str(rd), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0, f"reflect failed:\n{r.stdout}{r.stderr}"
    out = json.load(open(rd / "reflect-24h.json"))
    assert out["changes"] == [] and out["owner_edit_ratio"] == 0, f"reflect scored blocks outside the written span as owner edits: {out['counts']} {[(c['kind'], (c['before'] or c['after'] or '')[:60]) for c in out['changes']]}"
    assert out["span"] == {"draft_blocks_outside": 4, "landed_blocks_outside": 8}, out["span"]  # title, status table, About heading and paragraph; those plus the previous run's four blocks
    assert (props.read_text() if props.exists() else "") == before_props, "reflect filed a proposal from the frame or another run's section"
    assert not dels.exists() or all(v == 0 for v in json.load(open(dels)).values()), "reflect counted the About block as a deletion"
    print("reflect-span  ok")

    # reflect-markup: the exact read-back pair alone is no edit
    d = vm.reflect_diff("| # | Item |\n|---|---|\n| 1 | **[x](https://example.com/u)** |", "| # | Item |\n| --- | --- |\n| 1 | [**x**](https://example.com/u) |")
    assert d["changes"] == [] and d["owner_edit_ratio"] == 0, d
    # beside a real wording edit in the same row, the proposed regex names the removed words, not the link
    before = "| # | Item | Note |\n|---|---|---|\n| 1 | **[Cache rebuild](https://example.com/t/1)** | finished, we think it is likely stable |"
    after = "| # | Item | Note |\n| --- | --- | --- |\n| 1 | [**Cache rebuild**](https://example.com/t/1) | finished |"
    d = vm.reflect_diff(before, after)
    assert len(d["changes"]) == 1 and d["changes"][0]["kind"] == "wording", d
    c = d["changes"][0]
    assert "**[Cache rebuild](https://example.com/t/1)**" in c["before"] and "**[Cache rebuild](https://example.com/t/1)**" in c["after"], f"before and after disagree on the link spelling: {c}"
    rx = vm._proposed_regex(c["before"], c["after"])
    assert rx and "\\*" not in rx and "we" in rx and "likely" in rx, f"the proposed regex came from the link markup, not the removed words: {rx}"
    assert d["owner_edit_ratio"] < 0.3, f"the edit ratio counts the link markup: {d['owner_edit_ratio']}"
    # the canonical form covers italic and nested markers too, and leaves a plain link alone
    assert vm.canon_markup("[*x*](u) [_y_](u) [***z***](u) [**[Tag] t**](u) [p](u)") == "*[x](u)* _[y](u)_ ***[z](u)*** **[[Tag] t](u)** [p](u)"
    print("reflect-markup ok")

    # reflect-superseded (ADR 0021): the same section re-landed by a later run of the same workflow. The older run's
    # read-back is the newer draft, so a scored diff would read as owner edits of the whole section. It scores nothing.
    def row(run_id, doc, draft):
        d = runs / wf_id / f"kirocrew-{run_id}"; d.mkdir(parents=True, exist_ok=True)
        (d / "draft.md").write_text(draft)
        (d / "result.json").write_text(json.dumps({"status": "ok", "landed": {"mode": "chorus", "doc_id": doc}}))
        (d / "scorecard.json").write_text(json.dumps({"run_id": run_id, "workflow": wf_id}))
        return {"run_id": run_id, "workflow": wf_id, "started": f"2026-11-{run_id[6:8]}T{run_id[9:11]}:{run_id[11:13]}:00Z", "run_dir": str(d), "result": json.load(open(d / "result.json"))}
    old = row("20261127-090000-aaaaaa", "docBBBBBBBBB", DRAFT_TWO_SECTIONS)
    new = row("20261128-190000-aaaaaa", "docBBBBBBBBB", DRAFT_TWO_SECTIONS.replace("Two items this run.", "Two items, both finished."))
    other = row("20261128-200000-cccccc", "docBBBBBBBBB", DRAFT_TWO_SECTIONS.replace("## 11/28/2026 (covers 11/25/2026 to 11/27/2026)", "## 11/29/2026 (covers 11/26/2026 to 11/28/2026)"))
    ledger.mkdir(parents=True, exist_ok=True)
    (ledger / "runs.jsonl").write_text("\n".join(json.dumps(x) for x in (old, new, other)) + "\n")
    rows = vm.runs_from_ledger(ledger)
    assert vm.superseded_by(rows, old["run_id"], wf_id, "docBBBBBBBBB", vm._draft_heading(old["run_dir"])) == new["run_id"], "the older landing of the same section is not seen as superseded"
    assert vm.superseded_by(rows, new["run_id"], wf_id, "docBBBBBBBBB", vm._draft_heading(new["run_dir"])) is None, "a later run writing a NEW section of the rolling document superseded the current one"
    assert vm.superseded_by(rows, other["run_id"], wf_id, "docBBBBBBBBB", vm._draft_heading(other["run_dir"])) is None
    old_dir = pathlib.Path(old["run_dir"]); (old_dir / "landed-24h.md").write_text(LANDED_WHOLE_DOC.replace("Two items this run.", "Two items, both finished."))
    before_props = props.read_text() if props.exists() else ""
    r = sh("reflect", str(old_dir), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), "--dry-run", check=False)
    assert r.returncode == 0 and json.loads(r.stdout)["status"] == "superseded", f"dry run did not name the run superseded:\n{r.stdout}{r.stderr}"
    assert not (old_dir / "reflect-24h.json").exists(), "reflect --dry-run wrote reflect-24h.json for a superseded run"
    r = sh("reflect", str(old_dir), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0, f"reflect failed:\n{r.stdout}{r.stderr}"
    out = json.load(open(old_dir / "reflect-24h.json"))
    assert out["status"] == "superseded" and out["superseded_by"] == new["run_id"] and "owner_edit_ratio" not in out, out
    assert "owner_edit_ratio" not in json.load(open(old_dir / "scorecard.json")), "a superseded run got an owner_edit_ratio"
    assert (props.read_text() if props.exists() else "") == before_props, "reflect filed a proposal from a superseded run"
    last = json.loads((ledger / "reflect.jsonl").read_text().splitlines()[-1])
    assert last["status"] == "superseded" and last["run_id"] == old["run_id"] and "owner_edit_ratio" not in last, last
    # --due records a superseded run itself and lists it to no worker
    for d in (old_dir / "reflect-24h.json",):
        d.unlink()
    import datetime as _dt
    nowt = _dt.datetime.now(_dt.timezone.utc)
    stamp = lambda h: (nowt - _dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    old["started"], new["started"], other["started"] = stamp(40), stamp(30), stamp(26)
    (ledger / "runs.jsonl").write_text("\n".join(json.dumps(x) for x in (old, new, other)) + "\n")
    r = sh("reflect", "--due", "--ledger-root", str(ledger), check=False)
    assert old["run_dir"] not in r.stdout and new["run_dir"] in r.stdout and other["run_dir"] in r.stdout, f"--due listed a superseded run or dropped a live one:\n{r.stdout}{r.stderr}"
    assert json.load(open(old_dir / "reflect-24h.json"))["status"] == "superseded" and "1 superseded" in r.stderr, r.stderr
    print("reflect-superseded ok")

    # reflect-in-place: a view rewritten whole each run (sink.document.rewrite "in_place") opens its draft with a content
    # heading that differs per wake, so the heading match above never fires. Any later landed run on the document replaced it.
    view_a = row("20261129-100000-aaaaaa", "docCCCCCCCCC", "# Inbox\n\n## Open threads\n\n| a |\n| --- |\n| 1 |\n")
    view_b = row("20261129-110000-bbbbbb", "docCCCCCCCCC", "# Inbox\n\n## Needs you\n\n| a |\n| --- |\n| 2 |\n")
    vrows = [view_a, view_b]
    assert vm.superseded_by(vrows, view_a["run_id"], wf_id, "docCCCCCCCCC", "## Open threads") is None, "the heading rule alone must stay as it was"
    assert vm.superseded_by(vrows, view_a["run_id"], wf_id, "docCCCCCCCCC", "## Open threads", True) == view_b["run_id"], "an in-place view was not superseded by the later wake"
    assert vm.superseded_by(vrows, view_b["run_id"], wf_id, "docCCCCCCCCC", "## Needs you", True) is None, "the newest wake was called superseded"
    vinst = tmp / "inst-view"
    (vinst / "workflows").mkdir(parents=True, exist_ok=True)
    (vinst / "workflows" / "view-wf.json").write_text(json.dumps({"sink": {"document": {"rewrite": "in_place"}}}))
    (vinst / "workflows" / "plain-wf.json").write_text(json.dumps({"sink": {"document": {"kind": "rolling"}}}))
    assert vm._rewrites_in_place(vinst, "view-wf") is True and vm._rewrites_in_place(vinst, "plain-wf") is False
    assert vm._rewrites_in_place(vinst, "no-such-wf") is False and vm._rewrites_in_place(None, "view-wf") is False
    print("reflect-in-place ok")

    # reflect-suspect (ADR 0021): a read-back that shares almost nothing with the draft is a wrong base, not an owner
    # rewrite. The ratio is recorded as suspect, the scorecard is left alone and nothing is filed or auto-applied
    new_dir = pathlib.Path(new["run_dir"])
    (new_dir / "landed-24h.md").write_text(LANDED_WHOLE_DOC.replace("Two items this run.", "A different document entirely, rewritten by a later worker.")
                                           .replace("| 1 | [**Cache rebuild**](https://example.com/t/1) | a builder | finished 11/27/2026 |", "| 1 | [**Shard move**](https://example.com/t/9) | another builder | not started |")
                                           .replace("| 2 | [**Queue split**](https://example.com/t/2) | a builder | in review |", "| 2 | [**Index drop**](https://example.com/t/8) | another builder | blocked |"))
    r = sh("reflect", str(new_dir), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), "--dry-run", check=False)
    dry = json.loads(r.stdout)
    assert dry["status"] == "suspect" and dry["owner_edit_ratio"] >= 0.5, f"a near-total rewrite was scored as owner edits: {dry['status']} {dry['owner_edit_ratio']}"
    assert dry["would_file"] == {"proposals": 0, "facts": 0, "deletions": 0, "proposed_regexes": []}, dry["would_file"]
    before_props = props.read_text() if props.exists() else ""
    before_wf = (inst / "workflows" / f"{wf_id}.json").read_text()
    r = sh("reflect", str(new_dir), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0, f"reflect failed:\n{r.stdout}{r.stderr}"
    out = json.load(open(new_dir / "reflect-24h.json"))
    assert out["status"] == "suspect" and out["owner_edit_ratio"] >= 0.5 and out["changes"], out["status"]
    assert "owner_edit_ratio" not in json.load(open(new_dir / "scorecard.json")), "a suspect ratio reached the scorecard"
    assert (props.read_text() if props.exists() else "") == before_props, "reflect filed proposals from a suspect diff"
    assert (inst / "workflows" / f"{wf_id}.json").read_text() == before_wf, "reflect auto-applied a rule from a suspect diff"
    assert not (inst / "context" / wf_id / "mistakes.md").exists() or "reflect 24h on run " + new["run_id"] not in (inst / "context" / wf_id / "mistakes.md").read_text(), "reflect filed a mistakes row from a suspect diff"
    last = json.loads((ledger / "reflect.jsonl").read_text().splitlines()[-1])
    assert last["status"] == "suspect" and last["owner_edit_ratio"] >= 0.5, last
    print("reflect-suspect ok")

    # reflect-readback (ADR 0022): what the reader adds to a read-back is not an owner edit. Each class alone through the
    # module, then both together end to end through `vstack reflect --dry-run` on a run whose draft matches the document
    draft = "## Note\n\nCOUNT(*) drops after one ORDER BY on resource.attributes.* [P1].\n\n| # | Item |\n|---|---|\n| 1 | map_key fields (resource.attributes.*) |\n\nSources used: docs.read, mail.search"
    # class 1: the untrusted-content wrapper, as its own line and trailing the last paragraph (no blank line before it)
    wrapped = f"<untrusted-content nonce=0123456789abcdef>\n{draft}\n</untrusted-content nonce=0123456789abcdef>"
    c = vm.canon_readback(wrapped, draft)
    assert "untrusted-content" not in c and c.strip() == draft.strip(), c
    d = vm.reflect_diff(draft, c)
    assert d["changes"] == [] and d["owner_edit_ratio"] == 0, f"the wrapper reached the diff: {d}"
    d = vm.reflect_diff(draft, wrapped)
    assert d["changes"] and any(ch["kind"] == "fact" for ch in d["changes"]), "fixture no longer reproduces the fact row the nonce digits caused"
    # class 2: the reader's markdown escapes where the draft has the bare character
    escaped = draft.replace("COUNT(*)", "COUNT(\\*)").replace("attributes.*", "attributes.\\*").replace("map_key", "map\\_key").replace("[P1]", "\\[P1\\]")
    c = vm.canon_readback(escaped, draft)
    assert c == draft, c
    assert vm.reflect_diff(draft, escaped)["changes"], "fixture no longer reproduces the escape rows"
    # an escape the draft itself spells is kept, and a bare character is never escaped
    assert vm.canon_readback("a \\* b", "a \\* b") == "a \\* b" and vm.canon_readback("a * b", "a \\* b") == "a * b"
    # the block id comments the prompt asks for are reader lines too
    assert vm.canon_readback("<!-- id=x, type=paragraph, hash=1 -->\ntext", "text") == "text"
    # end to end: a draft of one section, read back with the wrapper, the escapes and the id comments, files nothing
    rb = runs / wf_id / "kirocrew-20261128-210000-dddddd"; rb.mkdir(parents=True)
    (rb / "draft.md").write_text(draft + "\n")
    (rb / "landed-24h.md").write_text("<untrusted-content nonce=0123456789abcdef>\n<!-- id=r-0, type=heading, hash=1 -->\n" + escaped.replace("\n\n", "\n\n<!-- id=r-n, type=block, hash=n -->\n") + "\n</untrusted-content nonce=0123456789abcdef>\n")
    (rb / "result.json").write_text(json.dumps({"status": "ok", "landed": {"mode": "chorus", "doc_id": "docDDDDDDDDD"}}))
    (rb / "scorecard.json").write_text(json.dumps({"run_id": "20261128-210000-dddddd", "workflow": wf_id}))
    r = sh("reflect", str(rb), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), "--dry-run", check=False)
    assert r.returncode == 0, f"reflect --dry-run failed:\n{r.stdout}{r.stderr}"
    dry = json.loads(r.stdout)
    assert dry["status"] == "ok" and dry["changes"] == [] and dry["owner_edit_ratio"] == 0, f"a read-back artifact was scored as an owner edit: {dry['counts']} {[(c['kind'], (c['before'] or c['after'] or '')[:60]) for c in dry['changes']]}"
    assert dry["would_file"] == {"proposals": 0, "facts": 0, "deletions": 0, "proposed_regexes": []}, dry["would_file"]
    # a real edit beside the artifacts is still seen, with the artifacts gone from the filed text
    (rb / "landed-24h.md").write_text("<untrusted-content nonce=0123456789abcdef>\n" + escaped.replace("in review", "").replace("Sources used: docs.read, mail.search", "Sources used: docs.read, mail.search").replace("drops after one", "falls after one") + "\n</untrusted-content nonce=0123456789abcdef>\n")
    r = sh("reflect", str(rb), "--age", "24h", "--instance", str(inst), "--ledger-root", str(ledger), "--dry-run", check=False)
    dry = json.loads(r.stdout)
    assert len(dry["changes"]) == 1 and dry["changes"][0]["kind"] == "wording" and "\\*" not in dry["changes"][0]["after"] and "untrusted" not in dry["changes"][0]["after"], dry["changes"]
    print("reflect-readback ok")

    # second-workflow: a second workflow beside program-update in the example instance must not break this
    # selftest's fixture copy (12/06/2026 ablation: 5 of 6 replicates that added one saw `engine FAIL`)
    tmp2 = pathlib.Path(tempfile.mkdtemp(prefix="vstack-selftest-2nd-"))
    try:
        inst2 = tmp2 / "inst"
        shutil.copytree(EXAMPLE, inst2)
        extra = json.load(open(EXAMPLE / "workflows" / "program-update.json"))
        extra["id"] = "second-digest"
        extra.setdefault("gate", {})["extra_checklists"] = []
        (inst2 / "workflows" / "second-digest.json").write_text(json.dumps(extra, indent=2))
        shutil.copy(EXAMPLE / "workflows" / "program-update.sample.json", inst2 / "workflows" / "second-digest.sample.json")
        kept = sorted(p.name for p in (inst2 / "workflows").glob("*.json"))
        assert "second-digest.json" in kept, kept
        r = sh("check", "--instance", str(inst2), check=False)
        assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"a second example workflow fails check:\n{r.stdout}{r.stderr}"
        # the selftest copy above drops every workflow but program-update, so the behaviours do not see it
        copied = [p.name for p in (inst / "workflows").glob("*.json")]
        assert set(copied) <= {"program-update.json", "program-update.sample.json"}, copied
    finally:
        shutil.rmtree(tmp2, ignore_errors=True)
    print("second-workflow ok")

    # harness-allow: the claude harness command carries Bash allow rules for the two engine commands the prompt
    # orders (check-run, record), on this checkout's absolute path
    vm2 = __import__("types").ModuleType("vstack_mod2"); vm2.__file__ = str(VSTACK)
    exec(compile(VSTACK.read_text(), str(VSTACK), "exec"), vm2.__dict__)
    pf = tmp / "p.md"; pf.write_text("x")
    cmd, _ = vm2.harness_cmd("claude", pf, tmp)
    assert f"Bash({VSTACK.resolve()} check-run:*)" in cmd and f"Bash({VSTACK.resolve()} record:*)" in cmd, cmd
    assert cmd.count("--allowedTools") == 1 and "Bash(cat:*)" in cmd, cmd
    print("harness-allow ok")


OWN_MEDIA = "/api/docs/docEEEEEEEEE/media/" + "0a1b2c3d" * 8
OWN_CARD = """## Card of a builder

Three changes shipped in the window.

![Code activity](charts/a_builder_code_activity.png)

*Figure 1: code activity of a builder.*
"""
OWN_NOTES = """## Notes of 12/29/2026

Opening paragraph of the notes. The service answered every read of the window without a fault, the team kept the on-call plan of the quarter before, and the three open items of the earlier notes were closed by the builders who owned them, each with a link in the tracker.

### Glossary

| Term | Meaning |
|---|---|
| cache | a store of results |

### Terms as the team defines them, copied from the long table of the team and cut by the engine at eighty characters

The closing paragraph stays.
"""
OWN_WEEKLY = """## 12/29/2026 (covers 12/21/2026 to 12/27/2026)

Two people this week.

| # | Name | Kudos | Manager kudos | Manager growth areas |
|---|---|---|---|---|
| 1 | A builder | Shipped the cache rebuild | Simplifies: [note](https://example.com/n/1) | none |
| 2 | Another builder | Closed four tickets | Owns operations: [note](https://example.com/n/2) | Communicates risk early |
"""
OWN_WEEKLY_LENS = OWN_WEEKLY.replace("Owns operations: [note](https://example.com/n/2)", "Writes documents: [write-up of 12/21/2026](https://example.com/n/9) Owns operations: [note](https://example.com/n/2)") \
                            .replace("| none |", "| Closes action items |")


def reflect_own_writes(tmp, inst, vm, wf_id):
    """reflect-image, reflect-learned, reflect-fact-cut and reflect-inside (ADR 0043): reflect does not learn from what
    the factory wrote itself. Every case of the table through the module's own functions and end to end through
    `vstack reflect`, the runs the code cannot judge included."""
    import contextlib, datetime as _dt, io, types
    runs = tmp / "own-runs"; ledger = tmp / "own-ledger"; ledger.mkdir()
    ZERO = {"proposals": 0, "facts": 0, "deletions": 0, "proposed_regexes": []}

    def run(wf, run_id, draft, landed=None, doc="docEEEEEEEEE"):
        d = runs / wf / f"kirocrew-{run_id}"; d.mkdir(parents=True, exist_ok=True)
        (d / "draft.md").write_text(draft)
        if landed is not None:
            (d / "landed-24h.md").write_text(landed)
        (d / "result.json").write_text(json.dumps({"status": "ok", "landed": {"mode": "chorus", "doc_id": doc}}))
        (d / "scorecard.json").write_text(json.dumps({"run_id": run_id, "workflow": wf}))
        return d

    def reflect(d, i, *extra, led=None):
        r = sh("reflect", str(d), "--age", "24h", "--instance", str(i), "--ledger-root", str(led or ledger), *extra, check=False)
        assert r.returncode == 0, f"reflect {' '.join(extra)} failed on {d.name}:\n{r.stdout}{r.stderr}"
        return json.loads(r.stdout), r.stderr

    kinds = lambda d: sorted(c["kind"] for c in d["changes"])

    # reflect-image: an image the document store took in reads back under a media path. It is the draft's image
    back = OWN_CARD.replace("charts/a_builder_code_activity.png", OWN_MEDIA)
    d = vm.reflect_diff(OWN_CARD, back)
    assert d["changes"] == [] and d["owner_edit_ratio"] == 0, f"an image read back under the media path is scored as an edit: {d}"
    # the fixture holds the cause: the same pair the other way round (the media path in the draft) is no rule and still
    # reads as one deletion plus one structure change, which is what every landed card filed before this rule
    assert kinds(vm.reflect_diff(back, OWN_CARD)) == ["deletion", "structure"], vm.reflect_diff(back, OWN_CARD)["changes"]
    # the code does not guess: an http target in the draft, another alt text, and an image inside a paragraph stay changes
    http = OWN_CARD.replace("charts/a_builder_code_activity.png", "https://example.com/charts/a.png")
    assert kinds(vm.reflect_diff(http, back)) == ["deletion", "structure"], "an image with an http target in the draft was paired with a media path"
    assert vm.reflect_diff(http, http.replace("charts/a.png", "charts/b.png"))["changes"], "two different http targets read as no change"
    assert vm.reflect_diff(OWN_CARD, back.replace("![Code activity]", "![Commit activity]"))["changes"], "an image with another alt text was paired"
    inline = "## Card\n\nThe chart ![Code activity](charts/a.png) shows three changes.\n"
    assert vm.reflect_diff(inline, inline.replace("charts/a.png", OWN_MEDIA))["changes"], "an image inside a paragraph was rewritten"
    # two images with one alt text pair in document order, each with its own file
    two = OWN_CARD + "\n![Code activity](charts/a_builder_review_activity.png)\n\nA closing line.\n"
    two_back = two.replace("charts/a_builder_code_activity.png", OWN_MEDIA).replace("charts/a_builder_review_activity.png", OWN_MEDIA.replace("0a1b", "9f8e"))
    d = vm.reflect_diff(two, two_back)
    assert d["changes"] == [] and d["owner_edit_ratio"] == 0, f"two images with one alt text: {d['changes']}"
    # one file drawn twice is two equal blocks: the class of repeated equal blocks that reflect leaves (the second copy
    # pairs with the first). It is never a deletion and files nothing
    twice = OWN_CARD + "\n![Code activity](charts/a_builder_code_activity.png)\n\nA closing line.\n"
    d = vm.reflect_diff(twice, twice.replace("charts/a_builder_code_activity.png", OWN_MEDIA))
    assert all(c["kind"] == "structure" and c["before"] is None for c in d["changes"]), d["changes"]
    rd = run(wf_id, "20261230-080000-111111", OWN_CARD, "<!-- id=i-0, type=heading, hash=1 -->\n" + back)
    dry, _ = reflect(rd, inst, "--dry-run")
    assert dry["status"] == "ok" and dry["changes"] == [] and dry["owner_edit_ratio"] == 0 and dry["would_file"] == ZERO, f"an unedited card with one image: {dry['counts']} {dry['would_file']}"
    print("reflect-image ok")

    # reflect-learned: a deletion whose key a "do not write section" entry of the workflow names counts nothing
    wf_file = inst / "workflows" / f"{wf_id}.json"
    ctx = inst / "context" / wf_id
    dels = ctx / "deletions.json"
    base_wf = json.load(open(wf_file))
    long_key = "Terms as the team defines them, copied from the long table of the team and cut by the engine at eighty characters"[:80]
    rule = lambda key: f"do not write section {key} (deleted by the owner in three landed documents, reflect 12/08/2026)"
    assert vm._deletion_key("### Glossary") == "Glossary" and vm._deletion_key("| 1 | L1 | Term | Meaning |\n| x |") == "Term | Meaning"
    assert vm.learned_keys({"writer": {"extra_inputs": [rule("Glossary"), rule(long_key), "read the glossary first", {"not": "a text"}]}}) == {"Glossary", long_key}
    assert vm.learned_keys({}) == set() and vm.learned_keys(None) == set()
    # the owner took out the Glossary heading, its table and the long heading. Three deletions
    gone = OWN_NOTES[:OWN_NOTES.index("### Glossary")] + "The closing paragraph stays.\n"
    assert "Glossary" not in gone and "Terms as the team" not in gone
    rd = run(wf_id, "20261230-081000-222222", OWN_NOTES, gone)

    def counts_now():
        return json.load(open(dels)) if dels.exists() else {}
    # case: a workflow with no such rule. Nothing is skipped, each deletion counts as before
    before_counts = counts_now()
    dry, _ = reflect(rd, inst, "--dry-run")
    assert dry["counts"]["deletion"] == 3 and dry["would_file"]["deletions"] == 3 and not any(c.get("learned") for c in dry["changes"]), dry["changes"]
    # case: the workflow learned two of the three keys, one of them cut at eighty characters
    learned_wf = json.loads(json.dumps(base_wf)); learned_wf.setdefault("writer", {})["extra_inputs"] = [rule("Glossary"), rule(long_key)]
    wf_file.write_text(json.dumps(learned_wf, indent=2) + "\n")
    wf_bytes = wf_file.read_bytes()
    dry, _ = reflect(rd, inst, "--dry-run")
    marked = sorted(vm._deletion_key(c["before"]) for c in dry["changes"] if c.get("learned"))
    assert marked == sorted(["Glossary", long_key]) and dry["counts"]["deletion"] == 3 and dry["would_file"]["deletions"] == 1, f"{marked} {dry['would_file']}"
    out, _ = reflect(rd, inst)
    rec = json.load(open(rd / "reflect-24h.json"))
    assert out["filed"]["deletions"] == 1 and rec["filed"] == out["filed"], f"reflect-24h.json does not hold what the reflect filed: {rec.get('filed')} {out['filed']}"
    assert sum(1 for c in rec["changes"] if c.get("learned")) == 2, "a learned deletion left the record"
    after_counts = counts_now()
    moved = {k: after_counts[k] - before_counts.get(k, 0) for k in after_counts if after_counts[k] != before_counts.get(k, 0)}
    assert moved == {"Term | Meaning": 1}, f"a learned key was counted again: {moved}"
    assert wf_file.read_bytes() == wf_bytes, "reflect rewrote the workflow file for a key it learned before"
    # case: the rule names a section the draft does not hold. No deletion arises and nothing is printed about it
    rd = run(wf_id, "20261230-082000-333333", gone, gone)
    dry, err = reflect(rd, inst, "--dry-run")
    assert dry["changes"] == [] and dry["would_file"] == ZERO and "learned" not in err and "do not write" not in err, f"{dry['changes']} {err}"
    wf_file.write_text(json.dumps(base_wf, indent=2) + "\n")
    print("reflect-learned ok")

    # reflect-fact-cut: the row shows the span that differs, and two sides that are one text as cells give no row
    head = "The service answered every read of the window without a fault, and the team kept the same on-call plan as the quarter before, "
    assert len(head) > 100
    b, a = vm.fact_cells(head * 2 + "with 4 pages in March.", head * 2 + "with 7 pages in April.")
    assert b != a and b.startswith("... ") and "4 pages in March" in b and "7 pages in April" in a and len(b) <= 4 + vm.REFLECT_FACT_CUT["width"], (b, a)
    old_cut = lambda t: t.replace("|", "\\|").replace("\n", " ")[:140]
    assert old_cut(head * 2 + "with 4 pages in March.") == old_cut(head * 2 + "with 7 pages in April."), "the fixture no longer differs past character 140"
    b, a = vm.fact_cells("4 pages | in March", "7 pages | in March")
    assert not b.startswith("... ") and b == "4 pages \\| in March" and a == "7 pages \\| in March", (b, a)
    b, a = vm.fact_cells("one sentence that ends in 2026", "one sentence that ends in 2026 and a second sentence that was added")
    assert b != a and a.startswith(b), (b, a)
    assert vm.fact_cells("a fact of 12/29/2026\nacross two lines", "a fact of 12/29/2026 across two lines") == ("a fact of 12/29/2026 across two lines",) * 2
    para = "## Result\n\n" + head * 2 + "with [4 pages](https://example.com/p/4) in March 2026.\n"
    rd = run(wf_id, "20261230-083000-444444", para, para.replace("[4 pages](https://example.com/p/4) in March", "[7 pages](https://example.com/p/7) in April"))
    facts = ctx / "reflect-facts.md"; mist = ctx / "mistakes.md"
    mist_before = mist.read_text() if mist.exists() else None
    out, _ = reflect(rd, inst)
    assert out["counts"]["fact"] == 1 and out["filed"]["facts"] == 1 and "mistakes" not in out["filed"], out
    row = [l for l in facts.read_text().splitlines() if l.startswith("| 1 |")][0]
    assert "20261230-083000-444444 24h" in row and "4 pages" in row and "7 pages" in row and row.endswith("| open |") and "| ... " in row, row
    assert (mist.read_text() if mist.exists() else None) == mist_before, "reflect wrote a fact row into mistakes.md"
    r = sh("reflect", "--facts", "--instance", str(inst), check=False)
    assert r.returncode == 0 and f"{wf_id}: 1 open" in r.stdout and "7 pages" in r.stdout and "1 open row(s)" in r.stdout, r.stdout + r.stderr
    facts.write_text(facts.read_text().replace("| open |", "| read |"))
    r = sh("reflect", "--facts", "--instance", str(inst), check=False)
    assert r.returncode == 0 and "0 open row(s)" in r.stdout and wf_id + ":" not in r.stdout, r.stdout
    # the guard, in process: a fact change whose sides are one text as cells. The pairing cannot produce one today,
    # so the diff is put in by hand. No row, the change stays in the record, one line on stderr names the run and block
    rd = run(wf_id, "20261230-084000-555555", para, para)
    real_diff, rows_before = vm.reflect_diff, facts.read_text()
    vm.reflect_diff = lambda s, l: {"draft_blocks": 2, "landed_blocks": 2, "owner_edit_ratio": 0.01,
                                    "changes": [{"block": 1, "kind": "fact", "before": "a fact of 12/29/2026\nacross two lines", "after": "a fact of 12/29/2026 across two lines"}]}
    try:
        so, se = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
            rc = vm.reflect(types.SimpleNamespace(instance=str(inst), ledger_root=str(ledger), facts=False, due=False, run_dir=str(rd), age="24h", doc_id=None, dry_run=False, render=False, harness="kirocrew"))
    finally:
        vm.reflect_diff = real_diff
    printed = json.loads(so.getvalue().splitlines()[0])
    assert rc == 0 and printed["counts"]["fact"] == 1 and printed["filed"]["facts"] == 0, so.getvalue()
    assert facts.read_text() == rows_before, "a row was written for two sides that are one text as cells"
    assert "20261230-084000-555555" in se.getvalue() and "block 1" in se.getvalue() and "no row written" in se.getvalue(), se.getvalue()
    assert json.load(open(rd / "reflect-24h.json"))["changes"][0]["kind"] == "fact", "the change left the record"
    print("reflect-fact-cut ok")

    # reflect-inside: a document two workflows write has one owner, and the inner one names it
    si = tmp / "inst-inside"
    shutil.copytree(EXAMPLE, si)
    base = json.load(open(EXAMPLE / "workflows" / "program-update.json"))
    base.setdefault("gate", {})["extra_checklists"] = []

    def put(wid, document):
        w = json.loads(json.dumps(base)); w["id"] = wid; w["sink"] = {**w["sink"], "document": document}
        (si / "workflows" / f"{wid}.json").write_text(json.dumps(w, indent=2))
        shutil.copy(EXAMPLE / "workflows" / "program-update.sample.json", si / "workflows" / f"{wid}.sample.json")

    def check():
        r = sh("check", "--instance", str(si), check=False)
        return r.returncode, r.stdout + r.stderr

    put("weekly-notes", {"kind": "rolling", "title": "Team weekly"})
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "columns": ["Manager kudos", "Manager growth areas"]})
    put("event-card", {"kind": "per_event", "event": "card"})
    rc, text = check()
    assert rc == 0 and "invariants: PASS" in text, f"one outer and one inner workflow on one title fail check:\n{text}"
    sl = tmp / "inside-ledger"; sl.mkdir()
    doc = "docGGGGGGGGG"
    weekly = run("weekly-notes", "20261229-111405-aaaaaa", OWN_WEEKLY, OWN_WEEKLY_LENS, doc)
    lens = run("manager-lens", "20261229-113541-bbbbbb", "# Manager lens\n\n| Name | Manager kudos |\n|---|---|\n| Another builder | Writes documents |\n", OWN_WEEKLY_LENS, doc)
    stamp = lambda h: (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    row = lambda d, wf, h: {"run_id": d.name.split("-", 1)[1], "workflow": wf, "started": stamp(h), "run_dir": str(d), "result": json.load(open(d / "result.json"))}
    weekly_row, lens_row = row(weekly, "weekly-notes", 30), row(lens, "manager-lens", 29)
    write_ledger = lambda *rows: (sl / "runs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    # a Weekly section no inner run wrote into: the two cells are the owner's edits, one fact and one wording change
    write_ledger(weekly_row)
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert dry["status"] == "ok" and kinds(dry) == ["fact", "wording"] and "left_out" not in dry, f"{dry['status']} {dry['counts']}"
    # the inner run landed afterwards: its declared columns leave both sides, nothing is left to file
    write_ledger(weekly_row, lens_row)
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert dry["status"] == "ok" and dry["changes"] == [] and dry["would_file"] == ZERO and dry["left_out"] == {"by": ["manager-lens"], "columns": ["Manager growth areas", "Manager kudos"]}, f"{dry['status']} {dry.get('counts')} {dry.get('left_out')}"
    # an edit of the owner outside those columns is still seen
    (weekly / "landed-24h.md").write_text(OWN_WEEKLY_LENS.replace("Closed four tickets", "Closed four tickets and one incident"))
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert kinds(dry) == ["wording"] and "one incident" in dry["changes"][0]["after"] and "Manager kudos" not in dry["changes"][0]["after"] and "n/9" not in dry["changes"][0]["after"], dry["changes"]
    (weekly / "landed-24h.md").write_text(OWN_WEEKLY_LENS)
    assert vm.drop_columns("| a | Manager kudos | b |\n|---|---|---|\n| 1 | x \\| y | 2 |\n| short |\n\ntext", ["manager kudos"]) == ("| a | b |\n|---|---|\n| 1 | 2 |\n| short |\n\ntext", True)
    assert vm.drop_columns("| a | b |\n|---|---|\n| 1 | 2 |", ["Manager kudos"]) == ("| a | b |\n|---|---|\n| 1 | 2 |", False)
    # a later section of the outer workflow ends the reach of the inner run
    nxt = run("weekly-notes", "20261230-111405-cccccc", OWN_WEEKLY.replace("## 12/29/2026", "## 12/30/2026"), None, doc)
    assert vm.inner_landings([weekly_row, row(nxt, "weekly-notes", 6), {**lens_row, "run_id": "20261230-120000-dddddd"}], weekly_row["run_id"], "weekly-notes", doc, {"manager-lens"}) == []
    assert vm.inner_landings([weekly_row, lens_row, row(nxt, "weekly-notes", 6)], weekly_row["run_id"], "weekly-notes", doc, {"manager-lens"}) == ["manager-lens"]
    # the inner run itself is compared with nothing: recorded, nothing filed, and --due hands it to no worker
    dry, _ = reflect(lens, si, "--dry-run", led=sl)
    assert dry["status"] == "not_compared" and "inside the document of weekly-notes" in dry["note"] and dry["would_file"] == ZERO and not (lens / "reflect-24h.json").exists(), dry
    r = sh("reflect", "--due", "--instance", str(si), "--ledger-root", str(sl), check=False)
    assert r.returncode == 0 and str(weekly) in r.stdout and str(lens) not in r.stdout and "1 run(s) recorded as not_compared" in r.stderr, r.stdout + r.stderr
    rec = json.load(open(lens / "reflect-24h.json"))
    assert rec["status"] == "not_compared" and "changes" not in rec, rec
    last = json.loads((sl / "reflect.jsonl").read_text().splitlines()[-1])
    assert last["status"] == "not_compared" and last["workflow"] == "manager-lens" and "owner_edit_ratio" not in last, last
    assert not (si / "context" / "manager-lens").exists() and not (si / "context" / "weekly-notes").exists(), "a run that was not compared filed something"
    (lens / "reflect-24h.json").unlink()
    # an inner workflow that declares no columns: the outer run it wrote into is compared with nothing either
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes"})
    assert check()[0] == 0
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert dry["status"] == "not_compared" and "declares no sink.document.columns" in dry["note"] and dry["would_file"] == ZERO, dry
    write_ledger(weekly_row)
    assert reflect(weekly, si, "--dry-run", led=sl)[0]["status"] == "ok", "an outer run no inner run wrote into was not compared"
    write_ledger(weekly_row, lens_row)
    # declared columns no table of the draft section holds: what the inner run wrote cannot be left out
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "columns": ["Lens"]})
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert dry["status"] == "not_compared" and "no table of the draft section" in dry["note"], dry
    # the second shape of sharing: an inner workflow that writes a section of its own (own_section). Both workflows are
    # compared as they were before the sharing was named: the outer run with a later landing of the inner one on the
    # same document, and the inner run by its own section
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "columns": ["Manager kudos", "Manager growth areas"]})
    put("section-notes", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "own_section": True})
    rc, text = check()
    assert rc == 0, f"an inner workflow with a section of its own fails check:\n{text}"
    review = "## Review of 12/29/2026\n\nOne document was reviewed, with 2 findings.\n"
    sect = run("section-notes", "20261229-120000-ffffff", review, review.replace("2 findings", "3 findings") + "\n" + OWN_WEEKLY_LENS, doc)
    write_ledger(weekly_row, row(sect, "section-notes", 28))
    dry, _ = reflect(weekly, si, "--dry-run", led=sl)
    assert dry["status"] == "ok" and kinds(dry) == ["fact", "wording"] and "left_out" not in dry, f"an outer run with a later own-section landing: {dry['status']} {dry.get('counts')} {dry.get('note')}"
    dry, _ = reflect(sect, si, "--dry-run", led=sl)
    assert dry["status"] == "ok" and kinds(dry) == ["fact"] and "3 findings" in dry["changes"][0]["after"] and dry["span"]["landed_blocks_outside"] == 3, f"an own-section run is not compared by its own section: {dry['status']} {dry.get('counts')} {dry.get('span')}"
    r = sh("reflect", "--due", "--instance", str(si), "--ledger-root", str(sl), check=False)
    assert r.returncode == 0 and str(weekly) in r.stdout and str(sect) in r.stdout and "not_compared" not in r.stderr, r.stdout + r.stderr
    put("section-notes", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "own_section": True, "columns": ["Manager kudos"]})
    rc, text = check()
    assert rc != 0 and sum("Team weekly" in l for l in text.splitlines()) == 1 and "own_section and sink.document.columns" in text and "section-notes.json" in text, text
    assert reflect(sect, si, "--dry-run", led=sl)[0]["status"] == "not_compared"
    for name in ("section-notes.json", "section-notes.sample.json"):
        (si / "workflows" / name).unlink()
    write_ledger(weekly_row, lens_row)
    # a per-event document no other workflow names, and an instance whose documents.json is broken: compared as before
    (si / "documents.json").write_text("{ not json")
    card = run("event-card", "20261230-090000-eeeeee", OWN_CARD, OWN_CARD.replace("Three changes", "Four changes"), "docHHHHHHHHH")
    dry, _ = reflect(card, si, "--dry-run", led=sl)
    assert dry["status"] == "ok" and len(dry["changes"]) == 1, f"reflect read documents.json or refused a per-event document: {dry}"
    (si / "documents.json").unlink()
    # no single owner: two outer workflows, then none. check prints one line with the title and the files, and a run of
    # either workflow is compared with nothing
    for document, why in (({"kind": "rolling", "title": "Team weekly"}, "2 of them name no other"),):
        put("manager-lens", document)
        rc, text = check()
        line = [l for l in text.splitlines() if "Team weekly" in l]
        assert rc != 0 and len(line) == 1 and "manager-lens.json" in line[0] and "weekly-notes.json" in line[0] and why in line[0], text
        for d in (weekly, lens):
            dry, _ = reflect(d, si, "--dry-run", led=sl)
            assert dry["status"] == "not_compared" and why in dry["note"] and "Team weekly" in dry["note"] and dry["would_file"] == ZERO, dry
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes"})
    put("weekly-notes", {"kind": "rolling", "title": "Team weekly", "inside": "manager-lens"})
    rc, text = check()
    assert rc != 0 and sum("Team weekly" in l for l in text.splitlines()) == 1 and "none owns the document" in text, text
    assert reflect(weekly, si, "--dry-run", led=sl)[0]["status"] == "not_compared"
    put("weekly-notes", {"kind": "rolling", "title": "Team weekly"})
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "event-card"})
    rc, text = check()
    assert rc != 0 and "does not name weekly-notes" in text, text
    put("manager-lens", {"kind": "rolling", "title": "Lens of its own", "inside": "weekly-notes"})
    rc, text = check()
    assert rc != 0 and "no other workflow writes a rolling document of this title" in text, text
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "columns": "Manager kudos"})
    rc, text = check()
    assert rc != 0 and "is not a list of table headers" in text, text
    put("manager-lens", {"kind": "rolling", "title": "Team weekly", "inside": "weekly-notes", "columns": ["Manager kudos", "Manager growth areas"]})
    assert check()[0] == 0
    # a workflow file that cannot be read: the run's own, then another one that names the title. Nothing is written,
    # one line on stderr names the file, the exit is 0 and --due lists the run again
    good = (si / "workflows" / "weekly-notes.json").read_text()
    for broken in ("weekly-notes", "manager-lens"):
        p = si / "workflows" / f"{broken}.json"
        kept = p.read_text()
        p.write_text(kept[:-40])
        before = sorted(str(x) for x in weekly.iterdir()), (sl / "reflect.jsonl").read_text()
        r = sh("reflect", str(weekly), "--age", "24h", "--instance", str(si), "--ledger-root", str(sl), check=False)
        assert r.returncode == 0 and json.loads(r.stdout)["status"] == "not_judged", f"{broken}: {r.stdout}{r.stderr}"
        assert r.stderr.count("\n") == 1 and f"{broken}.json" in r.stderr and "not judged" in r.stderr, r.stderr
        assert (sorted(str(x) for x in weekly.iterdir()), (sl / "reflect.jsonl").read_text()) == before, "a run that was not judged left a file or a ledger line"
        assert not (si / "context" / "weekly-notes").exists()
        r = sh("reflect", "--due", "--instance", str(si), "--ledger-root", str(sl), check=False)
        assert r.returncode == 0 and str(weekly) in r.stdout, f"--due no longer lists a run that was not judged:\n{r.stdout}{r.stderr}"
        p.write_text(kept)
    assert (si / "workflows" / "weekly-notes.json").read_text() == good
    # a broken file that names neither the title nor the workflow is no reason to wait
    (si / "workflows" / "event-card.json").write_text("{ not json")
    assert reflect(weekly, si, "--dry-run", led=sl)[0]["status"] == "ok"
    print("reflect-inside ok")


def two_root_behaviours():
    """ADR 0037: a tiny pack (the example instance with one context folder) beside a tiny private folder that
    holds team.json, one invented person and no workflow of its own."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vstack-selftest-roots-")).resolve()
    try:
        pack, priv = tmp / "pack", tmp / "private"
        shutil.copytree(EXAMPLE, pack)
        (pack / "vstack.lock").unlink()
        for p in (pack / "workflows").glob("*.json"):
            if p.name not in ("program-update.json", "program-update.sample.json"):
                p.unlink()
        ctx = pack / "context" / "program-update"
        ctx.mkdir(parents=True)
        (ctx / "rules.md").write_text("# Pack rules\n\n- **one-ask**: the update ends with one ask.\n")
        (ctx / "count.py").write_text("import sys\nok = 'Lantern' in open(sys.argv[1]).read()\n"
                                      "print('count: PASS' if ok else 'the draft never names the program')\nsys.exit(0 if ok else 1)\n")
        (pack / "context" / "style-rules.json").write_text(json.dumps({"semicolons": True, "exempt_line_prefixes": ["Sources:"]}))
        policy = {"required_extra_checklists": ["${instance}/context/program-update/rules.md"],
                  "required_style_rules": "${instance}/context/style-rules.json"}
        (pack / "gate-policy.json").write_text(json.dumps(policy))
        wf_path = pack / "workflows" / "program-update.json"
        wf = json.load(open(wf_path))
        marker = tmp / "post-record.txt"
        wf["gate"]["extra_checklists"] = ["${instance}/context/program-update/rules.md"]
        wf["draft_contract"] = {"checks": [{"script": "${instance}/context/program-update/count.py", "why": "the draft names the program (selftest)"}]}
        wf["writer"]["extra_inputs"] = ["the person file ${data}/people/mira/person.json", "the state file ${config.stateFile}",
                                        "the overlay file ${instance}/people/mira/person.json", "the root [${instance}]", "the team ${team.name}"]
        wf["config"]["stateFile"] = "${instance}/context/program-update/state.json."
        wf["config"]["postChannel"] = "${team.channel.post}"
        wf["record"] = {"post_record": f"{sys.executable} -c \"import pathlib; pathlib.Path('{marker}').write_text('${{data}}')\""}
        wf_path.write_text(json.dumps(wf, indent=2))
        priv.mkdir()
        team = {"pack": "../pack", "name": "Harbor Telemetry", "channel": {"post": "#harbor-leads"}}
        (priv / "team.json").write_text(json.dumps(team))
        (priv / "people" / "mira").mkdir(parents=True)
        (priv / "people" / "mira" / "person.json").write_text(json.dumps({"name": "Mira Okafor", "role": "Engineer II"}))
        runs = tmp / "runs"; ledger = tmp / "ledger"; cache = tmp / "cache"
        state = ["--run-root", str(runs), "--ledger-root", str(ledger), "--cache-root", str(cache), "--skills-dir", str(HERE / "skills")]
        common = ["--instance", str(priv), *state]
        one = tmp / "one"
        shutil.copytree(EXAMPLE, one)
        ctx_two = (pack, priv, one, wf_path, wf, team, policy, runs, ledger, marker, state, common, tmp)
        roots_lookup(*ctx_two)
        roots_values(*ctx_two)
        roots_lock_and_id(*ctx_two)
        roots_private_steps(*ctx_two)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def roots_lookup(pack, priv, one, wf_path, wf, team, policy, runs, ledger, marker, state, common, tmp):
    """two-roots: every lookup under the instance is the private folder first and the pack second."""
    # check, render, map and gen-cron on a private folder that holds no workflow
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "workflows: 1" in r.stdout and "invariants: PASS" in r.stdout, f"check fails on a private folder beside a pack:\n{r.stdout}{r.stderr}"
    r = sh("render", str(wf_path), *common, check=False)
    assert r.returncode == 0, f"render of a pack workflow fails:\n{r.stdout}{r.stderr}"
    live = r.stdout
    assert "${" not in live, f"a reference is left in the prompt: {sorted(set(re.findall(r'[$][{][^}]*[}]', live)))}"
    assert f"each scored the same way: {pack}/context/program-update/rules.md" in live, "${instance}/<path> did not find the pack file"
    assert f"`{pack}/context/program-update/count.py`" in live, "the checks script did not resolve to the pack"
    assert f"the state file {priv}/context/program-update/state.json." in live, "a path neither root holds did not go to the private folder"
    assert "MCP server `docs-mcp`, tool `read_document`" in live, "the connectors of the pack are not bound"
    assert "Operating Principles" in live, "the glossary of the pack is not in the prompt"
    assert f"The rules file is {pack}/context/style-rules.json" in live, "gate-policy.json of the pack is not read"
    assert f"check-run {runs}/program-update/" in live and f"--workflow {wf_path} --instance {priv}`" in live, "the engine commands of the prompt do not name the private folder"
    r = sh("render", str(wf_path), "--dry-run", *common, check=False)
    assert r.returncode == 0 and f"Read the sample evidence {pack}/workflows/program-update.sample.json" in r.stdout, f"the sample twin of the pack is not used:\n{r.stdout[:400]}{r.stderr}"
    r = sh("map", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "program-update" in r.stdout, f"map does not list the pack workflow:\n{r.stdout}{r.stderr}"
    r = sh("gen-cron", "--instance", str(priv), "--harness", "kirocrew", check=False)
    assert r.returncode == 0 and f"render {wf_path} " in r.stdout and f"--instance {priv}" in r.stdout, f"gen-cron does not emit the pack workflow with the private folder:\n{r.stdout}{r.stderr}"
    # check-run and record find the workflow by the run folder name, run the pack script and expand ${data}
    rd = runs / "program-update" / "print-20261230-000000-aaaaaa"
    rd.mkdir(parents=True)
    (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\nThe update names nothing.\n")
    (rd / "gate.md").write_text("passes: 2\n"); (rd / "brief.md").write_text("a\nb\nc\n"); (rd / "diff.md").write_text("first run\n")
    (rd / "evidence.json").write_text(json.dumps({"sources": [], "evidence_hash": "x"}))
    (rd / "result.json").write_text(json.dumps({"status": "ok", "mode": "dry-run"}))
    r = sh("check-run", str(rd), "--instance", str(priv), check=False)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "count.py the draft never names the program" in out and "no workflow resolved" not in out, f"check-run did not run the pack script:\n{out}"
    assert f"style rules: {pack}/context/style-rules.json" in out, f"check-run did not read the pack style rules:\n{out}"
    (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\nProject Lantern is on track.\n")
    r = sh("check-run", str(rd), "--instance", str(priv), check=False)
    assert r.returncode == 0, f"check-run is unmet on a passing draft:\n{r.stdout}{r.stderr}"
    r = sh("record", str(rd), "--instance", str(priv), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0 and marker.exists() and marker.read_text() == str(priv), f"record did not run post_record with the private folder:\n{r.stdout}{r.stderr}"
    # the private folder overrides one file at a time: a rules file, the sample twin, the connectors
    (priv / "context" / "program-update").mkdir(parents=True)
    (priv / "context" / "program-update" / "rules.md").write_text("# My rules\n\n- **two-asks**: the update ends with two asks.\n")
    (priv / "workflows").mkdir()
    shutil.copy(pack / "workflows" / "program-update.sample.json", priv / "workflows" / "program-update.sample.json")
    conn = json.load(open(pack / "connectors.json"))
    conn["connectors"]["docs.read"] = {"server": "notes-mcp", "tool": "read_note"}
    (priv / "connectors.json").write_text(json.dumps(conn))
    r = sh("render", str(wf_path), *common, check=False)
    assert r.returncode == 0 and f"each scored the same way: {priv}/context/program-update/rules.md" in r.stdout, f"a private file did not override the pack file:\n{r.stderr}"
    assert f"`{pack}/context/program-update/count.py`" in r.stdout, "an override of one file moved its neighbour"
    assert "MCP server `notes-mcp`, tool `read_note`" in r.stdout and "docs-mcp" not in r.stdout, "the private connectors did not override the pack"
    r = sh("render", str(wf_path), "--dry-run", *common, check=False)
    assert f"Read the sample evidence {priv}/workflows/program-update.sample.json" in r.stdout, "a private sample twin did not override the pack twin"
    # documents.json and gate-policy.json of the pack are read by check
    (pack / "documents.json").write_text("{ not json")
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode != 0 and "documents.json: not valid JSON" in r.stdout, f"check does not read documents.json of the pack:\n{r.stdout}{r.stderr}"
    (pack / "documents.json").unlink()
    (pack / "gate-policy.json").write_text(json.dumps({"required_extra_checklists": ["${instance}/context/program-update/other.md"]}))
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode != 0 and "lacks the required checklist" in r.stdout, f"check does not read gate-policy.json of the pack:\n{r.stdout}{r.stderr}"
    (pack / "gate-policy.json").write_text(json.dumps(policy))
    # new-workflow writes into the private folder with defaults from the nearest pack workflow
    r = sh("new-workflow", "program-digest", "--instance", str(priv), "--defaults", "--skills-dir", str(HERE / "skills"), check=False)
    assert r.returncode == 0 and "nearest: program-update" in r.stdout and "invariants: PASS" in r.stdout, f"new-workflow fails beside a pack:\n{r.stdout}{r.stderr}"
    assert (priv / "workflows" / "program-digest.json").exists() and not (pack / "workflows" / "program-digest.json").exists(), "new-workflow did not write into the private folder"
    r = sh("new-workflow", "program-update", "--instance", str(priv), "--defaults", check=False)
    assert r.returncode != 0 and "never overwrites" in r.stderr, "new-workflow accepted the id of a pack workflow"
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "workflows: 2" in r.stdout, f"check does not count the private and the pack workflow:\n{r.stdout}{r.stderr}"
    # a workflow the private folder holds finds its roots from its own path, so its commands stay as they were
    r = sh("render", str(priv / "workflows" / "program-digest.json"), "--dry-run", *common, check=False)
    assert r.returncode == 0 and "--instance" not in r.stdout, f"a workflow of the private folder carries --instance in its engine commands:\n{r.stderr}"
    r = sh("gen-cron", "--instance", str(priv), "--harness", "kirocrew", check=False)
    mine = [l for l in r.stdout.splitlines() if "program-digest" in l]
    assert len(mine) == 1 and "--instance" not in mine[0], f"gen-cron names --instance for a workflow of the private folder: {mine}"
    for p in (priv / "workflows").glob("program-digest*"):
        p.unlink()
    for sub in ("context", "adr"):
        shutil.rmtree(priv / sub / "program-digest", ignore_errors=True)
    shutil.rmtree(priv / "runs", ignore_errors=True)
    # an instance with no pack prints what it printed: no pack line, ${instance}/<path> is the instance path
    w1 = json.load(open(one / "workflows" / "program-update.json"))
    w1["writer"]["extra_inputs"] = ["the file ${instance}/context/none.md", "the root [${instance}]"]
    (one / "workflows" / "program-update.json").write_text(json.dumps(w1, indent=2))
    r = sh("check", "--instance", str(one), check=False)
    assert r.returncode == 0 and r.stdout == "workflows: 1\ninvariants: PASS\n", f"check on an instance with no pack prints something new:\n{r.stdout}{r.stderr}"
    r = sh("render", str(one / "workflows" / "program-update.json"), "--instance", str(one), *state, check=False)
    assert r.returncode == 0 and f"the file {one}/context/none.md" in r.stdout and f"the root [{one}]" in r.stdout and "--instance" not in r.stdout, f"render on an instance with no pack changed:\n{r.stderr}"
    print("two-roots     ok")


def roots_values(pack, priv, one, wf_path, wf, team, policy, runs, ledger, marker, state, common, tmp):
    """data-var, team-values and shadow-list, on the folders roots_lookup left (three private overrides)."""
    one_wf = one / "workflows" / "program-update.json"
    # data-var: ${data} is the private folder even when the pack holds the same path, ${instance} alone too
    (pack / "people" / "mira").mkdir(parents=True)
    (pack / "people" / "mira" / "person.json").write_text("{}")
    r = sh("render", str(wf_path), *common, check=False)
    assert f"the person file {priv}/people/mira/person.json" in r.stdout, f"${{data}} did not expand to the private folder:\n{r.stderr}"
    assert f"the overlay file {priv}/people/mira/person.json" in r.stdout and f"the root [{priv}]" in r.stdout, "${instance} is not private first"
    (priv / "people" / "mira" / "person.json").rename(priv / "people" / "mira" / "person.json.off")
    r = sh("render", str(wf_path), *common, check=False)
    assert f"the person file {priv}/people/mira/person.json" in r.stdout, "${data} followed the pack once the private file was gone"
    assert f"the overlay file {pack}/people/mira/person.json" in r.stdout, "${instance}/<path> did not fall back to the pack"
    (priv / "people" / "mira" / "person.json.off").rename(priv / "people" / "mira" / "person.json")
    shutil.rmtree(pack / "people")
    w1 = json.load(open(one_wf))
    w1["writer"]["extra_inputs"] = ["the data ${data}/x", "the root [${instance}]"]
    one_wf.write_text(json.dumps(w1, indent=2))
    r = sh("render", str(one_wf), "--instance", str(one), *state, check=False)
    assert r.returncode == 0 and f"the data {one}/x" in r.stdout and f"the root [{one}]" in r.stdout, f"${{data}} and ${{instance}} are not the instance when there is no pack:\n{r.stderr}"
    print("data-var      ok")

    # team-values: ${team.<key>} from team.json, nested and through config, check names a missing key
    r = sh("render", str(wf_path), *common, check=False)
    assert "the team Harbor Telemetry" in r.stdout and "target: #harbor-leads" in r.stdout, "${team.<key>} did not expand"
    (priv / "team.json").write_text(json.dumps({"pack": "../pack", "channel": {"post": "#harbor-leads"}}))
    r = sh("check", "--instance", str(priv), check=False)
    lines = [l for l in r.stdout.splitlines() if "FAIL" in l]
    assert r.returncode != 0 and len(lines) == 1, f"check does not refuse a missing team key with one line:\n{r.stdout}{r.stderr}"
    assert all(w in lines[0] for w in ("program-update", "`${team.name}`", "team.json", "`name`")), f"the line does not name the workflow, the file and the key: {lines[0]}"
    r = sh("render", str(wf_path), *common, check=False)
    assert r.returncode != 0 and "pre-flight failed (invariants)" in r.stderr and "Traceback" not in r.stderr, "render wrote a prompt with a team reference as text"
    (priv / "team.json").write_text("{ not json")
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode != 0 and "team.json" in r.stderr and "Traceback" not in r.stderr, f"a broken team.json is not one plain line:\n{r.stderr}"
    (priv / "team.json").write_text(json.dumps({"pack": "../gone", "name": "x"}))
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode != 0 and str(tmp / "gone") in r.stderr and "Traceback" not in r.stderr, f"a missing pack is not one plain line:\n{r.stderr}"
    (priv / "team.json").write_text(json.dumps(team))
    (one / "team.json").write_text(json.dumps({"name": "Lantern Crew"}))
    w1["writer"]["extra_inputs"] = ["the team ${team.name}"]
    one_wf.write_text(json.dumps(w1, indent=2))
    r = sh("render", str(one_wf), "--instance", str(one), *state, check=False)
    assert r.returncode == 0 and "the team Lantern Crew" in r.stdout, f"team values need a pack:\n{r.stderr}"
    (one / "team.json").unlink()
    w1["writer"].pop("extra_inputs")
    one_wf.write_text(json.dumps(w1, indent=2))
    print("team-values   ok")

    # shadow-list: one line per pack file the private folder replaces
    r = sh("check", "--instance", str(priv), check=False)
    over = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("override ")]
    assert r.returncode == 0 and f"pack: {pack}" in r.stdout.splitlines(), f"check does not name the pack:\n{r.stdout}{r.stderr}"
    assert over == ["override connectors.json", "override context/program-update/rules.md", "override workflows/program-update.sample.json"], f"the override list is wrong: {over}"
    (priv / "connectors.json").rename(priv / "connectors-mine.json")
    r = sh("check", "--instance", str(priv), check=False)
    over = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("override ")]
    assert "override connectors-mine.json (stands in for connectors.json of the pack)" in over, f"a connectors file under another name is a silent override: {over}"
    (priv / "connectors-mine.json").unlink()
    (priv / "workflows" / "program-update.sample.json").unlink()
    (priv / "context" / "program-update" / "rules.md").unlink()
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "override " not in r.stdout and f"pack: {pack}" in r.stdout, f"check lists an override that is gone:\n{r.stdout}"
    print("shadow-list   ok")


def roots_lock_and_id(pack, priv, one, wf_path, wf, team, policy, runs, ledger, marker, state, common, tmp):
    """pack-lock and render-by-id."""
    # pack-lock: two lines, each pin read from its own line, a warning for a pack at another commit
    vm = __import__("types").ModuleType("vstack_mod3"); vm.__file__ = str(VSTACK)
    exec(compile(VSTACK.read_text(), str(VSTACK), "exec"), vm.__dict__)
    assert vm.lock_pins("vstack abc1234\n") == ("abc1234", ""), "a one-line lock no longer parses"
    assert vm.lock_pins("abc1234\n") == ("abc1234", "") and vm.lock_pins("") == ("", ""), "a bare or empty lock no longer parses"
    assert vm.lock_pins("vstack abc1234\npack def5678\n") == ("abc1234", "def5678"), "the engine pin is not read from its own line"
    assert vm.lock_pins("pack def5678\nvstack abc1234\n") == ("abc1234", "def5678"), "the order of the two lines matters"
    git = ["git", "-C", str(pack), "-c", "user.email=selftest@example.com", "-c", "user.name=selftest"]
    for step in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "pack"]):
        subprocess.run(git + step, check=True, capture_output=True)
    pack_head = subprocess.run(git + ["rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    eng_head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert pack_head, "git did not commit the selftest pack"
    (priv / "vstack.lock").write_text(f"vstack {eng_head or 'abc1234'}\npack 0000000\n")
    r = sh("check", "--instance", str(priv), check=False)
    want = f"vstack: warning: instance pins pack 0000000, the pack checkout {pack} is {pack_head} (re-run a dry run, then move the pin)"
    assert r.returncode == 0 and want in r.stderr, f"no warning for a pack at another commit:\n{r.stderr}"
    assert "instance pins vstack" not in r.stderr, f"the engine pin was read from the pack line:\n{r.stderr}"
    (priv / "vstack.lock").write_text(f"vstack {eng_head or 'abc1234'}\npack {pack_head}\n")
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "warning" not in r.stderr, f"a lock that matches both checkouts still warns:\n{r.stderr}"
    if eng_head:
        (priv / "vstack.lock").write_text(f"vstack 0000000\npack {pack_head}\n")
        r = sh("check", "--instance", str(priv), check=False)
        assert f"vstack: warning: instance pins vstack 0000000, this checkout is {eng_head}" in r.stderr and "pins pack" not in r.stderr, f"the engine warning changed:\n{r.stderr}"
    (priv / "vstack.lock").unlink()
    print("pack-lock     ok")

    # render-by-id: an id, a path under the private folder, and one plain line for a workflow nobody holds
    r = sh("render", "program-update", "--dry-run", *common, check=False)
    assert r.returncode == 0 and "# Workflow run: program-update (writer) on print [DRY RUN]" in r.stdout, f"render by id fails:\n{r.stdout[:300]}{r.stderr}"
    assert f"--workflow {wf_path} --instance {priv}" in r.stdout, "render by id did not find the pack workflow"
    r = sh("render", str(priv / "workflows" / "program-update.json"), "--dry-run", *common, check=False)
    assert r.returncode == 0 and f"--workflow {wf_path} --instance {priv}" in r.stdout, f"a path under the private folder does not find the pack workflow:\n{r.stderr}"
    r = sh("render", "program-update", "--dry-run", *state, env={**os.environ, "VSTACK_INSTANCE": str(priv)}, check=False)
    assert r.returncode == 0 and "the team Harbor Telemetry" in r.stdout, f"render by id does not read $VSTACK_INSTANCE:\n{r.stderr}"
    for arg in ("talent-card", str(priv / "workflows" / "talent-card.json")):
        r = sh("render", arg, "--dry-run", *common, check=False)
        err = r.stderr.strip().splitlines()
        assert r.returncode == 1 and len(err) == 1 and "Traceback" not in r.stderr, f"a missing workflow is not one plain line ({arg}):\n{r.stderr}"
        assert "talent-card" in err[0] and f"{priv}/workflows" in err[0] and f"{pack}/workflows" in err[0], f"the line does not name the id and both folders: {err}"
    r = sh("render", "program-update", "--dry-run", "--instance", str(one), *state, check=False)
    assert r.returncode == 0 and "--instance" not in r.stdout, f"render by id fails on an instance with no pack:\n{r.stderr}"
    bare = {k: v for k, v in os.environ.items() if k != "VSTACK_INSTANCE"}
    r = sh("render", str(tmp / "nowhere" / "x.json"), "--dry-run", *state, env=bare, check=False)
    assert r.returncode == 1 and len(r.stderr.strip().splitlines()) == 1 and "Traceback" not in r.stderr, f"a missing file with no instance is not one plain line:\n{r.stderr}"
    print("render-by-id  ok")



def roots_private_steps(pack, priv, one, wf_path, wf, team, policy, runs, ledger, marker, state, common, tmp):
    """override-walk, private-post-record and cron-team-zone (ADR 0039)."""
    def listed():
        r = sh("check", "--instance", str(priv), check=False)
        assert r.returncode == 0, f"check fails:\n{r.stdout}{r.stderr}"
        return [l.split("override ", 1)[1] for l in r.stdout.splitlines() if l.startswith("  override ")]

    # override-walk
    before = listed()
    noise = []
    for root in (pack, priv):
        for rel, body in (("README.md", "# notes\n"), (".gitignore", "__pycache__/\n"), ("tools/helper.py", "print(1)\n"), ("people/mira/person.json", "{}\n")):
            f = root / rel
            if not f.exists():
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body)
                noise.append(f)
    assert listed() == before, f"a file outside workflows/, context/ and the root files of the engine is listed as an override: {sorted(set(listed()) - set(before))}"
    extra = [pack / "context" / "program-update" / "walk.md", priv / "context" / "program-update" / "walk.md", priv / "gate-policy.json"]
    had_policy = extra[2].exists()
    for f in extra[:2]:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("# walk\n")
    if not had_policy:
        extra[2].write_text(json.dumps(policy))
    want = sorted(set(before) | {"context/program-update/walk.md", "gate-policy.json"})
    assert listed() == want, f"an override under context/ or a root file of the engine is not listed: {listed()} != {want}"
    for f in noise + extra[:2] + ([] if had_policy else [extra[2]]):
        f.unlink()
    for d in (pack / "tools", priv / "tools", pack / "people" / "mira", pack / "people"):
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    print("override-walk ok")

    # private-post-record
    mine = tmp / "post-record-private.txt"
    rd = runs / "program-update" / "print-20261230-000001-bbbbbb"
    rd.mkdir(parents=True)
    (rd / "draft.md").write_text("# draft\n\nSources: used a.b; unavailable none\n\nProject Lantern is on track.\n")
    (rd / "gate.md").write_text("passes: 2\n"); (rd / "brief.md").write_text("a\nb\nc\n"); (rd / "diff.md").write_text("first run\n")
    (rd / "evidence.json").write_text(json.dumps({"sources": [], "evidence_hash": "x"}))
    (rd / "result.json").write_text(json.dumps({"status": "ok", "mode": "dry-run"}))
    team_file, wf_text = (priv / "team.json").read_text(), wf_path.read_text()
    private_step = f"{sys.executable} -c \"import pathlib; pathlib.Path('{mine}').write_text('${{data}} ${{team.name}}')\""
    (priv / "team.json").write_text(json.dumps({**json.loads(team_file), "post_record": private_step}))
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"check fails on a team.json with post_record:\n{r.stdout}{r.stderr}"
    r = sh("render", "program-update", "--dry-run", *common, check=False)
    assert r.returncode == 0 and str(mine) not in r.stdout, "post_record of team.json reached a prompt as a team value"
    if marker.exists():
        marker.unlink()
    r = sh("record", str(rd), "--instance", str(priv), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0 and marker.exists() and not mine.exists(), f"the workflow's own post-record step did not win over the private one:\n{r.stdout}{r.stderr}"
    assert "post_record:" not in r.stdout and "post_record: exit 0" in r.stderr, f"the post-record line is not on standard error:\n{r.stdout}\n{r.stderr}"
    w = json.loads(wf_text)
    del w["record"]
    wf_path.write_text(json.dumps(w, indent=2))
    marker.unlink()
    r = sh("record", str(rd), "--instance", str(priv), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0 and mine.exists() and mine.read_text() == f"{priv} Harbor Telemetry" and not marker.exists(), \
        f"post_record of the private team.json did not run for a pack workflow with no step of its own:\n{r.stdout}{r.stderr}"
    mine.unlink()
    (priv / "team.json").write_text(team_file)
    r = sh("record", str(rd), "--instance", str(priv), "--ledger-root", str(ledger), check=False)
    assert r.returncode == 0 and not mine.exists() and "post_record" not in r.stdout + r.stderr, f"a run with no post-record step anywhere ran one:\n{r.stdout}{r.stderr}"
    wf_path.write_text(wf_text)
    print("private-post-record ok")

    # cron-team-zone
    w = json.loads(wf_text)
    w["trigger"] = {**w.get("trigger", {}), "cron": "${team.schedule.weekly}", "timezone": "${team.timezone}"}
    wf_path.write_text(json.dumps(w, indent=2))
    (priv / "team.json").write_text(json.dumps({**json.loads(team_file), "timezone": "Europe/Lisbon", "schedule": {"weekly": "0 9 * * 1"}}))
    r = sh("gen-cron", "--instance", str(priv), "--harness", "kirocrew", check=False)
    assert r.returncode == 0 and "--cron '0 9 * * 1' --timezone Europe/Lisbon" in r.stdout and "${team." not in r.stdout, f"gen-cron did not expand the team values of the trigger:\n{r.stdout}{r.stderr}"
    r = sh("gen-cron", "--instance", str(priv), "--harness", "claude", check=False)
    assert r.returncode == 0 and r.stdout.startswith("CRON_TZ=Europe/Lisbon 0 9 * * 1 "), f"the cron line does not carry the team's zone and schedule:\n{r.stdout}{r.stderr}"
    setup_file = pack / "setup.json"
    setup_file.write_text(json.dumps({"version": 1, "questions": [
        {"id": "zone", "ask": "Which time zone should schedules use?", "default": "${timezone}", "required": True, "actions": [{"do": "store", "key": "timezone"}]}]}))
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"check fails on a pack workflow that takes its zone from the team:\n{r.stdout}{r.stderr}"
    w["trigger"]["timezone"] = "Europe/Lisbon"
    wf_path.write_text(json.dumps(w, indent=2))
    r = sh("check", "--instance", str(priv), check=False)
    line = [l for l in r.stdout.splitlines() if "trigger.timezone" in l]
    assert "invariants: PASS" not in r.stdout and len(line) == 1 and "program-update" in line[0] and "${team.timezone}" in line[0] and "Europe/Lisbon" in line[0], \
        f"a pack workflow with a literal zone passes although the pack asks for the zone:\n{r.stdout}{r.stderr}"
    (priv / "workflows").mkdir(exist_ok=True)
    (priv / "workflows" / "program-update.json").write_text(json.dumps(w, indent=2))
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"a manager's own workflow file may not hold a literal zone:\n{r.stdout}{r.stderr}"
    (priv / "workflows" / "program-update.json").unlink()
    (priv / "workflows").rmdir()
    setup_file.unlink()
    r = sh("check", "--instance", str(priv), check=False)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"a literal zone fails in a pack that asks for no zone:\n{r.stdout}{r.stderr}"
    wf_path.write_text(wf_text)
    (priv / "team.json").write_text(team_file)
    print("cron-team-zone ok")


def vs(*args, env=None, stdin=""):
    """vstack with its standard input given, so a command that would ask a question reads what the test wrote."""
    return subprocess.run([sys.executable, str(VSTACK), *args], capture_output=True, text=True, env=env, input=stdin)


def tree(root):
    """Every file under a folder with its bytes, .git left out, so a test can show that nothing was written."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts}


FAKECREW = """#!/bin/sh
# a stand-in for a harness command line and its gateway. No network, no real gateway.
case "$1" in
  bots) cat "$FAKECREW_BOTS" ;;
  serve) if [ -n "$FAKECREW_HANG" ]; then sleep 30; fi; echo "tools: 3" ;;
  *) exit 2 ;;
esac
"""

FAKE_HARNESS = """#!/bin/sh
# a stand-in for a harness: with FAKE_HARNESS_WRITES set it writes the files of a met contract into the run folder
while [ $# -gt 0 ]; do if [ "$1" = "-C" ]; then run="$2"; fi; shift; done
[ -n "$FAKE_HARNESS_WRITES" ] || exit 0
printf '# draft\\n\\nSources: used a.b; unavailable none\\n\\nProject Lantern is on track.\\n' > "$run/draft.md"
printf 'passes: 2\\n' > "$run/gate.md"; printf 'a\\nb\\nc\\n' > "$run/brief.md"; printf 'first run\\n' > "$run/diff.md"
printf '{"sources": [], "evidence_hash": "x"}' > "$run/evidence.json"; printf '{"status": "ok", "mode": "dry-run"}' > "$run/result.json"
"""


def setup_pack(tmp):
    """A tiny pack with invented questions: the example instance with one workflow, two templates and a setup.json."""
    pack = tmp / "home" / "pack"
    shutil.copytree(EXAMPLE, pack)
    (pack / "vstack.lock").unlink()
    for p in (pack / "workflows").glob("*.json"):
        if p.name not in ("program-update.json", "program-update.sample.json"):
            p.unlink()
    wf_path = pack / "workflows" / "program-update.json"
    wf = json.load(open(wf_path))
    wf["writer"]["extra_inputs"] = ["the team ${team.name}"]
    wf["trigger"]["timezone"] = "${team.timezone}"  # the pack asks for the zone, so its workflow takes it from the team (ADR 0039)
    wf_path.write_text(json.dumps(wf, indent=2))
    (pack / "context" / "program-update").mkdir(parents=True)
    (pack / "context" / "program-update" / "rules.md").write_text("# Pack rules\n\n- **one-ask**: the update ends with one ask.\n")
    person = pack / "templates" / "person"
    (person / "notes").mkdir(parents=True)
    (person / "person.json").write_text('{"alias": "${item}", "manager": "${answers.owner}", "team": "${team.name}"}\n')
    (person / "notes" / "about-${item}.md").write_text("# Notes on ${item}\n\nA reference of a workflow stays as written: ${instance}/people/${item}\n")
    (pack / "templates" / "roster.json").write_text('{"manager": ${json.owner}, "reports": ${json.reports}}\n')
    setup = {
        "version": 1,
        "folder": {"ask": "Where should your private folder live?", "default": "~/work/${login}-team-data"},
        "questions": [
            {"id": "owner", "ask": "What is your login name?", "default": "${login}", "required": True, "pattern": "^[a-z][a-z0-9]*$",
             "actions": [{"do": "store", "key": "owner.login"}]},
            {"id": "team", "ask": "What is your team called?", "required": True,
             "actions": [{"do": "store", "key": "name"}, {"do": "store", "key": "slug", "value": "${slug}"}]},
            {"id": "reports", "ask": "Who reports to you? Separate the names with spaces.", "type": "list", "required": True, "pattern": "^[a-z]+$",
             "actions": [{"do": "store", "key": "reports"}, {"do": "folder_per_item", "template": "templates/person", "to": "people/${item}"},
                         {"do": "write", "template": "templates/roster.json", "to": "roster.json"}]},
            {"id": "scope", "ask": "Give the path of a text file with the scope of your team, or press Enter to add it later.", "type": "path",
             "actions": [{"do": "copy", "to": "context/scope/${team.slug}.md"}]},
            {"id": "timezone", "ask": "Which time zone should schedules use?", "default": "${timezone}", "required": True,
             "actions": [{"do": "store", "key": "timezone"}]},
            {"id": "bot", "ask": "What is your assistant called?", "default": "Harbor Bot", "actions": [{"do": "store", "key": "bot.name"}]},
        ],
        "skills": ["write-exec-update"],
        "smoke_test": {"workflow": "program-update", "harness": "codex"},
        "checks": [
            {"id": "harness-on-path", "severity": "required", "command": "command -v fakecrew", "on_fail": "Install the harness and put it on the path."},
            {"id": "bot-exists", "severity": "required", "command": "fakecrew bots | grep -qx \"$VSTACK_TEAM_BOT_NAME\"", "on_fail": "Create the assistant named in team.json."},
            {"id": "sign-in", "severity": "warning", "command": "test -f \"$VSTACK_DATA/.signed-in\"", "on_fail": "Sign in again."},
            {"id": "tool-server", "severity": "required", "command": "fakecrew serve", "timeout": 2, "on_fail": "The tool server did not start."},
        ],
    }
    (pack / "setup.json").write_text(json.dumps(setup, indent=2))
    git = ["git", "-C", str(pack), "-c", "user.email=selftest@example.com", "-c", "user.name=selftest"]
    for step in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "pack"]):
        subprocess.run(git + step, check=True, capture_output=True)
    return pack, setup


def setup_doctor_behaviours():
    """ADR 0038: `vstack setup` creates a private folder from the questions of a pack's setup.json, and
    `vstack doctor` reads the folder and the pack and prints one line per finding."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vstack-selftest-setup-")).resolve()
    try:
        (tmp / "home").mkdir()
        (tmp / "bin").mkdir()
        for name, body in (("fakecrew", FAKECREW), ("codex", FAKE_HARNESS)):
            (tmp / "bin" / name).write_text(body)
            (tmp / "bin" / name).chmod(0o755)
        (tmp / "bots.txt").write_text("Harbor Bot\n")
        env = {**os.environ, "HOME": str(tmp / "home"), "LOGNAME": "tessa", "USER": "tessa", "TZ": "Europe/Lisbon",
               "PATH": f"{tmp / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKECREW_BOTS": str(tmp / "bots.txt")}
        env.pop("VSTACK_INSTANCE", None)
        pack, setup = setup_pack(tmp)
        priv = setup_behaviours(tmp, pack, setup, env)
        setup_rerun_behaviours(tmp, pack, env)
        setup_next_behaviour(tmp, pack, env)
        doctor_behaviours(tmp, pack, setup, priv, env)
        doctor_commands(tmp, pack, setup, priv, env)
        optional_and_marker_behaviours(tmp, pack, setup, priv, env)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def setup_behaviours(tmp, pack, setup, env):
    """setup-answers, setup-dry-run, setup-rerun and setup-terminal."""
    priv = tmp / "home" / "data"
    scope = tmp / "scope.txt"
    scope.write_text("The team owns the harbor sensors.\n")
    ans = tmp / "answers.json"
    full = {"team": "Harbor Telemetry", "reports": ["mira", "joss"], "scope": str(scope)}
    ans.write_text(json.dumps(full))
    first = ["setup", "--pack", str(pack), "--instance", str(priv), "--answers", str(ans)]
    outside = tree(tmp)

    # setup-dry-run: every file is named and nothing is written
    r = vs(*first, "--dry-run", env=env)
    assert r.returncode == 0 and not priv.exists(), f"a dry run of setup wrote the folder or failed:\n{r.stdout}{r.stderr}"
    for rel in ("team.json", "vstack.lock", "people/mira/person.json", "people/joss/notes/about-joss.md", "roster.json", "context/scope/harbor-telemetry.md"):
        assert f"would write {rel} (" in r.stdout, f"the dry run does not name {rel}:\n{r.stdout}"
    assert "nothing was written" in r.stdout and tree(tmp) == outside, "the dry run wrote a file"
    print("setup-dry-run ok")

    # setup-answers: an answers file, no prompt, the files of every action, each printed before it is written
    r = vs(*first, env=env)
    assert r.returncode == 0, f"setup --answers fails:\n{r.stdout}{r.stderr}"
    assert "?" not in r.stdout, f"setup --answers asked a question:\n{r.stdout}"
    team = json.load(open(priv / "team.json"))
    want = {"pack": "~/pack", "owner": {"login": "tessa"}, "name": "Harbor Telemetry", "slug": "harbor-telemetry", "reports": ["mira", "joss"],
            "timezone": "Europe/Lisbon", "bot": {"name": "Harbor Bot"}}
    assert team == want, f"team.json is not the pack pointer and the stored answers: {team}"
    assert list(team)[0] == "pack", "the pack pointer is not the first key of team.json"
    heads = [subprocess.run(["git", "-C", str(d), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() for d in (HERE, pack)]
    assert heads[1], "git did not commit the selftest pack"
    lock = (priv / "vstack.lock").read_text()
    assert lock == "".join(f"{n} {h}\n" for n, h in zip(("vstack", "pack"), heads) if h), f"vstack.lock does not hold the two commits: {lock!r}"
    assert json.load(open(priv / "people" / "mira" / "person.json")) == {"alias": "mira", "manager": "tessa", "team": "Harbor Telemetry"}, "the folder of a list item is not the template with its names filled"
    notes = (priv / "people" / "joss" / "notes" / "about-joss.md").read_text()
    assert notes.startswith("# Notes on joss\n") and "${instance}/people/joss" in notes, f"a template lost a workflow reference or kept ${{item}}:\n{notes}"
    assert json.load(open(priv / "roster.json")) == {"manager": "tessa", "reports": ["mira", "joss"]}, "the generated file is not the template with the answers as JSON"
    assert (priv / "context" / "scope" / "harbor-telemetry.md").read_text() == scope.read_text(), "the named file was not copied to its path"
    named = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("write ")]
    assert sorted(named) == sorted(tree(priv)), f"the files printed are not the files written: {sorted(named)} against {sorted(tree(priv))}"
    assert '    "name": "Harbor Telemetry",' in r.stdout, "team.json is not printed before it is written"
    assert r.stdout.splitlines()[-1] == f"next: vstack doctor --instance {priv}", f"setup does not end with the next command: {r.stdout.splitlines()[-1]}"
    after = tree(tmp)
    assert {k: v for k, v in after.items() if not k.startswith("home/data/")} == outside, "setup wrote outside the private folder"
    r = vs("check", "--instance", str(priv), env=env)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"the folder setup made does not pass check:\n{r.stdout}{r.stderr}"
    # an answer that is missing, breaks its pattern or names no question stops setup before any write
    for answers, word in (({"reports": ["mira"]}, "`team` needs an answer"), ({"team": "T", "reports": ["Mira!"]}, "does not match ^[a-z]+$"),
                          ({"team": "T", "reports": ["mira"], "tean": "x"}, "tean"), ({"team": "T", "reports": ["mira"], "scope": str(tmp / "nowhere.txt")}, "no such file")):
        bad = tmp / "bad.json"
        bad.write_text(json.dumps(answers))
        r = vs("setup", "--pack", str(pack), "--instance", str(tmp / "home" / "data2"), "--answers", str(bad), env=env)
        assert r.returncode == 1 and word in r.stderr and "Traceback" not in r.stderr and not (tmp / "home" / "data2").exists(), f"setup did not stop on {answers}:\n{r.stdout}{r.stderr}"
    # an action that would write outside the private folder stops setup, and so does a setup.json with a broken question
    pack2 = tmp / "pack2"
    shutil.copytree(pack, pack2, ignore=shutil.ignore_patterns(".git"))
    for change, word in ((lambda s: s["questions"][1]["actions"].append({"do": "write", "template": "templates/roster.json", "to": "../escape.json"}), "outside"),
                         (lambda s: s["questions"][1]["actions"].append({"do": "write", "template": "../answers.json", "to": "x.json"}), "outside"),
                         (lambda s: s["questions"][0]["actions"].append({"do": "store", "key": "pack"}), "no key of team.json"),
                         (lambda s: s["questions"][2].pop("type"), "`folder_per_item` needs `type` list"),
                         (lambda s: s["checks"].append({"id": "skills", "severity": "required", "command": "true", "on_fail": "x"}), "the id is taken")):
        s2 = json.loads(json.dumps(setup))
        change(s2)
        (pack2 / "setup.json").write_text(json.dumps(s2))
        r = vs("setup", "--pack", str(pack2), "--instance", str(tmp / "home" / "data2"), "--answers", str(ans), env=env)
        assert r.returncode == 1 and word in r.stderr and "Traceback" not in r.stderr, f"setup did not refuse ({word}):\n{r.stdout}{r.stderr}"
        assert not (tmp / "home" / "data2").exists() and not (tmp / "home" / "escape.json").exists(), f"setup wrote a file before it refused ({word})"
    r = vs("setup", "--instance", str(tmp / "home" / "data2"), "--answers", str(ans), env=env)
    assert r.returncode == 1 and "--pack" in r.stderr, f"setup with no pack is not one plain line:\n{r.stderr}"
    # with no --instance the folder is the key `folder` of the answers file, else the default of the pack
    ans2 = tmp / "answers2.json"
    ans2.write_text(json.dumps({**full, "folder": str(tmp / "home" / "data3")}))
    r = vs("setup", "--pack", str(pack), "--answers", str(ans2), "--dry-run", env=env)
    assert r.returncode == 0 and f"setup: private folder {tmp / 'home' / 'data3'} (new)" in r.stdout, f"the key `folder` is not read:\n{r.stdout}{r.stderr}"
    r = vs("setup", "--pack", str(pack), "--answers", str(ans), "--dry-run", env=env)
    assert r.returncode == 0 and f"setup: private folder {tmp / 'home' / 'work' / 'tessa-team-data'} (new)" in r.stdout, f"the default folder of the pack is not used:\n{r.stdout}{r.stderr}"
    print("setup-answers ok")
    return priv


def setup_next_behaviour(tmp, pack, env):
    """setup-next: the pack's `next` lines are printed after the doctor command, with the folder and the pack filled in."""
    original = (pack / "setup.json").read_text()
    conf = json.loads(original)
    conf["next"] = ["Register the jobs: python3 ${pack}/scripts/jobs.py --instance ${folder} --dry-run", "Then read ${folder}/team.json"]
    (pack / "setup.json").write_text(json.dumps(conf))
    folder = tmp / "home" / "next-folder"
    ans = tmp / "answers-next.json"
    ans.write_text(json.dumps({"team": "Harbor Telemetry", "reports": ["mira"]}))
    r = vs("setup", "--pack", str(pack), "--instance", str(folder), "--answers", str(ans), "--dry-run", env=env)
    lines = r.stdout.splitlines()
    assert r.returncode == 0 and lines[-3] == f"next: vstack doctor --instance {folder}", f"the doctor command is not the line before the pack's lines:\n{r.stdout}"
    assert lines[-2:] == [f"then: Register the jobs: python3 {pack}/scripts/jobs.py --instance {folder} --dry-run", f"then: Then read {folder}/team.json"], f"the pack's next lines are not the last lines:\n{r.stdout}"
    for bad in ("not a list", [1], [""]):
        (pack / "setup.json").write_text(json.dumps({**conf, "next": bad}))
        r = vs("setup", "--pack", str(pack), "--instance", str(folder), "--answers", str(ans), "--dry-run", env=env)
        assert r.returncode != 0 and "`next` must be a list of lines" in r.stderr and "Traceback" not in r.stderr, f"a bad `next` is not refused in one plain line ({bad!r}):\n{r.stderr}"
    (pack / "setup.json").write_text(original)
    r = vs("setup", "--pack", str(pack), "--instance", str(folder), "--answers", str(ans), "--dry-run", env=env)
    assert r.stdout.splitlines()[-1] == f"next: vstack doctor --instance {folder}", "a pack with no `next` changed the last line of setup"
    print("setup-next    ok")


def setup_rerun_behaviours(tmp, pack, env):
    """setup-rerun and setup-terminal: a rerun asks only what is missing, keeps what a person edited, and the
    terminal path reads the same answers a file would."""
    scope = tmp / "scope.txt"
    priv = tmp / "home" / "rerun"
    base = ["setup", "--pack", str(pack), "--instance", str(priv)]
    a1 = tmp / "a1.json"
    a1.write_text(json.dumps({"team": "Harbor Telemetry", "reports": ["mira", "joss"]}))
    r = vs(*base, "--answers", str(a1), env=env)
    assert r.returncode == 0 and not (priv / "context" / "scope").exists(), f"the first run with no scope answer fails:\n{r.stdout}{r.stderr}"
    # a rerun with only the missing answer: everything else is read back from team.json, nothing differs
    a2 = tmp / "a2.json"
    a2.write_text(json.dumps({"scope": str(scope)}))
    before = tree(priv)
    r = vs(*base, "--answers", str(a2), env=env)
    assert r.returncode == 0, f"a rerun with one answer fails:\n{r.stdout}{r.stderr}"
    after = tree(priv)
    assert {k for k in after if k not in before} == {"context/scope/harbor-telemetry.md"}, f"a rerun wrote more than the missing file: {sorted(set(after) - set(before))}"
    assert all(after[k] == v for k, v in before.items()), "a rerun changed a file it already wrote"
    assert "write context/scope/harbor-telemetry.md" in r.stdout and "same  team.json" in r.stdout and "same  people/mira/person.json" in r.stdout, f"a rerun does not say what it kept:\n{r.stdout}"
    # a file a person edited is kept, and --force replaces it
    mine = priv / "people" / "mira" / "person.json"
    mine.write_text('{"alias": "mira", "edited": true}\n')
    r = vs(*base, "--answers", str(a1), env=env)
    assert r.returncode == 0 and "keep  people/mira/person.json (it exists and differs, pass --force to replace it)" in r.stdout and json.load(open(mine))["edited"], f"setup replaced an edited file:\n{r.stdout}"
    r = vs(*base, "--answers", str(a1), "--force", "--dry-run", env=env)
    assert "would write people/mira/person.json" in r.stdout and json.load(open(mine))["edited"], "--force with --dry-run wrote or did not plan the replacement"
    r = vs(*base, "--answers", str(a1), "--force", env=env)
    assert r.returncode == 0 and json.load(open(mine)).get("team") == "Harbor Telemetry", f"--force did not replace the edited file:\n{r.stdout}{r.stderr}"
    # an answer that differs from the one in team.json is kept unless --force
    a3 = tmp / "a3.json"
    a3.write_text(json.dumps({"team": "Other Name"}))
    r = vs(*base, "--answers", str(a3), env=env)
    assert r.returncode == 0 and json.load(open(priv / "team.json"))["name"] == "Harbor Telemetry" and "keep  team.json key name" in r.stdout, f"setup replaced a stored answer:\n{r.stdout}"
    r = vs(*base, "--answers", str(a3), "--force", env=env)
    assert json.load(open(priv / "team.json"))["name"] == "Other Name", f"--force did not replace the stored answer:\n{r.stdout}{r.stderr}"
    # a folder whose team.json names another pack stops setup
    other = tmp / "home" / "other-pack"
    shutil.copytree(pack, other, ignore=shutil.ignore_patterns(".git"))
    r = vs("setup", "--pack", str(other), "--instance", str(priv), "--answers", str(a1), env=env)
    assert r.returncode == 1 and "names the pack" in r.stderr and "Traceback" not in r.stderr, f"setup moved a folder to another pack:\n{r.stdout}{r.stderr}"
    print("setup-rerun   ok")

    # setup-terminal: no --answers, the questions come from standard input, an empty line takes the default,
    # an answer that does not match is asked again, and a rerun asks only what is missing
    term = tmp / "home" / "terminal"
    r = vs("setup", "--pack", str(pack), "--instance", str(term), env=env, stdin="\nHarbor Telemetry\nMira!\nmira joss\n\n\n\n")
    assert r.returncode == 0, f"setup from the terminal fails:\n{r.stdout}{r.stderr}"
    assert "What is your login name? [tessa]: " in r.stdout and "What is your team called?: " in r.stdout, f"the questions are not printed with their defaults:\n{r.stdout}"
    assert "not accepted: `reports`: 'Mira!' does not match ^[a-z]+$" in r.stdout, f"a bad answer is not refused and asked again:\n{r.stdout}"
    t = json.load(open(term / "team.json"))
    assert t["owner"] == {"login": "tessa"} and t["reports"] == ["mira", "joss"] and t["timezone"] == "Europe/Lisbon", f"the terminal answers differ from the file answers: {t}"
    assert (term / "people" / "joss" / "person.json").is_file(), "the terminal run made no folder for a report"
    r = vs("setup", "--pack", str(pack), "--instance", str(term), env=env, stdin="\n")
    assert r.returncode == 0 and "Give the path of a text file" in r.stdout and "What is your team called?" not in r.stdout and "login name" not in r.stdout, f"a rerun asked a question it had an answer to:\n{r.stdout}"
    r = vs("setup", "--pack", str(pack), "--instance", str(tmp / "home" / "terminal2"), env=env, stdin="")
    assert r.returncode == 1 and "input ended" in r.stderr and "Traceback" not in r.stderr and not (tmp / "home" / "terminal2").exists(), f"an empty input is not one plain line:\n{r.stdout}{r.stderr}"
    print("setup-terminal ok")


def findings(r):
    """The lines `doctor` printed as (status, id, message)."""
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r"(ok|warn|FAIL|skip)\s+([a-z][a-z0-9-]*): (.*)$", line)
        if m:
            out.append(m.groups())
    return out


def doctor(priv, env, *extra, skills=None):
    return vs("doctor", "--instance", str(priv), "--skills-dir", str(skills or HERE / "skills"), *extra, env=env)


def status_of(r, fid):
    return [(s, m) for s, i, m in findings(r) if i == fid]


def doctor_behaviours(tmp, pack, setup, priv, env):
    """doctor-generic: the engine's own checks, one line per finding with a fixed id."""
    env = {**env, "FAKE_HARNESS_WRITES": "1"}
    quiet = tree(tmp)
    r = doctor(priv, env)
    assert r.returncode == 0, f"doctor fails on the folder setup made:\n{r.stdout}{r.stderr}"
    got = findings(r)
    ids = [i for _, i, _ in got]
    for fid in ("pack", "setup-file", "engine-commit", "pack-commit", "team-keys", "setup-files", "workflow-keys", "list-folders", "invariants",
                "overrides", "home-paths", "public-remote", "skills", "smoke-test", "harness-on-path", "bot-exists", "sign-in", "tool-server"):
        assert fid in ids, f"doctor prints no line with the id {fid}:\n{r.stdout}"
    assert not any(s == "FAIL" for s, _, _ in got), f"doctor reports a failure on a good folder:\n{r.stdout}"
    assert status_of(r, "sign-in")[0][0] == "warn" and "Sign in again." in status_of(r, "sign-in")[0][1], f"a failed warning check is not a warning with its words:\n{r.stdout}"
    assert r.stdout.splitlines()[-1].startswith("doctor: 0 failure(s), 1 warning(s)"), f"the last line is not the count: {r.stdout.splitlines()[-1]}"
    assert tree(tmp) == quiet, "doctor wrote a file"
    r = doctor(priv, env, "--json")
    data = json.loads(r.stdout)
    assert r.returncode == 0 and data["failures"] == 0 and {f["id"] for f in data["findings"]} >= {"pack", "smoke-test", "tool-server"}, f"--json is not the findings:\n{r.stdout}"
    assert all(set(f) >= {"id", "status", "message"} for f in data["findings"]), "a JSON finding lacks id, status or message"
    print("doctor-generic ok")

    # doctor-answers: removing one required answer is exit 1 with the line that names it
    team_path = priv / "team.json"
    team_text = team_path.read_text()
    t = json.loads(team_text)
    del t["name"]
    team_path.write_text(json.dumps(t))
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 1, f"doctor exits {r.returncode} with a required answer removed:\n{r.stdout}"
    line = status_of(r, "team-keys")
    assert line and line[0][0] == "FAIL" and "`name`" in line[0][1] and "question `team`" in line[0][1], f"the line for the removed answer is wrong:\n{r.stdout}"
    wk = status_of(r, "workflow-keys")
    assert wk and wk[0][0] == "FAIL" and "program-update" in wk[0][1] and "`name`" in wk[0][1], f"the workflow that needs the key is not named:\n{r.stdout}"
    team_path.write_text(team_text)
    t = json.loads(team_text)
    t["reports"] = "mira joss"
    team_path.write_text(json.dumps(t))
    assert doctor(priv, env, "--no-run").returncode == 0, "a list stored as words is not read as a list"
    team_path.write_text(team_text)
    print("doctor-answers ok")

    # doctor-folders: every list item has its folder
    (priv / "people" / "joss").rename(priv / "people" / "joss-gone")
    r = doctor(priv, env, "--no-run")
    line = status_of(r, "list-folders")
    assert r.returncode == 1 and line and line[0][0] == "FAIL" and "joss" in line[0][1] and "people/joss" in line[0][1], f"a report with no folder is not named:\n{r.stdout}"
    (priv / "people" / "joss-gone").rename(priv / "people" / "joss")
    print("doctor-folders ok")

    # doctor-lock: a lock at another commit is a warning, and so is a missing one
    lock = (priv / "vstack.lock").read_text()
    (priv / "vstack.lock").write_text("vstack 0000000\npack 0000000\n")
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 0 and status_of(r, "engine-commit")[0][0] == "warn" and "pins vstack 0000000" in status_of(r, "engine-commit")[0][1], f"the engine lock mismatch is not a warning:\n{r.stdout}"
    assert status_of(r, "pack-commit")[0][0] == "warn" and "pins pack 0000000" in status_of(r, "pack-commit")[0][1], f"the pack lock mismatch is not a warning:\n{r.stdout}"
    (priv / "vstack.lock").unlink()
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 0 and status_of(r, "engine-commit")[0][0] == "warn" and "vstack.lock" in status_of(r, "engine-commit")[0][1], f"a missing lock is not a warning:\n{r.stdout}"
    (priv / "vstack.lock").write_text(lock)
    print("doctor-lock   ok")

    # doctor-shadow: an override with no reason is a warning, a listed reason clears it
    shadowed = priv / "context" / "program-update" / "rules.md"
    shadowed.parent.mkdir(parents=True, exist_ok=True)
    shadowed.write_text("# My rules\n")
    r = doctor(priv, env, "--no-run")
    line = status_of(r, "overrides")
    assert r.returncode == 0 and line[0][0] == "warn" and "context/program-update/rules.md" in line[0][1], f"an override with no reason is not a warning:\n{r.stdout}"
    (priv / "overrides.json").write_text(json.dumps({"context/program-update/rules.md": "one more rule of this team"}))
    r = doctor(priv, env, "--no-run")
    assert status_of(r, "overrides")[0][0] == "ok", f"an override with a reason still warns:\n{r.stdout}"
    (priv / "overrides.json").write_text(json.dumps({"context/program-update/rules.md": ""}))
    assert status_of(doctor(priv, env, "--no-run"), "overrides")[0][0] == "warn", "an empty reason counts as a reason"
    shadowed.unlink(); (priv / "overrides.json").unlink()
    print("doctor-shadow ok")

    # doctor-home-paths: another user's home path in the private folder or the pack is a failure
    me = priv / "notes.txt"
    me.write_text("see /home/tessa/work and the example /home/<you>/work\n")
    assert status_of(doctor(priv, env, "--no-run"), "home-paths")[0][0] == "ok", "the owner's own home path or a placeholder is flagged"
    me.write_text("line one\nsee /home/someone/work/notes\n")
    r = doctor(priv, env, "--no-run")
    line = status_of(r, "home-paths")
    assert r.returncode == 1 and line[0][0] == "FAIL" and "notes.txt:2" in line[0][1], f"another user's home path is not a failure with its line:\n{r.stdout}"
    me.unlink()
    stray = pack / "context" / "stray.md"
    stray.write_text("/Users/colleague/projects\n")
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 1 and "stray.md:1" in status_of(r, "home-paths")[0][1], f"the pack is not searched:\n{r.stdout}"
    stray.unlink()
    print("doctor-paths  ok")

    # doctor-remote: a public remote on the private folder is a failure, an internal one is not
    subprocess.run(["git", "-C", str(priv), "init", "-q"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(priv), "remote", "add", "origin", "ssh://git.internal.example/team-data.git"], check=True)
    assert status_of(doctor(priv, env, "--no-run"), "public-remote")[0][0] == "ok", "an internal remote is flagged"
    subprocess.run(["git", "-C", str(priv), "remote", "set-url", "origin", "https://github.com/someone/team-data.git"], check=True)
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 1 and status_of(r, "public-remote")[0][0] == "FAIL" and "github.com" in status_of(r, "public-remote")[0][1], f"a public remote is not a failure:\n{r.stdout}"
    shutil.rmtree(priv / ".git")
    print("doctor-remote ok")

    # doctor-skills and doctor-smoke
    empty = tmp / "no-skills"
    empty.mkdir()
    r = doctor(priv, env, "--no-run", skills=empty)
    assert r.returncode == 1 and status_of(r, "skills")[0][0] == "FAIL" and "write-exec-update" in status_of(r, "skills")[0][1], f"a missing skill is not named:\n{r.stdout}"
    fix = status_of(r, "skills")[-1][1]
    want = f"vstack link-skills --canonical {HERE / 'skills'} --targets {empty} --skills write-exec-update"
    assert want in fix, f"the last skills line does not give the command that links the missing skill:\n{r.stdout}"
    r = doctor(priv, {k: v for k, v in env.items() if k != "FAKE_HARNESS_WRITES"})
    line = status_of(r, "smoke-test")
    assert r.returncode == 1 and line[0][0] == "FAIL" and "program-update" in line[0][1] and "unmet" in line[0][1], f"a dry run that leaves the contract unmet is not a failure:\n{r.stdout}"
    r = doctor(priv, env)
    assert r.returncode == 0 and status_of(r, "smoke-test")[0][0] == "ok" and "contract met" in status_of(r, "smoke-test")[0][1], f"a met contract is not ok:\n{r.stdout}"
    r = doctor(priv, env, "--no-run")
    assert [s for s, _ in status_of(r, "smoke-test")] == ["skip"] and [s for s, _ in status_of(r, "tool-server")] == ["skip"], f"--no-run runs a program:\n{r.stdout}"
    print("doctor-smoke  ok")

    # run-json: a failing post-record step never breaks the JSON `run` prints, and doctor still reads the result
    wf_file = pack / "workflows" / "program-update.json"
    wf_text = wf_file.read_text()
    w = json.loads(wf_text)
    w["record"] = {"post_record": f"{sys.executable} -c \"import sys; sys.exit(3)\""}
    w.setdefault("config", {})["word"] = "Lantern"
    w["draft_contract"] = {"must_match": [{"pattern": "^Project ${config.word} is", "why": "the draft names the program, a reference of the config (selftest)"}]}
    wf_file.write_text(json.dumps(w, indent=2))
    scratch = tmp / "run-json"
    r = vs("run", "program-update", "--dry-run", "--harness", "codex", "--instance", str(priv), "--skills-dir", str(HERE / "skills"),
           "--run-root", str(scratch / "runs"), "--cache-root", str(scratch / "cache"), "--ledger-root", str(scratch / "ledger"), env=env)
    try:
        meta = json.loads(r.stdout)
    except ValueError:
        raise AssertionError(f"the output of run is not one JSON object when the post-record step fails:\n{r.stdout[:300]}")
    assert meta["contract"]["met"], f"run judges the contract with a config reference left as text: {meta['contract']}"
    assert "post_record: exit 3" in r.stderr, f"the post-record line is not on standard error:\n{r.stderr}"
    r = doctor(priv, env)
    assert status_of(r, "smoke-test")[0][0] == "ok", f"doctor does not read the smoke test past a failing post-record step:\n{r.stdout}"
    vm = __import__("types").ModuleType("vstack_mod4"); vm.__file__ = str(VSTACK)
    exec(compile(VSTACK.read_text(), str(VSTACK), "exec"), vm.__dict__)
    assert vm.json_tail('a line {with} braces\n{\n  "a": {"b": 1}\n}\n') == {"a": {"b": 1}}, "the last JSON object is not read past an earlier line"
    assert vm.json_tail("no result here\n") is None and vm.json_tail("") is None, "text with no JSON object is not None"
    wf_file.write_text(wf_text)
    print("run-json      ok")

    # doctor-pack: no folder, no pointer, a pack that is gone and a setup.json that is broken are findings, never a traceback
    for what, make, want in (("no folder", lambda: tmp / "home" / "nowhere", "FAIL pack:"),
                             ("no team.json", lambda: (tmp / "home" / "empty").mkdir() or tmp / "home" / "empty", "FAIL pack:")):
        r = vs("doctor", "--instance", str(make()), env=env)
        assert r.returncode == 1 and want in r.stdout and "Traceback" not in r.stderr, f"doctor with {what}:\n{r.stdout}{r.stderr}"
    gone = tmp / "home" / "gone"
    gone.mkdir()
    (gone / "team.json").write_text(json.dumps({"pack": "../no-such-pack"}))
    r = vs("doctor", "--instance", str(gone), env=env)
    assert r.returncode == 1 and "FAIL pack:" in r.stdout and "no-such-pack" in r.stdout and "Traceback" not in r.stderr, f"doctor with a pack that is gone:\n{r.stdout}{r.stderr}"
    original = (pack / "setup.json").read_text()
    (pack / "setup.json").write_text('{"questions": [{"id": "x"}]}')
    r = doctor(priv, env, "--no-run")
    assert r.returncode == 1 and status_of(r, "setup-file")[0][0] == "FAIL" and "`ask`" in status_of(r, "setup-file")[0][1], f"a broken setup.json is not named:\n{r.stdout}"
    (pack / "setup.json").write_text(original)
    r = vs("doctor", env={k: v for k, v in env.items() if k != "VSTACK_INSTANCE"})
    assert r.returncode == 1 and len(r.stderr.strip().splitlines()) == 1, f"doctor with no instance is not one plain line:\n{r.stderr}"
    print("doctor-pack   ok")


def optional_and_marker_behaviours(tmp, pack, setup, priv, env):
    """optional-team-value and pack-marker (ADR 0041)."""
    env = {**env, "FAKE_HARNESS_WRITES": "1"}
    setup_file, wf_file, team_file = pack / "setup.json", pack / "workflows" / "program-update.json", priv / "team.json"
    kept = {f: f.read_text() for f in (setup_file, wf_file, team_file)}
    conf = json.loads(kept[setup_file])
    conf["questions"].append({"id": "channel", "ask": "Which channel gets the brief? Press Enter to leave it unset.",
                              "actions": [{"do": "store", "key": "channels.brief"}]})
    setup_file.write_text(json.dumps(conf, indent=2))
    w = json.loads(kept[wf_file])
    w["writer"]["extra_inputs"] = ["the team ${team.name}", "the channel ${team.channels.brief}"]
    wf_file.write_text(json.dumps(w, indent=2))
    assert "channels" not in json.loads(kept[team_file]), "the folder of the selftest already holds the optional key"
    state = ["--skills-dir", str(HERE / "skills"), "--run-root", str(tmp / "opt" / "runs"), "--cache-root", str(tmp / "opt" / "cache"), "--ledger-root", str(tmp / "opt" / "ledger")]
    r = vs("check", "--instance", str(priv), env=env)
    assert r.returncode == 0 and "invariants: PASS" in r.stdout, f"a key of an optional question that team.json lacks fails check:\n{r.stdout}{r.stderr}"
    r = vs("render", "program-update", "--dry-run", "--harness", "print", "--instance", str(priv), *state, env=env)
    assert r.returncode == 0 and "the channel (not set)" in r.stdout and "${team." not in r.stdout, f"an unset optional value is not read as (not set):\n{r.stdout[-600:]}{r.stderr}"
    assert "not set" not in team_file.read_text(), "the stand-in was written into team.json"
    rule = [l for l in r.stdout.splitlines() if l.startswith("- A team value shown as `(not set)`")]
    assert len(rule) == 1 and "Skip" in rule[0], f"the prompt shows (not set) and never says to skip what needs it:\n{r.stdout[:1500]}"
    r = doctor(priv, env, "--no-run")
    warns = [w for s_, w in status_of(r, "team-keys") if s_ == "warn"]
    assert r.returncode == 0 and len(warns) == 1 and "`channels.brief`" in warns[0] and "channel" in warns[0], f"doctor does not name the unset optional key as a warning:\n{r.stdout}"
    w["writer"]["extra_inputs"].append("a value ${team.never.asked}")
    wf_file.write_text(json.dumps(w, indent=2))
    r = vs("check", "--instance", str(priv), env=env)
    assert r.returncode == 1 and "never.asked" in r.stdout, f"a key no question stores is not a failure any more:\n{r.stdout}"
    w["writer"]["extra_inputs"].pop()
    wf_file.write_text(json.dumps(w, indent=2))
    team = json.loads(kept[team_file])
    team["channels"] = {"brief": "#harbor-brief"}
    team_file.write_text(json.dumps(team, indent=2))
    r = vs("render", "program-update", "--dry-run", "--harness", "print", "--instance", str(priv), *state, env=env)
    assert r.returncode == 0 and "the channel #harbor-brief" in r.stdout, f"a set optional value is not read:\n{r.stderr}"
    assert "(not set)" not in r.stdout, "a prompt with every value set still carries the rule about a value that is not set"
    assert not [w for s_, w in status_of(doctor(priv, env, "--no-run"), "team-keys") if s_ == "warn"], "doctor warns about an optional key that is set"
    for f, text in kept.items():
        f.write_text(text)
    print("optional-team-value ok")

    # pack-marker: the pack key must name a pack, a folder with a setup.json or a workflows folder, and never the private folder
    team = json.loads(kept[team_file])
    for pointer, words in ((str(tmp), "no setup.json and no workflows folder"), ("..", "no setup.json and no workflows folder"), (".", "the private folder itself")):
        team_file.write_text(json.dumps({**team, "pack": pointer}, indent=2))
        r = vs("check", "--instance", str(priv), env=env)
        assert r.returncode == 1 and words in r.stdout + r.stderr and "Traceback" not in r.stderr, f"a pack key that names {pointer} passes check:\n{r.stdout}{r.stderr}"
    team_file.write_text(kept[team_file])
    r = vs("check", "--instance", str(priv), env=env)
    assert r.returncode == 0, f"check fails on a real pack:\n{r.stdout}{r.stderr}"
    print("pack-marker   ok")

    # harness-missing: a harness program that is not installed is one line that names it, never a traceback
    bare = {**env, "PATH": "/usr/bin:/bin"}
    scratch = tmp / "no-harness"
    r = vs("run", "program-update", "--dry-run", "--harness", "codex", "--instance", str(priv), "--skills-dir", str(HERE / "skills"),
           "--run-root", str(scratch / "runs"), "--cache-root", str(scratch / "cache"), "--ledger-root", str(scratch / "ledger"), env=bare)
    said = [l for l in r.stderr.splitlines() if l.strip()]
    assert r.returncode != 0 and "Traceback" not in r.stderr and len(said) == 1, f"a missing harness program is not one plain line:\n{r.stderr}"
    assert "`codex`" in said[0] and "not installed" in said[0] and "Install" in said[0], f"the line does not name the program and what to install: {said[0]}"
    r = doctor(priv, bare)
    line = status_of(r, "smoke-test")
    assert r.returncode == 1 and line[0][0] == "FAIL" and "`codex`" in line[0][1] and "not installed" in line[0][1], f"doctor does not name the missing harness program:\n{r.stdout}"
    print("harness-missing ok")


def doctor_commands(tmp, pack, setup, priv, env):
    """doctor-commands: a check the pack declares is a command with a timeout. A missing command, a timeout and a
    failure are findings with the pack's words, never a crash."""
    env = {**env, "FAKE_HARNESS_WRITES": "1"}
    r = doctor(priv, env, "--no-run")
    assert [s for s, _ in status_of(r, "harness-on-path")] == ["skip"], "--no-run did not skip the declared checks"
    r = doctor(priv, {**env, "PATH": "/usr/bin:/bin"})
    line = status_of(r, "harness-on-path")
    assert r.returncode == 1 and line[0][0] == "FAIL" and "Install the harness and put it on the path." in line[0][1], f"a missing program is not a finding with the words of the pack:\n{r.stdout}{r.stderr}"
    assert status_of(r, "bot-exists")[0][0] == "FAIL" and "Traceback" not in r.stderr
    (tmp / "bots.txt").write_text("Another Bot\n")
    line = status_of(doctor(priv, env), "bot-exists")
    assert line[0][0] == "FAIL" and "Create the assistant named in team.json." in line[0][1], "a Bot that is not there is not a finding"
    (tmp / "bots.txt").write_text("Harbor Bot\n")
    assert status_of(doctor(priv, env), "bot-exists")[0][0] == "ok", "the team value is not in the environment of a declared check"
    import time
    t0 = time.time()
    r = doctor(priv, {**env, "FAKECREW_HANG": "1"})
    line = status_of(r, "tool-server")
    assert r.returncode == 1 and line[0][0] == "FAIL" and "timed out after 2" in line[0][1] and "The tool server did not start." in line[0][1], f"a hanging command is not a timeout finding:\n{r.stdout}"
    assert time.time() - t0 < 25, "a hanging command held doctor past its timeout"
    original = (pack / "setup.json").read_text()
    s2 = json.loads(original)
    s2["checks"] += [{"id": "missing-tool", "severity": "warning", "command": "no-such-program-xyz --version", "on_fail": "Install it."},
                     {"id": "paths", "severity": "required", "command": "test \"$VSTACK_DATA\" = \"" + str(priv) + "\" && test -d \"$VSTACK_PACK\" && test \"$VSTACK_INSTANCE\" = \"" + str(priv) + "\"", "on_fail": "x"}]
    (pack / "setup.json").write_text(json.dumps(s2))
    r = doctor(priv, env, "--no-run")
    line = status_of(r, "missing-tool")
    assert r.returncode == 0 and line == [("skip", line[0][1])], "--no-run did not skip a check"
    r = doctor(priv, env)
    line = status_of(r, "missing-tool")
    assert line[0][0] == "warn" and "Install it." in line[0][1] and "exit 127" in line[0][1], f"a command that does not exist is not a warning with its exit code:\n{r.stdout}"
    assert status_of(r, "paths")[0][0] == "ok", f"VSTACK_DATA, VSTACK_PACK or VSTACK_INSTANCE is not set for a declared check:\n{r.stdout}"
    (pack / "setup.json").write_text(original)
    print("doctor-commands ok")


if __name__ == "__main__":
    main()
