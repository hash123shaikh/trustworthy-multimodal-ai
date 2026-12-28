# Agent team

Role files for continuing this project with [Claude Code](https://claude.com/claude-code). They were added after the study was finished.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/agents-dark.svg">
  <img alt="Agent team: Role files in .claude/agents/ for continuing the work with Claude Code. They were added after the study." src="../images/agents-light.svg">
</picture>

| Where | What |
|---|---|
| `.claude/agents/` | 12 roles: what each one owns, its rules, and when it is done |
| `.claude/rules/` | data governance, scientific method, Python, testing, model evaluation |
| `.claude/settings.json` | blocks direct runs of the closed external test and edits to generated reports |
| [HANDOVER.md](../study/HANDOVER.md) | the 13-item report after each task |

Start with the orchestrator: "Use the master-orchestrator agent to plan ...". Each file has one owner at a time, so two agents never change the same file.
