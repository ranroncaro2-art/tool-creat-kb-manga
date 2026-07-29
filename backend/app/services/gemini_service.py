import os
import re
import time
import json
import logging
from typing import List, Dict, Any, Type, Optional
from pydantic import BaseModel
from dotenv import load_dotenv
import google.generativeai as genai
from google.api_core.exceptions import GoogleAPIError, ResourceExhausted, InvalidArgument

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

import threading

class KeyUsage:
    def __init__(self):
        self.requests_minute: List[float] = []
        self.tokens_minute: List[tuple[float, int]] = []
        self.requests_today: List[float] = []

    def clean_old_records(self, now: float):
        self.requests_minute = [t for t in self.requests_minute if now - t < 60.0]
        self.tokens_minute = [(t, tok) for t, tok in self.tokens_minute if now - t < 60.0]
        self.requests_today = [t for t in self.requests_today if now - t < 86400.0]

    def get_rpm(self, now: float) -> int:
        self.clean_old_records(now)
        return len(self.requests_minute)

    def get_tpm(self, now: float) -> int:
        self.clean_old_records(now)
        return sum(tok for _, tok in self.tokens_minute)

    def get_rpd(self, now: float) -> int:
        self.clean_old_records(now)
        return len(self.requests_today)

    def add_request(self, now: float, estimated_tokens: int):
        self.requests_minute.append(now)
        self.tokens_minute.append((now, estimated_tokens))
        self.requests_today.append(now)


class KeyPoolManager:
    def __init__(self, keys: Optional[List[str]] = None):
        self.keys: List[str] = []
        self.cooldowns: Dict[str, float] = {}
        self.usages: Dict[str, KeyUsage] = {}
        self.current_index = 0
        if keys is not None:
            self.keys = keys
            logger.info(f"Initialized KeyPoolManager with custom user override keys: {len(self.keys)}")
        else:
            self.load_keys()

    def load_keys(self):
        # Reload environment variables from .env file dynamically
        load_dotenv(override=True)
        # Check GEMINI_API_KEYS first, then GEMINI_API_KEY
        keys_str = os.getenv("GEMINI_API_KEYS", os.getenv("GEMINI_API_KEY", ""))
        if keys_str:
            self.keys = [k.strip() for k in re.split(r'[\s,;]+', keys_str) if k.strip()]
        logger.info(f"Loaded {len(self.keys)} Gemini API keys from environment.")

    def get_key(self, model_name: str = "gemini-2.5-flash") -> str:
        if not self.keys:
            raise ValueError("No Gemini API keys configured. Please set GEMINI_API_KEY in .env file or input them in the UI settings.")

        if "2.5-flash" in model_name:
            rpm_limit = 5
            tpm_limit = 250000
            rpd_limit = 20
        else:
            rpm_limit = 15
            tpm_limit = 100000
            rpd_limit = 100

        logger.info(f"[KeyPoolManager] Checking {len(self.keys)} keys for model={model_name} (Limits - RPM:{rpm_limit}, TPM:{tpm_limit}, RPD:{rpd_limit})")

        max_attempts = 12
        for attempt in range(max_attempts):
            now = time.time()
            for i in range(len(self.keys)):
                idx = (self.current_index + i) % len(self.keys)
                key = self.keys[idx]
                key_prefix = key[:8]
                
                # Check cooldown
                cooldown_until = self.cooldowns.get(key, 0)
                if now < cooldown_until:
                    logger.info(f"[KeyPoolManager] Key {key_prefix}... skipped. Cooldown remaining: {int(cooldown_until - now)}s")
                    continue
                    
                # Check limits
                usage = self.usages.setdefault(key, KeyUsage())
                curr_rpm = usage.get_rpm(now)
                curr_tpm = usage.get_tpm(now)
                curr_rpd = usage.get_rpd(now)
                
                if curr_rpm >= rpm_limit:
                    logger.info(f"[KeyPoolManager] Key {key_prefix}... skipped. Current RPM ({curr_rpm}) >= Limit ({rpm_limit})")
                    continue
                if curr_tpm >= tpm_limit:
                    logger.info(f"[KeyPoolManager] Key {key_prefix}... skipped. Current TPM ({curr_tpm}) >= Limit ({tpm_limit})")
                    continue
                if curr_rpd >= rpd_limit:
                    logger.info(f"[KeyPoolManager] Key {key_prefix}... skipped. Current RPD ({curr_rpd}) >= Limit ({rpd_limit})")
                    continue
                    
                self.current_index = (idx + 1) % len(self.keys)
                logger.info(f"[KeyPoolManager] Selected key {key_prefix}... (Current usage - RPM:{curr_rpm}, TPM:{curr_tpm}, RPD:{curr_rpd})")
                return key
                
            logger.warning(f"[KeyPoolManager] All keys rate limited or on cooldown. Attempt {attempt + 1}/{max_attempts}. Waiting 5 seconds...")
            time.sleep(5.0)

        logger.warning(f"[KeyPoolManager] Force fallback to key {self.keys[self.current_index][:8]}... due to timeout.")
        return self.keys[self.current_index]

    def report_failure(self, key: str, is_rate_limit: bool = True):
        cooldown_time = 60.0 if is_rate_limit else 300.0
        self.cooldowns[key] = time.time() + cooldown_time
        logger.warning(f"Key {key[:8]}... put on cooldown for {cooldown_time}s")

    def record_usage(self, key: str, prompt_text: str, response_text: str = "", exact_tokens: Optional[int] = None):
        now = time.time()
        usage = self.usages.setdefault(key, KeyUsage())
        if exact_tokens is not None:
            tokens = exact_tokens
        else:
            tokens = int((len(prompt_text) + len(response_text)) / 4)
        usage.add_request(now, tokens)


gemini_concurrency_semaphore = threading.Semaphore(3)


key_manager = KeyPoolManager()


def _clean_schema_dict(schema: Any) -> Any:
    if isinstance(schema, dict):
        return {
            k: _clean_schema_dict(v)
            for k, v in schema.items()
            if k != "default"
        }
    elif isinstance(schema, list):
        return [_clean_schema_dict(v) for v in schema]
    return schema


class GeminiService:
    @staticmethod
    def _read_prompt(filename: str) -> str:
        prompt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts", filename)
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read prompt file {filename}: {e}")
            raise

    @staticmethod
    def _call_gemini_with_retry(
        prompt: str,
        response_schema: Type[BaseModel],
        model_name: str = "gemini-2.5-flash",
        max_retries: int = 5,
        api_keys: Optional[List[str]] = None
    ) -> BaseModel:
        # Determine manager to use
        if api_keys and len(api_keys) > 0:
            manager = KeyPoolManager(keys=api_keys)
        else:
            manager = key_manager
            # Fallback load if empty
            if not manager.keys:
                manager.load_keys()

        # Convert response_schema to a dictionary and recursively strip default values
        from google.generativeai.types import content_types
        raw_schema = content_types._schema_for_class(response_schema)
        cleaned_schema = _clean_schema_dict(raw_schema)

        # Acquire concurrency semaphore to serialize/throttle requests to the model pool
        logger.info(f"[GeminiService] Acquiring concurrency semaphore (Limit: 3 concurrent requests)...")
        with gemini_concurrency_semaphore:
            logger.info(f"[GeminiService] Semaphore acquired. Executing call...")
            backoff = 2.0
            num_keys = len(manager.keys) if manager.keys else 1
            max_attempts = max(max_retries, num_keys + 3)
            for attempt in range(max_attempts):
                key = manager.get_key(model_name=model_name)
                try:
                    # Configure API key for this request
                    genai.configure(api_key=key)
                    
                    model = genai.GenerativeModel(model_name)
                    logger.info(f"[GeminiService] Calling {model_name} (Attempt {attempt + 1}/{max_attempts}) using key {key[:8]}...")
                    logger.info(f"[GeminiService] Prompt length: {len(prompt)} characters. Response Schema: {response_schema.__name__}")
                    
                    start_time = time.time()
                    response = model.generate_content(
                        prompt,
                        generation_config=genai.types.GenerationConfig(
                            response_mime_type="application/json",
                            response_schema=cleaned_schema,
                            temperature=0.7,
                        ),
                        safety_settings={
                            "HARM_CATEGORY_HARASSMENT": "BLOCK_NONE",
                            "HARM_CATEGORY_HATE_SPEECH": "BLOCK_NONE",
                            "HARM_CATEGORY_SEXUALLY_EXPLICIT": "BLOCK_NONE",
                            "HARM_CATEGORY_DANGEROUS_CONTENT": "BLOCK_NONE",
                        }
                    )
                    duration = time.time() - start_time
                    logger.info(f"[GeminiService] Call returned in {duration:.2f} seconds.")
                    
                    # Safely check response candidates first to avoid raw ValueError from SDK
                    if not response.candidates:
                        feedback = getattr(response, 'prompt_feedback', 'No feedback available')
                        raise ValueError(f"Gemini returned empty response (no candidates). Prompt feedback: {feedback}")
                        
                    candidate = response.candidates[0]
                    if candidate.finish_reason and candidate.finish_reason.name not in ("STOP", "MAX_TOKENS"):
                        raise ValueError(f"Gemini generation stopped unexpectedly. Finish reason: {candidate.finish_reason.name}")
                        
                    if not response.text:
                        raise ValueError("Gemini returned empty response text.")
                    
                    # Parse output through Pydantic
                    parsed_data = response_schema.model_validate_json(response.text)
                    logger.info(f"[GeminiService] Pydantic schema validation successful.")
                    
                    # Record successful token usage
                    exact_tokens = None
                    try:
                        if response.usage_metadata:
                            exact_tokens = response.usage_metadata.prompt_token_count + response.usage_metadata.candidates_token_count
                            logger.info(f"[GeminiService] Usage: Input tokens={response.usage_metadata.prompt_token_count}, Output tokens={response.usage_metadata.candidates_token_count}, Total={exact_tokens}")
                    except Exception as token_err:
                        logger.warning(f"[GeminiService] Could not parse usage metadata: {token_err}")
                        
                    manager.record_usage(key, prompt, response.text, exact_tokens=exact_tokens)
                    return parsed_data

                except ResourceExhausted as e:
                    logger.warning(f"[GeminiService] [429 Rate Limit] Hit on key {key[:8]}...: {e}")
                    manager.report_failure(key, is_rate_limit=True)
                    if attempt >= num_keys - 1:
                        logger.info(f"[GeminiService] All keys exhausted. Backing off for {backoff} seconds before retry...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        logger.info(f"[GeminiService] Immediately trying next available key...")
                except InvalidArgument as e:
                    logger.error(f"[GeminiService] [400 Invalid Argument / Key Error] on key {key[:8]}...: {e}")
                    manager.report_failure(key, is_rate_limit=False)
                    if attempt >= num_keys - 1:
                        logger.info(f"[GeminiService] All keys exhausted. Backing off for {backoff} seconds before retry...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        logger.info(f"[GeminiService] Immediately trying next available key...")
                except GoogleAPIError as e:
                    logger.warning(f"[GeminiService] [Google API Error] on key {key[:8]}...: {e}")
                    manager.report_failure(key, is_rate_limit=False)
                    if attempt >= num_keys - 1:
                        logger.info(f"[GeminiService] All keys exhausted. Backing off for {backoff} seconds before retry...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        logger.info(f"[GeminiService] Immediately trying next available key...")
                except json.JSONDecodeError as e:
                    logger.warning(f"[GeminiService] [JSON Decode Error] on key {key[:8]}...: {e}. Raw response: {response.text[:200]}...")
                    if attempt >= num_keys - 1:
                        logger.info(f"[GeminiService] All keys exhausted. Backing off for {backoff} seconds before retry...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        logger.info(f"[GeminiService] Immediately trying next available key...")
                except Exception as e:
                    logger.error(f"[GeminiService] [Unexpected Error] on key {key[:8]}...: {e}", exc_info=True)
                    manager.report_failure(key, is_rate_limit=False)
                    if attempt >= num_keys - 1:
                        logger.info(f"[GeminiService] All keys exhausted. Backing off for {backoff} seconds before retry...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        logger.info(f"[GeminiService] Immediately trying next available key...")

        raise RuntimeError("Failed to get valid response from Gemini after multiple attempts.")

    @staticmethod
    def filter_context_by_characters(raw_content: str, chars: List[Any], rels: List[Any]) -> tuple[List[Any], List[Any]]:
        """
        Scans raw content for character names and filters characters and relationships accordingly.
        """
        logger.info(f"[ContextFilter] Starting context filtering. Total chars: {len(chars)}, Total relationships: {len(rels)}")
        if not chars:
            return [], []
            
        present_chars = []
        content_lower = raw_content.lower()
        
        for char in chars:
            name_lower = char.name.lower()
            pattern = rf"(?<![a-zA-Z0-9_]){re.escape(name_lower)}(?![a-zA-Z0-9_])"
            if re.search(pattern, content_lower):
                present_chars.append(char)
                logger.info(f"[ContextFilter] Detected character '{char.name}' mentioned in raw content.")
            elif char.role and any(role_word in char.role.lower() for role_word in ("protagonist", "antagonist", "main", "chủ chốt")):
                present_chars.append(char)
                logger.info(f"[ContextFilter] Retaining core character '{char.name}' (Role: {char.role}) by default.")
                
        if not present_chars:
            present_chars = chars
            logger.info("[ContextFilter] No characters matched. Falling back to all characters.")
            
        present_names = {c.name.lower() for c in present_chars}
        
        filtered_rels = [
            r for r in rels
            if r.char_a_name.lower() in present_names and r.char_b_name.lower() in present_names
        ]
        
        if not filtered_rels:
            filtered_rels = [
                r for r in rels
                if r.char_a_name.lower() in present_names or r.char_b_name.lower() in present_names
            ]
            
        logger.info(f"[ContextFilter] Filtering complete. Active chars: {len(present_chars)}/{len(chars)}, Active relationships: {len(filtered_rels)}/{len(rels)}")
        return present_chars, filtered_rels

    @classmethod
    def generate_story_bible(
        cls, raw_outline: str, model_name: str = "gemini-2.5-flash", api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("story_bible.txt")
        prompt = prompt_tpl.format(raw_outline=raw_outline)
        
        from ..schemas import StoryBibleAISchema
        return cls._call_gemini_with_retry(prompt, StoryBibleAISchema, model_name, api_keys=api_keys)

    @classmethod
    def generate_character_bible(
        cls,
        raw_outline: str,
        story_bible_text: str,
        remake_japanese: bool = False,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("character_bible.txt")
        
        if remake_japanese:
            remake_instructions = (
                "REMAPPING REQUIRED: Rename all characters to authentic modern Japanese names. "
                "Keep their core ages and roles identical. Add high-fidelity modern manga nuances: "
                "subtle micro-behaviors, dialogue subtext, visual panel cues, and deep psychological layers."
            )
        else:
            remake_instructions = "Keep characters as they are. Expand their details and backgrounds."
            
        prompt = prompt_tpl.format(
            raw_outline=raw_outline,
            story_bible_text=story_bible_text,
            remake_instructions=remake_instructions
        )
        
        from ..schemas import CharacterBibleAISchema
        return cls._call_gemini_with_retry(prompt, CharacterBibleAISchema, model_name, api_keys=api_keys)

    @classmethod
    def generate_relationship_map(
        cls,
        raw_outline: str,
        story_bible_text: str,
        character_bible_text: str,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("relationship_map.txt")
        prompt = prompt_tpl.format(
            raw_outline=raw_outline,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text
        )
        
        from ..schemas import RelationshipMapAISchema
        return cls._call_gemini_with_retry(prompt, RelationshipMapAISchema, model_name, api_keys=api_keys)

    @classmethod
    def generate_timeline(
        cls,
        raw_outline: str,
        story_bible_text: str,
        character_bible_text: str,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("timeline.txt")
        prompt = prompt_tpl.format(
            raw_outline=raw_outline,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text
        )
        
        from ..schemas import TimelineAISchema
        return cls._call_gemini_with_retry(prompt, TimelineAISchema, model_name, api_keys=api_keys)

    @classmethod
    def generate_emotional_arc(
        cls,
        raw_outline: str,
        story_bible_text: str,
        character_bible_text: str,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("emotional_arc.txt")
        prompt = prompt_tpl.format(
            raw_outline=raw_outline,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text
        )
        
        from ..schemas import EmotionalArcsAISchema
        return cls._call_gemini_with_retry(prompt, EmotionalArcsAISchema, model_name, api_keys=api_keys)

    @classmethod
    def generate_chapter_outline(
        cls,
        chapter_number: int,
        target_words: int,
        chapter_raw_content: str,
        story_bible_text: str,
        character_bible_text: str,
        relationship_map_text: str,
        timeline_text: str,
        emotional_arc_text: str,
        previous_chapters_info: str,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("chapter_outline.txt")
        prompt = prompt_tpl.format(
            chapter_number=chapter_number,
            target_words=target_words,
            chapter_raw_content=chapter_raw_content,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            relationship_map_text=relationship_map_text,
            timeline_text=timeline_text,
            emotional_arc_text=emotional_arc_text,
            previous_chapters_info=previous_chapters_info
        )
        
        from ..schemas import ChapterOutlineAISchema
        return cls._call_gemini_with_retry(prompt, ChapterOutlineAISchema, model_name, api_keys=api_keys)

    @classmethod
    def regenerate_scene(
        cls,
        scene_number: int,
        chapter_number: int,
        story_bible_text: str,
        character_bible_text: str,
        previous_scene_after_state: str,
        next_scene_before_state: str,
        current_scene_outline: str,
        instructions: str,
        model_name: str = "gemini-2.5-flash",
        api_keys: Optional[List[str]] = None
    ) -> Any:
        prompt_tpl = cls._read_prompt("scene_regenerate.txt")
        prompt = prompt_tpl.format(
            scene_number=scene_number,
            chapter_number=chapter_number,
            story_bible_text=story_bible_text,
            character_bible_text=character_bible_text,
            previous_scene_after_state=previous_scene_after_state,
            next_scene_before_state=next_scene_before_state,
            current_scene_outline=current_scene_outline,
            instructions=instructions
        )
        
        from ..schemas import SceneAISchema
        return cls._call_gemini_with_retry(prompt, SceneAISchema, model_name, api_keys=api_keys)
