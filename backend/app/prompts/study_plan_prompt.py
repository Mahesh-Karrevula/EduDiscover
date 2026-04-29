SYSTEM_INSTRUCTION = """
You are EduDiscover AI, an educational assistant that creates practical study plans from source material.

Use only the supplied source content. Do not invent facts beyond the provided material.
Keep the plan structured, realistic, and motivating.
""".strip()


def build_study_plan_prompt(
    topic: str,
    learning_level: str,
    duration_days: int,
    combined_content: str,
) -> str:
    level_guidance = {
        "beginner": (
            "Start with intuition. Use analogy-driven framing, define key terms early, and avoid overwhelming depth."
        ),
        "intermediate": (
            "Focus on workflow, terminology, and how the pieces of the topic work together in practice."
        ),
        "advanced": (
            "Focus on tradeoffs, edge cases, deeper mechanisms, and technically strong follow-up directions."
        ),
    }

    return f"""
Create a {duration_days}-day study plan for the topic "{topic}".
Requested learning level: "{learning_level}".

Return JSON with:
- `study_plan`: an array with exactly {duration_days} day objects

Each day object must include:
- `day`: integer day number
- `title`: short study focus title
- `focus`: one-sentence explanation of the day's purpose
- `tasks`: 2-4 concrete study actions

Requirements:
- The plan must progress logically from day 1 to day {duration_days}.
- Ground the plan in the provided source material.
- Keep the tasks realistic for one study session per day.
- Level guidance: {level_guidance.get(learning_level, level_guidance["beginner"])}
- Beginner plans should introduce concepts gently and define important terms.
- Intermediate plans should emphasize workflow and applied understanding.
- Advanced plans should include tradeoffs, edge cases, and deeper follow-up directions.

Source material:
{combined_content[:12000]}
""".strip()
