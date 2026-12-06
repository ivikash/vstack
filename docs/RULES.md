# Rules nothing enforces yet

A rule with an enforcer is code, not prose, and is not repeated here. The header of
`scripts/check.sh` lists every check group with the behaviour it fails on. The selftests
(`scripts/engine-selftest.py`, `scripts/vault-selftest.py`, `scripts/style-check.py --selftest`,
`scripts/promo-lint.py`, `scripts/adr-index.py --selftest`) name each behaviour they prove. `vstack
check` prints the invariant it refused, and each ADR under [docs/adr/](adr/README.md) records why.
This table holds only the rules a model can still ignore without anything failing (agent-text audit
of 12/06/2026, `tools/agent_text_inventory.py`). Each row is a candidate for a check, and
`check.sh agent-text` refuses a row here that restates an enforcer.

| Rule | Where it lives | Level |
|---|---|---|
| A passed gate rule names what it checked | validate-writing `## Red flags`, prompt stage 4 | skill, prompt |
| A recurring Known Gap gets an enforcer, never a stronger sentence | `vstack retro`, this table | process |
| A judgement rule on a promotion document fails with the offending text quoted | `skills/validate-writing/checklist.md` section H | skill |
| A decision from a review is a code artifact, not chat | `docs/decisions/<date>-<topic>.md`, `decisions.md` | process |
| Excuses have rebuttals | `skills/leadership-writing/rationalizations.md` | skill |
