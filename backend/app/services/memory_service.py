from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class MemoryResult:
    recent_searches: list[str]
    continue_learning: list[dict[str, Any]]
    memory_status: str
    warning: str | None = None


@dataclass
class MemoryMatch:
    topic: str
    snapshot: dict[str, Any]
    learning_level: str
    match_type: str
    score: float
    last_searched: str


class SearchMemoryService:
    def __init__(
        self,
        *,
        history_file: str,
        history_limit: int,
        memento_api_key: str,
        memento_base_url: str,
    ) -> None:
        self.history_file = Path(history_file)
        self.history_limit = history_limit
        self.memento_api_key = memento_api_key
        self.memento_base_url = memento_base_url

    def get_recent_searches(self) -> MemoryResult:
        history = self._load_history()
        return MemoryResult(
            recent_searches=[item["topic"] for item in history[: self.history_limit]],
            continue_learning=self._build_continue_learning(history),
            memory_status=self._status(),
            warning=self._warning(),
        )

    def find_best_snapshot_match(self, topic: str) -> MemoryMatch | None:
        normalized_topic = topic.strip().lower()
        if not normalized_topic:
            return None

        history = self._load_history()
        exact_item = next(
            (
                item
                for item in history
                if item.get("topic", "").strip().lower() == normalized_topic
                and _has_summary_snapshot(item.get("response_snapshot", {}))
            ),
            None,
        )
        if exact_item:
            return MemoryMatch(
                topic=exact_item["topic"],
                snapshot=exact_item.get("response_snapshot", {}),
                learning_level=exact_item.get("learning_level", "beginner"),
                match_type="exact",
                score=1.0,
                last_searched=exact_item.get("searched_at", ""),
            )

        best_item: dict[str, Any] | None = None
        best_score = 0.0
        for item in history:
            snapshot = item.get("response_snapshot", {})
            if not _has_summary_snapshot(snapshot):
                continue
            candidate_topic = item.get("topic", "")
            score = _topic_similarity_score(normalized_topic, candidate_topic)
            if score > best_score:
                best_score = score
                best_item = item

        if best_item and best_score >= 0.62:
            return MemoryMatch(
                topic=best_item["topic"],
                snapshot=best_item.get("response_snapshot", {}),
                learning_level=best_item.get("learning_level", "beginner"),
                match_type="similar",
                score=best_score,
                last_searched=best_item.get("searched_at", ""),
            )

        return None

    def remember_search(
        self,
        topic: str,
        *,
        learning_level: str,
        response_snapshot: dict[str, Any],
    ) -> MemoryResult:
        return self._upsert_topic_snapshot(
            topic,
            learning_level=learning_level,
            snapshot_patch=response_snapshot,
            increment_search_count=True,
        )

    def remember_study_plan(
        self,
        topic: str,
        *,
        learning_level: str,
        study_plan_snapshot: dict[str, Any],
    ) -> MemoryResult:
        return self._upsert_topic_snapshot(
            topic,
            learning_level=learning_level,
            snapshot_patch={"saved_study_plan": study_plan_snapshot},
            increment_search_count=False,
        )

    def remember_chat_history(
        self,
        topic: str,
        *,
        learning_level: str,
        chat_history: list[dict[str, Any]],
    ) -> MemoryResult:
        return self._upsert_topic_snapshot(
            topic,
            learning_level=learning_level,
            snapshot_patch={"chat_history": chat_history},
            increment_search_count=False,
        )

    def clear_chat_for_topic(self, topic: str) -> MemoryResult:
        learning_level = self._existing_learning_level(topic)
        if learning_level is None:
            raise ValueError("Topic not found in memory.")
        return self._upsert_topic_snapshot(
            topic,
            learning_level=learning_level,
            snapshot_patch={"chat_history": []},
            increment_search_count=False,
        )

    def rename_topic(self, old_topic: str, new_topic: str) -> MemoryResult:
        old_clean = old_topic.strip()
        new_clean = new_topic.strip()
        if not old_clean or not new_clean:
            raise ValueError("Both old and new topic are required.")

        history = self._load_history()
        source_item = next(
            (item for item in history if item.get("topic", "").strip().lower() == old_clean.lower()),
            None,
        )
        if not source_item:
            raise ValueError("Topic not found in memory.")

        target_item = next(
            (item for item in history if item.get("topic", "").strip().lower() == new_clean.lower()),
            None,
        )

        timestamp = datetime.now(timezone.utc).isoformat()
        merged_snapshot = {
            **(target_item.get("response_snapshot", {}) if target_item else {}),
            **source_item.get("response_snapshot", {}),
            "topic": new_clean,
            "learning_level": source_item.get("learning_level", "beginner"),
        }
        merged_count = int(source_item.get("search_count", 1))
        if target_item:
            merged_count += int(target_item.get("search_count", 1))

        updated_history = [
            {
                "topic": new_clean,
                "searched_at": timestamp,
                "search_count": max(1, merged_count),
                "learning_level": source_item.get("learning_level", "beginner"),
                "response_snapshot": self._sanitize_snapshot(merged_snapshot),
            }
        ]
        updated_history.extend(
            item
            for item in history
            if item.get("topic", "").strip().lower() not in {old_clean.lower(), new_clean.lower()}
        )

        self._save_history(updated_history[:50])
        return MemoryResult(
            recent_searches=[item["topic"] for item in updated_history[: self.history_limit]],
            continue_learning=self._build_continue_learning(updated_history),
            memory_status=self._status(),
            warning=self._warning(),
        )

    def delete_topic(self, topic: str) -> MemoryResult:
        topic_clean = topic.strip().lower()
        if not topic_clean:
            raise ValueError("Topic is required.")
        history = self._load_history()
        updated_history = [
            item for item in history if item.get("topic", "").strip().lower() != topic_clean
        ]
        if len(updated_history) == len(history):
            raise ValueError("Topic not found in memory.")

        self._save_history(updated_history[:50])
        return MemoryResult(
            recent_searches=[item["topic"] for item in updated_history[: self.history_limit]],
            continue_learning=self._build_continue_learning(updated_history),
            memory_status=self._status(),
            warning=self._warning(),
        )

    def clear_all_memory(self) -> MemoryResult:
        self._save_history([])
        return MemoryResult(
            recent_searches=[],
            continue_learning=[],
            memory_status=self._status(),
            warning=self._warning(),
        )

    def export_memory_payload(self) -> dict[str, Any]:
        history = self._load_history()
        return {
            "memory_status": self._status(),
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "history": history,
        }

    def _existing_learning_level(self, topic: str) -> str | None:
        history = self._load_history()
        match = next(
            (item for item in history if item.get("topic", "").strip().lower() == topic.strip().lower()),
            None,
        )
        if not match:
            return None
        return match.get("learning_level", "beginner")

    def _upsert_topic_snapshot(
        self,
        topic: str,
        *,
        learning_level: str,
        snapshot_patch: dict[str, Any],
        increment_search_count: bool,
    ) -> MemoryResult:
        history = self._load_history()
        timestamp = datetime.now(timezone.utc).isoformat()
        previous_match = next(
            (item for item in history if item.get("topic", "").strip().lower() == topic.lower()),
            None,
        )
        previous_count = int(previous_match.get("search_count", 1)) if previous_match else 1
        next_count = previous_count + 1 if increment_search_count else max(1, previous_count)
        previous_snapshot = previous_match.get("response_snapshot", {}) if previous_match else {}

        merged_snapshot = {
            **previous_snapshot,
            **snapshot_patch,
            "topic": topic,
            "learning_level": learning_level,
        }

        updated_history = [
            {
                "topic": topic,
                "searched_at": timestamp,
                "search_count": next_count,
                "learning_level": learning_level,
                "response_snapshot": self._sanitize_snapshot(merged_snapshot),
            }
        ]
        updated_history.extend(
            item for item in history if item.get("topic", "").strip().lower() != topic.lower()
        )

        self._save_history(updated_history[:50])

        return MemoryResult(
            recent_searches=[item["topic"] for item in updated_history[: self.history_limit]],
            continue_learning=self._build_continue_learning(updated_history),
            memory_status=self._status(),
            warning=self._warning(),
        )

    def _load_history(self) -> list[dict[str, Any]]:
        if not self.history_file.exists():
            return []

        try:
            payload = json.loads(self.history_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

        if not isinstance(payload, list):
            return []

        cleaned_history: list[dict[str, Any]] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            topic = str(item.get("topic", "")).strip()
            searched_at = str(item.get("searched_at", "")).strip()
            learning_level = str(item.get("learning_level", "beginner")).strip().lower() or "beginner"
            search_count = item.get("search_count", 1)
            try:
                search_count = max(1, int(search_count))
            except (TypeError, ValueError):
                search_count = 1
            response_snapshot = item.get("response_snapshot")
            if not isinstance(response_snapshot, dict):
                response_snapshot = {}
            if topic:
                cleaned_history.append(
                    {
                        "topic": topic,
                        "searched_at": searched_at,
                        "search_count": search_count,
                        "learning_level": learning_level,
                        "response_snapshot": self._sanitize_snapshot(response_snapshot),
                    }
                )
        return cleaned_history

    def _save_history(self, history: list[dict[str, Any]]) -> None:
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self.history_file.write_text(
            json.dumps(history, indent=2),
            encoding="utf-8",
        )

    def _build_continue_learning(self, history: list[dict[str, Any]]) -> list[dict[str, Any]]:
        personalized_items: list[dict[str, Any]] = []

        for item in history[: self.history_limit]:
            count = int(item.get("search_count", 1))
            topic = item["topic"]
            reason = "Recently explored"
            if count >= 3:
                reason = "Popular in your study trail"
            elif count == 2:
                reason = "Revisited topic"
            snapshot = item.get("response_snapshot", {})
            has_study_plan = (
                isinstance(snapshot, dict)
                and isinstance(snapshot.get("saved_study_plan"), dict)
                and bool(snapshot.get("saved_study_plan", {}).get("study_plan"))
            )

            personalized_items.append(
                {
                    "topic": topic,
                    "reason": reason,
                    "search_count": count,
                    "last_searched": item.get("searched_at", ""),
                    "learning_level": item.get("learning_level", "beginner"),
                    "has_study_plan": has_study_plan,
                    "snapshot": snapshot,
                }
            )

        return personalized_items

    def _status(self) -> str:
        return "local-json"

    def _warning(self) -> str | None:
        return None

    @staticmethod
    def _sanitize_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
        resources = snapshot.get("resources", [])
        if not isinstance(resources, list):
            resources = []
        warning = snapshot.get("warning")
        if warning is None:
            cleaned_warning = None
        else:
            cleaned_warning = str(warning).strip() or None
        saved_study_plan = snapshot.get("saved_study_plan")
        if not isinstance(saved_study_plan, dict):
            saved_study_plan = {}
        raw_study_plan_items = saved_study_plan.get("study_plan", [])
        if not isinstance(raw_study_plan_items, list):
            raw_study_plan_items = []

        sanitized_study_plan_items: list[dict[str, Any]] = []
        for item in raw_study_plan_items[:14]:
            if not isinstance(item, dict):
                continue
            raw_tasks = item.get("tasks", [])
            if not isinstance(raw_tasks, list):
                raw_tasks = []
            try:
                day_number = int(item.get("day", len(sanitized_study_plan_items) + 1))
            except (TypeError, ValueError):
                day_number = len(sanitized_study_plan_items) + 1
            sanitized_study_plan_items.append(
                {
                    "day": day_number,
                    "title": str(item.get("title", "")).strip(),
                    "focus": str(item.get("focus", "")).strip(),
                    "tasks": [
                        str(task).strip()
                        for task in raw_tasks[:4]
                        if str(task).strip()
                    ],
                }
            )

        sanitized_saved_study_plan = {
            "topic": str(saved_study_plan.get("topic", "")).strip(),
            "learning_level": str(saved_study_plan.get("learning_level", "beginner")).strip().lower()
            or "beginner",
            "duration_days": _safe_int(saved_study_plan.get("duration_days"), default=7),
            "study_plan": sanitized_study_plan_items,
            "source_status": str(saved_study_plan.get("source_status", "")).strip(),
            "llm_status": str(saved_study_plan.get("llm_status", "")).strip(),
            "warning": (
                str(saved_study_plan.get("warning", "")).strip() or None
                if saved_study_plan.get("warning") is not None
                else None
            ),
        }
        if not sanitized_study_plan_items:
            sanitized_saved_study_plan = {}

        chat_history = snapshot.get("chat_history", [])
        if not isinstance(chat_history, list):
            chat_history = []
        sanitized_chat_history: list[dict[str, str]] = []
        for turn in chat_history[-12:]:
            if not isinstance(turn, dict):
                continue
            role = str(turn.get("role", "")).strip().lower()
            message = str(turn.get("message", "")).strip()
            if role not in {"user", "assistant"} or not message:
                continue
            sanitized_chat_history.append({"role": role, "message": message})

        return {
            "topic": str(snapshot.get("topic", "")).strip(),
            "learning_level": str(snapshot.get("learning_level", "beginner")).strip().lower()
            or "beginner",
            "resources": [
                {
                    "title": str(resource.get("title", "")).strip(),
                    "url": str(resource.get("url", "")).strip(),
                    "description": str(resource.get("description", "")).strip(),
                }
                for resource in resources[:5]
                if isinstance(resource, dict) and resource.get("title") and resource.get("url")
            ],
            "summary": str(snapshot.get("summary", "")).strip(),
            "key_points": [
                str(point).strip()
                for point in snapshot.get("key_points", [])[:5]
                if str(point).strip()
            ]
            if isinstance(snapshot.get("key_points", []), list)
            else [],
            "related_topics": [
                str(topic).strip()
                for topic in snapshot.get("related_topics", [])[:5]
                if str(topic).strip()
            ]
            if isinstance(snapshot.get("related_topics", []), list)
            else [],
            "source_status": str(snapshot.get("source_status", "")).strip(),
            "llm_status": str(snapshot.get("llm_status", "")).strip(),
            "warning": cleaned_warning,
            "saved_study_plan": sanitized_saved_study_plan,
            "chat_history": sanitized_chat_history,
        }


def _safe_int(value: object, *, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _has_summary_snapshot(snapshot: dict[str, Any]) -> bool:
    if not isinstance(snapshot, dict):
        return False
    return bool(
        str(snapshot.get("summary", "")).strip()
        and isinstance(snapshot.get("resources"), list)
        and snapshot.get("resources")
    )


def _topic_similarity_score(source: str, target: str) -> float:
    source_tokens = _topic_tokens(source)
    target_tokens = _topic_tokens(target)
    if not source_tokens or not target_tokens:
        return 0.0
    overlap = len(source_tokens.intersection(target_tokens))
    max_size = max(len(source_tokens), len(target_tokens))
    return overlap / max_size


def _topic_tokens(value: str) -> set[str]:
    return {token for token in value.lower().strip().split() if token}
