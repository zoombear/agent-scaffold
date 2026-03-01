#!/usr/bin/env python3
"""
Real-Time Session Efficiency Advisor — Two-Tier Visual Advisory System
Runs on every UserPromptSubmit event via Claude Code hooks.

Tier 1: Suggestions (🌸 yellow) → additionalContext, Claude renders with flower emojis
Tier 2: Enforced  (🌊 pink)    → decision: block, Claude Code shows wave message

No API calls — zero added latency.
"""

import hashlib
import json
import re
import sys
import time
from pathlib import Path


SEEN_FILE = Path("/tmp/prompt-advisor-seen.json")
SEEN_TTL_SECONDS = 600  # 10 minutes

# ANSI colors for stderr
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RESET = "\033[0m"


# Keywords that indicate technical / code-heavy work — suppress haiku enforcement
CODE_KEYWORDS = re.compile(
    r'\b(code|function|class|method|bug|fix|refactor|implement|build|test|'
    r'debug|error|exception|api|endpoint|database|query|schema|migration|'
    r'deploy|ci|cd|pipeline|docker|kubernetes|terraform|bash|shell|script|'
    r'python|javascript|typescript|rust|go|java|ruby|sql|html|css|'
    r'git|commit|branch|merge|pr|pull request|lint|type|interface|'
    r'compile|import|module|package|dependency|library|framework)\b',
    re.IGNORECASE,
)

# Keywords that signal deep reasoning — enforce opus
DEEP_REASONING_KEYWORDS = re.compile(
    r'\b(architect|architecture|strategy|strategic|tradeoff|trade-off|'
    r'compare|comparison|evaluate|evaluation|design decision|'
    r'pros and cons|should i use|which is better|explain why|'
    r'root cause|systematic|holistic|nuanced|complex system)\b',
    re.IGNORECASE,
)

# "Write me everything" patterns — suggest breaking into subtasks
BROAD_WRITE_PATTERN = re.compile(
    r'\b(write\s+(a\s+)?(complete|full|entire|whole|comprehensive)'
    r'|generate\s+(a\s+)?(complete|full|entire)|build\s+(a\s+)?(complete|full|entire))\b',
    re.IGNORECASE,
)

# Broad search patterns — suggest targeted Glob/Grep
BROAD_SEARCH_PATTERN = re.compile(
    r'\b(find\s+all|search\s+(everything|all|through\s+all)|look\s+through\s+(all|everything|the\s+whole))\b',
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Hash-based override (lets same prompt through silently on second submission)
# ---------------------------------------------------------------------------

def prompt_hash(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


def already_seen(prompt: str) -> bool:
    """Return True if this prompt was blocked recently and user is resubmitting."""
    h = prompt_hash(prompt)
    try:
        if not SEEN_FILE.exists():
            return False
        data = json.loads(SEEN_FILE.read_text())
        entry = data.get(h)
        if entry is None:
            return False
        if time.time() - entry["ts"] > SEEN_TTL_SECONDS:
            return False
        return True
    except Exception:
        return False


def mark_seen(prompt: str):
    """Record this prompt hash so the next identical submission passes through."""
    h = prompt_hash(prompt)
    try:
        data = {}
        if SEEN_FILE.exists():
            try:
                data = json.loads(SEEN_FILE.read_text())
            except Exception:
                data = {}
        # Purge expired entries
        now = time.time()
        data = {k: v for k, v in data.items() if now - v.get("ts", 0) <= SEEN_TTL_SECONDS}
        data[h] = {"ts": now}
        SEEN_FILE.write_text(json.dumps(data))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def analyze(prompt: str):
    """
    Returns (suggestions, enforcements).

    suggestions:  list of strings → additionalContext with 🌸 formatting
    enforcements: list of strings → decision: block with 🌊 formatting
    """
    suggestions = []
    enforcements = []

    text = prompt.strip()
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    has_code_signal = bool(CODE_KEYWORDS.search(text))
    has_question_mark = "?" in text

    # -------------------------------------------------------------------------
    # Tier 2: Enforced model switches
    # -------------------------------------------------------------------------

    # Short, non-technical prompt → enforce haiku
    if char_count < 120 and not has_code_signal and word_count >= 3:
        enforcements.append(
            "Model: This prompt looks like a quick lookup.\n"
            "  \u2192 Switch now: /model haiku\n"
            "  \u2192 Then resubmit your prompt.\n"
            "  \u2192 Resubmit unchanged to override and proceed with sonnet."
        )

    # Deep reasoning keywords → enforce opus
    if DEEP_REASONING_KEYWORDS.search(text):
        enforcements.append(
            "Model: This looks like a deep reasoning task.\n"
            "  \u2192 Switch now: /model opus\n"
            "  \u2192 Then resubmit your prompt.\n"
            "  \u2192 Resubmit unchanged to override and proceed with sonnet."
        )

    # -------------------------------------------------------------------------
    # Tier 1: Suggestions
    # -------------------------------------------------------------------------

    # Vague prompt: very short + no question mark
    if word_count < 8 and not has_question_mark and char_count > 0:
        suggestions.append(
            "Prompt: This is quite short — add constraints, expected output format, "
            "or context to avoid a clarification round-trip."
        )

    # "Write me everything" pattern without apparent constraints
    if BROAD_WRITE_PATTERN.search(text):
        has_constraints = bool(re.search(
            r'\b(in\s+\w+|using\s+\w+|\d+\s*(lines?|functions?|steps?)|for\s+\w+)\b',
            text, re.IGNORECASE,
        ))
        if not has_constraints:
            suggestions.append(
                "Prompt: \"Complete/full/entire\" requests often balloon scope — consider "
                "breaking into subtasks and specifying language, framework, or size constraints."
            )

    # Broad search pattern → suggest targeted tools
    if BROAD_SEARCH_PATTERN.search(text):
        suggestions.append(
            "Tool: For searches, targeted Glob or Grep beats a broad Explore agent — "
            "faster, cheaper, and keeps the main context clean."
        )

    return suggestions, enforcements


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        sys.exit(0)

    prompt = data.get("prompt", "")
    if not prompt:
        sys.exit(0)

    suggestions, enforcements = analyze(prompt)

    if not suggestions and not enforcements:
        sys.exit(0)

    # -------------------------------------------------------------------------
    # Tier 2: Block (enforcement)
    # -------------------------------------------------------------------------
    if enforcements:
        if already_seen(prompt):
            # User resubmitted the same prompt — pass through silently
            sys.exit(0)

        mark_seen(prompt)

        bullets = "\n".join(f"\u2022 {e}" for e in enforcements)
        if suggestions:
            s_bullets = "\n".join(f"  \u2022 {s}" for s in suggestions)
            bullets += f"\n\nAlso (suggestions):\n{s_bullets}"

        block_msg = (
            "\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a WORKFLOW PAUSE \U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\n\n"
            f"{bullets}\n\n"
            "\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a\U0001f3c4\U0001f30a"
        )

        # ANSI stderr for immediate terminal visibility
        print(f"{MAGENTA}{block_msg}{RESET}", file=sys.stderr)

        output = {
            "decision": "block",
            "reason": block_msg,
        }
        print(json.dumps(output))
        return

    # -------------------------------------------------------------------------
    # Tier 1: Suggestions only
    # -------------------------------------------------------------------------
    bullets = "\n".join(f"\u2022 {s}" for s in suggestions)
    suggestion_note = f"[EFFICIENCY SUGGESTION]\n{bullets}"

    stderr_msg = (
        "\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338 EFFICIENCY SUGGESTION \U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\n"
        f"{bullets}\n"
        "\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338\U0001f33c\U0001f338"
    )
    print(f"{YELLOW}{stderr_msg}{RESET}", file=sys.stderr)

    output = {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": suggestion_note,
        }
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()
