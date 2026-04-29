import { useEffect, useMemo, useState } from "react";

import {
  chatOnTopic,
  clearAllMemory,
  clearChatForTopic,
  deleteSavedTopic,
  exportMemory,
  fetchHistory,
  generateStudyPlan,
  renameSavedTopic,
  searchTopic,
} from "./api";

const suggestionTopics = [
  "Machine Learning Basics",
  "DBMS normalization",
  "Federated Learning",
  "Linear Regression",
];

const learningLevels = ["beginner", "intermediate", "advanced"];

const navItems = [
  { id: "dashboard", label: "Dashboard", shortLabel: "Home" },
  { id: "resources", label: "Resources", shortLabel: "Links" },
  { id: "summary", label: "AI Summary", shortLabel: "Summary" },
  { id: "related", label: "Related Topics", shortLabel: "Related" },
  { id: "study-plan", label: "Study Plan", shortLabel: "Plan" },
  { id: "memory", label: "Continue Learning", shortLabel: "Memory" },
];

const initialState = {
  topic: "",
  learning_level: "beginner",
  resources: [],
  summary: "",
  key_points: [],
  related_topics: [],
  recent_searches: [],
  continue_learning: [],
  source_status: "",
  llm_status: "",
  memory_status: "",
  warning: "",
};

function App() {
  const [topic, setTopic] = useState("");
  const [learningLevel, setLearningLevel] = useState("beginner");
  const [activeView, setActiveView] = useState("dashboard");
  const [data, setData] = useState(initialState);
  const [isLoading, setIsLoading] = useState(false);
  const [isPlanLoading, setIsPlanLoading] = useState(false);
  const [error, setError] = useState("");
  const [studyPlanError, setStudyPlanError] = useState("");
  const [chatError, setChatError] = useState("");
  const [memoryActionError, setMemoryActionError] = useState("");
  const [isMemoryActionLoading, setIsMemoryActionLoading] = useState(false);
  const [isMemoryExporting, setIsMemoryExporting] = useState(false);
  const [renamingTopic, setRenamingTopic] = useState("");
  const [renameDraft, setRenameDraft] = useState("");
  const [isChatLoading, setIsChatLoading] = useState(false);
  const [chatInput, setChatInput] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [planDuration, setPlanDuration] = useState(7);
  const [studyPlanData, setStudyPlanData] = useState({
    topic: "",
    learning_level: "beginner",
    duration_days: 7,
    study_plan: [],
    llm_status: "",
    source_status: "",
    warning: null,
  });

  function syncMemoryState(memoryPayload) {
    if (!memoryPayload) {
      return;
    }
    setData((currentData) => ({
      ...currentData,
      recent_searches: memoryPayload.recent_searches || currentData.recent_searches,
      continue_learning: memoryPayload.continue_learning || currentData.continue_learning,
      memory_status: memoryPayload.memory_status || currentData.memory_status,
    }));
  }

  async function runSearch(nextTopic) {
    const cleanedTopic = nextTopic.trim();
    if (!cleanedTopic) {
      setError("Please enter a topic to start your study path.");
      return;
    }
    const isSameTopic =
      cleanedTopic.toLowerCase() === (data.topic || "").trim().toLowerCase();

    setIsLoading(true);
    setError("");
    setStudyPlanError("");
    setChatError("");
    setMemoryActionError("");
    setRenamingTopic("");
    setRenameDraft("");
    setTopic(cleanedTopic);
    setActiveView("dashboard");

    try {
      const result = await searchTopic(cleanedTopic, learningLevel);
      setData(result);
      setLearningLevel(result.learning_level || learningLevel);
      const savedPlan = result.saved_study_plan;
      if (!isSameTopic && savedPlan?.topic && Array.isArray(savedPlan.study_plan) && savedPlan.study_plan.length) {
        setPlanDuration(savedPlan.duration_days || 7);
        setStudyPlanData({
          topic: savedPlan.topic,
          learning_level: savedPlan.learning_level || result.learning_level || "beginner",
          duration_days: savedPlan.duration_days || 7,
          study_plan: savedPlan.study_plan || [],
          llm_status: savedPlan.llm_status || "",
          source_status: savedPlan.source_status || "",
          warning: savedPlan.warning || null,
        });
      } else {
        setStudyPlanData((currentPlan) =>
          isSameTopic
            ? currentPlan
            : {
                topic: "",
                learning_level: "beginner",
                duration_days: 7,
                study_plan: [],
                llm_status: "",
                source_status: "",
                warning: null,
              },
        );
      }
      if (!isSameTopic && Array.isArray(result.chat_history)) {
        setChatMessages(result.chat_history.slice(-12));
      } else {
        setChatMessages((currentMessages) => (isSameTopic ? currentMessages : []));
      }
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    let isMounted = true;

    async function loadHistory() {
      try {
        const history = await fetchHistory();
        if (!isMounted) {
          return;
        }

        setData((currentData) => ({
          ...currentData,
          recent_searches: history.recent_searches || [],
          continue_learning: history.continue_learning || [],
          memory_status: history.memory_status || currentData.memory_status,
          warning: currentData.warning || history.warning || "",
        }));
      } catch {
        // Keep the landing experience resilient if history loading is unavailable.
      }
    }

    loadHistory();

    return () => {
      isMounted = false;
    };
  }, []);

  async function handleSearch(event) {
    event.preventDefault();
    await runSearch(topic);
  }

  function renderSkeletonLines(count, className = "skeleton-line") {
    return Array.from({ length: count }, (_, index) => (
      <span key={`${className}-${index}`} className={className} />
    ));
  }

  const hasSearched = Boolean(data.topic);
  const displayedTopic = data.topic || topic || "Ready for a new topic";
  const resourceStatus =
    data.source_status === "live"
      ? "Live web sources"
      : hasSearched
        ? "Fallback resources"
        : "Sources standby";
  const llmProviderBadgeText =
    data.llm_status === "live"
      ? "LLM: Gemini"
      : data.llm_status === "live-openrouter"
        ? "LLM: OpenRouter (fallback)"
        : "LLM: Fallback";
  const llmProviderBadgeClass =
    data.llm_status === "live"
      ? "llm-provider-badge gemini"
      : data.llm_status === "live-openrouter"
        ? "llm-provider-badge openrouter"
        : "llm-provider-badge fallback";
  const memoryStatus =
    data.memory_status === "local-json" ? "Persistent memory" : "Memory standby";
  const memoryFreshnessLabel =
    data.served_from_memory && data.memory_freshness?.label
      ? `Cache freshness: ${data.memory_freshness.label}`
      : "";
  const currentLearningLevel = learningLevel;
  const lastGeneratedLevel = data.learning_level || learningLevel;

  function restoreSnapshot(savedItem) {
    const snapshot = savedItem?.snapshot;
    if (!snapshot || !snapshot.topic) {
      runSearch(savedItem?.topic || "");
      return;
    }

    setTopic(snapshot.topic);
    setLearningLevel(snapshot.learning_level || "beginner");
    setActiveView("dashboard");
    setError("");
    setStudyPlanError("");
    setChatError("");
    setData((currentData) => ({
      ...currentData,
      ...snapshot,
      recent_searches: currentData.recent_searches,
      continue_learning: currentData.continue_learning,
      memory_status: currentData.memory_status,
    }));

    const savedPlan = snapshot.saved_study_plan;
    if (savedPlan?.topic && Array.isArray(savedPlan.study_plan) && savedPlan.study_plan.length) {
      setPlanDuration(savedPlan.duration_days || 7);
      setStudyPlanData({
        topic: savedPlan.topic,
        learning_level: savedPlan.learning_level || snapshot.learning_level || "beginner",
        duration_days: savedPlan.duration_days || 7,
        study_plan: savedPlan.study_plan || [],
        llm_status: savedPlan.llm_status || "",
        source_status: savedPlan.source_status || "",
        warning: savedPlan.warning || null,
      });
    } else {
      setStudyPlanData({
        topic: "",
        learning_level: snapshot.learning_level || "beginner",
        duration_days: 7,
        study_plan: [],
        llm_status: "",
        source_status: "",
        warning: null,
      });
    }

    const savedChat = Array.isArray(snapshot.chat_history) ? snapshot.chat_history : [];
    setChatMessages(savedChat.slice(-12));
  }

  async function handleGenerateStudyPlan() {
    const currentTopic = data.topic || topic;
    const selectedLevel = learningLevel;

    if (!currentTopic.trim()) {
      setStudyPlanError("Search a topic first so we can generate a study plan.");
      return;
    }

    setIsPlanLoading(true);
    setStudyPlanError("");
    setChatError("");
    setActiveView("study-plan");

    try {
      const result = await generateStudyPlan(currentTopic, selectedLevel, planDuration);
      setStudyPlanData(result);
      syncMemoryState(result);
    } catch (planError) {
      setStudyPlanError(planError.message);
    } finally {
      setIsPlanLoading(false);
    }
  }

  async function handleTopicChat(event) {
    event.preventDefault();
    const currentTopic = data.topic || topic;
    const question = chatInput.trim();

    if (!currentTopic.trim()) {
      setChatError("Search a topic first before starting topic chat.");
      return;
    }
    if (!question) {
      setChatError("Ask a question to continue chatting with AI.");
      return;
    }

    const nextHistory = [...chatMessages, { role: "user", message: question }];
    setChatMessages(nextHistory);
    setChatInput("");
    setIsChatLoading(true);
    setChatError("");

    try {
      const result = await chatOnTopic(
        currentTopic,
        question,
        learningLevel,
        chatMessages,
        {
          summary: data.summary,
          key_points: data.key_points,
          related_topics: data.related_topics,
          resources: data.resources,
          saved_study_plan:
            studyPlanData.topic === currentTopic && studyPlanData.study_plan.length
              ? studyPlanData
              : {},
        },
      );
      setChatMessages(
        Array.isArray(result.chat_history) && result.chat_history.length
          ? result.chat_history
          : [...nextHistory, { role: "assistant", message: result.reply }],
      );
      syncMemoryState(result);
    } catch (requestError) {
      setChatError(requestError.message);
    } finally {
      setIsChatLoading(false);
    }
  }

  function startRenameTopic(topicName, currentSnapshotTopic) {
    setMemoryActionError("");
    setRenamingTopic(topicName);
    setRenameDraft(currentSnapshotTopic || topicName);
  }

  function cancelRenameTopic() {
    setRenamingTopic("");
    setRenameDraft("");
    setMemoryActionError("");
  }

  async function handleClearTopicChat(topicName) {
    setMemoryActionError("");
    setIsMemoryActionLoading(true);
    try {
      const result = await clearChatForTopic(topicName);
      syncMemoryState(result);
      if ((data.topic || topic).trim().toLowerCase() === topicName.trim().toLowerCase()) {
        setChatMessages([]);
      }
    } catch (requestError) {
      setMemoryActionError(requestError.message);
    } finally {
      setIsMemoryActionLoading(false);
    }
  }

  async function handleRenameTopic(oldTopic) {
    const nextTopic = renameDraft.trim();
    if (!nextTopic) {
      setMemoryActionError("Enter a valid topic name.");
      return;
    }

    setMemoryActionError("");
    setIsMemoryActionLoading(true);
    try {
      const result = await renameSavedTopic(oldTopic, nextTopic);
      syncMemoryState(result);
      const activeTopic = (data.topic || topic).trim().toLowerCase();
      if (activeTopic === oldTopic.trim().toLowerCase()) {
        setTopic(nextTopic);
        setData((currentData) => ({
          ...currentData,
          topic: nextTopic,
        }));
        setStudyPlanData((currentPlan) =>
          currentPlan.topic.trim().toLowerCase() === oldTopic.trim().toLowerCase()
            ? {
                ...currentPlan,
                topic: nextTopic,
              }
            : currentPlan,
        );
      }
      setRenamingTopic("");
      setRenameDraft("");
    } catch (requestError) {
      setMemoryActionError(requestError.message);
    } finally {
      setIsMemoryActionLoading(false);
    }
  }

  async function handleDeleteTopic(topicName) {
    setMemoryActionError("");
    setIsMemoryActionLoading(true);
    try {
      const result = await deleteSavedTopic(topicName);
      syncMemoryState(result);
      const activeTopic = (data.topic || topic).trim().toLowerCase();
      if (activeTopic === topicName.trim().toLowerCase()) {
        setTopic("");
        setData((currentData) => ({ ...initialState, ...result }));
        setStudyPlanData({
          topic: "",
          learning_level: "beginner",
          duration_days: 7,
          study_plan: [],
          llm_status: "",
          source_status: "",
          warning: null,
        });
        setChatMessages([]);
      }
    } catch (requestError) {
      setMemoryActionError(requestError.message);
    } finally {
      setIsMemoryActionLoading(false);
    }
  }

  async function handleClearAllMemory() {
    setMemoryActionError("");
    setIsMemoryActionLoading(true);
    try {
      const result = await clearAllMemory();
      syncMemoryState(result);
      setTopic("");
      setData((currentData) => ({
        ...initialState,
        memory_status: result.memory_status || currentData.memory_status,
        recent_searches: result.recent_searches || [],
        continue_learning: result.continue_learning || [],
      }));
      setStudyPlanData({
        topic: "",
        learning_level: "beginner",
        duration_days: 7,
        study_plan: [],
        llm_status: "",
        source_status: "",
        warning: null,
      });
      setChatMessages([]);
      setRenamingTopic("");
      setRenameDraft("");
    } catch (requestError) {
      setMemoryActionError(requestError.message);
    } finally {
      setIsMemoryActionLoading(false);
    }
  }

  async function handleExportMemory() {
    setMemoryActionError("");
    setIsMemoryExporting(true);
    try {
      const payload = await exportMemory();
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `edudiscover-memory-${Date.now()}.json`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setMemoryActionError(requestError.message);
    } finally {
      setIsMemoryExporting(false);
    }
  }

  const overviewCards = useMemo(
    () => [
      {
        id: "resources",
        eyebrow: "Resources",
        title: `${data.resources.length || 0} learning links ready`,
        description: hasSearched
          ? "Open the strongest sources first and compare their angles."
          : "Search a topic to pull curated reading links into the workspace.",
      },
      {
        id: "summary",
        eyebrow: "AI Summary",
        title: data.summary ? "Your study brief is ready" : "Summary waiting for a topic",
        description: data.summary
          ? data.summary
          : "Gemini will turn fetched sources into a concise learning brief.",
      },
      {
        id: "related",
        eyebrow: "Related Topics",
        title: `${data.related_topics.length || 0} next-step ideas`,
        description: data.related_topics.length
          ? data.related_topics.slice(0, 3).join(" | ")
          : "We will suggest useful follow-up concepts after the first search.",
      },
      {
        id: "memory",
        eyebrow: "Continue Learning",
        title: `${data.continue_learning.length || data.recent_searches.length || 0} remembered topics`,
        description:
          data.continue_learning[0]?.topic ||
          data.recent_searches[0] ||
          "Your search memory becomes a quick-return study rail.",
      },
      {
        id: "study-plan",
        eyebrow: "Study Plan",
        title: studyPlanData.study_plan.length
          ? `${studyPlanData.study_plan.length}-day plan ready`
          : "Generate a guided learning path",
        description: studyPlanData.study_plan.length
          ? `Built for ${studyPlanData.learning_level} level over ${studyPlanData.duration_days} days.`
          : "Turn the current topic into a structured multi-day roadmap.",
      },
    ],
    [
      data.continue_learning,
      data.recent_searches,
      data.related_topics,
      data.resources.length,
      data.summary,
      hasSearched,
      studyPlanData.duration_days,
      studyPlanData.learning_level,
      studyPlanData.study_plan.length,
    ],
  );

  function renderEmptyState(title, copy) {
    return (
      <div className="empty-state">
        <strong>{title}</strong>
        <p>{copy}</p>
      </div>
    );
  }

  function renderResourceContent() {
    if (isLoading) {
      return (
        <div className="resource-stack" aria-hidden="true">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={`resource-skeleton-${index}`} className="resource-card skeleton-card">
              <div className="resource-index ghost-box" />
              <div className="resource-body">
                {renderSkeletonLines(1)}
                {renderSkeletonLines(2, "skeleton-line short")}
              </div>
            </div>
          ))}
        </div>
      );
    }

    if (data.resources.length) {
      return (
        <ul className="resource-stack">
          {data.resources.map((resource, index) => (
            <li key={resource.url} className="resource-card">
              <div className="resource-index">0{index + 1}</div>
              <div className="resource-body">
                <a href={resource.url} target="_blank" rel="noreferrer">
                  {resource.title}
                </a>
                <p className="resource-description">
                  {resource.description || "Open this resource to explore the topic in more depth."}
                </p>
              </div>
            </li>
          ))}
        </ul>
      );
    }

    if (error) {
      return renderEmptyState(
        "Resources are unavailable right now.",
        "Try again after checking your backend keys or network access.",
      );
    }

    if (hasSearched) {
      return renderEmptyState(
        "No matching resources were surfaced.",
        "Try a broader topic or a different phrasing to pull stronger study material.",
      );
    }

    return renderEmptyState(
      "Your curated reading list will appear here.",
      'Try a starter topic like "Machine Learning Basics" or "Federated Learning".',
    );
  }

  function renderSummaryContent() {
    if (isLoading) {
      return (
        <div className="summary-skeleton" aria-hidden="true">
          {renderSkeletonLines(3)}
          <div className="bullet-skeleton">{renderSkeletonLines(4, "skeleton-line short")}</div>
        </div>
      );
    }

    if (data.summary) {
      return (
        <>
          <p className="summary-copy">{data.summary}</p>
          {data.key_points.length ? (
            <ul className="summary-list">
              {data.key_points.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          ) : null}

          <section className="topic-chat-panel">
            <div className="topic-chat-head">
              <strong>Topic Chat</strong>
              <span>Continue asking on {data.topic || topic || "this topic"}</span>
            </div>

            <div className="topic-chat-thread">
              {chatMessages.length ? (
                chatMessages.map((message, index) => (
                  <article
                    key={`${message.role}-${index}`}
                    className={`chat-bubble ${message.role === "user" ? "user" : "assistant"}`}
                  >
                    <p>{message.message}</p>
                  </article>
                ))
              ) : (
                <p className="chat-empty-copy">
                  Ask a follow-up and we will continue the discussion using your current topic summary.
                </p>
              )}

              {isChatLoading ? (
                <article className="chat-bubble assistant skeleton-card" aria-hidden="true">
                  {renderSkeletonLines(2)}
                </article>
              ) : null}
            </div>

            {chatError ? (
              <div className="message-banner error-banner chat-error-banner">
                <strong>Chat request failed.</strong>
                <p>{chatError}</p>
              </div>
            ) : null}

            <form className="topic-chat-form" onSubmit={handleTopicChat}>
              <input
                type="text"
                value={chatInput}
                onChange={(event) => setChatInput(event.target.value)}
                placeholder="Ask a follow-up question about this topic"
                aria-label="Ask a follow-up question"
                disabled={isChatLoading}
              />
              <button type="submit" disabled={isChatLoading}>
                {isChatLoading ? "Thinking..." : "Ask AI"}
              </button>
            </form>
          </section>
        </>
      );
    }

    if (error) {
      return renderEmptyState(
        "Summary is temporarily unavailable.",
        "Once search succeeds, the AI-generated overview will show up here.",
      );
    }

    return renderEmptyState(
      "Your study brief will appear here.",
      "We will distill the fetched sources into a short explanation and sharp key points.",
    );
  }

  function renderRelatedContent() {
    if (isLoading) {
      return (
        <div className="topic-cluster" aria-hidden="true">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={`related-skeleton-${index}`} className="topic-pill skeleton-card">
              {renderSkeletonLines(1)}
            </div>
          ))}
        </div>
      );
    }

    if (data.related_topics.length) {
      return (
        <div className="topic-cluster">
          {data.related_topics.map((relatedTopic) => (
            <button
              type="button"
              key={relatedTopic}
              className="topic-pill"
              onClick={() => runSearch(relatedTopic)}
            >
              {relatedTopic}
            </button>
          ))}
        </div>
      );
    }

    if (error) {
      return renderEmptyState(
        "Related topics are paused.",
        "Run a successful search and the next-step topics will appear here.",
      );
    }

    return renderEmptyState(
      "Suggested follow-up concepts will appear here.",
      "These are meant to keep the learning journey moving after the first search.",
    );
  }

      function renderMemoryContent() {
    if (isLoading && !data.continue_learning.length) {
      return (
        <div className="learning-cards" aria-hidden="true">
          {Array.from({ length: 3 }, (_, index) => (
            <div key={`history-skeleton-${index}`} className="learning-card skeleton-card">
              {renderSkeletonLines(1)}
              {renderSkeletonLines(1, "skeleton-line short")}
            </div>
          ))}
        </div>
      );
    }

    if (data.continue_learning.length) {
      return (
        <div className="learning-cards">
          <section className="memory-controls-panel">
            <p className="memory-controls-title">Memory Controls</p>
            <div className="memory-controls-actions">
              <button
                type="button"
                className="memory-action-button"
                onClick={handleExportMemory}
                disabled={isMemoryExporting || isMemoryActionLoading}
              >
                {isMemoryExporting ? "Exporting..." : "Export JSON"}
              </button>
              <button
                type="button"
                className="memory-action-button danger"
                onClick={handleClearAllMemory}
                disabled={isMemoryActionLoading || isMemoryExporting}
              >
                Clear All Memory
              </button>
            </div>
          </section>

          {memoryActionError ? (
            <div className="message-banner error-banner">
              <strong>Memory action failed.</strong>
              <p>{memoryActionError}</p>
            </div>
          ) : null}

          {data.continue_learning.map((item) => {
            const snapshotTopic = item?.snapshot?.topic || item.topic;
            const isRenaming = renamingTopic === item.topic;

            return (
              <article key={item.topic} className="learning-card">
                <button
                  type="button"
                  className="learning-restore-button"
                  onClick={() => restoreSnapshot(item)}
                >
                  <strong>{item.topic}</strong>
                  <span>
                    {item.reason}
                    {item.has_study_plan ? " | Study plan saved" : ""}
                  </span>
                </button>

                {isRenaming ? (
                  <div className="memory-rename-row">
                    <input
                      type="text"
                      value={renameDraft}
                      onChange={(event) => setRenameDraft(event.target.value)}
                      aria-label={`Rename topic ${item.topic}`}
                      disabled={isMemoryActionLoading}
                    />
                    <button
                      type="button"
                      className="memory-action-button"
                      onClick={() => handleRenameTopic(item.topic)}
                      disabled={isMemoryActionLoading}
                    >
                      Save
                    </button>
                    <button
                      type="button"
                      className="memory-action-button subtle"
                      onClick={cancelRenameTopic}
                      disabled={isMemoryActionLoading}
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <div className="memory-actions-row">
                    <button
                      type="button"
                      className="memory-action-button subtle"
                      onClick={() => startRenameTopic(item.topic, snapshotTopic)}
                      disabled={isMemoryActionLoading}
                    >
                      Rename
                    </button>
                    <button
                      type="button"
                      className="memory-action-button subtle"
                      onClick={() => handleClearTopicChat(item.topic)}
                      disabled={isMemoryActionLoading}
                    >
                      Clear Chat
                    </button>
                    <button
                      type="button"
                      className="memory-action-button danger"
                      onClick={() => handleDeleteTopic(item.topic)}
                      disabled={isMemoryActionLoading}
                    >
                      Delete Topic
                    </button>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      );
    }

    if (data.recent_searches.length) {
      return (
        <div className="learning-cards">
          <section className="memory-controls-panel">
            <p className="memory-controls-title">Memory Controls</p>
            <div className="memory-controls-actions">
              <button
                type="button"
                className="memory-action-button"
                onClick={handleExportMemory}
                disabled={isMemoryExporting || isMemoryActionLoading}
              >
                {isMemoryExporting ? "Exporting..." : "Export JSON"}
              </button>
              <button
                type="button"
                className="memory-action-button danger"
                onClick={handleClearAllMemory}
                disabled={isMemoryActionLoading || isMemoryExporting}
              >
                Clear All Memory
              </button>
            </div>
          </section>
          <div className="topic-cluster">
            {data.recent_searches.map((recentSearch) => (
              <button
                type="button"
                key={recentSearch}
                className="topic-pill"
                onClick={() => runSearch(recentSearch)}
              >
                {recentSearch}
              </button>
            ))}
          </div>
        </div>
      );
    }

    return renderEmptyState(
      "Your study trail is empty.",
      "After a few searches, this area will become your quickest way back in.",
    );
  }
  function renderStudyPlanContent() {
    const hasPlan =
      studyPlanData.topic === (data.topic || topic) &&
      studyPlanData.learning_level === learningLevel &&
      studyPlanData.duration_days === planDuration &&
      studyPlanData.study_plan.length > 0;

    return (
      <div className="study-plan-stack">
        <div className="study-plan-controls">
          <div className="duration-selector">
            {[3, 7, 14].map((days) => (
              <button
                type="button"
                key={days}
                className={`duration-chip${planDuration === days ? " active" : ""}`}
                onClick={() => setPlanDuration(days)}
              >
                {days} days
              </button>
            ))}
          </div>

          <button
            type="button"
            className="plan-generate-button"
            onClick={handleGenerateStudyPlan}
            disabled={isPlanLoading}
          >
            {isPlanLoading ? "Building plan..." : "Generate Study Plan"}
          </button>
        </div>

        {studyPlanError ? (
          <div className="message-banner error-banner">
            <strong>Study plan could not be generated.</strong>
            <p>{studyPlanError}</p>
          </div>
        ) : null}

        {studyPlanData.warning && !studyPlanError ? (
          <div className="message-banner info-banner">
            <strong>Study plan is using fallback mode.</strong>
            <p>{studyPlanData.warning}</p>
          </div>
        ) : null}

        {isPlanLoading ? (
          <div className="plan-grid" aria-hidden="true">
            {Array.from({ length: planDuration }, (_, index) => (
              <div key={`plan-skeleton-${index}`} className="plan-card skeleton-card">
                {renderSkeletonLines(1)}
                {renderSkeletonLines(1, "skeleton-line short")}
                {renderSkeletonLines(3)}
              </div>
            ))}
          </div>
        ) : hasPlan ? (
          <div className="plan-grid">
            {studyPlanData.study_plan.map((day) => (
              <article key={`${day.day}-${day.title}`} className="plan-card">
                <div className="plan-card-head">
                  <span className="plan-day">Day {day.day}</span>
                  <strong>{day.title}</strong>
                </div>
                <p className="plan-focus">{day.focus}</p>
                <ul className="plan-task-list">
                  {day.tasks.map((task) => (
                    <li key={task}>{task}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        ) : (
          renderEmptyState(
            "No study plan generated yet.",
            "Pick a duration and generate a roadmap for the current topic at the selected learning level.",
          )
        )}
      </div>
    );
  }

  function renderDashboardView() {
    return (
      <div className="view-stack">
        <section className="workspace-topbar dashboard-searchbar">
          <div className="topbar-copy">
            <p className="topbar-label">Current topic</p>
            <h2>{displayedTopic}</h2>
          </div>

          <form className="workspace-search" onSubmit={handleSearch}>
            <input
              type="text"
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
              placeholder="Search a topic, concept, or chapter"
              aria-label="Enter topic"
            />
            <button type="submit" disabled={isLoading}>
              {isLoading ? "Searching..." : "Search"}
            </button>
          </form>
        </section>

        <div className="suggestion-strip dashboard-suggestions">
          {suggestionTopics.map((suggestion) => (
            <button
              type="button"
              key={suggestion}
              className="suggestion-pill"
              onClick={() => runSearch(suggestion)}
            >
              {suggestion}
            </button>
          ))}
        </div>

        <section className="hero-panel">
          <div className="hero-panel-copy">
            <p className="hero-eyebrow">AI Study Discovery Studio</p>
            <h1>Switch between discovery, compression, and memory without losing flow.</h1>
            <p className="hero-body">
              This workspace is built so students can search once, explore the best links,
              understand the topic quickly, and then continue learning from where they left off.
            </p>
          </div>

          <div className="hero-metrics">
            <div className="metric-card">
              <span className="metric-value level-text">{currentLearningLevel}</span>
              <span className="metric-label">Selected learning level</span>
            </div>
            <div className="metric-card">
              <span className="metric-value level-text">{lastGeneratedLevel}</span>
              <span className="metric-label">Last generated level</span>
            </div>
            <div className="metric-card">
              <span className="metric-value">{data.resources.length || 0}</span>
              <span className="metric-label">Resources surfaced</span>
            </div>
          </div>
        </section>

        <section className="panel-surface level-panel">
          <div className="section-head">
            <div>
              <p className="section-kicker">Learning Level</p>
              <h2>Choose how deep the explanation should go</h2>
            </div>
            <span className="section-badge">Adaptive summaries</span>
          </div>

          <div className="level-selector">
            {learningLevels.map((level) => (
              <button
                type="button"
                key={level}
                className={`level-chip${currentLearningLevel === level ? " active" : ""}`}
                onClick={() => setLearningLevel(level)}
              >
                <strong>{level}</strong>
                <span>
                  {level === "beginner"
                    ? "Analogy-first explanations with clear definitions."
                    : level === "intermediate"
                      ? "Workflow-driven explanations with key terminology."
                      : "Tradeoffs, edge cases, and deeper follow-up topics."}
                </span>
              </button>
            ))}
          </div>
        </section>

        <section className="dashboard-grid">
          {overviewCards.map((card) => (
            <button
              type="button"
              key={card.id}
              className="dashboard-card"
              onClick={() => setActiveView(card.id)}
            >
              <p className="card-eyebrow">{card.eyebrow}</p>
              <h3>{card.title}</h3>
              <p>{card.description}</p>
              <span className="card-link">Open panel</span>
            </button>
          ))}
        </section>
      </div>
    );
  }

  function renderActiveView() {
    switch (activeView) {
      case "resources":
        return (
          <section className="panel-surface view-panel">
            <div className="section-head">
              <div>
                <p className="section-kicker">Resources</p>
                <h2>Best places to open first</h2>
              </div>
              <span className="section-badge">{data.resources.length || 0} links</span>
            </div>
            {renderResourceContent()}
          </section>
        );
      case "summary":
        return (
          <section className="panel-surface view-panel feature-panel">
            <div className="section-head">
              <div>
                <p className="section-kicker">AI Summary</p>
                <h2>Fast understanding layer</h2>
              </div>
              <div className="section-badge-group">
                <span className={`section-badge ${llmProviderBadgeClass}`}>{llmProviderBadgeText}</span>
                <span className="section-badge">Study brief</span>
              </div>
            </div>
            {renderSummaryContent()}
          </section>
        );
      case "related":
        return (
          <section className="panel-surface view-panel">
            <div className="section-head">
              <div>
                <p className="section-kicker">Related Topics</p>
                <h2>Where to go next</h2>
              </div>
              <span className="section-badge">Jump in</span>
            </div>
            {renderRelatedContent()}
          </section>
        );
      case "study-plan":
        return (
          <section className="panel-surface view-panel feature-panel">
            <div className="section-head">
              <div>
                <p className="section-kicker">Study Plan</p>
                <h2>Build a guided learning roadmap</h2>
              </div>
              <span className="section-badge">{planDuration} day plan</span>
            </div>
            {renderStudyPlanContent()}
          </section>
        );
      case "memory":
        return (
          <section className="panel-surface view-panel">
            <div className="section-head">
              <div>
                <p className="section-kicker">Continue Learning</p>
                <h2>Your active study trail</h2>
              </div>
              <span className="section-badge">Persistent memory</span>
            </div>
            {renderMemoryContent()}
          </section>
        );
      case "dashboard":
      default:
        return renderDashboardView();
    }
  }

  return (
    <main className="workspace-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <p className="brand-mark">EduDiscover AI</p>
          <h2>Learning workspace</h2>
          <p>Search once, then move through focused panels instead of one long page.</p>
        </div>

        <nav className="sidebar-nav" aria-label="Workspace navigation">
          {navItems.map((item) => (
            <button
              type="button"
              key={item.id}
              className={`nav-item${activeView === item.id ? " active" : ""}`}
              onClick={() => setActiveView(item.id)}
            >
              <span className="nav-label">{item.label}</span>
              <span className="nav-short">{item.shortLabel}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="status-pill">{resourceStatus}</span>
          <span className={`status-pill ${llmProviderBadgeClass}`}>{llmProviderBadgeText}</span>
          <span className="status-pill">{memoryStatus}</span>
        </div>
      </aside>

      <section className="workspace-main">
        {error ? (
          <div className="message-banner error-banner">
            <strong>Search could not complete.</strong>
            <p>{error}</p>
          </div>
        ) : null}

        {!error && data.warning ? (
          <div className="message-banner info-banner">
            <strong>{data.source_status === "memory-cache" ? "Served from memory cache." : "Running with fallback services."}</strong>
            <p>{data.warning}</p>
          </div>
        ) : null}

        {memoryFreshnessLabel ? (
          <div className="message-banner cache-banner">
            <strong>Cached response freshness</strong>
            <p>{memoryFreshnessLabel}</p>
          </div>
        ) : null}

        {renderActiveView()}
      </section>
    </main>
  );
}

export default App;


