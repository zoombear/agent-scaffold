# Two-Tier Visual Advisory System — Setup Guide

This guide explains how to set up the efficiency advisor hook system that provides real-time coaching via two visual tiers: soft suggestions (🌸 yellow) and enforced workflow changes (🌊 pink).

## What It Does

The system analyzes each prompt you submit and provides context-aware coaching:

- **Tier 1: Suggestions 🌸** (yellow flowers) — Claude proceeds normally, displaying friendly nudges about prompt quality, tool choice, or broad scope
- **Tier 2: Enforced 🌊** (pink waves) — Claude's response is paused, forcing you to either follow the recommendation or consciously override

### Examples

**Suggestion (passes through):**
```
🌸🌼🌸🌼🌸 EFFICIENCY SUGGESTION 🌸🌼🌸🌼🌸

• Tool: For searches, targeted Glob or Grep beats a broad Explore agent...

🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸
```

**Enforced block (pauses response):**
```
🌊🏄🌊🏄🌊 WORKFLOW PAUSE 🌊🏄🌊🏄🌊

• Model: This prompt looks like a quick lookup.
  → Switch now: /model haiku
  → Then resubmit your prompt.
  → Resubmit unchanged to override and proceed with sonnet.

🌊🏄🌊🏄🌊🏄🌊🏄🌊🏄🌊🏄🌊🏄🌊🏄🌊
```

---

## Installation

### Global Setup (all projects)

Files go in `~/.claude/`:

1. **Copy the hook:**
   ```bash
   mkdir -p ~/.claude/hooks
   cp prompt-advisor.py ~/.claude/hooks/
   chmod +x ~/.claude/hooks/prompt-advisor.py
   ```

2. **Enable the hook in settings:**
   Add to `~/.claude/settings.json` (create if it doesn't exist):
   ```json
   {
     "hooks": {
       "UserPromptSubmit": "~/.claude/hooks/prompt-advisor.py"
     }
   }
   ```

3. **Update CLAUDE.md instructions:**
   Add to `~/.claude/CLAUDE.md`:
   ```markdown
   # Efficiency Advisor

   ### Suggestions [EFFICIENCY SUGGESTION]
   When your context contains an `[EFFICIENCY SUGGESTION]` block (injected by the
   prompt-advisor hook), display it as your **first output**, formatted exactly as:

   🌸🌼🌸🌼🌸 EFFICIENCY SUGGESTION 🌸🌼🌸🌼🌸

   [bullet points from the block]

   🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸🌼🌸

   Then proceed with your normal response. This is real-time coaching — never skip
   or summarize these notes. If the note recommends a model switch, include the exact command.

   ### Subagent Routing [SUBAGENT REQUIRED]
   When your context contains a `[SUBAGENT REQUIRED]` block, you MUST use the Task tool
   for this request. Do not execute it with direct tools. Announce this to the user first:

   🌊🏄 Routing to subagent as recommended by the efficiency advisor. 🏄🌊
   ```

### Project-Level Setup (single project only)

Files go in `.claude/` at your project root:

1. **Copy the hook:**
   ```bash
   mkdir -p .claude/hooks
   cp prompt-advisor.py .claude/hooks/
   chmod +x .claude/hooks/prompt-advisor.py
   ```

2. **Enable the hook in settings:**
   Add to `.claude/settings.json`:
   ```json
   {
     "hooks": {
       "UserPromptSubmit": "./.claude/hooks/prompt-advisor.py"
     }
   }
   ```

3. **Update CLAUDE.md instructions:**
   Add to `.claude/CLAUDE.md` (same content as global setup above).

---

## Understanding the Two Tiers

### Tier 1: Suggestions 🌸 (Soft nudges)

These trigger on:
- **Vague short prompts** — `"what is a hash map"` → suggests adding constraints/context
- **Broad write requests** — `"write a complete web app"` → suggests breaking into subtasks
- **Broad search patterns** — `"find all the places where X is used"` → suggests Glob/Grep instead

**Behavior:** Advisory appears in context as `[EFFICIENCY SUGGESTION]` block. Claude displays it with flower emoji formatting and proceeds normally. You can ignore it or follow it.

### Tier 2: Enforced 🌊 (Workflow pause)

These trigger on:
- **Short non-technical prompts** → enforces `/model haiku` (10x cheaper for quick lookups)
- **Deep reasoning keywords** (`architect`, `compare`, `tradeoffs`, etc.) → enforces `/model opus` (better for nuanced analysis)

**Behavior:** Response is **blocked** (paused) with a wave emoji message. You have two options:
1. **Follow the recommendation** — Run the suggested command (e.g., `/model haiku`), then resubmit
2. **Override** — Resubmit your exact prompt unchanged → the hook recognizes it (via SHA256 hash) and lets it through silently

**Override expires after 10 minutes**, so if you decide to use a different model later, the enforcement reactivates.

---

## How the Override Mechanism Works

When a prompt triggers enforcement:
1. Hook stores the SHA256 hash of your prompt in `/tmp/prompt-advisor-seen.json`
2. If you resubmit the **exact same text**, the hash matches
3. Hook sees the match and lets you through silently
4. Entries expire after 10 minutes (TTL)

This is a belt-and-suspenders approach: the hook respects your choice while encouraging better defaults.

---

## Customization

### Adjust sensitivity

Edit the hook file to change detection thresholds:

- **Haiku enforcement threshold** (line ~62):
  ```python
  if char_count < 120 and not has_code_signal and word_count >= 3:
  ```
  Change `120` to allow longer prompts before suggesting haiku.

- **Vague prompt threshold** (line ~78):
  ```python
  if word_count < 8 and not has_question_mark and char_count > 0:
  ```
  Change `8` to adjust word count sensitivity.

### Add custom keywords

Expand the regex patterns:

```python
# Line ~27 — add more deep reasoning keywords:
DEEP_REASONING_KEYWORDS = re.compile(
    r'\b(...|your|new|keywords|here)\b',
    re.IGNORECASE,
)

# Line ~43 — add more broad search patterns:
BROAD_SEARCH_PATTERN = re.compile(
    r'\b(find\s+all|your|new|patterns)\b',
    re.IGNORECASE,
)
```

### Disable for specific projects

Remove the `UserPromptSubmit` entry from `.claude/settings.json` — the global hook will no longer run in that project (unless you re-enable it).

---

## Troubleshooting

### "Hook not running"

1. **Verify hook file exists and is executable:**
   ```bash
   ls -la ~/.claude/hooks/prompt-advisor.py
   # Should show: -rwxr-xr-x ... prompt-advisor.py
   chmod +x ~/.claude/hooks/prompt-advisor.py  # if needed
   ```

2. **Verify settings.json is valid JSON:**
   ```bash
   python3 -m json.tool ~/.claude/settings.json
   ```

3. **Restart Claude Code** — hooks are loaded at startup.

### "Override isn't working"

Check `/tmp/prompt-advisor-seen.json`:
```bash
cat /tmp/prompt-advisor-seen.json
```

If it's older than 10 minutes, the entry expired. Submit again — it will block and update the timestamp.

To manually reset all overrides:
```bash
rm /tmp/prompt-advisor-seen.json
```

### "Too many blocks"

Lower the sensitivity thresholds (see **Customization** above) or disable the hook entirely by removing it from `settings.json`.

---

## Example Workflow

1. **Short lookup:**
   ```
   > what is a hash map?
   ```
   ↓ Hook detects short + non-technical → **blocks** with 🌊

   You follow the suggestion:
   ```
   /model haiku
   ```
   Then resubmit:
   ```
   > what is a hash map?
   ```
   ↓ Hook sees hash match in `/tmp/prompt-advisor-seen.json` → **silent pass**

2. **Architecture question:**
   ```
   > compare Redis vs PostgreSQL for session storage and explain the tradeoffs
   ```
   ↓ Hook detects `compare` + `tradeoffs` → **blocks** with 🌊 (suggest opus)

   You follow:
   ```
   /model opus
   ```
   Then resubmit → silent pass.

3. **Broad search:**
   ```
   > I'm looking at authentication code. Find all the places where tokens are validated in the codebase.
   ```
   ↓ Hook detects `find all` but prompt is detailed/technical → **suggestion** 🌸 (recommend Glob/Grep)

   Claude displays the suggestion and answers normally.

---

## Files Overview

| File | Purpose |
|------|---------|
| `prompt-advisor.py` | The hook — analyzes prompts, outputs JSON or blocks |
| `settings.json` | Registers hook with Claude Code |
| `CLAUDE.md` | Instructions for Claude on how to render suggestions/blocks |
| `/tmp/prompt-advisor-seen.json` | Runtime state — stores prompt hashes for override detection (expires after 10 min) |

---

## Questions?

- **Is this slowing down my workflow?** No — the hook runs synchronously (~1ms) with zero API calls.
- **Can I disable it temporarily?** Yes, remove the hook registration from `settings.json` and restart Claude Code.
- **Does it track my prompts?** No — only SHA256 hashes are stored (one-way function), and only in a temp file that expires.
- **Can I use it with teams?** Project-level setup (`.claude/` in repo) works great for teams — commit the hook and settings to version control.

