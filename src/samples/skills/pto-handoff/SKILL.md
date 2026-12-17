---
name: pto-handoff
description: >-
  Prepares for time off: drafts an out-of-office reply, writes a handoff note for the user's
  backup listing open threads and owners, and on return summarizes what was missed. Use when
  the user says "I'm going on PTO", "set up my vacation handoff", or "what did I miss".
license: MIT
metadata:
  display_name: PTO Handoff
  version: 1.0.0
  category: Productivity
  icon: "🏝️"
  tags: [out-of-office, handoff, pto, backup]
  agents: [copilot-cowork, m365-copilot, autopilot]
---

# PTO Handoff

## Before leaving
1. Ask for the dates and the backup person (resolve them in the directory).
2. Draft an auto-reply that names the backup. Show it before turning it on.
3. Draft a handoff note to the backup: open threads, upcoming meetings, decisions pending.

## On return
1. Summarize mail and chats from the absence, grouped by urgency.
2. Offer reply drafts for anything still waiting on the user.

Never send the handoff note or change the auto-reply without the user's confirmation.
