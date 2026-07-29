"use client";

import React, { useState, useEffect } from "react";

const API_BASE = "http://localhost:8000/api";

// ==========================================
// TYPESCRIPT INTERFACES
// ==========================================

interface StoryBible {
  id: number;
  project_id: number;
  title: string;
  core_theme: string;
  genre: string;
  central_message: string;
  emotional_tone: string;
  style: string;
  target_audience: string;
  pov: string;
  overall_setting: string;
  story_summary: string;
}

interface Character {
  id: number;
  project_id: number;
  name: string;
  original_name: string | null;
  age: number;
  gender: string;
  role: string;
  appearance: string;
  occupation: string;
  personality: string;
  strengths: string;
  weaknesses: string;
  background: string;
  trauma: string;
  secrets: string;
  motivations: string;
  internal_conflict: string;
  external_goal: string;
  internal_goal: string;
  character_arc: string;
  speech_style: string;
}

interface Relationship {
  id: number;
  project_id: number;
  char_a_name: string;
  char_b_name: string;
  relationship_type: string;
  intimacy_level: number;
  current_emotions: string;
  dynamic_details: string;
}

interface TimelineEvent {
  id: number;
  project_id: number;
  day_time: string;
  location: string;
  description: string;
  characters_involved: string;
}

interface EmotionalArc {
  id: number;
  project_id: number;
  character_name: string;
  arc_progression: string;
}

interface GlobalState {
  time: string;
  weather: string;
  location: string;
  atmosphere: string;
}

interface CharacterStateDetail {
  location: string;
  clothing: string;
  accessories: string;
  props: string;
  physical_condition: string;
  emotional_state: string;
  current_goal: string;
  current_knowledge: string[];
}

interface RelationshipStateDetail {
  char_a_name: string;
  char_b_name: string;
  relationship_type: string;
  intimacy_level: number;
  current_emotions: string;
  dynamic_details: string;
}

interface ObjectStateDetail {
  object_name: string;
  status: string;
  owner: string;
  location: string;
}

interface StoryState {
  global_state: GlobalState;
  character_states: Record<string, CharacterStateDetail>;
  relationship_states: RelationshipStateDetail[];
  object_states: ObjectStateDetail[];
}

interface CharacterEmotionProgress {
  character_name: string;
  emotion_before: string;
  trigger: string;
  reaction: string;
  emotion_after: string;
}

interface InnerThought {
  character_name: string;
  thought: string;
}

interface HighlightDialogue {
  character_name: string;
  dialogue: string;
}

interface Scene {
  id: number;
  chapter_id: number;
  scene_number: number;
  scene_type: string;
  characters: string[];
  setting: GlobalState;
  purpose: string;
  audience_takeaway: string;
  events: string[];
  character_emotions: CharacterEmotionProgress[];
  inner_thoughts: InnerThought[];
  highlight_dialogues: HighlightDialogue[];
  micro_events: string[];
  visual_highlight: string;
  ending_emotion: string;
  transition_hook: string;
  result: string;
  is_locked: boolean;
  story_state_before: StoryState;
  story_state_after: StoryState;
  continuity_check: string[];
}

interface Chapter {
  id: number;
  project_id: number;
  chapter_number: number;
  title: string;
  target_words: number;
  raw_content: string;
  objective: string;
  summary: string;
  character_development: string;
  chapter_hook: string;
  is_locked: boolean;
  initial_story_state: StoryState;
  final_story_state: StoryState;
  scenes: Scene[];
}

interface Project {
  id: number;
  name: string;
  raw_outline: string | null;
  created_at: string;
  story_bible: StoryBible | null;
  characters: Character[];
  relationships: Relationship[];
  timeline_events: TimelineEvent[];
  emotional_arcs: EmotionalArc[];
  chapters: Chapter[];
}

interface ParsedChapter {
  chapter_number: number;
  target_words: number;
  raw_content: string;
}

interface ProgressStep {
  name: string;
  status: "pending" | "active" | "completed" | "error";
  message?: string;
}

export default function Dashboard() {
  // Navigation & Project selection states
  const [activeTab, setActiveTab] = useState<"outline" | "bible" | "detailed" | "export">("outline");
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<number | null>(null);
  const [projectData, setProjectData] = useState<Project | null>(null);
  
  // API Keys state (supports single key or comma-separated keys pool)
  const [customApiKeys, setCustomApiKeys] = useState("");
  const [selectedModel, setSelectedModel] = useState("gemini-2.5-flash");

  // Creation States
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectOutline, setNewProjectOutline] = useState("");
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [remakeJapanese, setRemakeJapanese] = useState(false);
  const [forceRegenerate, setForceRegenerate] = useState(false);

  // Parsing States
  const [rawOutline, setRawOutline] = useState("");
  const [parsedChapters, setParsedChapters] = useState<ParsedChapter[]>([]);
  
  // Generation / Pipeline status
  const [pipelineSteps, setPipelineSteps] = useState<ProgressStep[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);

  // Story Bible Edit States
  const [bibleOverviewTab, setBibleOverviewTab] = useState<"overview" | "characters" | "relationships" | "timeline" | "emotional">("overview");
  const [editedOverview, setEditedOverview] = useState<Partial<StoryBible>>({});
  
  // Chapter Navigation State in TAB 3
  const [activeChapterIndex, setActiveChapterIndex] = useState(0);
  const [expandedSceneId, setExpandedSceneId] = useState<number | null>(null);
  
  // Edit & Modal Buffers
  const [editingScene, setEditingScene] = useState<Scene | null>(null);
  const [editingChapter, setEditingChapter] = useState<Chapter | null>(null);
  const [regenerateInstructions, setRegenerateInstructions] = useState("");
  
  // Continuity Tracker
  const [continuityWarnings, setContinuityWarnings] = useState<string[]>([]);

  // ==========================================
  // API INTERACTION FUNCTIONS
  // ==========================================

  useEffect(() => {
    fetchProjects();
    const savedKeys = localStorage.getItem("gemini_api_keys") || "";
    setCustomApiKeys(savedKeys);
    const savedModel = localStorage.getItem("selected_gemini_model") || "gemini-2.5-flash";
    setSelectedModel(savedModel);
  }, []);

  const handleKeysChange = (val: string) => {
    setCustomApiKeys(val);
    localStorage.setItem("gemini_api_keys", val);
  };

  const handleModelChange = (val: string) => {
    setSelectedModel(val);
    localStorage.setItem("selected_gemini_model", val);
  };

  const getHeaders = () => {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (customApiKeys.trim()) {
      headers["X-Gemini-API-Keys"] = customApiKeys.trim();
    }
    return headers;
  };

  const fetchProjects = async () => {
    try {
      const res = await fetch(`${API_BASE}/projects`);
      if (res.ok) {
        const data = await res.json();
        setProjects(data);
        if (data.length > 0 && activeProjectId === null) {
          selectProject(data[0].id);
        }
      }
    } catch (err) {
      console.error("Failed to fetch projects:", err);
    }
  };

  const selectProject = async (id: number) => {
    setActiveProjectId(id);
    try {
      const res = await fetch(`${API_BASE}/projects/${id}`);
      if (res.ok) {
        const data = await res.json();
        setProjectData(data);
        setRawOutline(data.raw_outline || "");
        if (data.story_bible) {
          setEditedOverview(data.story_bible);
        }
        // Run continuity check on load
        checkContinuity(id);
      }
    } catch (err) {
      console.error("Failed to get project detail:", err);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;

    try {
      const res = await fetch(`${API_BASE}/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: newProjectName,
          raw_outline: newProjectOutline,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setProjects((prev) => [...prev, data]);
        selectProject(data.id);
        setShowCreateModal(false);
        setNewProjectName("");
        setNewProjectOutline("");
        setActiveTab("outline");
      }
    } catch (err) {
      console.error("Failed to create project:", err);
    }
  };

  const handleParseOutline = async () => {
    if (!rawOutline.trim()) return;
    try {
      const res = await fetch(`${API_BASE}/outline/parse`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_outline: rawOutline }),
      });
      if (res.ok) {
        const data = await res.json();
        setParsedChapters(data.chapters);
      } else {
        const err = await res.json();
        alert(`Parsing warning: ${err.detail}`);
      }
    } catch (err) {
      console.error("Failed to parse outline:", err);
    }
  };

  // Orchestrate pipeline execution step-by-step
  const handleGenerateStoryBiblePipeline = async (force: boolean = false) => {
    let projectId = activeProjectId;
    const shouldForce = force || forceRegenerate;
    
    if (!rawOutline.trim()) {
      alert("Please enter a raw outline first.");
      return;
    }

    setIsGenerating(true);
    setGenerationError(null);

    // Auto-create project if none is active
    if (!projectId) {
      try {
        const res = await fetch(`${API_BASE}/projects`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: "Manga Project (" + new Date().toLocaleDateString() + ")",
            raw_outline: rawOutline,
          }),
        });
        if (res.ok) {
          const newProj = await res.json();
          setProjects((prev) => [...prev, newProj]);
          setActiveProjectId(newProj.id);
          projectId = newProj.id;
          
          // Auto-parse chapters list
          const parsedRes = await fetch(`${API_BASE}/outline/parse`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ raw_outline: rawOutline }),
          });
          if (parsedRes.ok) {
            const parsedData = await parsedRes.json();
            setParsedChapters(parsedData.chapters);
          }
        } else {
          throw new Error("Failed to auto-create project.");
        }
      } catch (err: any) {
        setGenerationError("Failed to create project: " + err.message);
        setIsGenerating(false);
        return;
      }
    } else {
      // Save current raw outline to DB first
      try {
        await fetch(`${API_BASE}/projects/${projectId}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ raw_outline: rawOutline }),
        });
      } catch (e) {
        console.error("Failed to save outline before generating:", e);
      }
    }

    const updateStepStatus = (index: number, status: "pending" | "active" | "completed" | "error", message?: string) => {
      setPipelineSteps((prev) => {
        const copy = [...prev];
        copy[index] = { ...copy[index], status, message };
        return copy;
      });
    };

    try {
      // Fetch refreshed project data to make sure we have chapter database entries created
      let refRes = await fetch(`${API_BASE}/projects/${projectId}`);
      if (!refRes.ok) throw new Error("Failed to load project details.");
      let refData: Project = await refRes.json();
      setProjectData(refData);

      // Formulate steps dynamically based on database chapters
      const steps: ProgressStep[] = [
        { name: "Story Overview", status: "pending" },
        { name: "Character Bible", status: "pending" },
        { name: "Relationship Map", status: "pending" },
        { name: "Chronological Timeline", status: "pending" },
        { name: "Emotional Arc Graph", status: "pending" },
      ];
      
      const chaptersList = [...refData.chapters].sort((a, b) => a.chapter_number - b.chapter_number);
      for (let c of chaptersList) {
        steps.push({ name: `Generate Chapter ${c.chapter_number} Outline`, status: "pending" });
      }
      setPipelineSteps(steps);

      // Step 1: Overview
      if (refData.story_bible && !shouldForce) {
        updateStepStatus(0, "completed", "Existing (Skipped)");
      } else {
        updateStepStatus(0, "active");
        const sbRes = await fetch(`${API_BASE}/story-bible/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ project_id: projectId, model_name: selectedModel }),
        });
        if (!sbRes.ok) {
          updateStepStatus(0, "error");
          const errData = await sbRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Failed to generate Story Overview. Make sure API keys are valid.");
        }
        updateStepStatus(0, "completed");
        await selectProject(projectId!);
      }

      // Step 2: Characters
      if (refData.characters && refData.characters.length > 0 && !shouldForce) {
        updateStepStatus(1, "completed", "Existing (Skipped)");
      } else {
        updateStepStatus(1, "active");
        const charRes = await fetch(`${API_BASE}/characters/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ project_id: projectId, remake_japanese: remakeJapanese, model_name: selectedModel }),
        });
        if (!charRes.ok) {
          updateStepStatus(1, "error");
          const errData = await charRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Failed to generate Character Bible.");
        }
        updateStepStatus(1, "completed");
        await selectProject(projectId!);
      }

      // Step 3: Relationships
      if (refData.relationships && refData.relationships.length > 0 && !shouldForce) {
        updateStepStatus(2, "completed", "Existing (Skipped)");
      } else {
        updateStepStatus(2, "active");
        const relRes = await fetch(`${API_BASE}/relationships/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ project_id: projectId, model_name: selectedModel }),
        });
        if (!relRes.ok) {
          updateStepStatus(2, "error");
          const errData = await relRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Failed to generate Relationship Map.");
        }
        updateStepStatus(2, "completed");
        await selectProject(projectId!);
      }

      // Step 4: Timeline
      if (refData.timeline_events && refData.timeline_events.length > 0 && !shouldForce) {
        updateStepStatus(3, "completed", "Existing (Skipped)");
      } else {
        updateStepStatus(3, "active");
        const timeRes = await fetch(`${API_BASE}/timeline/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ project_id: projectId, model_name: selectedModel }),
        });
        if (!timeRes.ok) {
          updateStepStatus(3, "error");
          const errData = await timeRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Failed to generate Timeline.");
        }
        updateStepStatus(3, "completed");
        await selectProject(projectId!);
      }

      // Step 5: Emotional Arcs
      if (refData.emotional_arcs && refData.emotional_arcs.length > 0 && !shouldForce) {
        updateStepStatus(4, "completed", "Existing (Skipped)");
      } else {
        updateStepStatus(4, "active");
        const arcRes = await fetch(`${API_BASE}/emotional-arcs/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ project_id: projectId, model_name: selectedModel }),
        });
        if (!arcRes.ok) {
          updateStepStatus(4, "error");
          const errData = await arcRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Failed to generate Emotional Arcs.");
        }
        updateStepStatus(4, "completed");
        await selectProject(projectId!);
      }

      // Step 6+: Generate Chapters
      for (let i = 0; i < chaptersList.length; i++) {
        const chap = chaptersList[i];
        const stepIdx = 5 + i;
        updateStepStatus(stepIdx, "active");

        if (chap.is_locked) {
          updateStepStatus(stepIdx, "completed", "Locked (Skipped)");
          continue;
        }

        if (chap.title && chap.summary && !shouldForce) {
          updateStepStatus(stepIdx, "completed", "Existing (Skipped)");
          continue;
        }

        const chapGenRes = await fetch(`${API_BASE}/chapters/${chap.id}/generate`, {
          method: "POST",
          headers: getHeaders(),
          body: JSON.stringify({ model_name: selectedModel }),
        });
        if (!chapGenRes.ok) {
          updateStepStatus(stepIdx, "error");
          const errData = await chapGenRes.json().catch(() => ({}));
          throw new Error(errData.detail || `Failed to generate Chapter ${chap.chapter_number}`);
        }
        updateStepStatus(stepIdx, "completed");
        await selectProject(projectId!);
      }

      // Finish pipeline
      if (projectId) {
        await selectProject(projectId);
      }
      alert("Manga Detailed Outline Pipeline Completed Successfully!");
      setActiveTab("bible");
    } catch (err: any) {
      console.error(err);
      setGenerationError(err.message || "An unexpected error occurred during generation pipeline.");
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSaveStoryOverview = async () => {
    if (!projectData?.story_bible) return;
    try {
      const res = await fetch(`${API_BASE}/story-bible/generate`, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({ project_id: activeProjectId, model_name: selectedModel }),
      });
      if (res.ok) {
        alert("Story bible saved!");
        selectProject(activeProjectId!);
      }
    } catch (e) {
      console.error(e);
    }
  };

  // Toggle chapter lock
  const handleToggleChapterLock = async (chap: Chapter) => {
    try {
      const res = await fetch(`${API_BASE}/chapters/${chap.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_locked: !chap.is_locked }),
      });
      if (res.ok) {
        selectProject(activeProjectId!);
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Toggle scene lock
  const handleToggleSceneLock = async (scene: Scene) => {
    try {
      const res = await fetch(`${API_BASE}/scenes/${scene.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scene_number: scene.scene_number,
          scene_type: scene.scene_type,
          characters: scene.characters,
          setting: scene.setting,
          purpose: scene.purpose,
          audience_takeaway: scene.audience_takeaway,
          events: scene.events,
          character_emotions: scene.character_emotions,
          inner_thoughts: scene.inner_thoughts,
          highlight_dialogues: scene.highlight_dialogues,
          micro_events: scene.micro_events,
          visual_highlight: scene.visual_highlight,
          ending_emotion: scene.ending_emotion,
          transition_hook: scene.transition_hook,
          result: scene.result,
          is_locked: !scene.is_locked,
          story_state_before: scene.story_state_before,
          story_state_after: scene.story_state_after,
          continuity_check: scene.continuity_check
        }),
      });
      if (res.ok) {
        selectProject(activeProjectId!);
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Regenerate Chapter
  const handleRegenerateChapter = async (chapId: number) => {
    setIsGenerating(true);
    try {
      const res = await fetch(`${API_BASE}/chapters/${chapId}/generate`, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({ model_name: selectedModel }),
      });
      if (res.ok) {
        await selectProject(activeProjectId!);
        alert("Chapter outline regenerated successfully!");
      } else {
        const err = await res.json();
        alert(`Error: ${err.detail}`);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsGenerating(false);
    }
  };

  // Regenerate Scene
  const handleRegenerateScene = async (sceneId: number) => {
    if (!regenerateInstructions.trim()) {
      alert("Please enter revision instructions before regenerating.");
      return;
    }
    setIsGenerating(true);
    try {
      const res = await fetch(`${API_BASE}/scenes/${sceneId}/regenerate`, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({ instructions: regenerateInstructions, model_name: selectedModel }),
      });
      if (res.ok) {
        setRegenerateInstructions("");
        await selectProject(activeProjectId!);
        alert("Scene regenerated successfully!");
      } else {
        const err = await res.json();
        alert(`Error: ${err.detail}`);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsGenerating(false);
    }
  };

  // Edit Scene manual submit
  const handleSaveSceneEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingScene) return;

    try {
      const res = await fetch(`${API_BASE}/scenes/${editingScene.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scene_number: editingScene.scene_number,
          scene_type: editingScene.scene_type,
          characters: editingScene.characters,
          setting: editingScene.setting,
          purpose: editingScene.purpose,
          audience_takeaway: editingScene.audience_takeaway,
          events: editingScene.events,
          character_emotions: editingScene.character_emotions,
          inner_thoughts: editingScene.inner_thoughts,
          highlight_dialogues: editingScene.highlight_dialogues,
          micro_events: editingScene.micro_events,
          visual_highlight: editingScene.visual_highlight,
          ending_emotion: editingScene.ending_emotion,
          transition_hook: editingScene.transition_hook,
          result: editingScene.result,
          is_locked: editingScene.is_locked,
          story_state_before: editingScene.story_state_before,
          story_state_after: editingScene.story_state_after,
          continuity_check: editingScene.continuity_check
        }),
      });
      if (res.ok) {
        setEditingScene(null);
        selectProject(activeProjectId!);
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Edit Chapter manual submit
  const handleSaveChapterEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingChapter) return;

    try {
      const res = await fetch(`${API_BASE}/chapters/${editingChapter.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: editingChapter.title,
          target_words: editingChapter.target_words,
          objective: editingChapter.objective,
          summary: editingChapter.summary,
          character_development: editingChapter.character_development,
          chapter_hook: editingChapter.chapter_hook,
          initial_story_state: editingChapter.initial_story_state,
          final_story_state: editingChapter.final_story_state
        }),
      });
      if (res.ok) {
        setEditingChapter(null);
        selectProject(activeProjectId!);
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Continuity check
  const checkContinuity = async (id: number) => {
    try {
      const res = await fetch(`${API_BASE}/continuity/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: id }),
      });
      if (res.ok) {
        const data = await res.json();
        setContinuityWarnings(data.warnings || []);
      }
    } catch (e) {
      console.error(e);
    }
  };

  // Exports
  const handleExport = async (format: "json" | "markdown") => {
    if (!activeProjectId) return;
    try {
      const res = await fetch(`${API_BASE}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: activeProjectId, format: format }),
      });
      if (res.ok) {
        const data = await res.json();
        
        let blob;
        if (format === "json") {
          blob = new Blob([JSON.stringify(data.content, null, 2)], { type: "application/json" });
        } else {
          blob = new Blob([data.content], { type: "text/markdown" });
        }

        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = data.filename;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (e) {
      console.error(e);
    }
  };

  // ==========================================
  // RENDERS
  // ==========================================

  return (
    <div style={{ display: "flex", flexDirection: "column", minHeight: "100vh" }} suppressHydrationWarning>
      {/* HEADER SECTION */}
      <header className="glass-panel" style={{ margin: "1rem", padding: "1rem 2rem", display: "flex", justifyContent: "space-between", alignItems: "center", borderRadius: "12px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
          <span style={{ fontSize: "1.75rem" }}>⛩️</span>
          <div>
            <h1 style={{ fontSize: "1.25rem" }} className="gradient-text">MANGA OUTLINE GENERATOR</h1>
            <p style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>PHASE 1 - DETAILED NARRATIVE BUILDER</p>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
          
          {/* MULTI API KEY INPUT CONTAINER */}
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)", fontWeight: "600", whiteSpace: "nowrap" }}>🔑 GEMINI KEYS:</span>
            <input
              type="text"
              placeholder="API Key 1, API Key 2, ..."
              style={{ width: "240px", padding: "0.5rem", fontSize: "0.8rem", background: "rgba(10, 15, 30, 0.8)", border: "1px solid var(--border-color)", borderRadius: "8px", color: "#fff" }}
              value={customApiKeys}
              onChange={(e) => handleKeysChange(e.target.value)}
            />
          </div>

          {/* MODEL SELECTOR DROPDOWN */}
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)", fontWeight: "600", whiteSpace: "nowrap" }}>🤖 MODEL:</span>
            <select
              style={{ width: "150px", padding: "0.5rem", fontSize: "0.8rem", background: "rgba(10, 15, 30, 0.8)", border: "1px solid var(--border-color)", borderRadius: "8px", color: "#fff" }}
              value={selectedModel}
              onChange={(e) => handleModelChange(e.target.value)}
            >
              <option value="gemini-2.5-flash">Gemini 2.5 Flash</option>
              <option value="gemini-3.5-flash">Gemini 3.5 Flash</option>
              <option value="gemini-3.6-flash">Gemini 3.6 Flash</option>
            </select>
          </div>

          {projects.length > 0 && (
            <select
              style={{ width: "180px" }}
              value={activeProjectId || ""}
              onChange={(e) => selectProject(Number(e.target.value))}
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          )}

          <button className="btn btn-secondary" onClick={() => setShowCreateModal(true)}>
            ➕ New Project
          </button>
        </div>
      </header>

      {/* CORE CONTAINER */}
      <main style={{ flex: 1, padding: "0 1rem 2rem 1rem", display: "grid", gridTemplateColumns: isGenerating ? "320px 1fr" : "1fr", gap: "1.5rem" }}>
        
        {/* PIPELINE PROGRESS BAR */}
        {isGenerating && (
          <aside className="glass-panel" style={{ padding: "1.5rem", height: "fit-content" }}>
            <h3 style={{ marginBottom: "1rem", fontSize: "1rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>
              Generation Progress
            </h3>
            <div className="progress-list">
              {pipelineSteps.map((step, idx) => (
                <div key={idx} className="progress-item">
                  <span className={`progress-dot ${step.status}`}>
                    {step.status === "completed" && "✓"}
                    {step.status === "error" && "✗"}
                  </span>
                  <div>
                    <p style={{ fontWeight: step.status === "active" ? 600 : 400, color: step.status === "pending" ? "var(--text-muted)" : "var(--text-primary)" }}>
                      {step.name}
                    </p>
                    {step.message && <span style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>({step.message})</span>}
                  </div>
                </div>
              ))}
            </div>
            {generationError && (
              <div style={{ marginTop: "1rem", padding: "0.75rem", background: "rgba(239, 68, 68, 0.1)", border: "1px solid var(--danger)", borderRadius: "8px", color: "#fca5a5", fontSize: "0.8rem" }}>
                ⚠️ {generationError}
              </div>
            )}
          </aside>
        )}

        <section style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
          
          {/* TABS SELECTOR */}
          <div className="tab-container">
            <button className={`tab-btn ${activeTab === "outline" ? "active" : ""}`} onClick={() => setActiveTab("outline")}>
              📝 1. Input Outline
            </button>
            <button className={`tab-btn ${activeTab === "bible" ? "active" : ""}`} onClick={() => setActiveTab("bible")}>
              📖 2. Story Bible
            </button>
            <button className={`tab-btn ${activeTab === "detailed" ? "active" : ""}`} onClick={() => setActiveTab("detailed")}>
              📐 3. Detailed Outline
            </button>
            <button className={`tab-btn ${activeTab === "export" ? "active" : ""}`} onClick={() => setActiveTab("export")}>
              📥 4. Export & Download
            </button>
          </div>

          {/* ==========================================
              TAB 1: INPUT OUTLINE
              ========================================== */}
          {activeTab === "outline" && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 400px", gap: "1.5rem" }}>
              <div className="glass-panel" style={{ padding: "1.5rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
                <div>
                  <h2 style={{ fontSize: "1.25rem", marginBottom: "0.5rem" }}>Manga Raw Outline Input</h2>
                  <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                    Paste your raw manga chapter notes below. Use headers like <code># Chương 1</code> or <code>Chapter 2:</code>. Specify target words under each chapter if desired (e.g. <code>* mục tiêu: ~1500 từ</code>).
                  </p>
                </div>

                <textarea
                  style={{ flex: 1, minHeight: "450px" }}
                  placeholder="# Chương 1&#10;* mục tiêu: ~1500 từ&#10;nội dung: Nhân vật chính 32 tuổi..."
                  value={rawOutline}
                  onChange={(e) => setRawOutline(e.target.value)}
                />

                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                    <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", cursor: "pointer", margin: 0 }}>
                      <input
                        type="checkbox"
                        checked={remakeJapanese}
                        onChange={(e) => setRemakeJapanese(e.target.checked)}
                        style={{ width: "16px", height: "16px" }}
                      />
                      <span>Remake into modern Japanese names & pacing depth</span>
                    </label>
                    <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", cursor: "pointer", margin: 0 }}>
                      <input
                        type="checkbox"
                        checked={forceRegenerate}
                        onChange={(e) => setForceRegenerate(e.target.checked)}
                        style={{ width: "16px", height: "16px" }}
                      />
                      <span style={{ color: "#ffc107" }}>⚠️ Overwrite existing data (Tạo lại từ đầu)</span>
                    </label>
                  </div>

                  <div style={{ display: "flex", gap: "0.75rem" }}>
                    <button className="btn btn-secondary" onClick={handleParseOutline}>
                      🔍 Parse Chapters
                    </button>
                    <button className="btn btn-primary" onClick={() => handleGenerateStoryBiblePipeline()} disabled={isGenerating}>
                      ⚡ Generate Full Outlines
                    </button>
                  </div>
                </div>
              </div>

              {/* PARSED CHAPTERS LIST */}
              <div className="glass-panel" style={{ padding: "1.5rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
                <h3 style={{ fontSize: "1.1rem" }}>Parsed Chapters Summary</h3>
                <div style={{ overflowY: "auto", flex: 1, display: "flex", flexDirection: "column", gap: "0.75rem", maxHeight: "500px" }}>
                  {parsedChapters.length === 0 ? (
                    <div style={{ textAlign: "center", color: "var(--text-muted)", padding: "3rem 1rem" }}>
                      No chapters parsed yet. Enter outline details on the left and click "Parse Chapters".
                    </div>
                  ) : (
                    parsedChapters.map((chap, index) => (
                      <div key={index} className="glass-card" style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <span style={{ fontWeight: 700 }} className="gradient-text">Chapter {chap.chapter_number}</span>
                          <span className="badge badge-primary">{chap.target_words || 1500} words</span>
                        </div>
                        <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", overflow: "hidden", textOverflow: "ellipsis", display: "-webkit-box", WebkitLineClamp: 3, WebkitBoxOrient: "vertical" }}>
                          {chap.raw_content}
                        </p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {/* ==========================================
              TAB 2: STORY BIBLE
              ========================================== */}
          {activeTab === "bible" && (
            <div className="glass-panel" style={{ padding: "1.5rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "1rem" }}>
                <div>
                  <h2 style={{ fontSize: "1.25rem" }}>Story Bible</h2>
                  <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>Central details compiled by AI to ensure character consistency and plot coherence.</p>
                </div>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button className="btn btn-secondary" onClick={() => handleGenerateStoryBiblePipeline(true)}>
                    🔄 Full Regenerate
                  </button>
                  <button className="btn btn-primary" onClick={handleSaveStoryOverview}>
                    💾 Save Bible
                  </button>
                </div>
              </div>

              {/* Sub Navigation */}
              <div className="tab-container" style={{ marginBottom: "1.5rem" }}>
                <button className={`tab-btn ${bibleOverviewTab === "overview" ? "active" : ""}`} onClick={() => setBibleOverviewTab("overview")}>
                  🌐 Overview
                </button>
                <button className={`tab-btn ${bibleOverviewTab === "characters" ? "active" : ""}`} onClick={() => setBibleOverviewTab("characters")}>
                  👥 Character Bible ({projectData?.characters.length || 0})
                </button>
                <button className={`tab-btn ${bibleOverviewTab === "relationships" ? "active" : ""}`} onClick={() => setBibleOverviewTab("relationships")}>
                  🔗 Relationships
                </button>
                <button className={`tab-btn ${bibleOverviewTab === "timeline" ? "active" : ""}`} onClick={() => setBibleOverviewTab("timeline")}>
                  📅 Chronology Timeline
                </button>
                <button className={`tab-btn ${bibleOverviewTab === "emotional" ? "active" : ""}`} onClick={() => setBibleOverviewTab("emotional")}>
                  📈 Emotional Arcs
                </button>
              </div>

              {/* BIBLE OVERVIEW PANEL */}
              {bibleOverviewTab === "overview" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
                  {!projectData?.story_bible ? (
                    <div style={{ textAlign: "center", padding: "4rem 0", color: "var(--text-muted)" }}>
                      No Story Overview generated. Launch outline pipeline first.
                    </div>
                  ) : (
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
                      <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                        <div>
                          <label>Title</label>
                          <input type="text" value={editedOverview.title || ""} onChange={(e) => setEditedOverview({ ...editedOverview, title: e.target.value })} />
                        </div>
                        <div>
                          <label>Genre</label>
                          <input type="text" value={editedOverview.genre || ""} onChange={(e) => setEditedOverview({ ...editedOverview, genre: e.target.value })} />
                        </div>
                        <div>
                          <label>Core Theme</label>
                          <textarea value={editedOverview.core_theme || ""} onChange={(e) => setEditedOverview({ ...editedOverview, core_theme: e.target.value })} />
                        </div>
                        <div>
                          <label>Central Message</label>
                          <textarea value={editedOverview.central_message || ""} onChange={(e) => setEditedOverview({ ...editedOverview, central_message: e.target.value })} />
                        </div>
                      </div>
                      <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                        <div>
                          <label>Emotional Tone / Mood</label>
                          <input type="text" value={editedOverview.emotional_tone || ""} onChange={(e) => setEditedOverview({ ...editedOverview, emotional_tone: e.target.value })} />
                        </div>
                        <div>
                          <label>Target Audience & POV</label>
                          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                            <input type="text" placeholder="Audience" value={editedOverview.target_audience || ""} onChange={(e) => setEditedOverview({ ...editedOverview, target_audience: e.target.value })} />
                            <input type="text" placeholder="POV Style" value={editedOverview.pov || ""} onChange={(e) => setEditedOverview({ ...editedOverview, pov: e.target.value })} />
                          </div>
                        </div>
                        <div>
                          <label>Overall Setting</label>
                          <textarea value={editedOverview.overall_setting || ""} onChange={(e) => setEditedOverview({ ...editedOverview, overall_setting: e.target.value })} />
                        </div>
                        <div>
                          <label>Story Summary (Synopsis)</label>
                          <textarea value={editedOverview.story_summary || ""} onChange={(e) => setEditedOverview({ ...editedOverview, story_summary: e.target.value })} />
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* BIBLE CHARACTERS PANEL */}
              {bibleOverviewTab === "characters" && (
                <div className="bible-grid">
                  {(!projectData || projectData.characters.length === 0) ? (
                    <div style={{ gridColumn: "1/-1", textAlign: "center", padding: "4rem 0", color: "var(--text-muted)" }}>
                      No character profiles found. Generate story pipeline.
                    </div>
                  ) : (
                    projectData.characters.map((char) => (
                      <div key={char.id} className="glass-card" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                        <div style={{ borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>
                          <h3 style={{ fontSize: "1.1rem" }}>{char.name}</h3>
                          <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>
                            {char.role} ({char.age} y/o, {char.gender})
                          </span>
                        </div>
                        <div style={{ fontSize: "0.85rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                          {char.original_name && <p><strong>Original Name:</strong> {char.original_name}</p>}
                          <p><strong>Appearance:</strong> {char.appearance}</p>
                          <p><strong>Personality:</strong> {char.personality}</p>
                          <p><strong>Trauma:</strong> {char.trauma}</p>
                          <p><strong>Motivation:</strong> {char.motivations}</p>
                          <p><strong>Goal (Int/Ext):</strong> {char.internal_goal} / {char.external_goal}</p>
                          <p><strong>Speech Style:</strong> {char.speech_style}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* BIBLE RELATIONSHIPS PANEL */}
              {bibleOverviewTab === "relationships" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  {(!projectData || projectData.relationships.length === 0) ? (
                    <div style={{ textAlign: "center", padding: "4rem 0", color: "var(--text-muted)" }}>
                      No relationships mapped.
                    </div>
                  ) : (
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
                      {projectData.relationships.map((rel) => (
                        <div key={rel.id} className="glass-card" style={{ display: "flex", gap: "1rem" }}>
                          <span style={{ fontSize: "1.5rem" }}>🤝</span>
                          <div style={{ flex: 1 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
                              <h4 style={{ fontSize: "0.95rem" }}>{rel.char_a_name} ↔ {rel.char_b_name}</h4>
                              <span className="badge badge-accent">Intimacy: {rel.intimacy_level}/10</span>
                            </div>
                            <p style={{ fontSize: "0.85rem", color: "var(--text-primary)" }}><strong>Type:</strong> {rel.relationship_type}</p>
                            <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>{rel.current_emotions}</p>
                            <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "0.25rem", fontStyle: "italic" }}>{rel.dynamic_details}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* BIBLE TIMELINE PANEL */}
              {bibleOverviewTab === "timeline" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  {(!projectData || projectData.timeline_events.length === 0) ? (
                    <div style={{ textAlign: "center", padding: "4rem 0", color: "var(--text-muted)" }}>
                      No timeline events loaded.
                    </div>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                      {projectData.timeline_events.map((evt, idx) => (
                        <div key={evt.id} className="glass-card" style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
                          <span className="badge badge-primary" style={{ minWidth: "120px", textAlign: "center" }}>{evt.day_time}</span>
                          <div style={{ flex: 1 }}>
                            <p style={{ fontWeight: 600 }}>{evt.location}</p>
                            <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>{evt.description}</p>
                          </div>
                          <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Involved: {evt.characters_involved}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* BIBLE EMOTIONAL ARCS PANEL */}
              {bibleOverviewTab === "emotional" && (
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  {(!projectData || projectData.emotional_arcs.length === 0) ? (
                    <div style={{ textAlign: "center", padding: "4rem 0", color: "var(--text-muted)" }}>
                      No emotional arcs defined.
                    </div>
                  ) : (
                    projectData.emotional_arcs.map((arc) => (
                      <div key={arc.id} className="glass-card">
                        <h4 style={{ color: "var(--secondary)", marginBottom: "0.5rem" }}>{arc.character_name}</h4>
                        <p style={{ fontSize: "0.85rem", color: "var(--text-primary)" }}>{arc.arc_progression}</p>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          )}

          {/* ==========================================
              TAB 3: DETAILED OUTLINE
              ========================================== */}
          {activeTab === "detailed" && (
            <div style={{ display: "grid", gridTemplateColumns: "240px 1fr", gap: "1.5rem" }}>
              
              {/* SIDEBAR CHAPTER LIST */}
              <aside className="glass-panel" style={{ padding: "1rem", height: "fit-content" }}>
                <h3 style={{ fontSize: "0.95rem", marginBottom: "0.75rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>Chapters</h3>
                <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  {(!projectData || projectData.chapters.length === 0) ? (
                    <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>No Chapters</span>
                  ) : (
                    projectData.chapters
                      .sort((a, b) => a.chapter_number - b.chapter_number)
                      .map((chap, idx) => (
                        <button
                          key={chap.id}
                          className={`tab-btn ${activeChapterIndex === idx ? "active" : ""}`}
                          style={{ width: "100%", textAlign: "left", justifyContent: "space-between", display: "flex", alignItems: "center" }}
                          onClick={() => {
                            setActiveChapterIndex(idx);
                            setExpandedSceneId(null);
                          }}
                        >
                          <span>Ch. {chap.chapter_number}: {chap.title ? (chap.title.length > 12 ? chap.title.slice(0,12) + "..." : chap.title) : "Untitled"}</span>
                          <span>{chap.is_locked ? "🔒" : "🔓"}</span>
                        </button>
                      ))
                  )}
                </div>
              </aside>

              {/* MAIN CONTENT AREA */}
              <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
                
                {/* CHAPTER HEADER SUMMARY */}
                {projectData && projectData.chapters.length > 0 && (
                  <div className="glass-panel" style={{ padding: "1.5rem" }}>
                    {(() => {
                      const chap = [...projectData.chapters].sort((a, b) => a.chapter_number - b.chapter_number)[activeChapterIndex];
                      if (!chap) return null;
                      return (
                        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <div>
                              <h2 style={{ fontSize: "1.25rem" }}>Chapter {chap.chapter_number}: {chap.title}</h2>
                              <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>Target Words: {chap.target_words} words</p>
                            </div>
                            
                            <div style={{ display: "flex", gap: "0.5rem" }}>
                              <button className="btn btn-secondary" onClick={() => handleToggleChapterLock(chap)}>
                                {chap.is_locked ? "🔒 Unlock Chapter" : "🔓 Lock Chapter"}
                              </button>
                              <button className="btn btn-secondary" onClick={() => setEditingChapter(chap)}>
                                ✏️ Edit Chapter
                              </button>
                              <button className="btn btn-primary" onClick={() => handleRegenerateChapter(chap.id)} disabled={chap.is_locked || isGenerating}>
                                🔄 Regenerate Chapter Outline
                              </button>
                            </div>
                          </div>

                          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", fontSize: "0.85rem" }}>
                            <div className="glass-card">
                              <p style={{ color: "var(--secondary)", fontWeight: 600 }}>Objective & Focus</p>
                              <p style={{ marginTop: "0.25rem" }}>{chap.objective || "None"}</p>
                              
                              <p style={{ color: "var(--secondary)", fontWeight: 600, marginTop: "0.75rem" }}>Character Dev Arc</p>
                              <p style={{ marginTop: "0.25rem" }}>{chap.character_development || "None"}</p>
                            </div>
                            <div className="glass-card">
                              <p style={{ color: "var(--secondary)", fontWeight: 600 }}>Summary Synopsis</p>
                              <p style={{ marginTop: "0.25rem" }}>{chap.summary || "None"}</p>
                              
                              <p style={{ color: "var(--secondary)", fontWeight: 600, marginTop: "0.75rem" }}>Chapter Ending Hook</p>
                              <p style={{ marginTop: "0.25rem" }}>{chap.chapter_hook || "None"}</p>
                            </div>
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                )}

                {/* SCENES BREAKDOWN CARDS */}
                {projectData && projectData.chapters.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                    {(() => {
                      const chap = [...projectData.chapters].sort((a, b) => a.chapter_number - b.chapter_number)[activeChapterIndex];
                      if (!chap || chap.scenes.length === 0) {
                        return (
                          <div className="glass-panel" style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
                            No scenes outline generated for this chapter. Click "Regenerate Chapter Outline" to build them.
                          </div>
                        );
                      }

                      return chap.scenes.map((scene) => (
                        <div key={scene.id} className="glass-panel" style={{ padding: "1.25rem" }}>
                          
                          {/* COLLAPSED HEADER VIEW */}
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", cursor: "pointer" }} onClick={() => setExpandedSceneId(expandedSceneId === scene.id ? null : scene.id)}>
                            <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
                              <span style={{ fontSize: "1.2rem", fontWeight: 700 }} className="gradient-text">Scene {scene.scene_number}</span>
                              <span className="badge badge-primary">{scene.scene_type}</span>
                              <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                                📍 {scene.setting?.location || "No setting"} | 🎭 {scene.characters.join(", ")}
                              </span>
                            </div>
                            
                            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }} onClick={(e) => e.stopPropagation()}>
                              <button className="btn btn-icon" onClick={() => handleToggleSceneLock(scene)}>
                                {scene.is_locked ? "🔒" : "🔓"}
                              </button>
                              <button className="btn btn-icon" onClick={() => setEditingScene(scene)}>
                                ✏️
                              </button>
                              <span>{expandedSceneId === scene.id ? "▲" : "▼"}</span>
                            </div>
                          </div>

                          {/* EXPANDED DETAILED VIEW */}
                          {expandedSceneId === scene.id && (
                            <div style={{ marginTop: "1.25rem", borderTop: "1px solid var(--border-color)", paddingTop: "1.25rem", display: "flex", flexDirection: "column", gap: "1.25rem" }}>
                              
                              {/* 3-COLUMN METADATA */}
                              <div style={{ display: "grid", gridTemplateColumns: "1fr 1.5fr 1fr", gap: "1.25rem" }}>
                                <div className="glass-card" style={{ fontSize: "0.85rem" }}>
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--primary)", marginBottom: "0.5rem" }}>Scene Purpose</h4>
                                  <p>{scene.purpose}</p>
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--primary)", marginTop: "0.75rem", marginBottom: "0.5rem" }}>Audience Takeaway</h4>
                                  <p>{scene.audience_takeaway}</p>
                                </div>
                                <div className="glass-card" style={{ fontSize: "0.85rem" }}>
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--primary)", marginBottom: "0.5rem" }}>Events Sequence</h4>
                                  <ol style={{ paddingLeft: "1.25rem" }}>
                                    {scene.events.map((e, idx) => <li key={idx} style={{ marginBottom: "0.25rem" }}>{e}</li>)}
                                  </ol>
                                </div>
                                <div className="glass-card" style={{ fontSize: "0.85rem" }}>
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--primary)", marginBottom: "0.5rem" }}>Micro Events</h4>
                                  <ul style={{ paddingLeft: "1.25rem" }}>
                                    {scene.micro_events.map((m, idx) => <li key={idx} style={{ marginBottom: "0.25rem" }}>{m}</li>)}
                                  </ul>
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--primary)", marginTop: "0.75rem", marginBottom: "0.5rem" }}>Ending Emotion</h4>
                                  <span className="badge badge-secondary">{scene.ending_emotion}</span>
                                </div>
                              </div>

                              {/* DIALOGUE & VISUAL HIGHLIGHT */}
                              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.25rem" }}>
                                <div className="glass-card">
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--secondary)", marginBottom: "0.5rem" }}>Key Dialogue Highlights</h4>
                                  {scene.highlight_dialogues.map((d, idx) => (
                                    <p key={idx} style={{ fontSize: "0.85rem", marginBottom: "0.5rem", fontStyle: "italic" }}>
                                      <strong>{d.character_name}:</strong> "{d.dialogue}"
                                    </p>
                                  ))}
                                </div>
                                <div className="glass-card">
                                  <h4 style={{ fontSize: "0.9rem", color: "var(--secondary)", marginBottom: "0.5rem" }}>Visual Focus / Iconic Panel</h4>
                                  <p style={{ fontSize: "0.85rem" }}>{scene.visual_highlight}</p>
                                </div>
                              </div>

                              {/* STORY STATE BEFORE -> AFTER COMPARISON */}
                              <div>
                                <h4 style={{ fontSize: "0.95rem", color: "var(--accent)", marginBottom: "0.75rem" }}>Story State Shift Comparison</h4>
                                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
                                  
                                  {/* BEFORE */}
                                  <div className="glass-card" style={{ background: "rgba(16, 185, 129, 0.02)", borderColor: "rgba(16, 185, 129, 0.1)" }}>
                                    <h5 style={{ color: "var(--accent)", fontSize: "0.85rem", marginBottom: "0.5rem" }}>State BEFORE scene</h5>
                                    <div style={{ fontSize: "0.75rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                                      <p><strong>Global:</strong> {scene.story_state_before.global_state?.location} ({scene.story_state_before.global_state?.time})</p>
                                      {Object.entries(scene.story_state_before.character_states || {}).map(([cname, details]) => (
                                        <p key={cname}>
                                          <strong>{cname}:</strong> clothing: {details.clothing}, emotion: {details.emotional_state}, knows: {details.current_knowledge?.join(", ") || "nothing"}
                                        </p>
                                      ))}
                                    </div>
                                  </div>

                                  {/* AFTER */}
                                  <div className="glass-card" style={{ background: "rgba(236, 72, 153, 0.02)", borderColor: "rgba(236, 72, 153, 0.1)" }}>
                                    <h5 style={{ color: "var(--secondary)", fontSize: "0.85rem", marginBottom: "0.5rem" }}>State AFTER scene</h5>
                                    <div style={{ fontSize: "0.75rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                                      <p><strong>Global:</strong> {scene.story_state_after.global_state?.location} ({scene.story_state_after.global_state?.time})</p>
                                      {Object.entries(scene.story_state_after.character_states || {}).map(([cname, details]) => (
                                        <p key={cname}>
                                          <strong>{cname}:</strong> clothing: {details.clothing}, emotion: {details.emotional_state}, knows: {details.current_knowledge?.join(", ") || "nothing"}
                                        </p>
                                      ))}
                                    </div>
                                  </div>

                                </div>
                              </div>

                              {/* REGENERATE SINGLE SCENE CONTROLS */}
                              {!scene.is_locked && (
                                <div style={{ borderTop: "1px solid var(--border-color)", paddingTop: "1rem", display: "flex", gap: "1rem" }}>
                                  <input
                                    type="text"
                                    placeholder="Enter revision instructions (e.g., 'Make Mirei look more suspicious and emphasize Yoshimura's sweat micro-event.')"
                                    value={regenerateInstructions}
                                    onChange={(e) => setRegenerateInstructions(e.target.value)}
                                  />
                                  <button className="btn btn-accent" style={{ minWidth: "160px" }} onClick={() => handleRegenerateScene(scene.id)}>
                                    🔄 Regenerate Scene
                                  </button>
                                </div>
                              )}

                            </div>
                          )}

                        </div>
                      ));
                    })()}
                  </div>
                )}

                {/* CONTINUITY WARNINGS BANNER */}
                {continuityWarnings.length > 0 && (
                  <div className="glass-panel" style={{ padding: "1.5rem", background: "rgba(245, 158, 11, 0.05)", border: "1px solid var(--warning)", borderRadius: "12px" }}>
                    <h4 style={{ color: "var(--warning)", display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                      ⚠️ Narrative Continuity Check Warnings ({continuityWarnings.length})
                    </h4>
                    <ul style={{ fontSize: "0.8rem", color: "#fde68a", paddingLeft: "1.25rem" }}>
                      {continuityWarnings.map((warning, idx) => (
                        <li key={idx} style={{ marginBottom: "0.25rem" }}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                )}

              </div>
            </div>
          )}

          {/* ==========================================
              TAB 4: EXPORT & DOWNLOAD
              ========================================== */}
          {activeTab === "export" && (
            <div className="glass-panel" style={{ padding: "2rem", display: "flex", flexDirection: "column", gap: "1.5rem", alignItems: "center" }}>
              <div style={{ textAlign: "center" }}>
                <h2 style={{ fontSize: "1.5rem", marginBottom: "0.5rem" }}>Export Manga Scripts & Outlines</h2>
                <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                  Download the complete Story Bible and Detailed Scene-by-Scene Outlines for all chapters.
                </p>
              </div>

              <div style={{ display: "flex", gap: "1rem" }}>
                <button className="btn btn-primary" style={{ padding: "1rem 2rem", fontSize: "1rem" }} onClick={() => handleExport("markdown")}>
                  📥 Download Production Markdown (.md)
                </button>
                <button className="btn btn-secondary" style={{ padding: "1rem 2rem", fontSize: "1rem" }} onClick={() => handleExport("json")}>
                  🗄️ Download Data Schema (.json)
                </button>
              </div>
            </div>
          )}

        </section>
      </main>

      {/* ==========================================
          MODALS & DIALOGS
          ========================================== */}

      {/* CREATE NEW PROJECT MODAL */}
      {showCreateModal && (
        <div style={{ position: "fixed", top: 0, left: 0, right: 0, bottom: 0, background: "rgba(0,0,0,0.8)", backdropFilter: "blur(4px)", display: "flex", justifyContent: "center", alignItems: "center", zIndex: 100 }}>
          <form className="glass-panel" style={{ width: "500px", padding: "2rem", display: "flex", flexDirection: "column", gap: "1.25rem" }} onSubmit={handleCreateProject}>
            <h3 style={{ fontSize: "1.25rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>Create New Manga Project</h3>
            
            <div>
              <label>Project Title / Name</label>
              <input type="text" placeholder="e.g. Lost in Tokyo Station" value={newProjectName} onChange={(e) => setNewProjectName(e.target.value)} required />
            </div>

            <div>
              <label>Initial Raw Outline / Chapters Note</label>
              <textarea
                placeholder="# Chương 1: Gặp gỡ&#10;* mục tiêu: ~1500 từ&#10;nội dung: ..."
                value={newProjectOutline}
                onChange={(e) => setNewProjectOutline(e.target.value)}
                style={{ minHeight: "150px" }}
              />
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", marginTop: "0.5rem" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Create Project</button>
            </div>
          </form>
        </div>
      )}

      {/* EDIT CHAPTER OVERVIEW MODAL */}
      {editingChapter && (
        <div style={{ position: "fixed", top: 0, left: 0, right: 0, bottom: 0, background: "rgba(0,0,0,0.8)", backdropFilter: "blur(4px)", display: "flex", justifyContent: "center", alignItems: "center", zIndex: 100 }}>
          <form className="glass-panel" style={{ width: "600px", maxWidth: "90vw", maxHeight: "90vh", overflowY: "auto", padding: "2rem", display: "flex", flexDirection: "column", gap: "1.25rem" }} onSubmit={handleSaveChapterEdit}>
            <h3 style={{ fontSize: "1.25rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>Edit Chapter Overview Details</h3>
            
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
              <div>
                <label>Chapter Title</label>
                <input type="text" value={editingChapter.title} onChange={(e) => setEditingChapter({ ...editingChapter, title: e.target.value })} />
              </div>
              <div>
                <label>Target Words</label>
                <input type="number" value={editingChapter.target_words} onChange={(e) => setEditingChapter({ ...editingChapter, target_words: Number(e.target.value) })} />
              </div>
            </div>

            <div>
              <label>Chapter Objective / Narrative Goal</label>
              <textarea value={editingChapter.objective} onChange={(e) => setEditingChapter({ ...editingChapter, objective: e.target.value })} />
            </div>

            <div>
              <label>Summary Synopsis</label>
              <textarea value={editingChapter.summary} onChange={(e) => setEditingChapter({ ...editingChapter, summary: e.target.value })} />
            </div>

            <div>
              <label>Character Development Focus</label>
              <textarea value={editingChapter.character_development} onChange={(e) => setEditingChapter({ ...editingChapter, character_development: e.target.value })} />
            </div>

            <div>
              <label>Ending Chapter Hook</label>
              <textarea value={editingChapter.chapter_hook} onChange={(e) => setEditingChapter({ ...editingChapter, chapter_hook: e.target.value })} />
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setEditingChapter(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Save Changes</button>
            </div>
          </form>
        </div>
      )}

      {/* EDIT SCENE MODAL */}
      {editingScene && (
        <div style={{ position: "fixed", top: 0, left: 0, right: 0, bottom: 0, background: "rgba(0,0,0,0.8)", backdropFilter: "blur(4px)", display: "flex", justifyContent: "center", alignItems: "center", zIndex: 100 }}>
          <form className="glass-panel" style={{ width: "700px", maxWidth: "90vw", maxHeight: "90vh", overflowY: "auto", padding: "2rem", display: "flex", flexDirection: "column", gap: "1.25rem" }} onSubmit={handleSaveSceneEdit}>
            <h3 style={{ fontSize: "1.25rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.5rem" }}>Edit Scene Details</h3>
            
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
              <div>
                <label>Scene Type</label>
                <input type="text" value={editingScene.scene_type} onChange={(e) => setEditingScene({ ...editingScene, scene_type: e.target.value })} />
              </div>
              <div>
                <label>Characters Present (Comma Separated)</label>
                <input type="text" value={editingScene.characters.join(", ")} onChange={(e) => setEditingScene({ ...editingScene, characters: e.target.value.split(",").map(x => x.trim()) })} />
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
              <div>
                <label>Setting Location</label>
                <input type="text" value={editingScene.setting?.location || ""} onChange={(e) => setEditingScene({ ...editingScene, setting: { ...editingScene.setting, location: e.target.value } })} />
              </div>
              <div>
                <label>Setting Time</label>
                <input type="text" value={editingScene.setting?.time || ""} onChange={(e) => setEditingScene({ ...editingScene, setting: { ...editingScene.setting, time: e.target.value } })} />
              </div>
            </div>

            <div>
              <label>Scene Purpose / Goal</label>
              <textarea value={editingScene.purpose} onChange={(e) => setEditingScene({ ...editingScene, purpose: e.target.value })} />
            </div>

            <div>
              <label>Audience Takeaway</label>
              <textarea value={editingScene.audience_takeaway} onChange={(e) => setEditingScene({ ...editingScene, audience_takeaway: e.target.value })} />
            </div>

            <div>
              <label>Events Sequence (One per line)</label>
              <textarea
                value={editingScene.events.join("\n")}
                onChange={(e) => setEditingScene({ ...editingScene, events: e.target.value.split("\n") })}
                style={{ minHeight: "100px" }}
              />
            </div>

            <div>
              <label>Micro Events (One per line)</label>
              <textarea
                value={editingScene.micro_events.join("\n")}
                onChange={(e) => setEditingScene({ ...editingScene, micro_events: e.target.value.split("\n") })}
                style={{ minHeight: "80px" }}
              />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
              <div>
                <label>Ending Emotion</label>
                <input type="text" value={editingScene.ending_emotion} onChange={(e) => setEditingScene({ ...editingScene, ending_emotion: e.target.value })} />
              </div>
              <div>
                <label>Transition Hook</label>
                <input type="text" value={editingScene.transition_hook} onChange={(e) => setEditingScene({ ...editingScene, transition_hook: e.target.value })} />
              </div>
            </div>

            <div>
              <label>Visual Focus / Iconic Panel</label>
              <textarea value={editingScene.visual_highlight} onChange={(e) => setEditingScene({ ...editingScene, visual_highlight: e.target.value })} style={{ minHeight: "60px" }} />
            </div>

            <div>
              <label>Result / Outcome</label>
              <textarea value={editingScene.result} onChange={(e) => setEditingScene({ ...editingScene, result: e.target.value })} style={{ minHeight: "60px" }} />
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", marginTop: "0.5rem" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setEditingScene(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Save Changes</button>
            </div>
          </form>
        </div>
      )}

    </div>
  );
}
