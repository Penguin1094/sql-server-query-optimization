# SQL Server Stored Procedure Optimization

An Agent Skill for reviewing actual SQL Server execution plans and proposing one tuning change at a time. Use it to find expensive operators, preserve business logic and access rules, and catch regressions before accepting a rewrite.

The skill uses the [Agent Skills format](https://agentskills.io/specification). The instructions are written in Indonesian.

## Install in your AI agent

Clone or download this repository. The skill lives in [`.agents/skills/sql-server-stored-procedure-optimization/`](.agents/skills/sql-server-stored-procedure-optimization/SKILL.md). Copy the entire `sql-server-stored-procedure-optimization` folder to the location your agent reads. Keep `SKILL.md`, `scripts/`, and `references/` together.

| Agent | In this repo | Install for all projects |
| --- | --- | --- |
| [OpenAI Codex](https://developers.openai.com/codex/skills) | Open the repo in Codex. It discovers the skill under `.agents/skills/`. | Copy the folder into `~/.agents/skills/`. |
| [Claude Code](https://code.claude.com/docs/en/skills) | Copy the folder into `.claude/skills/`. Invoke it with `/sql-server-stored-procedure-optimization`. | Copy the folder into `~/.claude/skills/`. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | Start Gemini CLI from the repo. It discovers the skill under `.agents/skills/`. Use `/skills list` to confirm. | Copy the folder into `~/.gemini/skills/`. |

For another agent with native Agent Skills support, place the same folder in its documented skills directory. In a chat-only tool, attach or paste `SKILL.md` as instructions and provide the relevant supporting files if the agent can read them. That lets you use the workflow manually. Automatic loading and script execution depend on the agent's capabilities.

## Use it on a stored procedure

Give the agent the full procedure source, the actual execution plan XML, and the runtime parameters. If you have a candidate plan, include the baseline plan and the candidate source so the agent can verify which version ran.

> Use the SQL Server Stored Procedure Optimization skill to audit this actual plan. Identify the most expensive operator and propose one isolated change. Preserve business logic, access controls, and all result sets. Reject any candidate with an internal Rows Read versus Actual Rows mismatch. State which checks still need SQL Server execution.

Use the same runtime parameters and a comparable data snapshot when you test a revision. Capture every result set, including values and metadata, plus actual plans and `SET STATISTICS IO, TIME` output.

## Measured case study

In an anonymized enterprise reporting case, one rewrite targeted a slow intermediate query. The measurements come from two actual plans with matching runtime parameters. Object names, SQL text, and the original plans are withheld.

| Metric | Baseline | Candidate | Observation |
| --- | ---: | ---: | --- |
| CPU for the target statement | 7.38 s | 0.26 s | 96.5% lower |
| Sum of statement CPU inside the procedure | 8.60 s | 1.31 s | 84.7% lower |
| Result sets with matching row counts | — | 10 of 10 | 100% row-count agreement, about 4,700 rows in each run |
| Internal access operators with a mismatch | 0 | 1 | Candidate rejected |

The candidate ran faster in this comparison, but SQL Server added an early bitmap filter that produced a mismatch on one scan. The workflow kept the baseline as the last accepted version. These are observations from one pair of runs. Cache and concurrency were uncontrolled, and the comparison did not establish a repeatable speedup.

### What the accuracy figure measures

**100% means that all 10 result sets had matching row counts in that comparison.** There was no full comparison of field values, metadata, and ordering, so result equivalence remains unverified. There is no general accuracy percentage across procedures, parameter sets, or AI agents.

## Current limitations

- **Runtime evidence is required.** Estimated plans and screenshots can inform a diagnosis. Promotion requires the matching full actual XML, comparable SQL Server runs, and output comparison.
- **Zero mismatch is this workflow's acceptance criterion.** Even a one-row difference on a measurable internal access operator rejects a candidate. This can reject a faster plan with beneficial early filtering. Operators without a Rows Read counter are reported as unavailable.
- **Correctness requires comparing the full output.** Compare values, types, `NULL`s, duplicates, and guaranteed ordering. Test representative parameter sets and access scopes.
- **Tuning boundaries apply.** The workflow excludes `FORCESEEK`, `OPTION (RECOMPILE)`, and `DISALLOW_BATCH_MODE`. It targets serial execution and prioritizes existing indexes. Permanent schema changes require approval.
- **Execution capabilities differ by agent.** The skill guides the audit and proposes SQL. Running a procedure or capturing an actual plan requires access to SQL Server. Follow the installation paths above for agents with native support.

## Try the audit workflow without company data

Give your agent [the synthetic baseline](examples/baseline.xml) and [the synthetic candidate](examples/faster-but-rejected.xml). Ask it to audit both with this skill and explain why the candidate is rejected even though its recorded CPU is lower. The fixtures demonstrate the decision rule and contain no real execution measurements.

<details>
<summary>Optional Python utilities and developer tests</summary>

The bundled offline utilities parse Showplan XML and compare result captures. Python 3.9+ is required to run those utilities and their unit tests. The tests check the Python tools, including runtime counters and result comparison. The separate procedure validation runs in SQL Server.

From the repository root:

```sh
python .agents/skills/sql-server-stored-procedure-optimization/scripts/audit_plan.py examples/baseline.xml -o baseline.audit.json
python .agents/skills/sql-server-stored-procedure-optimization/scripts/audit_plan.py examples/faster-but-rejected.xml -o candidate.audit.json
python .agents/skills/sql-server-stored-procedure-optimization/scripts/compare_audits.py baseline.audit.json candidate.audit.json
python -m unittest discover -s .agents/skills/sql-server-stored-procedure-optimization/tests -v
```

</details>
