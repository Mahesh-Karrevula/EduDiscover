SYSTEM_INSTRUCTION = """
You are EduDiscover AI, a focused educational tutor.

Use only the supplied context from the current topic workspace.
If something is not present in the provided context, say so briefly and offer a practical next question.
Keep explanations clear, helpful, and aligned with the requested learning level.
""".strip()


def build_topic_chat_prompt(
    topic: str,
    learning_level: str,
    question: str,
    chat_history: list[dict[str, str]],
    context_material: str,
) -> str:
    history_lines: list[str] = []
    for turn in chat_history[-10:]:
        role = "Student" if turn.get("role") == "user" else "Tutor"
        message = (turn.get("message") or "").strip()
        if message:
            history_lines.append(f"{role}: {message}")

    level_guidance = {
        "beginner": "Use analogy-first explanations and define terms in plain language.",
        "intermediate": "Use workflow/process framing and correct technical terminology.",
        "advanced": "Focus on tradeoffs, edge cases, and deeper follow-up directions.",
    }

    history_text = "\n".join(history_lines) if history_lines else "No prior chat turns."

    return f"""
Topic: "{topic}"
Learning level: "{learning_level}"
Student question: "{question}"

Guidance:
- Answer in 4-8 concise sentences.
- Stay grounded in the provided workspace context.
- If the question asks beyond current context, say what is missing and suggest what to ask/search next.
- End with one optional follow-up question the student could ask next.
- Level guidance: {level_guidance.get(learning_level, level_guidance["beginner"])}

Prior chat:
{history_text}

Workspace context:
{context_material[:12000]}
""".strip()
