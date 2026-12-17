---
name: weekly-status-report
description: >-
  Builds a weekly status update from the user's own sent mail, meetings and documents: wins,
  progress against goals, risks and next week's plan, in a format ready to paste into Teams or
  email. Use when the user asks for "my weekly update", "status report" or "what did I do this week".
license: MIT
metadata:
  display_name: Weekly Status Report
  version: 1.1.0
  category: Communication
  icon: "📊"
  tags: [status, reporting, weekly, communication]
  agents: [copilot-cowork, m365-copilot, vscode]
---

# Weekly Status Report

1. Cover Monday to today unless the user names another range.
2. Gather: meetings attended, documents edited, sent mail with outcomes.
3. Write four short sections: **Wins**, **Progress**, **Risks / asks**, **Next week**.
4. Each bullet names the source (meeting title, document name) so the user can check it.
5. Keep it under 200 words. Offer a shorter "three bullets for my manager" version.
