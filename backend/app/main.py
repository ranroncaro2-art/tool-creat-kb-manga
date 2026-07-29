import re
import json
from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

from .database import engine, Base, get_db
from . import models, schemas
from .services.gemini_service import GeminiService

# Initialize Database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Manga Detailed Outline Generator API", version="1.0.0")

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for local development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper function to parse raw outlines
def parse_manga_outline(raw_text: str):
    pattern = r'(?im)^(?:#+\s*)?(?:chương|chapter)\s*(\d+)[:.\s-]*'
    matches = list(re.finditer(pattern, raw_text))
    
    if not matches:
        return []
        
    chapters = []
    for i in range(len(matches)):
        start = matches[i].end()
        end = matches[i+1].start() if i + 1 < len(matches) else len(raw_text)
        
        chapter_number = int(matches[i].group(1))
        content = raw_text[start:end].strip()
        
        # Try to parse target words like: * mục tiêu: ~1.500 từ or target: 1,500 words
        target_words = 0
        word_match = re.search(r'(?i)mục\s*tiêu\s*:\s*~?(\d+[\d.,\s]*)', content)
        if not word_match:
            word_match = re.search(r'(?i)target\s*(?:words)?\s*:\s*~?(\d+[\d.,\s]*)', content)
        if word_match:
            num_str = re.sub(r'[.,\s]', '', word_match.group(1))
            try:
                target_words = int(num_str)
            except ValueError:
                target_words = 0
            
        chapters.append({
            "chapter_number": chapter_number,
            "target_words": target_words,
            "raw_content": content
        })
        
    return chapters


# DB JSON parsing helpers
def decode_json_field(val, default):
    if not val:
        return default
    try:
        return json.loads(val)
    except:
        return default

def encode_json_field(val):
    if val is None:
        return None
    if isinstance(val, str):
        return val
    return json.dumps(val, default=str)


def format_scene_response(scene: models.Scene) -> schemas.SceneResponse:
    return schemas.SceneResponse(
        id=scene.id,
        chapter_id=scene.chapter_id,
        scene_number=scene.scene_number,
        scene_type=scene.scene_type,
        characters=decode_json_field(scene.characters, []),
        setting=decode_json_field(scene.setting, {}),
        purpose=scene.purpose,
        audience_takeaway=scene.audience_takeaway,
        events=decode_json_field(scene.events, []),
        character_emotions=decode_json_field(scene.character_emotions, []),
        inner_thoughts=decode_json_field(scene.inner_thoughts, []),
        highlight_dialogues=decode_json_field(scene.highlight_dialogues, []),
        micro_events=decode_json_field(scene.micro_events, []),
        visual_highlight=scene.visual_highlight,
        ending_emotion=scene.ending_emotion,
        transition_hook=scene.transition_hook,
        result=scene.result,
        is_locked=scene.is_locked,
        story_state_before=decode_json_field(scene.story_state_before, {}),
        story_state_after=decode_json_field(scene.story_state_after, {}),
        continuity_check=decode_json_field(scene.continuity_check, [])
    )


def format_chapter_response(chapter: models.Chapter) -> schemas.ChapterResponse:
    scenes = [format_scene_response(s) for s in sorted(chapter.scenes, key=lambda x: x.scene_number)]
    return schemas.ChapterResponse(
        id=chapter.id,
        project_id=chapter.project_id,
        chapter_number=chapter.chapter_number,
        title=chapter.title,
        target_words=chapter.target_words,
        raw_content=chapter.raw_content,
        objective=chapter.objective,
        summary=chapter.summary,
        character_development=chapter.character_development,
        chapter_hook=chapter.chapter_hook,
        is_locked=chapter.is_locked,
        initial_story_state=decode_json_field(chapter.initial_story_state, {}),
        final_story_state=decode_json_field(chapter.final_story_state, {}),
        scenes=scenes
    )


def format_project_response(project: models.Project, db: Session) -> schemas.ProjectResponse:
    story_bible = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    characters = db.query(models.Character).filter_by(project_id=project.id).all()
    relationships = db.query(models.Relationship).filter_by(project_id=project.id).all()
    timeline_events = db.query(models.TimelineEvent).filter_by(project_id=project.id).all()
    emotional_arcs = db.query(models.EmotionalArc).filter_by(project_id=project.id).all()
    chapters = db.query(models.Chapter).filter_by(project_id=project.id).order_by(models.Chapter.chapter_number).all()

    return schemas.ProjectResponse(
        id=project.id,
        name=project.name,
        raw_outline=project.raw_outline,
        created_at=project.created_at,
        story_bible=schemas.StoryBibleResponse.model_validate(story_bible) if story_bible else None,
        characters=[schemas.CharacterResponse.model_validate(c) for c in characters],
        relationships=[schemas.RelationshipResponse.model_validate(r) for r in relationships],
        timeline_events=[schemas.TimelineEventResponse.model_validate(t) for t in timeline_events],
        emotional_arcs=[schemas.EmotionalArcResponse.model_validate(e) for e in emotional_arcs],
        chapters=[format_chapter_response(c) for c in chapters]
    )

# ==========================================
# ENDPOINTS
# ==========================================

def format_story_state_to_markdown(state_json_str: str) -> str:
    import json
    if not state_json_str or state_json_str == "{}":
        return "No state data available."
    try:
        data = json.loads(state_json_str)
        md = ""
        
        # 1. Global State
        global_state = data.get("global_state", {})
        if global_state:
            md += "GLOBAL STATE:\n"
            md += f"- Time/Day: {global_state.get('time_day', 'N/A')}\n"
            md += f"- Location: {global_state.get('location', 'N/A')}\n"
            md += f"- Weather: {global_state.get('weather', 'N/A')}\n"
            md += f"- Active Conflict: {global_state.get('active_conflict', 'N/A')}\n\n"
            
        # 2. Characters State
        char_states = data.get("character_states", {})
        if char_states:
            md += "CURRENT CHARACTER STATE:\n"
            for name, status in char_states.items():
                md += f"- {name.upper()}:\n"
                md += f"  * Location: {status.get('location', 'N/A')}\n"
                md += f"  * Physical: {status.get('physical_condition', 'N/A')}\n"
                md += f"  * Emotion: {status.get('emotional_state', 'N/A')}\n"
                md += f"  * Goal: {status.get('current_goal', 'N/A')}\n"
                knowledge = status.get("current_knowledge", [])
                if knowledge:
                    md += "  * Knowledge:\n"
                    for k in knowledge:
                        md += f"    - {k}\n"
            md += "\n"
            
        # 3. Relationships State
        rel_states = data.get("relationship_states", [])
        if rel_states:
            md += "CURRENT RELATIONSHIP STATE:\n"
            for rel in rel_states:
                char_a = rel.get("char_a_name", "A")
                char_b = rel.get("char_b_name", "B")
                md += f"- {char_a} ↔ {char_b}:\n"
                md += f"  * Type: {rel.get('relationship_type', 'N/A')}\n"
                md += f"  * Trust: {rel.get('trust_level', 0)}/10\n"
                md += f"  * Emotional Bond: {rel.get('emotional_bond_level', 0)}/10\n"
                md += f"  * Conflict: {rel.get('conflict_level', 0)}/10\n"
                md += f"  * Emotions: {rel.get('current_emotions', 'N/A')}\n"
                md += f"  * Dynamics: {rel.get('dynamic_details', 'N/A')}\n"
            md += "\n"
            
        # 4. Objects State
        obj_states = data.get("object_states", [])
        if obj_states:
            md += "CURRENT OBJECT STATE:\n"
            for obj in obj_states:
                md += f"- {obj.get('object_name')}:\n"
                md += f"  * Status: {obj.get('status', 'N/A')}\n"
                md += f"  * Holder: {obj.get('owner', 'N/A')}\n"
                md += f"  * Location: {obj.get('location', 'N/A')}\n"
            md += "\n"
            
        return md.strip()
    except Exception as e:
        return f"Error formatting state: {e}"


def parse_api_keys_header(header_val: Optional[str]) -> Optional[List[str]]:
    if not header_val:
        return None
    # Split by any combination of whitespace (spaces, tabs, newlines), commas, or semicolons
    return [k.strip() for k in re.split(r'[\s,;]+', header_val) if k.strip()]


# 1. PARSE OUTLINE
class OutlineParseRequest(BaseModel):
    raw_outline: str

@app.post("/api/outline/parse", response_model=schemas.OutlineParseResponse)
def parse_outline(req: OutlineParseRequest):
    parsed = parse_manga_outline(req.raw_outline)
    if not parsed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not detect any chapter headers. Format example: '# Chương 1' or 'Chapter 2:'"
        )
    return schemas.OutlineParseResponse(chapters=[schemas.ParsedChapter(**c) for c in parsed])


# 2. PROJECTS MANAGEMENT
@app.get("/api/projects", response_model=List[schemas.ProjectResponse])
def get_projects(db: Session = Depends(get_db)):
    projects = db.query(models.Project).all()
    return [format_project_response(p, db) for p in projects]


@app.get("/api/projects/{project_id}", response_model=schemas.ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return format_project_response(project, db)


@app.post("/api/projects", response_model=schemas.ProjectResponse)
def create_project(req: schemas.ProjectCreate, db: Session = Depends(get_db)):
    # Create Project
    project = models.Project(name=req.name, raw_outline=req.raw_outline)
    db.add(project)
    db.commit()
    db.refresh(project)

    # Parse and insert chapters if raw outline is provided
    if req.raw_outline:
        parsed = parse_manga_outline(req.raw_outline)
        for c in parsed:
            chapter = models.Chapter(
                project_id=project.id,
                chapter_number=c["chapter_number"],
                target_words=c["target_words"],
                raw_content=c["raw_content"],
                title=f"Chapter {c['chapter_number']}"
            )
            db.add(chapter)
        db.commit()

    return format_project_response(project, db)


@app.put("/api/projects/{project_id}", response_model=schemas.ProjectResponse)
def update_project(project_id: int, req: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if req.name is not None:
        project.name = req.name
    if req.raw_outline is not None:
        project.raw_outline = req.raw_outline
        
        # Re-parse chapters that are not locked
        parsed = parse_manga_outline(req.raw_outline)
        existing_chapters = {c.chapter_number: c for c in project.chapters}
        
        for c in parsed:
            c_num = c["chapter_number"]
            if c_num in existing_chapters:
                existing = existing_chapters[c_num]
                if not existing.is_locked:
                    existing.target_words = c["target_words"]
                    existing.raw_content = c["raw_content"]
            else:
                new_c = models.Chapter(
                    project_id=project.id,
                    chapter_number=c_num,
                    target_words=c["target_words"],
                    raw_content=c["raw_content"],
                    title=f"Chapter {c_num}"
                )
                db.add(new_c)
                
    db.commit()
    db.refresh(project)
    return format_project_response(project, db)


# 3. STORY BIBLE GENERATION
class StoryBibleGenRequest(BaseModel):
    project_id: int
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/story-bible/generate", response_model=schemas.StoryBibleResponse)
def generate_story_bible(
    req: StoryBibleGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        api_keys = parse_api_keys_header(x_gemini_api_keys)
        
        # Generate Story Bible Overview
        bible_data = GeminiService.generate_story_bible(
            raw_outline=project.raw_outline or "",
            model_name=req.model_name,
            api_keys=api_keys
        )
        
        # Save or update in DB
        sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
        if not sb:
            sb = models.StoryBible(project_id=project.id)
            db.add(sb)
            
        sb.title = bible_data.title
        sb.core_theme = bible_data.core_theme
        sb.genre = bible_data.genre
        sb.central_message = bible_data.central_message
        sb.emotional_tone = bible_data.emotional_tone
        sb.style = bible_data.style
        sb.target_audience = bible_data.target_audience
        sb.pov = bible_data.pov
        sb.overall_setting = bible_data.overall_setting
        sb.story_summary = bible_data.story_summary
        
        db.commit()
        db.refresh(sb)
        return schemas.StoryBibleResponse.model_validate(sb)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 4. CHARACTER BIBLE GENERATION
class CharacterGenRequest(BaseModel):
    project_id: int
    remake_japanese: bool = False
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/characters/generate", response_model=List[schemas.CharacterResponse])
def generate_characters(
    req: CharacterGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    if not sb:
        raise HTTPException(status_code=400, detail="Story Bible Overview must be generated first")

    try:
        story_bible_text = f"Title: {sb.title}\nCore Theme: {sb.core_theme}\nGenre: {sb.genre}\nSetting: {sb.overall_setting}\nSummary: {sb.story_summary}"
        api_keys = parse_api_keys_header(x_gemini_api_keys)
        
        char_data = GeminiService.generate_character_bible(
            raw_outline=project.raw_outline or "",
            story_bible_text=story_bible_text,
            remake_japanese=req.remake_japanese,
            model_name=req.model_name,
            api_keys=api_keys
        )

        # Clear existing non-locked characters? (Let's overwrite all for fresh generations)
        db.query(models.Character).filter_by(project_id=project.id).delete()
        
        saved_chars = []
        for c in char_data.characters:
            char_obj = models.Character(
                project_id=project.id,
                name=c.name,
                original_name=c.original_name,
                age=c.age,
                gender=c.gender,
                role=c.role,
                appearance=c.appearance,
                occupation=c.occupation,
                personality=c.personality,
                strengths=c.strengths,
                weaknesses=c.weaknesses,
                background=c.background,
                trauma=c.trauma,
                secrets=c.secrets,
                motivations=c.motivations,
                internal_conflict=c.internal_conflict,
                external_goal=c.external_goal,
                internal_goal=c.internal_goal,
                character_arc=c.character_arc,
                speech_style=c.speech_style
            )
            db.add(char_obj)
            saved_chars.append(char_obj)
            
        db.commit()
        return [schemas.CharacterResponse.model_validate(c) for c in saved_chars]
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 5. RELATIONSHIPS GENERATION
class RelationshipGenRequest(BaseModel):
    project_id: int
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/relationships/generate", response_model=List[schemas.RelationshipResponse])
def generate_relationships(
    req: RelationshipGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    chars = db.query(models.Character).filter_by(project_id=project.id).all()
    if not sb or not chars:
        raise HTTPException(status_code=400, detail="Story Bible and Character Bible must be generated first")

    try:
        story_bible_text = f"Title: {sb.title}\nTheme: {sb.core_theme}\nSummary: {sb.story_summary}"
        character_bible_text = "\n".join([f"Name: {c.name}, Role: {c.role}, Background: {c.background}" for c in chars])
        api_keys = parse_api_keys_header(x_gemini_api_keys)

        rel_data = GeminiService.generate_relationship_map(
            raw_outline=project.raw_outline or "",
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            model_name=req.model_name,
            api_keys=api_keys
        )

        # Clear and rebuild
        db.query(models.Relationship).filter_by(project_id=project.id).delete()
        
        saved_rels = []
        for r in rel_data.relationships:
            rel_obj = models.Relationship(
                project_id=project.id,
                char_a_name=r.char_a_name,
                char_b_name=r.char_b_name,
                relationship_type=r.relationship_type,
                intimacy_level=r.intimacy_level,
                trust_level=r.trust_level,
                emotional_bond_level=r.emotional_bond_level,
                conflict_level=r.conflict_level,
                current_emotions=r.current_emotions,
                dynamic_details=r.dynamic_details
            )
            db.add(rel_obj)
            saved_rels.append(rel_obj)
            
        db.commit()
        return [schemas.RelationshipResponse.model_validate(r) for r in saved_rels]
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 6. TIMELINE GENERATION
class TimelineGenRequest(BaseModel):
    project_id: int
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/timeline/generate", response_model=List[schemas.TimelineEventResponse])
def generate_timeline(
    req: TimelineGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    chars = db.query(models.Character).filter_by(project_id=project.id).all()
    if not sb or not chars:
        raise HTTPException(status_code=400, detail="Story Bible and Character Bible must be generated first")

    try:
        story_bible_text = f"Title: {sb.title}\nSummary: {sb.story_summary}"
        character_bible_text = "\n".join([f"Name: {c.name}, Role: {c.role}" for c in chars])
        api_keys = parse_api_keys_header(x_gemini_api_keys)

        timeline_data = GeminiService.generate_timeline(
            raw_outline=project.raw_outline or "",
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            model_name=req.model_name,
            api_keys=api_keys
        )

        db.query(models.TimelineEvent).filter_by(project_id=project.id).delete()
        
        saved_events = []
        for e in timeline_data.events:
            ev_obj = models.TimelineEvent(
                project_id=project.id,
                day_time=e.day_time,
                location=e.location,
                description=e.description,
                characters_involved=e.characters_involved
            )
            db.add(ev_obj)
            saved_events.append(ev_obj)
            
        db.commit()
        return [schemas.TimelineEventResponse.model_validate(ev) for ev in saved_events]
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 7. EMOTIONAL ARC GENERATION
class EmotionalArcGenRequest(BaseModel):
    project_id: int
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/emotional-arcs/generate", response_model=List[schemas.EmotionalArcResponse])
def generate_emotional_arcs(
    req: EmotionalArcGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    chars = db.query(models.Character).filter_by(project_id=project.id).all()
    if not sb or not chars:
        raise HTTPException(status_code=400, detail="Story Bible and Character Bible must be generated first")

    try:
        story_bible_text = f"Title: {sb.title}\nSummary: {sb.story_summary}"
        character_bible_text = "\n".join([f"Name: {c.name}, Role: {c.role}, Motivation: {c.motivations}" for c in chars])
        api_keys = parse_api_keys_header(x_gemini_api_keys)

        arc_data = GeminiService.generate_emotional_arc(
            raw_outline=project.raw_outline or "",
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            model_name=req.model_name,
            api_keys=api_keys
        )

        db.query(models.EmotionalArc).filter_by(project_id=project.id).delete()
        
        saved_arcs = []
        for a in arc_data.emotional_arcs:
            arc_obj = models.EmotionalArc(
                project_id=project.id,
                character_name=a.character_name,
                arc_progression=a.arc_progression
            )
            db.add(arc_obj)
            saved_arcs.append(arc_obj)
            
        db.commit()
        return [schemas.EmotionalArcResponse.model_validate(a) for a in saved_arcs]
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 8. CHAPTER GENERATION
class ChapterGenRequest(BaseModel):
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/chapters/{chapter_id}/generate", response_model=schemas.ChapterResponse)
def generate_chapter_outline(
    chapter_id: int, req: ChapterGenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    chapter = db.query(models.Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    if chapter.is_locked:
        raise HTTPException(status_code=400, detail="Chapter is locked. Please unlock it to regenerate.")

    project = chapter.project
    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    chars = db.query(models.Character).filter_by(project_id=project.id).all()
    rels = db.query(models.Relationship).filter_by(project_id=project.id).all()
    timeline = db.query(models.TimelineEvent).filter_by(project_id=project.id).all()
    arcs = db.query(models.EmotionalArc).filter_by(project_id=project.id).all()

    if not sb or not chars:
        raise HTTPException(status_code=400, detail="Make sure Story Bible Overview and Character Bible are generated first.")

    try:
        # Filter characters and relationships based on raw content
        active_chars, active_rels = GeminiService.filter_context_by_characters(
            chapter.raw_content or "", chars, rels
        )

        # Context formulation
        story_bible_text = f"Title: {sb.title}\nTheme: {sb.core_theme}\nGenre: {sb.genre}\nSetting: {sb.overall_setting}\nSummary: {sb.story_summary}"
        
        # Compact character profiles context
        char_list = []
        for c in active_chars:
            details = [f"Name: {c.name}"]
            if c.age: details.append(f"Age: {c.age}")
            if c.role: details.append(f"Role: {c.role}")
            if c.personality: details.append(f"Personality: {c.personality}")
            if c.trauma: details.append(f"Core Wound/Trauma: {c.trauma}")
            if c.motivations: details.append(f"Motivation: {c.motivations}")
            if c.external_goal: details.append(f"External Goal: {c.external_goal}")
            if c.internal_goal: details.append(f"Internal Goal: {c.internal_goal}")
            if c.speech_style: details.append(f"Speech: {c.speech_style}")
            char_list.append("\n".join(details))
        character_bible_text = "\n\n".join(char_list)
        
        # Compact relationship context with new progression metrics
        rel_list = []
        for r in active_rels:
            details = [
                f"{r.char_a_name} ↔ {r.char_b_name}",
                f"Type: {r.relationship_type or 'N/A'}",
                f"Intimacy: {r.intimacy_level or 0}/10",
                f"Trust: {r.trust_level or 0}/10",
                f"Emotional Bond: {r.emotional_bond_level or 0}/10",
                f"Conflict: {r.conflict_level or 0}/10",
                f"Current Dynamic: {r.dynamic_details or 'N/A'}"
            ]
            rel_list.append("\n".join(details))
        relationship_map_text = "\n\n".join(rel_list)

        timeline_text = "\n".join([f"[{t.day_time} @ {t.location}]: {t.description} (Involved: {t.characters_involved})" for t in timeline])
        emotional_arc_text = "\n".join([f"{a.character_name}: {a.arc_progression}" for a in arcs])

        # Find previous chapter's final state
        previous_chapters_info = "None (This is Chapter 1)"
        prev_chapter = db.query(models.Chapter).filter(
            models.Chapter.project_id == project.id,
            models.Chapter.chapter_number == chapter.chapter_number - 1
        ).first()

        if prev_chapter:
            previous_chapters_info = f"Chapter {prev_chapter.chapter_number} Title: {prev_chapter.title}\n"
            previous_chapters_info += f"Summary: {prev_chapter.summary}\n"
            formatted_state = format_story_state_to_markdown(prev_chapter.final_story_state)
            previous_chapters_info += f"Final Story State:\n{formatted_state}\n"

        api_keys = parse_api_keys_header(x_gemini_api_keys)

        # Generate chapter outline using Gemini Service
        outline_data = GeminiService.generate_chapter_outline(
            chapter_number=chapter.chapter_number,
            target_words=chapter.target_words,
            chapter_raw_content=chapter.raw_content or "",
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            relationship_map_text=relationship_map_text,
            timeline_text=timeline_text,
            emotional_arc_text=emotional_arc_text,
            previous_chapters_info=previous_chapters_info,
            model_name=req.model_name,
            api_keys=api_keys
        )

        # Update Chapter info
        chapter.title = outline_data.title
        chapter.objective = outline_data.objective
        chapter.summary = outline_data.summary
        chapter.character_development = outline_data.character_development
        chapter.chapter_hook = outline_data.chapter_hook
        chapter.initial_story_state = encode_json_field(outline_data.initial_story_state.model_dump())
        chapter.final_story_state = encode_json_field(outline_data.final_story_state.model_dump())

        # Clean existing non-locked scenes in this chapter
        db.query(models.Scene).filter(
            models.Scene.chapter_id == chapter.id,
            models.Scene.is_locked == False
        ).delete()

        # Save new scenes
        for s in outline_data.scenes:
            # Check if there is already a locked scene at this number
            existing_locked = db.query(models.Scene).filter_by(
                chapter_id=chapter.id,
                scene_number=s.scene_number,
                is_locked=True
            ).first()
            if existing_locked:
                # Keep the locked scene instead of overwriting
                continue

            scene_obj = models.Scene(
                chapter_id=chapter.id,
                scene_number=s.scene_number,
                scene_type=s.scene_type,
                characters=encode_json_field(s.characters),
                setting=encode_json_field(s.setting.model_dump()),
                purpose=s.purpose,
                audience_takeaway=s.audience_takeaway,
                events=encode_json_field(s.events),
                character_emotions=encode_json_field([x.model_dump() for x in s.character_emotions]),
                inner_thoughts=encode_json_field([x.model_dump() for x in s.inner_thoughts]),
                highlight_dialogues=encode_json_field([x.model_dump() for x in s.highlight_dialogues]),
                micro_events=encode_json_field(s.micro_events),
                visual_highlight=s.visual_highlight,
                ending_emotion=s.ending_emotion,
                transition_hook=s.transition_hook,
                result=s.result,
                is_locked=False,
                story_state_before=encode_json_field(s.story_state_before.model_dump()),
                story_state_after=encode_json_field(s.story_state_after.model_dump()),
                continuity_check=encode_json_field(s.continuity_check)
            )
            db.add(scene_obj)

        db.commit()
        db.refresh(chapter)
        return format_chapter_response(chapter)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 9. SCENE REGENERATION
class SceneRegenRequest(BaseModel):
    instructions: str
    model_name: Optional[str] = "gemini-2.5-flash"

@app.post("/api/scenes/{scene_id}/regenerate", response_model=schemas.SceneResponse)
def regenerate_scene(
    scene_id: int, req: SceneRegenRequest, db: Session = Depends(get_db), x_gemini_api_keys: Optional[str] = Header(None)
):
    scene = db.query(models.Scene).filter_by(id=scene_id).first()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    if scene.is_locked:
        raise HTTPException(status_code=400, detail="Scene is locked. Unlock it to regenerate.")

    chapter = scene.chapter
    project = chapter.project
    sb = db.query(models.StoryBible).filter_by(project_id=project.id).first()
    chars = db.query(models.Character).filter_by(project_id=project.id).all()

    if not sb or not chars:
        raise HTTPException(status_code=400, detail="Story Bible Overview and Character Bible are required.")

    # Filter characters active in this scene or instructions
    active_text = (scene.characters or "") + " " + req.instructions
    active_chars, _ = GeminiService.filter_context_by_characters(active_text, chars, [])

    # Context setup
    story_bible_text = f"Title: {sb.title}\nTheme: {sb.core_theme}\nGenre: {sb.genre}\nSummary: {sb.story_summary}"
    character_bible_text = "\n".join([f"Name: {c.name}, Personality: {c.personality}" for c in active_chars])

    # Find previous scene's final state
    prev_scene = db.query(models.Scene).filter(
        models.Scene.chapter_id == chapter.id,
        models.Scene.scene_number == scene.scene_number - 1
    ).first()
    previous_scene_after_state = prev_scene.story_state_after if prev_scene else chapter.initial_story_state

    # Find next scene's starting state
    next_scene = db.query(models.Scene).filter(
        models.Scene.chapter_id == chapter.id,
        models.Scene.scene_number == scene.scene_number + 1
    ).first()
    next_scene_before_state = next_scene.story_state_before if next_scene else "{}"

    current_scene_outline = format_scene_response(scene).model_dump_json()
    api_keys = parse_api_keys_header(x_gemini_api_keys)

    try:
        regen_data = GeminiService.regenerate_scene(
            scene_number=scene.scene_number,
            chapter_number=chapter.chapter_number,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            previous_scene_after_state=previous_scene_after_state,
            next_scene_before_state=next_scene_before_state,
            current_scene_outline=current_scene_outline,
            instructions=req.instructions,
            model_name=req.model_name,
            api_keys=api_keys
        )

        # Update scene
        scene.scene_type = regen_data.scene_type
        scene.characters = encode_json_field(regen_data.characters)
        scene.setting = encode_json_field(regen_data.setting.model_dump())
        scene.purpose = regen_data.purpose
        scene.audience_takeaway = regen_data.audience_takeaway
        scene.events = encode_json_field(regen_data.events)
        scene.character_emotions = encode_json_field([x.model_dump() for x in regen_data.character_emotions])
        scene.inner_thoughts = encode_json_field([x.model_dump() for x in regen_data.inner_thoughts])
        scene.highlight_dialogues = encode_json_field([x.model_dump() for x in regen_data.highlight_dialogues])
        scene.micro_events = encode_json_field(regen_data.micro_events)
        scene.visual_highlight = regen_data.visual_highlight
        scene.ending_emotion = regen_data.ending_emotion
        scene.transition_hook = regen_data.transition_hook
        scene.result = regen_data.result
        scene.story_state_before = encode_json_field(regen_data.story_state_before.model_dump())
        scene.story_state_after = encode_json_field(regen_data.story_state_after.model_dump())
        scene.continuity_check = encode_json_field(regen_data.continuity_check)

        db.commit()
        db.refresh(scene)
        return format_scene_response(scene)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")


# 10. CONTINUITY VALIDATION
@app.post("/api/continuity/validate")
def validate_continuity(req: Dict[str, int], db: Session = Depends(get_db)):
    project_id = req.get("project_id")
    if not project_id:
        raise HTTPException(status_code=400, detail="project_id is required")

    project = db.query(models.Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    warnings = []
    chapters = db.query(models.Chapter).filter_by(project_id=project_id).order_by(models.Chapter.chapter_number).all()

    for idx, chap in enumerate(chapters):
        scenes = sorted(chap.scenes, key=lambda s: s.scene_number)
        
        # 1. Compare chapter initial state with scene 1 before state
        if scenes:
            chap_init = decode_json_field(chap.initial_story_state, {})
            scene1_before = decode_json_field(scenes[0].story_state_before, {})
            
            # Simple location check
            chap_loc = chap_init.get("global_state", {}).get("location")
            s1_loc = scene1_before.get("global_state", {}).get("location")
            if chap_loc and s1_loc and chap_loc != s1_loc:
                warnings.append(
                    f"Chapter {chap.chapter_number} starting location '{chap_loc}' does not match Scene 1 starting location '{s1_loc}'"
                )
                
        # 2. Check scene-to-scene transitions
        for i in range(len(scenes) - 1):
            s_curr = scenes[i]
            s_next = scenes[i+1]
            
            state_after = decode_json_field(s_curr.story_state_after, {})
            state_before = decode_json_field(s_next.story_state_before, {})
            
            # Check locations (unless scene transition hook implies teleportation/movement)
            loc_after = state_after.get("global_state", {}).get("location")
            loc_before = state_before.get("global_state", {}).get("location")
            if loc_after and loc_before and loc_after != loc_before:
                # Mismatch in location without transition explanation?
                if not s_curr.transition_hook:
                    warnings.append(
                        f"Chapter {chap.chapter_number}: Scene {s_curr.scene_number} ends in '{loc_after}' but Scene {s_next.scene_number} starts in '{loc_before}' without a transition hook."
                    )

            # Check character states (clothes / props teleportation)
            chars_after = state_after.get("character_states", {})
            chars_before = state_before.get("character_states", {})
            for char_name, c_state_after in chars_after.items():
                if char_name in chars_before:
                    c_state_before = chars_before[char_name]
                    # clothing teleportation check
                    cloth_a = c_state_after.get("clothing")
                    cloth_b = c_state_before.get("clothing")
                    if cloth_a and cloth_b and cloth_a != cloth_b:
                        warnings.append(
                            f"Chapter {chap.chapter_number}: Character '{char_name}' changes clothing from '{cloth_a}' to '{cloth_b}' instantaneously between Scene {s_curr.scene_number} and Scene {s_next.scene_number}."
                        )
                        
        # 3. Compare chapter final state with last scene's final state
        if scenes:
            chap_final = decode_json_field(chap.final_story_state, {})
            scene_last_after = decode_json_field(scenes[-1].story_state_after, {})
            chap_final_loc = chap_final.get("global_state", {}).get("location")
            last_scene_loc = scene_last_after.get("global_state", {}).get("location")
            if chap_final_loc and last_scene_loc and chap_final_loc != last_scene_loc:
                warnings.append(
                    f"Chapter {chap.chapter_number} final location '{chap_final_loc}' does not match last scene ending location '{last_scene_loc}'"
                )

        # 4. Compare chapter-to-chapter transition
        if idx < len(chapters) - 1:
            chap_next = chapters[idx+1]
            c_final = decode_json_field(chap.final_story_state, {})
            c_next_init = decode_json_field(chap_next.initial_story_state, {})
            
            loc_f = c_final.get("global_state", {}).get("location")
            loc_i = c_next_init.get("global_state", {}).get("location")
            if loc_f and loc_i and loc_f != loc_i:
                # If chapter location changes, it's normal but good to note if characters teleport without explanation
                pass

    return {"status": "success" if not warnings else "warnings", "warnings": warnings}


# 11. UPDATE SCENE
@app.put("/api/scenes/{scene_id}", response_model=schemas.SceneResponse)
def update_scene(scene_id: int, req: schemas.SceneCreate, db: Session = Depends(get_db)):
    scene = db.query(models.Scene).filter_by(id=scene_id).first()
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    scene.scene_type = req.scene_type
    scene.characters = encode_json_field(req.characters)
    scene.setting = encode_json_field(req.setting)
    scene.purpose = req.purpose
    scene.audience_takeaway = req.audience_takeaway
    scene.events = encode_json_field(req.events)
    scene.character_emotions = encode_json_field(req.character_emotions)
    scene.inner_thoughts = encode_json_field(req.inner_thoughts)
    scene.highlight_dialogues = encode_json_field(req.highlight_dialogues)
    scene.micro_events = encode_json_field(req.micro_events)
    scene.visual_highlight = req.visual_highlight
    scene.ending_emotion = req.ending_emotion
    scene.transition_hook = req.transition_hook
    scene.result = req.result
    scene.is_locked = req.is_locked
    scene.story_state_before = encode_json_field(req.story_state_before)
    scene.story_state_after = encode_json_field(req.story_state_after)
    scene.continuity_check = encode_json_field(req.continuity_check)

    db.commit()
    db.refresh(scene)
    return format_scene_response(scene)


# 12. UPDATE CHAPTER
class ChapterUpdateDetails(BaseModel):
    title: Optional[str] = None
    target_words: Optional[int] = None
    raw_content: Optional[str] = None
    objective: Optional[str] = None
    summary: Optional[str] = None
    character_development: Optional[str] = None
    chapter_hook: Optional[str] = None
    is_locked: Optional[bool] = None
    initial_story_state: Optional[Dict[str, Any]] = None
    final_story_state: Optional[Dict[str, Any]] = None

@app.put("/api/chapters/{chapter_id}", response_model=schemas.ChapterResponse)
def update_chapter(chapter_id: int, req: ChapterUpdateDetails, db: Session = Depends(get_db)):
    chapter = db.query(models.Chapter).filter_by(id=chapter_id).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    if req.title is not None:
        chapter.title = req.title
    if req.target_words is not None:
        chapter.target_words = req.target_words
    if req.raw_content is not None:
        chapter.raw_content = req.raw_content
    if req.objective is not None:
        chapter.objective = req.objective
    if req.summary is not None:
        chapter.summary = req.summary
    if req.character_development is not None:
        chapter.character_development = req.character_development
    if req.chapter_hook is not None:
        chapter.chapter_hook = req.chapter_hook
    if req.is_locked is not None:
        chapter.is_locked = req.is_locked
    if req.initial_story_state is not None:
        chapter.initial_story_state = encode_json_field(req.initial_story_state)
    if req.final_story_state is not None:
        chapter.final_story_state = encode_json_field(req.final_story_state)

    db.commit()
    db.refresh(chapter)
    return format_chapter_response(chapter)


# 13. EXPORT PROJECT
class ExportRequest(BaseModel):
    project_id: int
    format: str  # "json" | "markdown" | "txt"

@app.post("/api/export")
def export_project(req: ExportRequest, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter_by(id=req.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    formatted = format_project_response(project, db)

    if req.format.lower() == "json":
        return {"filename": f"{project.name.replace(' ', '_')}.json", "content": formatted.model_dump()}

    elif req.format.lower() == "markdown" or req.format.lower() == "txt":
        sb = formatted.story_bible
        md = f"# MANGA PRODUCTION OUTLINE: {project.name}\n\n"
        
        if sb:
            md += "## STORY BIBLE OVERVIEW\n"
            md += f"- **Title**: {sb.title}\n"
            md += f"- **Genre**: {sb.genre}\n"
            md += f"- **Core Theme**: {sb.core_theme}\n"
            md += f"- **Central Message**: {sb.central_message}\n"
            md += f"- **Emotional Tone**: {sb.emotional_tone}\n"
            md += f"- **POV**: {sb.pov}\n"
            md += f"- **Overall Setting**: {sb.overall_setting}\n"
            md += f"- **Summary**: {sb.story_summary}\n\n"

        md += "## CHARACTER BIBLE\n"
        for c in formatted.characters:
            md += f"### {c.name} (Age: {c.age}, Role: {c.role})\n"
            if c.original_name:
                md += f"- **Original Name**: {c.original_name}\n"
            md += f"- **Personality**: {c.personality}\n"
            md += f"- **Appearance**: {c.appearance}\n"
            md += f"- **Background**: {c.background}\n"
            md += f"- **Trauma**: {c.trauma}\n"
            md += f"- **Internal Conflict**: {c.internal_conflict}\n"
            md += f"- **External Goal**: {c.external_goal}\n"
            md += f"- **Internal Goal**: {c.internal_goal}\n"
            md += f"- **Speech Style**: {c.speech_style}\n\n"

        md += "## RELATIONSHIP MAP\n"
        for r in formatted.relationships:
            md += f"- **{r.char_a_name} ↔ {r.char_b_name}**: {r.relationship_type} (Intimacy: {r.intimacy_level}/10)\n"
            md += f"  - *Emotions*: {r.current_emotions}\n"
            md += f"  - *Dynamics*: {r.dynamic_details}\n\n"

        md += "## TIMELINE\n"
        for t in formatted.timeline_events:
            md += f"- **{t.day_time}** ({t.location}): {t.description} *(Characters: {t.characters_involved})*\n"
        md += "\n"

        md += "## EMOTIONAL ARCS\n"
        for a in formatted.emotional_arcs:
            md += f"- **{a.character_name}**: {a.arc_progression}\n"
        md += "\n"

        md += "## DETAILED CHAPTER OUTLINES\n"
        for chap in formatted.chapters:
            md += f"### CHAPTER {chap.chapter_number}: {chap.title}\n"
            md += f"- **Target Words**: {chap.target_words}\n"
            md += f"- **Objective**: {chap.objective}\n"
            md += f"- **Summary**: {chap.summary}\n"
            md += f"- **Character Development**: {chap.character_development}\n"
            md += f"- **Hook**: {chap.chapter_hook}\n\n"

            md += "#### SCENES BREAKDOWN\n"
            for s in chap.scenes:
                md += f"##### Scene {s.scene_number}: [{s.scene_type}]\n"
                md += f"- **Characters Present**: {', '.join(s.characters)}\n"
                md += f"- **Setting**: {s.setting.get('location', '')} | {s.setting.get('time', '')} | {s.setting.get('weather', '')}\n"
                md += f"- **Purpose**: {s.purpose}\n"
                md += f"- **Audience Takeaway**: {s.audience_takeaway}\n"
                
                md += "- **Events Sequence**:\n"
                for ev in s.events:
                    md += f"  1. {ev}\n"
                
                md += "- **Highlight Dialogues**:\n"
                for dia in s.highlight_dialogues:
                    md += f"  - *{dia.get('character_name')}:* \"{dia.get('dialogue')}\"\n"
                
                md += "- **Micro Events**:\n"
                for me in s.micro_events:
                    md += f"  - {me}\n"
                
                md += f"- **Visual Highlight**: {s.visual_highlight}\n"
                md += f"- **Ending Emotion**: {s.ending_emotion}\n"
                md += f"- **Transition Hook**: {s.transition_hook}\n"
                md += f"- **Result**: {s.result}\n"
                md += "\n"

        filename = f"{project.name.replace(' ', '_')}.md"
        return {"filename": filename, "content": md}

    else:
        raise HTTPException(status_code=400, detail="Unsupported export format")
