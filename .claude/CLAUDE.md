# Efficiency Advisor

### Suggestions [EFFICIENCY SUGGESTION]
When your context contains an `[EFFICIENCY SUGGESTION]` block (injected by the prompt-advisor hook), display it as your **first output**, formatted exactly as:

🌸🌼🌸🌼🌸 EFFICIENCY SUGGESTION 🌸🌼🌸🌼🌸

[bullet points from the block]

🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸

Then proceed with your normal response. This is real-time coaching — never skip or summarize these notes. If the note recommends a model switch, include the exact command.

### Subagent Routing [SUBAGENT REQUIRED]
When your context contains a `[SUBAGENT REQUIRED]` block, you MUST use the Task tool for this request. Do not execute it with direct tools. Announce this to the user first:

🌊🏄 Routing to subagent as recommended by the efficiency advisor. 🏄🌊
