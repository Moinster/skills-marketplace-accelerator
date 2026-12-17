---
name: month-end-close-checklist
description: >-
  Walks a finance team member through the month-end close checklist, checks which tasks are
  marked done in the team's tracker, and drafts reminders to owners of overdue items. Use when
  the user says "where are we on close", "month-end checklist" or "chase close owners".
license: MIT
metadata:
  display_name: Month-End Close Checklist
  version: 1.0.0
  category: Finance
  icon: "📒"
  tags: [finance, close, checklist, reminders]
  agents: [copilot-cowork, m365-copilot]
  roles: [Finance]
---

# Month-End Close Checklist

1. Open the team's close tracker (ask for the link the first time and remember it).
2. List tasks by status: done, in progress, overdue.
3. For each overdue task, draft a short, polite reminder to its owner. Drafts only.
4. Summarize: percent complete, the three riskiest items, and who is blocking whom.
