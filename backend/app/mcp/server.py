from __future__ import annotations

from .fastmcp_compat import FastMCP

from ..services.firecrawl_service import FirecrawlService
from ..services.gemini_service import GeminiService
from ..services.memory_service import SearchMemoryService


mcp_server = FastMCP("EduDiscover MCP Server")


@mcp_server.tool
def search_resources_tool(
    topic: str,
    api_key: str,
    api_url: str,
    timeout_ms: int,
    max_results: int,
) -> dict:
    result = FirecrawlService(
        api_key=api_key,
        api_url=api_url,
        timeout_ms=timeout_ms,
        max_results=max_results,
    ).search_resources(topic)
    return {
        "resources": result.resources,
        "combined_content": result.combined_content,
        "source_status": result.source_status,
        "warning": result.warning,
    }


@mcp_server.tool
def generate_learning_insights_tool(
    topic: str,
    learning_level: str,
    combined_content: str,
    api_key: str,
    model: str,
    api_base_url: str,
    timeout_ms: int,
    connect_timeout_ms: int,
    max_retries: int,
    retry_backoff_ms: int,
    openrouter_api_key: str,
    openrouter_model: str,
    openrouter_api_base_url: str,
    openrouter_timeout_ms: int,
    openrouter_app_title: str,
    openrouter_http_referer: str,
) -> dict:
    result = GeminiService(
        api_key=api_key,
        model=model,
        api_base_url=api_base_url,
        timeout_ms=timeout_ms,
        connect_timeout_ms=connect_timeout_ms,
        max_retries=max_retries,
        retry_backoff_ms=retry_backoff_ms,
        openrouter_api_key=openrouter_api_key,
        openrouter_model=openrouter_model,
        openrouter_api_base_url=openrouter_api_base_url,
        openrouter_timeout_ms=openrouter_timeout_ms,
        openrouter_app_title=openrouter_app_title,
        openrouter_http_referer=openrouter_http_referer,
    ).generate_learning_insights(topic, learning_level, combined_content)
    return {
        "summary": result.summary,
        "key_points": result.key_points,
        "related_topics": result.related_topics,
        "warning": result.warning,
        "source_status": result.source_status,
    }


@mcp_server.tool
def generate_study_plan_tool(
    topic: str,
    learning_level: str,
    duration_days: int,
    combined_content: str,
    api_key: str,
    model: str,
    api_base_url: str,
    timeout_ms: int,
    connect_timeout_ms: int,
    max_retries: int,
    retry_backoff_ms: int,
    openrouter_api_key: str,
    openrouter_model: str,
    openrouter_api_base_url: str,
    openrouter_timeout_ms: int,
    openrouter_app_title: str,
    openrouter_http_referer: str,
) -> dict:
    result = GeminiService(
        api_key=api_key,
        model=model,
        api_base_url=api_base_url,
        timeout_ms=timeout_ms,
        connect_timeout_ms=connect_timeout_ms,
        max_retries=max_retries,
        retry_backoff_ms=retry_backoff_ms,
        openrouter_api_key=openrouter_api_key,
        openrouter_model=openrouter_model,
        openrouter_api_base_url=openrouter_api_base_url,
        openrouter_timeout_ms=openrouter_timeout_ms,
        openrouter_app_title=openrouter_app_title,
        openrouter_http_referer=openrouter_http_referer,
    ).generate_study_plan(topic, learning_level, duration_days, combined_content)
    return {
        "study_plan": result.study_plan,
        "warning": result.warning,
        "source_status": result.source_status,
    }


@mcp_server.tool
def generate_topic_chat_reply_tool(
    topic: str,
    learning_level: str,
    question: str,
    chat_history: list[dict[str, str]],
    context_material: str,
    api_key: str,
    model: str,
    api_base_url: str,
    timeout_ms: int,
    connect_timeout_ms: int,
    max_retries: int,
    retry_backoff_ms: int,
    openrouter_api_key: str,
    openrouter_model: str,
    openrouter_api_base_url: str,
    openrouter_timeout_ms: int,
    openrouter_app_title: str,
    openrouter_http_referer: str,
) -> dict:
    result = GeminiService(
        api_key=api_key,
        model=model,
        api_base_url=api_base_url,
        timeout_ms=timeout_ms,
        connect_timeout_ms=connect_timeout_ms,
        max_retries=max_retries,
        retry_backoff_ms=retry_backoff_ms,
        openrouter_api_key=openrouter_api_key,
        openrouter_model=openrouter_model,
        openrouter_api_base_url=openrouter_api_base_url,
        openrouter_timeout_ms=openrouter_timeout_ms,
        openrouter_app_title=openrouter_app_title,
        openrouter_http_referer=openrouter_http_referer,
    ).generate_topic_chat_reply(
        topic,
        learning_level,
        question,
        chat_history,
        context_material,
    )
    return {
        "reply": result.reply,
        "warning": result.warning,
        "source_status": result.source_status,
    }


@mcp_server.tool
def get_recent_searches_tool(
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).get_recent_searches()
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def find_best_snapshot_match_tool(
    topic: str,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict | None:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).find_best_snapshot_match(topic)
    if not result:
        return None
    return {
        "topic": result.topic,
        "snapshot": result.snapshot,
        "learning_level": result.learning_level,
        "match_type": result.match_type,
        "score": result.score,
        "last_searched": result.last_searched,
    }


@mcp_server.tool
def remember_search_tool(
    topic: str,
    learning_level: str,
    response_snapshot: dict,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).remember_search(
        topic,
        learning_level=learning_level,
        response_snapshot=response_snapshot,
    )
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def remember_study_plan_tool(
    topic: str,
    learning_level: str,
    study_plan_snapshot: dict,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).remember_study_plan(
        topic,
        learning_level=learning_level,
        study_plan_snapshot=study_plan_snapshot,
    )
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def remember_chat_history_tool(
    topic: str,
    learning_level: str,
    chat_history: list[dict[str, str]],
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).remember_chat_history(
        topic,
        learning_level=learning_level,
        chat_history=chat_history,
    )
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def clear_chat_for_topic_tool(
    topic: str,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).clear_chat_for_topic(topic)
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def rename_topic_tool(
    old_topic: str,
    new_topic: str,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).rename_topic(old_topic, new_topic)
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def delete_topic_tool(
    topic: str,
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).delete_topic(topic)
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def clear_all_memory_tool(
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    result = SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).clear_all_memory()
    return {
        "recent_searches": result.recent_searches,
        "continue_learning": result.continue_learning,
        "memory_status": result.memory_status,
        "warning": result.warning,
    }


@mcp_server.tool
def export_memory_payload_tool(
    history_file: str,
    history_limit: int,
    memento_api_key: str,
    memento_base_url: str,
) -> dict:
    return SearchMemoryService(
        history_file=history_file,
        history_limit=history_limit,
        memento_api_key=memento_api_key,
        memento_base_url=memento_base_url,
    ).export_memory_payload()
