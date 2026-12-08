# SQL Server Stored Procedure Optimization

A Codex skill for tuning SQL Server stored procedures with actual Showplan XML and strict regression checks. The workflow preserves business logic, data access, and result-set contracts while pursuing zero mismatch on measurable access operators.

## Quick start

Clone or download this repository and open it in Codex. The skill is in [`.agents/skills/sql-server-stored-procedure-optimization`](.agents/skills/sql-server-stored-procedure-optimization/SKILL.md). To use it in another repository, copy the entire skill directory to that repository’s `.agents/skills/`. For user-wide installation, copy it to `~/.agents/skills/`.

Give Codex the full stored procedure, its actual execution plan XML, and the runtime parameters. Ask it to audit the plan and propose one isolated revision that preserves the output. The skill instructions are written in Indonesian.

## Demo

Run these commands from the repository root with Python 3.9 or newer.

```sh
python .agents/skills/sql-server-stored-procedure-optimization/scripts/audit_plan.py examples/baseline.xml -o baseline.audit.json
python .agents/skills/sql-server-stored-procedure-optimization/scripts/audit_plan.py examples/faster-but-rejected.xml -o candidate.audit.json
python .agents/skills/sql-server-stored-procedure-optimization/scripts/compare_audits.py baseline.audit.json candidate.audit.json
```

| Synthetic plan | CPU (ms) | Logical reads | Rows read | Rows returned by scan | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Baseline | 100 | 200 | 1,000 | 1,000 | Zero mismatch in this fixture |
| Candidate | 20 | 100 | 1,001 | 1,000 | Rejected because one row mismatched |

Both XML files are synthetic parser fixtures. The example demonstrates the decision rule and contains no SQL Server benchmark data. Zero mismatch is this workflow’s acceptance threshold. Actual SQL Server executions are required to verify runtime performance and correctness.

## Tests

```sh
python -m unittest discover -s .agents/skills/sql-server-stored-procedure-optimization/tests -v
```

The Python tools run offline. They parse plans and compare supplied result captures. Keep work plans and report rows local and use synthetic fixtures when sharing examples.
