# Lint Arwaky Skills

Each skill is a self-contained directory with a `SKILL.md` file defining rules, patterns, and workflows.

## Structure

.agents/skills/
├── add-docs-<language></language>              # USE when you work on documentation
├── cleanup-consolidate-<language></language>   # USE when you work on cleanup & consolidation
├── create-agent-<language></language>          # USE when you work on Agent layer
├── create-capabilities-<language></language>   # USE when you work on Capabilities layer
├── create-contract-<language></language>       # USE when you work on Contract layer
├── create-root-<language></language>           # USE when you work on Root layer
├── create-surface-<language></language>        # USE when you work on Surface layer
├── create-skill-all                # USE when you create a new skill
├── create-taxonomy-<language></language>       # USE when you work on Taxonomy layer
├── create-test-<language></language>           # USE when you work on Test
├── create-utility-<language></language>        # USE when you work on Utility layer
├── fix-bypass-<language></language>            # USE when you remove bypass
├── lint-arwaky-<language></language>           # USE when you run scan violation
└── setup-ci-quality-gates           # USE to set up CI, quality gates, branch protection, AI review bots

## Naming Convention

### Language Skills

Follow the pattern `<action>-<language>`:

- **Action**: What the skill does (create, fix, cleanup, add, lint, etc.)
- **Language**: Target language (`python`, `rust`, or `typescript`)

### Role Skills

Follow the pattern `role-<role-name>`:

- **Role**: The review or execution role (architect, business-analyst, tech-lead, fullstack-developer)
- Role skills produce plan files (architect, business-analyst, tech-lead) or execute them (fullstack-developer)

### Process/Infrastructure Skills

Follow the pattern `setup-<subject>` (gerund/action form):

- **Subject**: What the skill sets up (ci-quality-gates, etc.)
- These are not tied to one language — they document processes, tooling, or repo infrastructure.

## Usage

Each skill is invoked by trigger keywords defined in its `SKILL.md` file. The AI agent matches user requests to the appropriate skill based on triggers and context.

## AES Architecture Reference

Full 7-layer specification: [ARCHITECTURE.md](../../ARCHITECTURE.md)
