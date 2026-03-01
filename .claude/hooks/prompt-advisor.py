#!/usr/bin/env python3
"""
Real-Time Session Efficiency Advisor
Runs on every UserPromptSubmit event via Claude Code hooks.
Analyzes the prompt heuristically and injects an [EFFICIENCY NOTE] advisory
into Claude's context when issues are detected.
No API calls — zero added latency.
"""

import json
import re
import sys


# Keywords that indicate technical / code-heavy work — suppress haiku suggestion
CODE_KEYWORDS = re.compile(
    r'\b(code|function|class|method|bug|fix|refactor|implement|build|test|'
    r'debug|error|exception|api|endpoint|database|query|schema|migration|'
    r'deploy|ci|cd|pipeline|docker|kubernetes|terraform|bash|shell|script|'
    r'python|javascript|typescript|rust|go|java|ruby|sql|html|css|'
    r'git|commit|branch|merge|pr|pull request|lint|type|interface|'
    r'compile|import|module|package|dependency|library|framework)\b',
    re.IGNORECASE,
)

# Keywords that signal deep reasoning — suggest opus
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


def analyze(prompt: str):
    """Return a list of advisory bullet strings. Empty list = no nudge."""
    advisories = []
    text = prompt.strip()
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    has_code_signal = bool(CODE_KEYWORDS.search(text))
    has_question_mark = "?" in text

    # --- Model advisories ---

    # Short, non-technical prompt → suggest haiku
    if char_count < 120 and not has_code_signal and word_count >= 3:
        advisories.append(
            "Model: This looks like a quick lookup — `/model haiku` is ~10x cheaper and faster. "
            "Switch back with `/model sonnet` when you need code or reasoning."
        )

    # Deep reasoning keywords → suggest opus
    if DEEP_REASONING_KEYWORDS.search(text):
        advisories.append(
            "Model: This looks like a deep reasoning task — `/model opus` handles nuanced "
            "architecture and tradeoff analysis better. Switch back with `/model sonnet` afterward."
        )

    # --- Prompt quality advisories ---

    # Vague prompt: very short + no question mark
    if word_count < 8 and not has_question_mark and char_count > 0:
        advisories.append(
            "Prompt: This is quite short — adding constraints, expected output format, or context "
            "usually avoids a clarification round-trip."
        )

    # "Write me everything" pattern without apparent constraints
    if BROAD_WRITE_PATTERN.search(text):
        # Suppress if there are already constraint signals (language, framework, line count, etc.)
        has_constraints = bool(re.search(
            r'\b(in\s+\w+|using\s+\w+|\d+\s*(lines?|functions?|steps?)|for\s+\w+)\b',
            text, re.IGNORECASE,
        ))
        if not has_constraints:
            advisories.append(
                "Prompt: \"Complete/full/entire\" requests often balloon scope — consider breaking "
                "into subtasks and specifying language, framework, or size constraints."
            )

    # Broad search pattern → suggest targeted tools
    if BROAD_SEARCH_PATTERN.search(text):
        advisories.append(
            "Tool choice: For searches, targeted `Glob` or `Grep` beats a broad Explore agent — "
            "faster, cheaper, and keeps the main context clean."
        )

    return advisories


def main():
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        # If stdin isn't valid JSON, bail silently — don't break the hook chain
        sys.exit(0)

    prompt = data.get("prompt", "")
    if not prompt:
        sys.exit(0)

    advisories = analyze(prompt)
    if not advisories:
        # Silent exit = no advisory injected
        sys.exit(0)

    bullets = "\n".join(f"• {a}" for a in advisories)
    note = f"[EFFICIENCY NOTE]\n{bullets}"

    output = {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": note,
        }
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()
