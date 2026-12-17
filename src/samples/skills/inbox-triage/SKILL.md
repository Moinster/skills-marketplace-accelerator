---
name: inbox-triage
description: >-
  Sorts the last day of unread email into Act now, Reply today, Read later and Ignore, with a
  one-line reason for each, then offers reply drafts for the Act now items. Use when the user
  says "triage my inbox", "what needs my attention", or "catch me up on email".
license: MIT
metadata:
  display_name: Inbox Triage
  version: 1.0.0
  category: Productivity
  icon: "📥"
  tags: [email, triage, prioritization, outlook]
  agents: [copilot-cowork, m365-copilot, autopilot]
---

# Inbox Triage

1. Read unread messages from the last 24 hours (ask before widening the window).
2. Put each message in one bucket:
   - **Act now** - from the user's manager or a customer, or asks for something due within 48 hours
   - **Reply today** - a direct question to the user
   - **Read later** - FYI, newsletters the user opens often
   - **Ignore** - automated notifications with no action
3. Show a table: bucket, sender, subject, one-line reason.
4. Offer reply drafts for the Act now items. Create drafts only; never send.

Do not move, delete or flag anything unless the user asks.
