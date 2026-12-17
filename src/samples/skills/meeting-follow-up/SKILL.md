---
name: meeting-follow-up
description: >-
  Turns a finished Teams meeting into follow-through: reads the transcript or notes, lists
  decisions and owned action items, and drafts a recap email for the organizer to review.
  Use when the user says "follow up on my meeting", "send a recap", "what did I commit to",
  or "draft the meeting summary". Do NOT use to schedule new meetings.
license: MIT
metadata:
  display_name: Meeting Follow-Up
  version: 1.2.0
  category: Productivity
  icon: "📝"
  tags: [meetings, follow-up, action-items, recap, outlook]
  agents: [copilot-cowork, m365-copilot, autopilot, copilot-studio, vscode]
---

# Meeting Follow-Up

## When to use
After a meeting ends and the user wants a recap, a list of their commitments, or a follow-up draft.

## Steps
1. **Find the meeting.** Confirm the title and date with the user if more than one meeting matches.
2. **Read the source.** Prefer the transcript; fall back to meeting notes, chat and the agenda.
3. **Extract** three lists, each item quoting who said it:
   - Decisions made
   - Action items with an owner and a due date (write "no date set" rather than guessing)
   - Open questions
4. **Draft the recap** using [references/recap-template.md](references/recap-template.md).
5. **Save as a draft.** Never send. Tell the user where the draft is and what to check.

## Rules
- Only list commitments someone actually made. Do not invent owners or dates.
- Keep the recap under 250 words unless the user asks for more.
- If no transcript or notes exist, say so and ask the user for their notes.
