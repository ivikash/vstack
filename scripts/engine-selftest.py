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
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    two_root_behaviours()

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
    assert dry["would_file"] == {"proposals": 0, "mistakes": 0, "deletions": 0, "proposed_regexes": []}, f"dry run would file from the frame or another section: {dry['would_file']}"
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
    assert dry["would_file"] == {"proposals": 0, "mistakes": 0, "deletions": 0, "proposed_regexes": []}, dry["would_file"]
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
    assert dry["would_file"] == {"proposals": 0, "mistakes": 0, "deletions": 0, "proposed_regexes": []}, dry["would_file"]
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


if __name__ == "__main__":
    main()
