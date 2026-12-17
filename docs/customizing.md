# Customizing the look and content

**Brand.** `ORG_NAME`, `PRODUCT_NAME`, `BRAND_COLOR` and `LOGO_URL` cover most needs. For deeper
changes, edit the variables at the top of `src/web/styles.css` (`--bg`, `--panel`, `--card`, `--radius`,
fonts). A light theme ships too (*Appearance* in the sidebar).

**Layout.** The web app is plain JavaScript with no build step (`src/web/app.js`). Each page is a
`route("/path", async (page) => …)` block, so adding a page is one block plus one `navItem` line.

**Apps.** `src/app/agents.json` lists the Microsoft apps skills can target (VS Code, Microsoft 365
Copilot, Copilot Cowork, Copilot Studio, Autopilot), the install text shown for each, the docs link, and
whether the app takes a folder or a .zip. Ids appear in skill metadata (`metadata.agents`) and in `install_skill`.

**Starter content.** `src/samples/seed.json` defines the marketplaces and which sample skills are
featured or certified; each folder in `src/samples/skills/` is a normal skill package. Seeding runs only
when the database is empty.

**Skill format.** A folder with `SKILL.md`:

```markdown
---
name: my-skill                 # lowercase-hyphenated, unique
description: What it does and when to use it.
license: MIT
metadata:
  display_name: My Skill
  version: 1.0.0
  category: Productivity
  icon: "✨"
  tags: [one, two]
  agents: [copilot-cowork, m365-copilot]
  roles: [Finance]              # optional
---
# Instructions…
```
