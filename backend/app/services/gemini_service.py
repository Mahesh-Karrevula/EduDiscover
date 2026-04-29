from __future__ import annotations

import json
import time
from dataclasses import dataclass

import requests

from ..prompts.chat_prompt import (
    SYSTEM_INSTRUCTION as TOPIC_CHAT_SYSTEM_INSTRUCTION,
    build_topic_chat_prompt,
)
from ..prompts.summary_prompt import SYSTEM_INSTRUCTION, build_summary_prompt
from ..prompts.study_plan_prompt import (
    SYSTEM_INSTRUCTION as STUDY_PLAN_SYSTEM_INSTRUCTION,
    build_study_plan_prompt,
)


@dataclass
class LearningInsights:
    summary: str
    key_points: list[str]
    related_topics: list[str]
    warning: str | None = None
    source_status: str = "live"


@dataclass
class StudyPlanResult:
    study_plan: list[dict]
    warning: str | None = None
    source_status: str = "live"


@dataclass
class TopicChatResult:
    reply: str
    warning: str | None = None
    source_status: str = "live"


class GeminiService:
    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
    RESPONSE_SCHEMA = {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "description": "A short summary of the topic adapted to the requested learning level.",
            },
            "key_points": {
                "type": "array",
                "description": "Three to five concise learning takeaways.",
                "minItems": 3,
                "maxItems": 5,
                "items": {"type": "string"},
            },
            "related_topics": {
                "type": "array",
                "description": "Three to five logical follow-up topics to study next.",
                "minItems": 3,
                "maxItems": 5,
                "items": {"type": "string"},
            },
        },
        "required": ["summary", "key_points", "related_topics"],
    }
    STUDY_PLAN_SCHEMA = {
        "type": "object",
        "properties": {
            "study_plan": {
                "type": "array",
                "description": "A day-by-day study plan for the topic.",
                "items": {
                    "type": "object",
                    "properties": {
                        "day": {"type": "integer"},
                        "title": {"type": "string"},
                        "focus": {"type": "string"},
                        "tasks": {
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 2,
                            "maxItems": 4,
                        },
                    },
                    "required": ["day", "title", "focus", "tasks"],
                },
            }
        },
        "required": ["study_plan"],
    }

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        api_base_url: str,
        timeout_ms: int,
        connect_timeout_ms: int,
        max_retries: int,
        retry_backoff_ms: int,
        openrouter_api_key: str = "",
        openrouter_model: str = "",
        openrouter_api_base_url: str = "https://openrouter.ai/api/v1",
        openrouter_timeout_ms: int = 40000,
        openrouter_app_title: str = "EduDiscover AI",
        openrouter_http_referer: str = "",
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.api_base_url = api_base_url.rstrip("/")
        self.timeout_ms = timeout_ms
        self.connect_timeout_ms = connect_timeout_ms
        self.max_retries = max(0, max_retries)
        self.retry_backoff_ms = max(0, retry_backoff_ms)
        self.openrouter_api_key = openrouter_api_key
        self.openrouter_model = openrouter_model or "openai/gpt-4o-mini"
        self.openrouter_api_base_url = openrouter_api_base_url.rstrip("/")
        self.openrouter_timeout_ms = max(5000, openrouter_timeout_ms)
        self.openrouter_app_title = openrouter_app_title or "EduDiscover AI"
        self.openrouter_http_referer = openrouter_http_referer

    def generate_learning_insights(
        self,
        topic: str,
        learning_level: str,
        combined_content: str,
    ) -> LearningInsights:
        if not self.api_key and not self.openrouter_api_key:
            return self._fallback_insights(
                topic,
                learning_level=learning_level,
                warning="Gemini and OpenRouter API keys are missing. Using local summary placeholders.",
            )

        if not combined_content.strip():
            return self._fallback_insights(
                topic,
                learning_level=learning_level,
                warning="No source content was available for Gemini. Using local summary placeholders.",
            )

        payload = {
            "system_instruction": {
                "parts": [
                    {
                        "text": SYSTEM_INSTRUCTION,
                    }
                ]
            },
            "contents": [
                {
                    "parts": [
                        {
                            "text": build_summary_prompt(topic, learning_level, combined_content),
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
                "responseJsonSchema": self.RESPONSE_SCHEMA,
            },
        }

        parsed: dict | None = None
        provider = "gemini"
        provider_warning: str | None = None
        last_exc: Exception | None = None

        if self.api_key:
            try:
                response = self._post_with_retry(payload)
                response.raise_for_status()
                data = response.json()
                parsed = self._parse_json_response(data)
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
                last_exc = exc

        if parsed is None and self.openrouter_api_key:
            try:
                parsed = self._openrouter_json_completion(
                    system_instruction=SYSTEM_INSTRUCTION,
                    user_prompt=build_summary_prompt(topic, learning_level, combined_content),
                    temperature=0.2,
                )
                provider = "openrouter"
                provider_warning = (
                    f"Gemini unavailable ({self._format_exception_message(last_exc)}) - "
                    "served via OpenRouter fallback."
                ) if last_exc else "Served via OpenRouter."
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as openrouter_exc:
                if last_exc is None:
                    last_exc = openrouter_exc
                else:
                    last_exc = Exception(
                        f"{self._format_exception_message(last_exc)}; "
                        f"OpenRouter fallback failed: {self._format_exception_message(openrouter_exc)}"
                    )

        if parsed is None:
            return self._fallback_insights(
                topic,
                learning_level=learning_level,
                warning=(
                    f"Gemini generation failed: {self._format_exception_message(last_exc or Exception('unknown error'))}. "
                    "Using local summary placeholders."
                ),
            )

        summary = str(parsed.get("summary", "")).strip()
        key_points = [
            str(item).strip()
            for item in (parsed.get("key_points") or [])
            if str(item).strip()
        ][:5]
        related_topics = [
            str(item).strip()
            for item in (parsed.get("related_topics") or [])
            if str(item).strip()
        ][:5]
        if not summary or not key_points or not related_topics:
            return self._fallback_insights(
                topic,
                learning_level=learning_level,
                warning="Live model returned incomplete structured output. Using local summary placeholders.",
            )

        return LearningInsights(
            summary=summary,
            key_points=key_points,
            related_topics=related_topics,
            warning=provider_warning,
            source_status="live" if provider == "gemini" else "live-openrouter",
        )

    def generate_study_plan(
        self,
        topic: str,
        learning_level: str,
        duration_days: int,
        combined_content: str,
    ) -> StudyPlanResult:
        if not self.api_key and not self.openrouter_api_key:
            return self._fallback_study_plan(
                topic,
                learning_level=learning_level,
                duration_days=duration_days,
                warning="Gemini and OpenRouter API keys are missing. Using local study plan placeholders.",
            )

        if not combined_content.strip():
            return self._fallback_study_plan(
                topic,
                learning_level=learning_level,
                duration_days=duration_days,
                warning="No source content was available for Gemini. Using local study plan placeholders.",
            )

        payload = {
            "system_instruction": {
                "parts": [
                    {
                        "text": STUDY_PLAN_SYSTEM_INSTRUCTION,
                    }
                ]
            },
            "contents": [
                {
                    "parts": [
                        {
                            "text": build_study_plan_prompt(
                                topic,
                                learning_level,
                                duration_days,
                                combined_content,
                            ),
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.25,
                "responseMimeType": "application/json",
                "responseJsonSchema": self.STUDY_PLAN_SCHEMA,
            },
        }

        parsed: dict | None = None
        provider = "gemini"
        provider_warning: str | None = None
        last_exc: Exception | None = None

        if self.api_key:
            try:
                response = self._post_with_retry(payload)
                response.raise_for_status()
                data = response.json()
                parsed = self._parse_json_response(data)
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
                last_exc = exc

        if parsed is None and self.openrouter_api_key:
            try:
                parsed = self._openrouter_json_completion(
                    system_instruction=STUDY_PLAN_SYSTEM_INSTRUCTION,
                    user_prompt=build_study_plan_prompt(
                        topic,
                        learning_level,
                        duration_days,
                        combined_content,
                    ),
                    temperature=0.25,
                )
                provider = "openrouter"
                provider_warning = (
                    f"Gemini unavailable ({self._format_exception_message(last_exc)}) - "
                    "study plan served via OpenRouter fallback."
                ) if last_exc else "Study plan served via OpenRouter."
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as openrouter_exc:
                if last_exc is None:
                    last_exc = openrouter_exc
                else:
                    last_exc = Exception(
                        f"{self._format_exception_message(last_exc)}; "
                        f"OpenRouter fallback failed: {self._format_exception_message(openrouter_exc)}"
                    )

        if parsed is None:
            return self._fallback_study_plan(
                topic,
                learning_level=learning_level,
                duration_days=duration_days,
                warning=(
                    f"Gemini study plan generation failed: {self._format_exception_message(last_exc or Exception('unknown error'))}. "
                    "Using local study plan placeholders."
                ),
            )

        study_plan = parsed.get("study_plan", [])
        normalized_plan = []
        for index, day in enumerate(study_plan[:duration_days], start=1):
            if not isinstance(day, dict):
                continue
            tasks = day.get("tasks", [])
            if not isinstance(tasks, list):
                tasks = []
            normalized_plan.append(
                {
                    "day": int(day.get("day", index)),
                    "title": str(day.get("title", "")).strip() or f"Day {index}",
                    "focus": str(day.get("focus", "")).strip()
                    or self._default_day_focus(learning_level, index, duration_days),
                    "tasks": [str(task).strip() for task in tasks if str(task).strip()][:4]
                    or self._default_day_tasks(topic, learning_level, index),
                }
            )

        while len(normalized_plan) < duration_days:
            next_day = len(normalized_plan) + 1
            normalized_plan.append(
                {
                    "day": next_day,
                    "title": f"Day {next_day}: {topic}",
                    "focus": self._default_day_focus(learning_level, next_day, duration_days),
                    "tasks": self._default_day_tasks(topic, learning_level, next_day),
                }
            )

        return StudyPlanResult(
            study_plan=normalized_plan,
            warning=provider_warning,
            source_status="live" if provider == "gemini" else "live-openrouter",
        )

    def generate_topic_chat_reply(
        self,
        topic: str,
        learning_level: str,
        question: str,
        chat_history: list[dict[str, str]],
        context_material: str,
    ) -> TopicChatResult:
        if not self.api_key and not self.openrouter_api_key:
            return TopicChatResult(
                reply=(
                    "I can continue the topic chat, but no live LLM key is configured yet. "
                    "Add a valid Gemini or OpenRouter API key to enable live follow-up answers."
                ),
                warning="Gemini and OpenRouter API keys are missing. Using local chat fallback.",
                source_status="fallback",
            )

        payload = {
            "system_instruction": {
                "parts": [
                    {
                        "text": TOPIC_CHAT_SYSTEM_INSTRUCTION,
                    }
                ]
            },
            "contents": [
                {
                    "parts": [
                        {
                            "text": build_topic_chat_prompt(
                                topic,
                                learning_level,
                                question,
                                chat_history,
                                context_material,
                            ),
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.35,
                "responseMimeType": "text/plain",
            },
        }

        reply: str | None = None
        provider = "gemini"
        provider_warning: str | None = None
        last_exc: Exception | None = None

        if self.api_key:
            try:
                response = self._post_with_retry(payload)
                response.raise_for_status()
                data = response.json()
                reply = self._parse_text_response(data)
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
                last_exc = exc

        if reply is None and self.openrouter_api_key:
            try:
                reply = self._openrouter_text_completion(
                    system_instruction=TOPIC_CHAT_SYSTEM_INSTRUCTION,
                    user_prompt=build_topic_chat_prompt(
                        topic,
                        learning_level,
                        question,
                        chat_history,
                        context_material,
                    ),
                    temperature=0.35,
                )
                provider = "openrouter"
                provider_warning = (
                    f"Gemini unavailable ({self._format_exception_message(last_exc)}) - "
                    "chat served via OpenRouter fallback."
                ) if last_exc else "Chat served via OpenRouter."
            except (requests.RequestException, ValueError, KeyError, IndexError, json.JSONDecodeError) as openrouter_exc:
                if last_exc is None:
                    last_exc = openrouter_exc
                else:
                    last_exc = Exception(
                        f"{self._format_exception_message(last_exc)}; "
                        f"OpenRouter fallback failed: {self._format_exception_message(openrouter_exc)}"
                    )

        if reply is None:
            return TopicChatResult(
                reply=(
                    f"I could not generate a live answer right now. Based on the current context, "
                    f"a strong next step is to re-check the core summary for {topic} and ask a narrower question."
                ),
                warning=(
                    f"Gemini topic chat failed: {self._format_exception_message(last_exc or Exception('unknown error'))}. "
                    "Using local chat fallback."
                ),
                source_status="fallback",
            )

        return TopicChatResult(
            reply=reply,
            warning=provider_warning,
            source_status="live" if provider == "gemini" else "live-openrouter",
        )

    def _parse_json_response(self, payload: dict) -> dict:
        candidates = payload.get("candidates") or []
        if not candidates:
            raise ValueError("No candidates returned by Gemini.")

        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []
        if not parts:
            raise ValueError("Gemini returned no content parts.")

        text = parts[0].get("text", "").strip()
        if not text:
            raise ValueError("Gemini returned an empty text response.")

        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini response was not a JSON object.")
        return parsed

    def _parse_text_response(self, payload: dict) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            raise ValueError("No candidates returned by Gemini.")

        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []
        if not parts:
            raise ValueError("Gemini returned no content parts.")

        text = parts[0].get("text", "").strip()
        if not text:
            raise ValueError("Gemini returned an empty text response.")
        return text

    @staticmethod
    def _format_exception_message(exc: Exception) -> str:
        if isinstance(exc, requests.HTTPError) and exc.response is not None:
            status = exc.response.status_code
            if status == 503:
                return (
                    "503 Service Unavailable from Gemini (transient provider/model outage). "
                    "Try again, or switch to a stable model like gemini-2.5-flash"
                )
            if status == 429:
                return "429 rate limit from Gemini; reduce traffic or retry shortly"
        return str(exc)

    def _post_with_retry(self, payload: dict) -> requests.Response:
        url = f"{self.api_base_url}/{self.model}:generateContent"
        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }
        timeout = (self.connect_timeout_ms / 1000, self.timeout_ms / 1000)
        last_exc: requests.RequestException | None = None

        for attempt in range(self.max_retries + 1):
            try:
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=timeout,
                )
                if response.status_code in self.RETRYABLE_STATUS_CODES:
                    if attempt >= self.max_retries:
                        return response
                    sleep_s = (self.retry_backoff_ms / 1000) * (attempt + 1)
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                    continue
                return response
            except requests.Timeout as exc:
                last_exc = exc
                if attempt >= self.max_retries:
                    raise
                sleep_s = (self.retry_backoff_ms / 1000) * (attempt + 1)
                if sleep_s > 0:
                    time.sleep(sleep_s)
            except requests.RequestException as exc:
                # For non-timeout network issues, don't retry by default.
                last_exc = exc
                raise

        if last_exc:
            raise last_exc
        raise requests.RequestException("Gemini request failed before dispatch.")

    def _post_openrouter(self, payload: dict) -> requests.Response:
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "X-OpenRouter-Title": self.openrouter_app_title,
        }
        if self.openrouter_http_referer:
            headers["HTTP-Referer"] = self.openrouter_http_referer

        timeout = (self.connect_timeout_ms / 1000, self.openrouter_timeout_ms / 1000)
        response = requests.post(
            f"{self.openrouter_api_base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=timeout,
        )
        response.raise_for_status()
        return response

    def _openrouter_json_completion(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float,
    ) -> dict:
        payload = {
            "model": self.openrouter_model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        response = self._post_openrouter(payload)
        data = response.json()
        text = self._parse_openrouter_text(data)
        return self._load_json_text(text)

    def _openrouter_text_completion(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float,
    ) -> str:
        payload = {
            "model": self.openrouter_model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
        }
        response = self._post_openrouter(payload)
        data = response.json()
        return self._parse_openrouter_text(data).strip()

    @staticmethod
    def _parse_openrouter_text(payload: dict) -> str:
        choices = payload.get("choices") or []
        if not choices:
            raise ValueError("OpenRouter returned no choices.")
        message = choices[0].get("message") or {}
        content = message.get("content", "")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            text = "".join(
                str(part.get("text", ""))
                for part in content
                if isinstance(part, dict)
            )
        else:
            text = str(content)
        text = text.strip()
        if not text:
            raise ValueError("OpenRouter returned empty content.")
        return text

    @staticmethod
    def _load_json_text(text: str) -> dict:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
            cleaned = cleaned.strip()
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError("Model response was not a JSON object.")
        return parsed

    def _fallback_insights(
        self,
        topic: str,
        *,
        learning_level: str,
        warning: str,
    ) -> LearningInsights:
        level_copy = {
            "beginner": (
                "Use simple language and focus on what the topic is, why it matters, and where it is used."
            ),
            "intermediate": (
                "Use some domain terminology and explain the core workflow or structure of the topic."
            ),
            "advanced": (
                "Use technical language and focus on nuances, constraints, and deeper conceptual detail."
            ),
        }
        return LearningInsights(
            summary=(
                f"{topic} is ready for {learning_level}-level AI summarization, but a live model is not "
                "configured yet. Add a valid Gemini or OpenRouter API key to generate grounded study notes from "
                "the fetched resources."
            ),
            key_points=[
                f"{topic} can now flow from search results into the LLM layer.",
                level_copy.get(learning_level, level_copy["beginner"]),
                "A live LLM will replace these placeholders once an API key is configured.",
            ],
            related_topics=[
                f"Introduction to {topic}",
                f"Core concepts in {topic}",
                f"Applications of {topic}",
            ],
            warning=warning,
            source_status="fallback",
        )

    def _fallback_study_plan(
        self,
        topic: str,
        *,
        learning_level: str,
        duration_days: int,
        warning: str,
    ) -> StudyPlanResult:
        level_focus = {
            "beginner": "Start with analogy, definitions, and intuition before complexity.",
            "intermediate": "Focus on workflow, terminology, and how the topic works in practice.",
            "advanced": "Focus on tradeoffs, edge cases, and deeper technical considerations.",
        }
        study_plan = []
        for day in range(1, duration_days + 1):
            study_plan.append(
                {
                    "day": day,
                    "title": f"Day {day}: {topic}",
                    "focus": level_focus.get(learning_level, level_focus["beginner"]),
                    "tasks": [
                        f"Review the core ideas of {topic} for day {day}.",
                        f"Study {learning_level}-level material related to {topic}.",
                        "Write down the main ideas and follow-up questions.",
                    ],
                }
            )

        return StudyPlanResult(
            study_plan=study_plan,
            warning=warning,
            source_status="fallback",
        )

    @staticmethod
    def _default_day_focus(learning_level: str, day: int, duration_days: int) -> str:
        if learning_level == "beginner":
            if day == 1:
                return "Build intuition with an analogy-first view and define the core terms."
            if day == duration_days:
                return "Consolidate the basics and connect them to simple real-world examples."
            return "Strengthen understanding by connecting the main ideas step by step."
        if learning_level == "intermediate":
            if day == 1:
                return "Establish the core terminology and the overall workflow."
            if day == duration_days:
                return "Synthesize the workflow and explain how the main components interact."
            return "Focus on how the process works in practice and where each concept fits."
        if day == 1:
            return "Refresh the core mechanism so deeper tradeoffs have clear context."
        if day == duration_days:
            return "Pull together limitations, edge cases, and strong next-step topics."
        return "Examine tradeoffs, failure modes, and technically important edge cases."

    @staticmethod
    def _default_day_tasks(topic: str, learning_level: str, day: int) -> list[str]:
        if learning_level == "beginner":
            return [
                f"Write a plain-language explanation of {topic} for day {day}.",
                f"Define the key terms introduced in {topic}.",
                "Note one analogy or real-world example that makes the concept easier to remember.",
            ]
        if learning_level == "intermediate":
            return [
                f"Map the workflow or process used in {topic}.",
                "List the main technical terms and explain what each one means.",
                "Summarize how the major components interact during a typical use case.",
            ]
        return [
            f"List the main tradeoffs involved in {topic}.",
            "Identify one edge case, failure mode, or limitation worth understanding deeply.",
            "Write down deeper follow-up topics for the next study session.",
        ]
