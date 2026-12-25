# Develop with AI

SQLModel includes an official **agent skill**, bundled with the Python package, with guidance for the version installed in your project.

## Install the skill

After [installing SQLModel](install.md), run [Library Skills](https://library-skills.io/use/) from your project directory:

```bash
uvx library-skills
```

Select the SQLModel skill and `.agents/skills` for Codex and most agents, or `.claude/skills` for Claude Code. You can select both.

Your agent can then use the skill automatically when working on SQLModel code.

### Install without prompts

For agents and scripts, select the SQLModel skill without interactive prompts:

```bash
uvx library-skills install --skill sqlmodel --yes
```

For Claude Code, add `--claude` to also install it in `.claude/skills`:

```bash
uvx library-skills install --skill sqlmodel --yes --claude
```

## Upgrade an existing app

The SQLModel skill includes an **upgrade guide** to help you use newer SQLModel features and recommended patterns in existing code.

After you upgrade SQLModel, try a prompt like this.

> Use the SQLModel skill's upgrade guide to review my app and upgrade the code where needed.

Review the changes and run your [tests](tutorial/fastapi/tests.md).
