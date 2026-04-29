const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:5000";

export async function searchTopic(topic, learningLevel = "beginner", forceRefresh = false) {
  const response = await fetch(`${API_BASE_URL}/api/search`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ topic, learning_level: learningLevel, force_refresh: forceRefresh }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Search request failed.");
  }

  return response.json();
}

export async function fetchHistory() {
  const response = await fetch(`${API_BASE_URL}/api/history`);

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "History request failed.");
  }

  return response.json();
}

export async function generateStudyPlan(topic, learningLevel = "beginner", durationDays = 7) {
  const response = await fetch(`${API_BASE_URL}/api/study-plan`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      topic,
      learning_level: learningLevel,
      duration_days: durationDays,
    }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Study plan request failed.");
  }

  return response.json();
}

export async function chatOnTopic(
  topic,
  question,
  learningLevel = "beginner",
  chatHistory = [],
  context = {},
) {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      topic,
      question,
      learning_level: learningLevel,
      chat_history: chatHistory,
      ...context,
    }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Topic chat request failed.");
  }

  return response.json();
}

export async function clearChatForTopic(topic) {
  const response = await fetch(`${API_BASE_URL}/api/memory/clear-chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ topic }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Clear chat request failed.");
  }

  return response.json();
}

export async function renameSavedTopic(oldTopic, newTopic) {
  const response = await fetch(`${API_BASE_URL}/api/memory/rename-topic`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ old_topic: oldTopic, new_topic: newTopic }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Rename topic request failed.");
  }

  return response.json();
}

export async function deleteSavedTopic(topic) {
  const response = await fetch(`${API_BASE_URL}/api/memory/delete-topic`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ topic }),
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Delete topic request failed.");
  }

  return response.json();
}

export async function clearAllMemory() {
  const response = await fetch(`${API_BASE_URL}/api/memory/clear-all`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Clear all memory request failed.");
  }

  return response.json();
}

export async function exportMemory() {
  const response = await fetch(`${API_BASE_URL}/api/memory/export`);

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.error || "Export memory request failed.");
  }

  return response.json();
}
