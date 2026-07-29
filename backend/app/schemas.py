from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# ==========================================
# Sub-schemas for JSON columns and AI schemas
# ==========================================

class GlobalState(BaseModel):
    time: str = Field(..., description="Time of day, date, or epoch")
    weather: str = Field(..., description="Weather description, e.g., sunny, rainy, cold")
    location: str = Field(..., description="Specific location of the scene")
    atmosphere: str = Field(..., description="Overall emotional atmosphere or mood")

class CharacterStateDetail(BaseModel):
    location: str = Field(..., description="Where the character is")
    clothing: str = Field(..., description="What the character is wearing")
    accessories: str = Field(..., description="Accessories the character has")
    props: str = Field(..., description="Key items/props in possession")
    physical_condition: str = Field(..., description="Physical state (e.g. healthy, tired, wounded)")
    emotional_state: str = Field(..., description="Emotional state")
    current_goal: str = Field(..., description="Immediate goal of the character")
    current_knowledge: List[str] = Field(default=[], description="List of things the character knows at this point")

class RelationshipStateDetail(BaseModel):
    char_a_name: str = Field(..., description="First character name")
    char_b_name: str = Field(..., description="Second character name")
    relationship_type: str = Field(..., description="Type of relationship")
    intimacy_level: int = Field(..., description="Intimacy level (1 to 10)")
    trust_level: int = Field(..., description="Trust level (1 to 10)")
    emotional_bond_level: int = Field(..., description="Emotional bond level (1 to 10)")
    conflict_level: int = Field(..., description="Conflict level (1 to 10)")
    current_emotions: str = Field(..., description="How they currently feel about each other")
    dynamic_details: str = Field(..., description="Any dynamic changes or tension")

class ObjectStateDetail(BaseModel):
    object_name: str = Field(..., description="Name of the object")
    status: str = Field(..., description="Current state/status of the object")
    owner: str = Field(..., description="Current owner or holder of the object")
    location: str = Field(..., description="Current location of the object")

class StoryState(BaseModel):
    global_state: GlobalState = Field(..., alias="global_state")
    character_states: Dict[str, CharacterStateDetail] = Field(default={}, alias="character_states")
    relationship_states: List[RelationshipStateDetail] = Field(default=[], alias="relationship_states")
    object_states: List[ObjectStateDetail] = Field(default=[], alias="object_states")

class CharacterEmotionProgress(BaseModel):
    character_name: str
    emotion_before: str
    trigger: str
    reaction: str
    emotion_after: str

class InnerThought(BaseModel):
    character_name: str
    thought: str

class HighlightDialogue(BaseModel):
    character_name: str
    dialogue: str

# ==========================================
# Database ORM Pydantic schemas
# ==========================================

# Base classes
class ProjectBase(BaseModel):
    name: str

class ProjectCreate(ProjectBase):
    raw_outline: Optional[str] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    raw_outline: Optional[str] = None

# Character
class CharacterBase(BaseModel):
    name: str
    original_name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    role: Optional[str] = None
    appearance: Optional[str] = None
    occupation: Optional[str] = None
    personality: Optional[str] = None
    strengths: Optional[str] = None
    weaknesses: Optional[str] = None
    background: Optional[str] = None
    trauma: Optional[str] = None
    secrets: Optional[str] = None
    motivations: Optional[str] = None
    internal_conflict: Optional[str] = None
    external_goal: Optional[str] = None
    internal_goal: Optional[str] = None
    character_arc: Optional[str] = None
    speech_style: Optional[str] = None

class CharacterCreate(CharacterBase):
    pass

class CharacterResponse(CharacterBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True

# Relationship
class RelationshipBase(BaseModel):
    char_a_name: str
    char_b_name: str
    relationship_type: Optional[str] = None
    intimacy_level: int = 0
    trust_level: int = 0
    emotional_bond_level: int = 0
    conflict_level: int = 0
    current_emotions: Optional[str] = None
    dynamic_details: Optional[str] = None

class RelationshipCreate(RelationshipBase):
    pass

class RelationshipResponse(RelationshipBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True

# Timeline
class TimelineEventBase(BaseModel):
    day_time: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    characters_involved: Optional[str] = None

class TimelineEventCreate(TimelineEventBase):
    pass

class TimelineEventResponse(TimelineEventBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True

# Emotional Arc
class EmotionalArcBase(BaseModel):
    character_name: str
    arc_progression: Optional[str] = None

class EmotionalArcCreate(EmotionalArcBase):
    pass

class EmotionalArcResponse(EmotionalArcBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True

# Story Bible
class StoryBibleBase(BaseModel):
    title: Optional[str] = None
    core_theme: Optional[str] = None
    genre: Optional[str] = None
    central_message: Optional[str] = None
    emotional_tone: Optional[str] = None
    style: Optional[str] = None
    target_audience: Optional[str] = None
    pov: Optional[str] = None
    overall_setting: Optional[str] = None
    story_summary: Optional[str] = None

class StoryBibleCreate(StoryBibleBase):
    pass

class StoryBibleResponse(StoryBibleBase):
    id: int
    project_id: int

    class Config:
        from_attributes = True

# Scene
class SceneBase(BaseModel):
    scene_number: int
    scene_type: Optional[str] = None
    characters: List[str] = []
    setting: Optional[GlobalState] = None
    purpose: Optional[str] = None
    audience_takeaway: Optional[str] = None
    events: List[str] = []
    character_emotions: List[CharacterEmotionProgress] = []
    inner_thoughts: List[InnerThought] = []
    highlight_dialogues: List[HighlightDialogue] = []
    micro_events: List[str] = []
    visual_highlight: Optional[str] = None
    ending_emotion: Optional[str] = None
    transition_hook: Optional[str] = None
    result: Optional[str] = None
    is_locked: bool = False
    story_state_before: Optional[StoryState] = None
    story_state_after: Optional[StoryState] = None
    continuity_check: List[str] = []

class SceneCreate(BaseModel):
    scene_number: int
    scene_type: Optional[str] = None
    characters: List[str] = []
    setting: Dict[str, Any] = {}
    purpose: Optional[str] = None
    audience_takeaway: Optional[str] = None
    events: List[str] = []
    character_emotions: List[Dict[str, Any]] = []
    inner_thoughts: List[Dict[str, Any]] = []
    highlight_dialogues: List[Dict[str, Any]] = []
    micro_events: List[str] = []
    visual_highlight: Optional[str] = None
    ending_emotion: Optional[str] = None
    transition_hook: Optional[str] = None
    result: Optional[str] = None
    is_locked: bool = False
    story_state_before: Dict[str, Any] = {}
    story_state_after: Dict[str, Any] = {}
    continuity_check: List[str] = []

class SceneResponse(BaseModel):
    id: int
    chapter_id: int
    scene_number: int
    scene_type: Optional[str] = None
    characters: Any  # Decoded list
    setting: Any     # Decoded dict
    purpose: Optional[str] = None
    audience_takeaway: Optional[str] = None
    events: Any
    character_emotions: Any
    inner_thoughts: Any
    highlight_dialogues: Any
    micro_events: Any
    visual_highlight: Optional[str] = None
    ending_emotion: Optional[str] = None
    transition_hook: Optional[str] = None
    result: Optional[str] = None
    is_locked: bool
    story_state_before: Any
    story_state_after: Any
    continuity_check: Any

    class Config:
        from_attributes = True

# Chapter
class ChapterBase(BaseModel):
    chapter_number: int
    title: Optional[str] = None
    target_words: int = 0
    raw_content: Optional[str] = None
    objective: Optional[str] = None
    summary: Optional[str] = None
    character_development: Optional[str] = None
    chapter_hook: Optional[str] = None
    is_locked: bool = False
    initial_story_state: Optional[StoryState] = None
    final_story_state: Optional[StoryState] = None

class ChapterCreate(ChapterBase):
    pass

class ChapterResponse(BaseModel):
    id: int
    project_id: int
    chapter_number: int
    title: Optional[str] = None
    target_words: int
    raw_content: Optional[str] = None
    objective: Optional[str] = None
    summary: Optional[str] = None
    character_development: Optional[str] = None
    chapter_hook: Optional[str] = None
    is_locked: bool
    initial_story_state: Any
    final_story_state: Any
    scenes: List[SceneResponse] = []

    class Config:
        from_attributes = True

# Project Detailed Response
class ProjectResponse(ProjectBase):
    id: int
    raw_outline: Optional[str] = None
    created_at: datetime
    story_bible: Optional[StoryBibleResponse] = None
    characters: List[CharacterResponse] = []
    relationships: List[RelationshipResponse] = []
    timeline_events: List[TimelineEventResponse] = []
    emotional_arcs: List[EmotionalArcResponse] = []
    chapters: List[ChapterResponse] = []

    class Config:
        from_attributes = True

# Parser Response
class ParsedChapter(BaseModel):
    chapter_number: int
    target_words: int
    raw_content: str

class OutlineParseResponse(BaseModel):
    chapters: List[ParsedChapter]


# ==========================================
# Structured outputs schemas for Gemini API
# ==========================================

class StoryBibleAISchema(BaseModel):
    title: str = Field(..., description="Title of the manga")
    core_theme: str = Field(..., description="Core theme or central topic")
    genre: str = Field(..., description="Genre(s) of the story")
    central_message: str = Field(..., description="Moral or central message")
    emotional_tone: str = Field(..., description="Emotional tone, mood")
    style: str = Field(..., description="Visual/narrative art style description")
    target_audience: str = Field(..., description="Demographics or target audience")
    pov: str = Field(..., description="Point of view, e.g. third person limited to protagonist")
    overall_setting: str = Field(..., description="General worldbuilding setting details")
    story_summary: str = Field(..., description="High level synopsis of the entire story arc")

class CharacterAISchema(BaseModel):
    name: str = Field(..., description="Modern Japanese name (or native name if remake is requested)")
    original_name: Optional[str] = Field(None, description="Original name before remake, if applicable")
    age: int = Field(..., description="Age of character")
    gender: str = Field(..., description="Gender of character")
    role: str = Field(..., description="Story role, e.g. Protagonist, Antagonist, Supporting")
    appearance: str = Field(..., description="Detailed physical appearance")
    occupation: str = Field(..., description="Job or daily occupation")
    personality: str = Field(..., description="Key personality traits")
    strengths: str = Field(..., description="Key strengths or skills")
    weaknesses: str = Field(..., description="Key weaknesses, flaws or limitations")
    background: str = Field(..., description="Detailed background or history")
    trauma: str = Field(..., description="Psychological trauma or past wounds")
    secrets: str = Field(..., description="Secrets they keep from others")
    motivations: str = Field(..., description="Core driving force or motivation")
    internal_conflict: str = Field(..., description="Key internal conflict")
    external_goal: str = Field(..., description="External tangible goal")
    internal_goal: str = Field(..., description="Internal emotional/need goal")
    character_arc: str = Field(..., description="Growth arc description")
    speech_style: str = Field(..., description="Manner of speaking and communication style")

class CharacterBibleAISchema(BaseModel):
    characters: List[CharacterAISchema] = Field(..., description="List of all characters in the story")

class RelationshipAISchema(BaseModel):
    char_a_name: str
    char_b_name: str
    relationship_type: str = Field(..., description="e.g. Friends, Rivals, One-sided crush, Enemies")
    intimacy_level: int = Field(..., description="Level of intimacy/friendliness from 1 to 10")
    trust_level: int = Field(..., description="Level of trust from 1 to 10")
    emotional_bond_level: int = Field(..., description="Level of emotional bond from 1 to 10")
    conflict_level: int = Field(..., description="Level of conflict or tension from 1 to 10")
    current_emotions: str = Field(..., description="What they feel about each other")
    dynamic_details: str = Field(..., description="Subtexts, dynamics, or hidden tensions")

class RelationshipMapAISchema(BaseModel):
    relationships: List[RelationshipAISchema] = Field(..., description="Relationships between all key character pairs")

class TimelineEventAISchema(BaseModel):
    day_time: str = Field(..., description="Day, time, relative offset (e.g. Day 1 Afternoon)")
    location: str = Field(..., description="Where the event occurs")
    description: str = Field(..., description="What happens in this timeline event")
    characters_involved: str = Field(..., description="Names of characters involved, comma separated")

class TimelineAISchema(BaseModel):
    events: List[TimelineEventAISchema] = Field(..., description="Timeline sequence of major historical/plot events")

class EmotionalArcAISchema(BaseModel):
    character_name: str
    arc_progression: str = Field(..., description="Flow of emotional states throughout the narrative chapters")

class EmotionalArcsAISchema(BaseModel):
    emotional_arcs: List[EmotionalArcAISchema] = Field(..., description="Emotional progression maps for all key characters")

class SceneAISchema(BaseModel):
    scene_number: int = Field(..., description="Sequential number of the scene in this chapter")
    scene_type: str = Field(..., description="Type of scene: Hook, Introduction, Slice of Life, Dialogue, Emotional, Conflict, Misunderstanding, Discovery, Action, Reflection, Transition, Climax, Resolution")
    characters: List[str] = Field(..., description="Names of characters present in the scene")
    setting: GlobalState = Field(..., description="Global setting for this scene")
    purpose: str = Field(..., description="Structural narrative purpose of the scene")
    audience_takeaway: str = Field(..., description="What the audience understands or feels from this scene")
    events: List[str] = Field(..., description="Step-by-step description of happenings: opening, actions, reactions, micro events, conflict, inner thoughts, dialogue points, transition")
    character_emotions: List[CharacterEmotionProgress] = Field(..., description="Detailed emotional shifts for each active character")
    inner_thoughts: List[InnerThought] = Field(..., description="Key inner monologues or psychological states")
    highlight_dialogues: List[HighlightDialogue] = Field(..., description="Crucial subtext-rich quotes or exchanges")
    micro_events: List[str] = Field(..., description="1-3 physical minor actions or disruptions that add realism and tension")
    visual_highlight: str = Field(..., description="The most visually iconic panel/moment description (focusing on body language, lighting, composition)")
    ending_emotion: str = Field(..., description="Final mood note of the scene")
    transition_hook: str = Field(..., description="How this scene transitions to the next scene")
    result: str = Field(..., description="The net change resulting from the scene")
    story_state_before: StoryState = Field(..., description="Detailed state tracking BEFORE the scene starts")
    story_state_after: StoryState = Field(..., description="Detailed state tracking AFTER the scene completes, reflecting changes made by this scene")
    continuity_check: List[str] = Field(..., description="List of continuity validations run by the AI (e.g. check clothing, location logic, secret tracking)")

class ChapterOutlineAISchema(BaseModel):
    chapter_number: int
    title: str = Field(..., description="Manga chapter title")
    objective: str = Field(..., description="Narrative objective of this chapter")
    summary: str = Field(..., description="Brief synopsis of the chapter")
    character_development: str = Field(..., description="How characters grow or change in this chapter")
    chapter_hook: str = Field(..., description="Hook at the end of the chapter")
    initial_story_state: StoryState = Field(..., description="Overall story state BEFORE the first scene starts")
    scenes: List[SceneAISchema] = Field(..., description="Array of sequential scene breakdown outlines")
    final_story_state: StoryState = Field(..., description="Overall story state AFTER the last scene ends")
