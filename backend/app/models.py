from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
import datetime
from .database import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, default="Untitled Manga Project")
    raw_outline = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    story_bible = relationship("StoryBible", back_populates="project", uselist=False, cascade="all, delete-orphan")
    characters = relationship("Character", back_populates="project", cascade="all, delete-orphan")
    relationships = relationship("Relationship", back_populates="project", cascade="all, delete-orphan")
    timeline_events = relationship("TimelineEvent", back_populates="project", cascade="all, delete-orphan")
    emotional_arcs = relationship("EmotionalArc", back_populates="project", cascade="all, delete-orphan")
    chapters = relationship("Chapter", back_populates="project", cascade="all, delete-orphan")


class StoryBible(Base):
    __tablename__ = "story_bibles"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), unique=True)
    title = Column(String, nullable=True)
    core_theme = Column(Text, nullable=True)
    genre = Column(String, nullable=True)
    central_message = Column(Text, nullable=True)
    emotional_tone = Column(String, nullable=True)
    style = Column(String, nullable=True)
    target_audience = Column(String, nullable=True)
    pov = Column(String, nullable=True)
    overall_setting = Column(Text, nullable=True)
    story_summary = Column(Text, nullable=True)

    project = relationship("Project", back_populates="story_bible")


class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    name = Column(String, index=True)
    original_name = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String, nullable=True)
    role = Column(String, nullable=True)
    appearance = Column(Text, nullable=True)
    occupation = Column(String, nullable=True)
    personality = Column(Text, nullable=True)
    strengths = Column(Text, nullable=True)
    weaknesses = Column(Text, nullable=True)
    background = Column(Text, nullable=True)
    trauma = Column(Text, nullable=True)
    secrets = Column(Text, nullable=True)
    motivations = Column(Text, nullable=True)
    internal_conflict = Column(Text, nullable=True)
    external_goal = Column(Text, nullable=True)
    internal_goal = Column(Text, nullable=True)
    character_arc = Column(Text, nullable=True)
    speech_style = Column(Text, nullable=True)

    project = relationship("Project", back_populates="characters")


class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    char_a_name = Column(String, index=True)
    char_b_name = Column(String, index=True)
    relationship_type = Column(String, nullable=True)
    intimacy_level = Column(Integer, default=0) # e.g. 1-10
    trust_level = Column(Integer, default=0)
    emotional_bond_level = Column(Integer, default=0)
    conflict_level = Column(Integer, default=0)
    current_emotions = Column(Text, nullable=True)
    dynamic_details = Column(Text, nullable=True)

    project = relationship("Project", back_populates="relationships")


class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    day_time = Column(String, nullable=True)
    location = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    characters_involved = Column(Text, nullable=True) # comma separated or text

    project = relationship("Project", back_populates="timeline_events")


class EmotionalArc(Base):
    __tablename__ = "emotional_arcs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    character_name = Column(String, index=True)
    arc_progression = Column(Text, nullable=True) # JSON or descriptive text

    project = relationship("Project", back_populates="emotional_arcs")


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    chapter_number = Column(Integer, index=True)
    title = Column(String, nullable=True)
    target_words = Column(Integer, default=0)
    raw_content = Column(Text, nullable=True)
    objective = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    character_development = Column(Text, nullable=True)
    chapter_hook = Column(Text, nullable=True)
    is_locked = Column(Boolean, default=False)
    initial_story_state = Column(Text, default="{}") # JSON string
    final_story_state = Column(Text, default="{}") # JSON string

    project = relationship("Project", back_populates="chapters")
    scenes = relationship("Scene", back_populates="chapter", cascade="all, delete-orphan")


class Scene(Base):
    __tablename__ = "scenes"

    id = Column(Integer, primary_key=True, index=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id", ondelete="CASCADE"))
    scene_number = Column(Integer, index=True)
    scene_type = Column(String, nullable=True)
    characters = Column(Text, default="[]") # JSON string
    setting = Column(Text, default="{}") # JSON string
    purpose = Column(Text, nullable=True)
    audience_takeaway = Column(Text, nullable=True)
    events = Column(Text, default="[]") # JSON string (array of events)
    character_emotions = Column(Text, default="[]") # JSON string
    inner_thoughts = Column(Text, default="[]") # JSON string
    highlight_dialogues = Column(Text, default="[]") # JSON string
    micro_events = Column(Text, default="[]") # JSON string
    visual_highlight = Column(Text, nullable=True)
    ending_emotion = Column(String, nullable=True)
    transition_hook = Column(Text, nullable=True)
    result = Column(Text, nullable=True)
    is_locked = Column(Boolean, default=False)
    story_state_before = Column(Text, default="{}") # JSON string
    story_state_after = Column(Text, default="{}") # JSON string
    continuity_check = Column(Text, default="[]") # JSON string array

    chapter = relationship("Chapter", back_populates="scenes")
