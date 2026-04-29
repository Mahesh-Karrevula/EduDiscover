from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from ..mcp import EduDiscoverMCPClient


search_bp = Blueprint("search", __name__)


@search_bp.post("/search")
def search_topic():
    payload = request.get_json(silent=True) or {}
    topic = (payload.get("topic") or "").strip()
    learning_level = _normalize_learning_level(payload.get("learning_level"))
    force_refresh = bool(payload.get("force_refresh"))

    if not topic:
        return {"error": "Topic is required."}, 400

    mcp = _build_mcp_client()
    memory_args = _mcp_memory_args()

    if not force_refresh:
        memory_match = mcp.call_tool(
            "find_best_snapshot_match_tool",
            {
                "topic": topic,
                **memory_args,
            },
        )
        if memory_match:
            snapshot = {**memory_match.get("snapshot", {})}
            freshness = _build_freshness(memory_match.get("last_searched", ""))
            response_snapshot = {
                "topic": topic,
                "learning_level": learning_level,
                "resources": snapshot.get("resources", []),
                "summary": snapshot.get("summary", ""),
                "key_points": snapshot.get("key_points", []),
                "related_topics": snapshot.get("related_topics", []),
                "source_status": "memory-cache",
                "llm_status": "memory-cache",
                "warning": (
                    f"Served from {memory_match.get('match_type', 'similar')} memory match "
                    f"({memory_match.get('topic', topic)}) to reduce API usage."
                ),
                "saved_study_plan": snapshot.get("saved_study_plan", {}),
                "chat_history": snapshot.get("chat_history", []),
                "served_from_memory": True,
                "memory_match_topic": memory_match.get("topic"),
                "memory_match_type": memory_match.get("match_type"),
                "memory_match_score": round(float(memory_match.get("score", 0.0)), 2),
                "memory_freshness": freshness,
            }
            memory_result = mcp.call_tool(
                "remember_search_tool",
                {
                    "topic": topic,
                    "learning_level": learning_level,
                    "response_snapshot": response_snapshot,
                    **memory_args,
                },
            )

            return {
                **response_snapshot,
                "recent_searches": memory_result.get("recent_searches", []),
                "continue_learning": memory_result.get("continue_learning", []),
                "memory_status": memory_result.get("memory_status", "local-json"),
            }, 200

    firecrawl_result = mcp.call_tool(
        "search_resources_tool",
        {
            "topic": topic,
            "api_key": current_app.config["FIRECRAWL_API_KEY"],
            "api_url": current_app.config["FIRECRAWL_API_URL"],
            "timeout_ms": current_app.config["FIRECRAWL_TIMEOUT_MS"],
            "max_results": current_app.config["FIRECRAWL_MAX_RESULTS"],
        },
    )
    learning_insights = mcp.call_tool(
        "generate_learning_insights_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "combined_content": firecrawl_result.get("combined_content", ""),
            "api_key": current_app.config["GEMINI_API_KEY"],
            "model": current_app.config["GEMINI_MODEL"],
            "api_base_url": current_app.config["GEMINI_API_BASE_URL"],
            "timeout_ms": current_app.config["GEMINI_TIMEOUT_MS"],
            "connect_timeout_ms": current_app.config["GEMINI_CONNECT_TIMEOUT_MS"],
            "max_retries": current_app.config["GEMINI_MAX_RETRIES"],
            "retry_backoff_ms": current_app.config["GEMINI_RETRY_BACKOFF_MS"],
            "openrouter_api_key": current_app.config["OPENROUTER_API_KEY"],
            "openrouter_model": current_app.config["OPENROUTER_MODEL"],
            "openrouter_api_base_url": current_app.config["OPENROUTER_API_BASE_URL"],
            "openrouter_timeout_ms": current_app.config["OPENROUTER_TIMEOUT_MS"],
            "openrouter_app_title": current_app.config["OPENROUTER_APP_TITLE"],
            "openrouter_http_referer": current_app.config["OPENROUTER_HTTP_REFERER"],
        },
    )

    warnings = [
        warning
        for warning in [
            firecrawl_result.get("warning"),
            learning_insights.get("warning"),
        ]
        if warning
    ]

    response_snapshot = {
        "topic": topic,
        "learning_level": learning_level,
        "resources": [
            {
                "title": resource.get("title", ""),
                "url": resource.get("url", ""),
                "description": resource.get("description", ""),
            }
            for resource in firecrawl_result.get("resources", [])
        ],
        "summary": learning_insights.get("summary", ""),
        "key_points": learning_insights.get("key_points", []),
        "related_topics": learning_insights.get("related_topics", []),
        "source_status": firecrawl_result.get("source_status", "fallback"),
        "llm_status": learning_insights.get("source_status", "fallback"),
        "warning": " ".join(warnings) if warnings else None,
        "saved_study_plan": {},
        "chat_history": [],
        "served_from_memory": False,
        "memory_freshness": None,
    }

    memory_result = mcp.call_tool(
        "remember_search_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "response_snapshot": response_snapshot,
            **memory_args,
        },
    )

    response = {
        **response_snapshot,
        "recent_searches": memory_result.get("recent_searches", []),
        "continue_learning": memory_result.get("continue_learning", []),
        "memory_status": memory_result.get("memory_status", "local-json"),
    }

    if memory_result.get("warning"):
        response["warning"] = " ".join(
            [item for item in [response.get("warning"), memory_result.get("warning")] if item]
        )

    return response, 200


@search_bp.get("/history")
def get_history():
    mcp = _build_mcp_client()
    result = mcp.call_tool("get_recent_searches_tool", _mcp_memory_args())
    return {
        "recent_searches": result.get("recent_searches", []),
        "continue_learning": result.get("continue_learning", []),
        "memory_status": result.get("memory_status", "local-json"),
        "warning": result.get("warning"),
    }, 200


@search_bp.post("/memory/clear-chat")
def clear_topic_chat():
    payload = request.get_json(silent=True) or {}
    topic = (payload.get("topic") or "").strip()
    if not topic:
        return {"error": "Topic is required."}, 400

    try:
        result = _build_mcp_client().call_tool(
            "clear_chat_for_topic_tool",
            {"topic": topic, **_mcp_memory_args()},
        )
    except Exception as exc:
        return {"error": str(exc)}, 404

    return {
        "recent_searches": result.get("recent_searches", []),
        "continue_learning": result.get("continue_learning", []),
        "memory_status": result.get("memory_status", "local-json"),
        "warning": result.get("warning"),
    }, 200


@search_bp.post("/memory/rename-topic")
def rename_topic():
    payload = request.get_json(silent=True) or {}
    old_topic = (payload.get("old_topic") or "").strip()
    new_topic = (payload.get("new_topic") or "").strip()
    if not old_topic or not new_topic:
        return {"error": "Both old_topic and new_topic are required."}, 400

    try:
        result = _build_mcp_client().call_tool(
            "rename_topic_tool",
            {
                "old_topic": old_topic,
                "new_topic": new_topic,
                **_mcp_memory_args(),
            },
        )
    except Exception as exc:
        return {"error": str(exc)}, 404

    return {
        "recent_searches": result.get("recent_searches", []),
        "continue_learning": result.get("continue_learning", []),
        "memory_status": result.get("memory_status", "local-json"),
        "warning": result.get("warning"),
    }, 200


@search_bp.post("/memory/delete-topic")
def delete_topic():
    payload = request.get_json(silent=True) or {}
    topic = (payload.get("topic") or "").strip()
    if not topic:
        return {"error": "Topic is required."}, 400

    try:
        result = _build_mcp_client().call_tool(
            "delete_topic_tool",
            {"topic": topic, **_mcp_memory_args()},
        )
    except Exception as exc:
        return {"error": str(exc)}, 404

    return {
        "recent_searches": result.get("recent_searches", []),
        "continue_learning": result.get("continue_learning", []),
        "memory_status": result.get("memory_status", "local-json"),
        "warning": result.get("warning"),
    }, 200


@search_bp.post("/memory/clear-all")
def clear_all_memory():
    result = _build_mcp_client().call_tool("clear_all_memory_tool", _mcp_memory_args())
    return {
        "recent_searches": result.get("recent_searches", []),
        "continue_learning": result.get("continue_learning", []),
        "memory_status": result.get("memory_status", "local-json"),
        "warning": result.get("warning"),
    }, 200


@search_bp.get("/memory/export")
def export_memory():
    payload = _build_mcp_client().call_tool("export_memory_payload_tool", _mcp_memory_args())
    return payload, 200


@search_bp.post("/study-plan")
def generate_study_plan():
    payload = request.get_json(silent=True) or {}
    topic = (payload.get("topic") or "").strip()
    learning_level = _normalize_learning_level(payload.get("learning_level"))
    duration_days = _normalize_duration_days(payload.get("duration_days"))

    if not topic:
        return {"error": "Topic is required."}, 400

    mcp = _build_mcp_client()
    firecrawl_result = mcp.call_tool(
        "search_resources_tool",
        {
            "topic": topic,
            "api_key": current_app.config["FIRECRAWL_API_KEY"],
            "api_url": current_app.config["FIRECRAWL_API_URL"],
            "timeout_ms": current_app.config["FIRECRAWL_TIMEOUT_MS"],
            "max_results": current_app.config["FIRECRAWL_MAX_RESULTS"],
        },
    )
    study_plan_result = mcp.call_tool(
        "generate_study_plan_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "duration_days": duration_days,
            "combined_content": firecrawl_result.get("combined_content", ""),
            "api_key": current_app.config["GEMINI_API_KEY"],
            "model": current_app.config["GEMINI_MODEL"],
            "api_base_url": current_app.config["GEMINI_API_BASE_URL"],
            "timeout_ms": current_app.config["GEMINI_TIMEOUT_MS"],
            "connect_timeout_ms": current_app.config["GEMINI_CONNECT_TIMEOUT_MS"],
            "max_retries": current_app.config["GEMINI_MAX_RETRIES"],
            "retry_backoff_ms": current_app.config["GEMINI_RETRY_BACKOFF_MS"],
            "openrouter_api_key": current_app.config["OPENROUTER_API_KEY"],
            "openrouter_model": current_app.config["OPENROUTER_MODEL"],
            "openrouter_api_base_url": current_app.config["OPENROUTER_API_BASE_URL"],
            "openrouter_timeout_ms": current_app.config["OPENROUTER_TIMEOUT_MS"],
            "openrouter_app_title": current_app.config["OPENROUTER_APP_TITLE"],
            "openrouter_http_referer": current_app.config["OPENROUTER_HTTP_REFERER"],
        },
    )

    warnings = [
        warning
        for warning in [firecrawl_result.get("warning"), study_plan_result.get("warning")]
        if warning
    ]

    response = {
        "topic": topic,
        "learning_level": learning_level,
        "duration_days": duration_days,
        "study_plan": study_plan_result.get("study_plan", []),
        "source_status": firecrawl_result.get("source_status", "fallback"),
        "llm_status": study_plan_result.get("source_status", "fallback"),
        "warning": " ".join(warnings) if warnings else None,
    }

    memory_result = mcp.call_tool(
        "remember_study_plan_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "study_plan_snapshot": response,
            **_mcp_memory_args(),
        },
    )
    response["recent_searches"] = memory_result.get("recent_searches", [])
    response["continue_learning"] = memory_result.get("continue_learning", [])
    response["memory_status"] = memory_result.get("memory_status", "local-json")

    if memory_result.get("warning"):
        response["warning"] = " ".join(
            [item for item in [response.get("warning"), memory_result.get("warning")] if item]
        )

    return response, 200


@search_bp.post("/chat")
def chat_on_topic():
    payload = request.get_json(silent=True) or {}
    topic = (payload.get("topic") or "").strip()
    question = (payload.get("question") or "").strip()
    learning_level = _normalize_learning_level(payload.get("learning_level"))
    chat_history = _normalize_chat_history(payload.get("chat_history"))

    if not topic:
        return {"error": "Topic is required."}, 400
    if not question:
        return {"error": "Question is required."}, 400

    context_material = _build_chat_context(payload)

    mcp = _build_mcp_client()
    chat_result = mcp.call_tool(
        "generate_topic_chat_reply_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "question": question,
            "chat_history": chat_history,
            "context_material": context_material,
            "api_key": current_app.config["GEMINI_API_KEY"],
            "model": current_app.config["GEMINI_MODEL"],
            "api_base_url": current_app.config["GEMINI_API_BASE_URL"],
            "timeout_ms": current_app.config["GEMINI_TIMEOUT_MS"],
            "connect_timeout_ms": current_app.config["GEMINI_CONNECT_TIMEOUT_MS"],
            "max_retries": current_app.config["GEMINI_MAX_RETRIES"],
            "retry_backoff_ms": current_app.config["GEMINI_RETRY_BACKOFF_MS"],
            "openrouter_api_key": current_app.config["OPENROUTER_API_KEY"],
            "openrouter_model": current_app.config["OPENROUTER_MODEL"],
            "openrouter_api_base_url": current_app.config["OPENROUTER_API_BASE_URL"],
            "openrouter_timeout_ms": current_app.config["OPENROUTER_TIMEOUT_MS"],
            "openrouter_app_title": current_app.config["OPENROUTER_APP_TITLE"],
            "openrouter_http_referer": current_app.config["OPENROUTER_HTTP_REFERER"],
        },
    )

    updated_chat_history = [
        *chat_history,
        {"role": "user", "message": question},
        {"role": "assistant", "message": chat_result.get("reply", "")},
    ][-12:]

    memory_result = mcp.call_tool(
        "remember_chat_history_tool",
        {
            "topic": topic,
            "learning_level": learning_level,
            "chat_history": updated_chat_history,
            **_mcp_memory_args(),
        },
    )

    response = {
        "topic": topic,
        "learning_level": learning_level,
        "reply": chat_result.get("reply", ""),
        "chat_history": updated_chat_history,
        "llm_status": chat_result.get("source_status", "fallback"),
        "warning": chat_result.get("warning"),
        "recent_searches": memory_result.get("recent_searches", []),
        "continue_learning": memory_result.get("continue_learning", []),
        "memory_status": memory_result.get("memory_status", "local-json"),
    }
    if memory_result.get("warning"):
        response["warning"] = " ".join(
            [item for item in [response.get("warning"), memory_result.get("warning")] if item]
        )

    return response, 200


def _build_mcp_client() -> EduDiscoverMCPClient:
    return EduDiscoverMCPClient()


def _mcp_memory_args() -> dict:
    return {
        "history_file": current_app.config["SEARCH_HISTORY_FILE"],
        "history_limit": current_app.config["SEARCH_HISTORY_LIMIT"],
        "memento_api_key": current_app.config["MEMENTO_API_KEY"],
        "memento_base_url": current_app.config["MEMENTO_BASE_URL"],
    }


def _normalize_learning_level(value: str | None) -> str:
    allowed_levels = {"beginner", "intermediate", "advanced"}
    normalized = (value or "beginner").strip().lower()
    return normalized if normalized in allowed_levels else "beginner"


def _normalize_duration_days(value: int | str | None) -> int:
    allowed_days = {3, 7, 14}
    try:
        normalized = int(value or 7)
    except (TypeError, ValueError):
        normalized = 7
    return normalized if normalized in allowed_days else 7


def _normalize_chat_history(value: object) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []

    cleaned: list[dict[str, str]] = []
    for item in value[-12:]:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", "")).strip().lower()
        message = str(item.get("message", "")).strip()
        if role not in {"user", "assistant"} or not message:
            continue
        cleaned.append({"role": role, "message": message})
    return cleaned


def _build_chat_context(payload: dict) -> str:
    summary = str(payload.get("summary", "")).strip()
    key_points = payload.get("key_points", [])
    related_topics = payload.get("related_topics", [])
    resources = payload.get("resources", [])
    saved_study_plan = payload.get("saved_study_plan", {})

    lines: list[str] = []
    if summary:
        lines.append(f"Summary:\n{summary}")
    if isinstance(key_points, list) and key_points:
        lines.append(
            "Key points:\n"
            + "\n".join(f"- {str(point).strip()}" for point in key_points[:6] if str(point).strip())
        )
    if isinstance(related_topics, list) and related_topics:
        lines.append(
            "Related topics:\n"
            + "\n".join(
                f"- {str(topic).strip()}"
                for topic in related_topics[:6]
                if str(topic).strip()
            )
        )
    if isinstance(resources, list) and resources:
        resource_lines: list[str] = []
        for resource in resources[:5]:
            if not isinstance(resource, dict):
                continue
            title = str(resource.get("title", "")).strip()
            description = str(resource.get("description", "")).strip()
            if title:
                line = title
                if description:
                    line = f"{line}: {description}"
                resource_lines.append(f"- {line}")
        if resource_lines:
            lines.append("Resources:\n" + "\n".join(resource_lines))
    if isinstance(saved_study_plan, dict) and isinstance(saved_study_plan.get("study_plan"), list):
        day_lines: list[str] = []
        for day in saved_study_plan.get("study_plan", [])[:14]:
            if not isinstance(day, dict):
                continue
            day_number = day.get("day")
            title = str(day.get("title", "")).strip()
            focus = str(day.get("focus", "")).strip()
            if day_number and title:
                item = f"Day {day_number} - {title}"
                if focus:
                    item = f"{item}: {focus}"
                day_lines.append(f"- {item}")
        if day_lines:
            lines.append("Saved study plan:\n" + "\n".join(day_lines))

    if not lines:
        return "No prior summary context provided. Use the topic itself as the main context."
    return "\n\n".join(lines)


def _build_freshness(last_searched: str) -> dict | None:
    if not last_searched:
        return None
    try:
        then = datetime.fromisoformat(last_searched)
    except ValueError:
        return None
    now = datetime.now(timezone.utc)
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    delta = now - then
    seconds = max(0, int(delta.total_seconds()))
    if seconds < 60:
        label = "just now"
    elif seconds < 3600:
        minutes = seconds // 60
        label = f"{minutes} min ago"
    elif seconds < 86400:
        hours = seconds // 3600
        label = f"{hours} hr ago"
    else:
        days = seconds // 86400
        label = f"{days} day ago" if days == 1 else f"{days} days ago"
    return {
        "last_searched_at": last_searched,
        "age_seconds": seconds,
        "label": label,
    }
