SYSTEM_INSTRUCTION = """
You are EduDiscover AI, an educational assistant that helps students start learning a topic quickly.

Use only the supplied source content. Do not invent facts beyond the provided material.
Adapt the explanation to the requested learning level.
Keep the tone encouraging and practical.
""".strip()


def build_summary_prompt(topic: str, learning_level: str, combined_content: str) -> str:
    level_guidance = {
        "beginner": (
            "Explain the topic in plain language. Include one simple analogy or familiar comparison, "
            "define 1-3 important terms explicitly, and focus on intuitive understanding before details."
        ),
        "intermediate": (
            "Assume the student has some background. Explain the typical workflow or process clearly, "
            "use core terminology confidently, and connect the moving parts together."
        ),
        "advanced": (
            "Assume the student is already familiar with the area. Focus on tradeoffs, edge cases, "
            "limitations, and nuanced technical considerations. Make related topics more depth-oriented."
        ),
    }

    return f"""
Create a concise learning brief for the topic "{topic}" using only the source material below.
Requested learning level: "{learning_level}".

Return:
- `summary`: 2-4 sentences that explain the topic at the requested learning level
- `key_points`: 3-5 short bullet-style takeaways
- `related_topics`: 3-5 next topics a student should explore after this one

Requirements:
- Keep the summary grounded in the provided sources.
- Make key points specific and easy to scan.
- Make related topics distinct, useful, and realistic follow-up concepts.
- Adapt the tone and depth to the requested learning level.
- Do not mention missing context, source limitations, or that you are an AI.
- Level guidance: {level_guidance.get(learning_level, level_guidance["beginner"])}
- Beginner mode must make the topic feel approachable and define terms clearly.
- Intermediate mode must emphasize workflow, process, and core terminology.
- Advanced mode must emphasize tradeoffs, edge cases, and deeper follow-up topics.

Source material:
{combined_content[:12000]}
""".strip()
