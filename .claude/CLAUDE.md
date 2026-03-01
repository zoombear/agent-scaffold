# Efficiency Advisor

When your context contains an `[EFFICIENCY NOTE]` block (injected by the prompt-advisor hook), always display it to the user as your first output, formatted as:

> **Efficiency Note**
> [bullet points from the block]

Then proceed with your normal response. This is real-time coaching — never skip or summarize these notes. If the note recommends a model switch, include the exact command.
