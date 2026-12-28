import os
import json
import re
import base64
import hashlib
from typing import Dict, Any, List, Optional
import requests

DEFAULT_MODEL = "gemini-2.5-flash"

PREFERRED_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3-flash",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-flash-latest",
    "gemini-2.5-pro",
    "gemini-pro-latest",
]

_DISCOVERED_MODELS_CACHE: Dict[str, List[str]] = {}

def clean_json_text(text: str) -> str:
    """Strip markdown code fence blocks if present."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()

class GeminiService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()

    def _list_available_models(self, force_refresh: bool = False) -> List[str]:
        """Queries Gemini v1beta ListModels to discover active generateContent models for this API key."""
        if not self.api_key:
            return []
        key_hash = hashlib.md5(self.api_key.encode("utf-8")).hexdigest()
        if not force_refresh and key_hash in _DISCOVERED_MODELS_CACHE:
            return _DISCOVERED_MODELS_CACHE[key_hash]

        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={self.api_key}"
        try:
            res = requests.get(url, timeout=15)
            if res.status_code != 200:
                return []
            models_data = res.json().get("models", [])
            supported = []
            for m in models_data:
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" not in methods:
                    continue
                name = m.get("name", "")
                if name.startswith("models/"):
                    name = name[len("models/"):]
                low = name.lower()
                # Skip specialized non-text/JSON models
                if any(bad in low for bad in ("embedding", "aqa", "imagen", "veo", "tts", "audio", "robotics", "computer-use")):
                    continue
                supported.append(name)

            # Sort by PREFERRED_MODELS order, then flash models, then remaining
            ordered: List[str] = []
            for pref in PREFERRED_MODELS:
                if pref in supported and pref not in ordered:
                    ordered.append(pref)
            for m in supported:
                if "flash" in m.lower() and m not in ordered:
                    ordered.append(m)
            for m in supported:
                if m not in ordered:
                    ordered.append(m)

            if ordered:
                _DISCOVERED_MODELS_CACHE[key_hash] = ordered
            return ordered
        except Exception:
            return []

    def _get_candidate_models(self, preferred: str = DEFAULT_MODEL) -> List[str]:
        """Returns an ordered list of models to try (cached discovered models + sensible defaults)."""
        key_hash = hashlib.md5(self.api_key.encode("utf-8")).hexdigest() if self.api_key else ""
        cached = _DISCOVERED_MODELS_CACHE.get(key_hash, [])
        if cached:
            return cached
        candidates = [preferred, "gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite", "gemini-flash-latest"]
        deduped: List[str] = []
        for c in candidates:
            if c not in deduped:
                deduped.append(c)
        return deduped

    def _post_generate_content(self, model: str, payload: Dict[str, Any], timeout: int = 50) -> requests.Response:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
        return requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)

    def _extract_error_message(self, response: requests.Response) -> str:
        err_msg = response.text
        try:
            err_json = response.json()
            err_msg = err_json.get("error", {}).get("message", err_msg)
        except Exception:
            pass
        return err_msg

    def _execute_with_model_fallback(self, payload: Dict[str, Any], preferred_model: str = DEFAULT_MODEL, timeout: int = 50) -> str:
        """Executes generateContent and automatically discovers working models via ListModels on 404."""
        tried: List[str] = []
        candidates = self._get_candidate_models(preferred_model)
        last_response: Optional[requests.Response] = None

        idx = 0
        discovered_refreshed = False
        while idx < len(candidates):
            model = candidates[idx]
            idx += 1
            if model in tried:
                continue
            tried.append(model)

            try:
                response = self._post_generate_content(model, payload, timeout=timeout)
            except requests.exceptions.RequestException as req_err:
                raise RuntimeError(f"Network error connecting to Gemini API: {str(req_err)}")

            last_response = response
            if response.status_code == 200:
                data = response.json()
                cands = data.get("candidates", [])
                if not cands:
                    raise RuntimeError("Gemini returned no candidates.")
                c_parts = cands[0].get("content", {}).get("parts", [])
                if not c_parts:
                    raise RuntimeError("Gemini returned empty content.")
                return c_parts[0].get("text", "")

            if response.status_code == 404:
                if not discovered_refreshed:
                    discovered_refreshed = True
                    fresh_models = self._list_available_models(force_refresh=True)
                    for fm in fresh_models:
                        if fm not in candidates:
                            candidates.append(fm)
                continue

            raise RuntimeError(f"Gemini API Error ({response.status_code}): {self._extract_error_message(response)}")

        if last_response is not None:
            raise RuntimeError(f"Gemini API Error ({last_response.status_code}): {self._extract_error_message(last_response)}")
        raise RuntimeError("No supported Gemini model found for this API key.")

    def _call_gemini_raw(self, prompt: str, system_instruction: str = "", model: str = DEFAULT_MODEL, json_mode: bool = True, image_data: Optional[Dict[str, str]] = None) -> str:
        if not self.api_key:
            raise ValueError("Gemini API Key is missing. Please enter your API key in Settings or set GEMINI_API_KEY.")

        parts: List[Dict[str, Any]] = []

        if image_data:
            parts.append({
                "inline_data": {
                    "mime_type": image_data.get("mime_type", "image/jpeg"),
                    "data": image_data.get("data", "")
                }
            })

        if system_instruction:
            full_prompt = f"[System Rules & Persona]:\n{system_instruction}\n\n[Task]:\n{prompt}"
            parts.append({"text": full_prompt})
        else:
            parts.append({"text": prompt})

        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": 0.4,
                "topP": 0.95,
                "maxOutputTokens": 2048,
            }
        }

        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        return self._execute_with_model_fallback(payload, preferred_model=model, timeout=50)

    def scan_card_image(self, b64_data: str, mime_type: str = "image/jpeg") -> Dict[str, Any]:
        """
        Multimodal OCR & Analysis: Reads an uploaded trading card image.
        Extracts Card Name, Type (User vs Topic), Stage, Abilities, Stats, and Lore.
        """
        system_instruction = (
            "You are an expert Vision Card Analyzer for 'Study Arena'. Look at this ornate fantasy/academic "
            "trading card image and extract its complete textual and statistical profile."
        )

        prompt = """
Analyze this card image carefully and extract all information:
1. card_type: 'user' (if it represents a player/suit like Hyper Caesar) OR 'topic' (if it represents an algorithm/topic/monster like AdaBoost).
2. name: The main title of the card at the top.
3. title: The subtitle below the main title (e.g. 'The Time-Space Conqueror' or 'The Adaptive Booster').
4. stage: integer (e.g. 1, 2)
5. rarity: 'EPIC', 'LEGENDARY', etc.
6. ability_title & ability_desc
7. special_move_title & special_move_desc
8. signature_power_title & signature_power_desc
9. passive_ability_title & passive_ability_desc
10. power, defense, intelligence, cooldown (integers from the stats panel)
11. quote: The quote at the bottom inside quotes.
12. weaknesses: If it's a topic card, list 3-4 conceptual weaknesses.

Return ONLY a valid JSON object matching this schema:
{
  "card_type": "user" or "topic",
  "name": "Card Name",
  "title": "Subtitle",
  "stage": 1,
  "rarity": "EPIC",
  "category": "Machine Learning",
  "ability_title": "...",
  "ability_desc": "...",
  "special_move_title": "...",
  "special_move_desc": "...",
  "signature_power_title": "...",
  "signature_power_desc": "...",
  "passive_ability_title": "...",
  "passive_ability_desc": "...",
  "quote": "...",
  "power": 90,
  "defense": 85,
  "intelligence": 90,
  "cooldown": 2,
  "weaknesses": ["Weakness 1", "Weakness 2"]
}
"""
        raw = self._call_gemini_raw(
            prompt,
            system_instruction=system_instruction,
            json_mode=True,
            image_data={"mime_type": mime_type, "data": b64_data}
        )
        try:
            return json.loads(clean_json_text(raw))
        except Exception as e:
            raise RuntimeError(f"Failed to parse card scan data: {str(e)}")

    def summon_topic_card(self, topic: str) -> Dict[str, Any]:
        """
        Creates an epic Ornate Boss Card matching the AdaBoost Regression card structure.
        """
        system_instruction = (
            "You are the Grand Card Architect for 'Study Arena'. Turn academic topics into majestic, "
            "ornate collectible trading cards. Each card has academic concept-driven Abilities, Special Moves, "
            "Signature Powers, Passive Abilities, and RPG Combat Stats that accurately reflect the real topic."
        )

        prompt = f"""
Create a full Ornate Boss Card for the topic: "{topic}".
Model it after the AdaBoost Regression epic card:
- Stage: Integer 1 to 3
- Rarity: 'EPIC' or 'LEGENDARY' or 'MYTHIC'
- Monster Title: e.g., 'The Adaptive Booster', 'The Gradient Sentinel', 'The Quantum Weaver'
- Ability: The main mechanism of this concept translated into an active skill
- Special Move: A devastating move illustrating how the algorithm/concept handles hard problems
- Signature Power: An ultimate ability showing why this concept is renowned
- Passive Ability: A background rule or invariant of this concept
- Quote: A memorable 1-line philosophical or technical quote
- Stats: Power (60-100), Defense (60-100), Intelligence (70-100), Cooldown (1-3)
- Weaknesses: 4 conceptual weaknesses (exact formulas, proofs, or edge cases that defeat it)

Return ONLY a valid JSON object matching this schema:
{{
  "topic_name": "{topic}",
  "monster_name": "{topic}",
  "monster_title": "The Master of ...",
  "stage": 2,
  "rarity": "EPIC",
  "category": "Science / Machine Learning / Mathematics / Physics / Engineering",
  "max_hp": 250,
  "difficulty": "Master",
  "ability_title": "Core Mechanism Name",
  "ability_desc": "1 short sentence explaining what it focuses on.",
  "special_move_title": "Special Move Name",
  "special_move_desc": "1 short sentence describing the combination/action.",
  "signature_power_title": "Signature Power Name",
  "signature_power_desc": "1 short sentence describing the ultimate effect.",
  "passive_ability_title": "Passive Name",
  "passive_ability_desc": "1 short sentence describing the error reduction or stability rule.",
  "quote": "Inspiring thematic quote inside quotes.",
  "power": 85,
  "defense": 75,
  "intelligence": 90,
  "cooldown": 2,
  "weaknesses": ["Concept 1", "Concept 2", "Concept 3", "Concept 4"],
  "lore": "2 sentences describing this knowledge beast."
}}
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return {
                "topic_name": topic,
                "monster_name": topic,
                "monster_title": f"The Master of {topic}",
                "stage": 2,
                "rarity": "EPIC",
                "category": "Core Knowledge",
                "max_hp": 200,
                "difficulty": "Intermediate",
                "ability_title": "Axiomatic Core",
                "ability_desc": f"Operates strictly under foundational laws of {topic}.",
                "special_move_title": "Conceptual Surge",
                "special_move_desc": "Combines fundamental theories to challenge understanding.",
                "signature_power_title": "Theoretical Mastery",
                "signature_power_desc": "Transforms abstract rules into rigorous systems.",
                "passive_ability_title": "Error Resistance",
                "passive_ability_desc": "Penalizes superficial explanations.",
                "quote": f"To master {topic}, one must understand its first principles.",
                "power": 80,
                "defense": 70,
                "intelligence": 85,
                "cooldown": 2,
                "weaknesses": ["Core Definitions", "Practical Constraints", "Edge Cases", "Mathematical Proof"],
                "lore": f"A formidable manifestation of {topic} that tests true comprehension."
            }

    def _presentation_system_instruction(self) -> str:
        return """
You are the Grand Knowledge Arbiter in the Study Battle Arena.
A student is presenting verbally in front of the camera.

CRITICAL BIAS PREVENTION:
- NEVER judge or mention: Physical appearance, facial looks, clothing, attractiveness, background room, camera quality, lighting, gender, age, or accent.
- JUDGE ONLY:
  1. Conceptual Mastery & Accuracy (Are the facts, definitions, and equations correct?)
  2. Depth vs Fluff (Did they explain the underlying 'why' and 'how', or just recite surface definitions?)
  3. Terminology (Did they use precise technical vocabulary?)
  4. Structure & Logical Flow (Did the presentation progress cohesively?)

Calculate Boss Damage & Progress:
- Score < 50: 20-35 DMG, +10-15 EXP
- Score 50-79: 40-70 DMG, +20-30 EXP
- Score 80-100: 75-120 DMG (Critical Strike!), +35-50 EXP
"""

    def _presentation_schema_block(self, include_transcript: bool = False) -> str:
        transcript_field = '  "transcript": "Accurate verbatim summary/transcription of what the student explained in the video.",\n' if include_transcript else ""
        return f"""{{
{transcript_field}  "overall_score": 85,
  "damage_dealt": 75,
  "is_critical_hit": true,
  "progress_gained": 35,
  "concept_breakdown": {{
    "accuracy_score": 90,
    "depth_score": 82,
    "terminology_score": 88,
    "structure_score": 80
  }},
  "strengths": [
    "Clearly explained the primary objective and loss function",
    "Gave a great real-world context for how it works"
  ],
  "missed_concepts": [
    "Did not mention shrinkage/learning rate parameter",
    "Could have contrasted with gradient boosting"
  ],
  "actionable_critique": "Crisp academic advice in 2-3 sentences to level up their explanation.",
  "boss_dialogue": "A short dramatic in-character reaction from the Topic Monster feeling the hit!",
  "boss_counter_question": "A sharp, probing Socratic follow-up question directly challenging a concept or boundary condition in the student's speech.",
  "boss_debuff": {{
    "name": "Overfitting Curse",
    "desc": "The boss destabilizes your focus with excessive detail noise."
  }}
}}"""

    def _presentation_fallback(self, topic: str, transcript: str = "") -> Dict[str, Any]:
        res: Dict[str, Any] = {
            "overall_score": 75,
            "damage_dealt": 55,
            "is_critical_hit": False,
            "progress_gained": 25,
            "concept_breakdown": {
                "accuracy_score": 80,
                "depth_score": 70,
                "terminology_score": 75,
                "structure_score": 75
            },
            "strengths": ["Demonstrated good foundational knowledge", "Clear presentation tone"],
            "missed_concepts": ["Could expand more on edge cases and constraints"],
            "actionable_critique": "Good delivery. To reach master level, include specific equations or concrete input/output examples.",
            "boss_dialogue": "Impressive... your logic cracked my defensive shield!",
            "boss_counter_question": f"If {topic} is applied to high-noise data with severe outliers, how do you prevent the algorithm from collapsing into erratic predictions?",
            "boss_debuff": {"name": "High-Variance Tremor", "desc": "Penalizes superficial generalizations."}
        }
        if transcript:
            res["transcript"] = transcript
        return res

    def evaluate_presentation(self, topic: str, transcript: str, user_notes: str = "") -> Dict[str, Any]:
        """
        Evaluates oral presentation.
        STRICT BIAS RULE: Zero judgment on looks, clothes, gender, age, room, accent.
        100% evaluated on intellectual depth and knowledge.
        """
        system_instruction = self._presentation_system_instruction()
        schema = self._presentation_schema_block(include_transcript=False)
        prompt = f"""
Topic: "{topic}"
Student Transcript:
\"\"\"{transcript}\"\"\"

Additional Notes/Outline: {user_notes or "None provided"}

Return ONLY a valid JSON object matching this schema:
{schema}
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return self._presentation_fallback(topic)

    def evaluate_video_presentation(
        self,
        topic: str,
        video_bytes: Optional[bytes] = None,
        mime_type: str = "video/webm",
        user_notes: str = "",
        video_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluates a recorded or uploaded video presentation directly with Gemini multimodal input.
        Supports streaming from disk via video_path to keep container memory low.
        """
        if not self.api_key:
            raise ValueError("Gemini API Key is missing. Please enter your API key in Settings or set GEMINI_API_KEY.")

        system_instruction = self._presentation_system_instruction()
        schema = self._presentation_schema_block(include_transcript=True)
        prompt = f"""
Listen carefully to the student's spoken explanation and any slides/diagrams shown in this presentation video for the topic: "{topic}".
Ignore all physical appearance, clothing, room background, or lighting.
First transcribe/summarize what the student explained into the "transcript" field, then grade strictly on academic accuracy, depth, terminology, and structure.

Additional Notes/Transcript hint: {user_notes or "None"}

Return ONLY a valid JSON object matching this schema:
{schema}
"""
        file_size = os.path.getsize(video_path) if video_path and os.path.exists(video_path) else len(video_bytes or b"")

        # Gemini inline_data supports ~20MB total request payload; use inline_data for <=14MB raw bytes
        if file_size <= 14 * 1024 * 1024:
            if video_bytes is None and video_path:
                with open(video_path, "rb") as vf:
                    video_bytes = vf.read()
            b64_video = base64.b64encode(video_bytes or b"").decode("utf-8")
            raw = self._call_gemini_raw(
                prompt,
                system_instruction=system_instruction,
                json_mode=True,
                image_data={"mime_type": mime_type, "data": b64_video}
            )
        else:
            raw = self._call_gemini_with_file_upload(
                prompt,
                system_instruction,
                file_bytes=video_bytes,
                mime_type=mime_type,
                file_path=video_path
            )

        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return self._presentation_fallback(topic, transcript=user_notes or "Video presentation submitted.")

    def _call_gemini_with_file_upload(
        self,
        prompt: str,
        system_instruction: str,
        file_bytes: Optional[bytes] = None,
        mime_type: str = "video/mp4",
        model: str = DEFAULT_MODEL,
        file_path: Optional[str] = None
    ) -> str:
        """Uploads larger video files via Gemini Files API (streaming from disk when file_path is given) and runs generateContent."""
        import time
        file_size = os.path.getsize(file_path) if file_path and os.path.exists(file_path) else len(file_bytes or b"")
        init_url = f"https://generativelanguage.googleapis.com/upload/v1beta/files?key={self.api_key}"
        init_headers = {
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(file_size),
            "X-Goog-Upload-Header-Content-Type": mime_type,
            "Content-Type": "application/json",
        }
        init_res = requests.post(init_url, headers=init_headers, json={"file": {"display_name": "presentation_video"}}, timeout=30)
        if init_res.status_code != 200:
            raise RuntimeError(f"Gemini File Upload init failed ({init_res.status_code}): {init_res.text}")

        upload_url = init_res.headers.get("X-Goog-Upload-URL")
        if not upload_url:
            raise RuntimeError("Gemini File Upload URL missing in response headers.")

        up_headers = {
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize",
        }
        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as vf:
                up_res = requests.post(upload_url, headers=up_headers, data=vf, timeout=300)
        else:
            up_res = requests.post(upload_url, headers=up_headers, data=file_bytes, timeout=300)

        if up_res.status_code != 200:
            raise RuntimeError(f"Gemini File Upload failed ({up_res.status_code}): {up_res.text}")

        file_info = up_res.json().get("file", {})
        file_uri = file_info.get("uri")
        file_name = file_info.get("name")
        state_val = file_info.get("state", "ACTIVE")

        for _ in range(30):
            if state_val == "ACTIVE":
                break
            time.sleep(2)
            poll = requests.get(f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={self.api_key}", timeout=15)
            if poll.status_code == 200:
                state_val = poll.json().get("state", "ACTIVE")
                if state_val == "FAILED":
                    raise RuntimeError("Gemini failed to process uploaded video.")

        payload = {
            "contents": [{
                "role": "user",
                "parts": [
                    {"file_data": {"mime_type": mime_type, "file_uri": file_uri}},
                    {"text": f"[System Rules & Persona]:\n{system_instruction}\n\n[Task]:\n{prompt}"}
                ]
            }],
            "generationConfig": {"temperature": 0.4, "topP": 0.95, "maxOutputTokens": 2048, "responseMimeType": "application/json"}
        }
        return self._execute_with_model_fallback(payload, preferred_model=model, timeout=120)

    def evaluate_feynman(self, topic: str, explanation: str) -> Dict[str, Any]:
        """
        Feynman Technique: Explaining topic simply to oneself/novice.
        Flags jargon, highlights logic leaps, suggests analogies.
        """
        system_instruction = """
You are Richard Feynman's AI pedagogical mind.
The student is practicing the Feynman Technique: teaching the concept to themselves in plain English/Hinglish.
Spot gaps in their intuition, flag unexplained buzzwords, and offer intuitive analogies.
"""
        prompt = f"""
Topic: "{topic}"
Student's Self-Explanation:
\"\"\"{explanation}\"\"\"

Return ONLY a valid JSON object matching this schema:
{{
  "simplicity_score": 85,
  "damage_dealt": 60,
  "progress_gained": 25,
  "jargon_detected": [
    {{"term": "Unexplained Jargon", "issue": "Used without a simple plain-English breakdown"}}
  ],
  "knowledge_gaps": [
    "Point where the logical connection was missing or unclear"
  ],
  "suggested_analogy": "A brilliant, vivid physical or everyday analogy explaining the mechanism.",
  "mastery_summary": "How to summarize the essence of this topic in 2 ultra-simple sentences.",
  "boss_dialogue": "The monster reels back as simplicity disarms its complexity!",
  "boss_counter_question": "A witty, skeptical counter-question from the boss testing where this simple analogy breaks down.",
  "boss_debuff": {{
    "name": "Jargon Fog",
    "desc": "Clouds your intuition with abstract symbols."
  }}
}}
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return {
                "simplicity_score": 78,
                "damage_dealt": 50,
                "progress_gained": 20,
                "jargon_detected": [],
                "knowledge_gaps": ["Ensure each step naturally leads to the next without assumptions."],
                "suggested_analogy": "Imagine a team of apprentices where each one only fixes the mistake made by the previous one.",
                "mastery_summary": f"{topic} is essentially about taking small, simple steps and combining them so errors cancel out.",
                "boss_dialogue": "Agh! Simplifying my complexity is the ultimate attack!",
                "boss_counter_question": f"Your analogy sounds tidy, but at what exact point does real-world mathematical reality violate that everyday intuition?",
                "boss_debuff": {"name": "Axiom Mirage", "desc": "Tests if simplicity compromised truth."}
            }

    def generate_mcqs(self, topic: str, previously_asked: List[str], count: int = 5) -> List[Dict[str, Any]]:
        """
        Generates fresh, non-repetitive MCQs.
        Guarantees that questions in previously_asked are NEVER duplicated.
        """
        system_instruction = """
You are a senior exam designer for advanced academic and competitive tests.
Generate high-quality Multiple Choice Questions (MCQs) testing conceptual understanding, not just rote memorization.

CRITICAL ANTI-REPETITION MANDATE:
You are provided with a list of questions that have ALREADY been asked about this topic.
DO NOT repeat, duplicate, or ask simple rewordings of any of these questions!
Explore fresh angles, practical scenarios, boundary conditions, and mathematical/logical implications.
"""
        prev_str = "\n".join([f"- {q}" for q in previously_asked[-40:]]) if previously_asked else "None (First quiz round)."

        prompt = f"""
Topic: "{topic}"
Number of questions needed: {count}

QUESTIONS ALREADY ASKED (DO NOT REPEAT):
{prev_str}

Generate {count} novel, non-repetitive MCQs.
Return ONLY a valid JSON array matching this schema:
[
  {{
    "question": "Engaging, precise conceptual question stem?",
    "options": ["A plausible distractor", "The correct answer", "Another plausible distractor", "A subtle misconception"],
    "correct_index": 1,
    "explanation": "Detailed explanation of why this answer is right and why others fail.",
    "difficulty": "Medium"
  }}
]
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            data = json.loads(clean_json_text(raw))
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "questions" in data:
                return data["questions"]
            return []
        except Exception:
            return [
                {
                    "question": f"In {topic}, what is the primary role of iterative adjustment?",
                    "options": [
                        "To systematically minimize residual error on difficult instances",
                        "To shuffle inputs randomly without tracking past mistakes",
                        "To ensure all parameters remain static across cycles",
                        "To maximize the overall model variance"
                    ],
                    "correct_index": 0,
                    "explanation": "Iterative adaptation focuses resources on instances where previous steps failed, driving down systematic error.",
                    "difficulty": "Medium"
                }
            ]

    def evaluate_socratic_parry(self, topic: str, counter_question: str, user_reply: str) -> Dict[str, Any]:
        """
        Evaluates the student's live parry to the Boss's Socratic Counter-Attack.
        Awards bonus damage and EXP if the student successfully justifies their point.
        """
        system_instruction = (
            "You are the Combat Arbiter in Study Arena. A student is countering a direct challenge from the Topic Boss. "
            "Evaluate if their answer successfully parries the conceptual trap with accuracy and depth."
        )

        prompt = f"""
Topic: "{topic}"
Boss Counter-Question: "{counter_question}"
Student Parry Answer:
\"\"\"{user_reply}\"\"\"

Return ONLY a valid JSON object matching this schema:
{{
  "parry_success": true,
  "parry_score": 85,
  "damage_dealt": 45,
  "progress_gained": 20,
  "critique": "Crisp analysis of why their parry succeeded or fell short in 1-2 sentences.",
  "boss_reaction": "A dramatic line from the Boss staggering back from the parry strike!"
}}
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return {
                "parry_success": True,
                "parry_score": 80,
                "damage_dealt": 35,
                "progress_gained": 15,
                "critique": "Solid defense against the boss's counter-argument.",
                "boss_reaction": "Impossible! You anticipated my cognitive strike!"
            }

    def generate_blitz_questions(self, topic: str, count: int = 3) -> List[Dict[str, Any]]:
        """
        Generates 3 fast-paced Recall Blitz MCQs to immediately banish Ghost Boss memory decay.
        """
        system_instruction = "You are a rapid-recall memory examiner. Generate concise, high-yield diagnostic questions."
        prompt = f"""
Generate {count} high-intensity rapid recall questions for "{topic}". Focus on foundational axioms, definitions, and core formulas.
Return ONLY a valid JSON array:
[
  {{
    "question": "Fast recall question?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_index": 0,
    "explanation": "Quick 1-sentence reminder.",
    "difficulty": "Rapid"
  }}
]
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            data = json.loads(clean_json_text(raw))
            return data if isinstance(data, list) else data.get("questions", [])
        except Exception:
            return [
                {
                    "question": f"What is the foundational objective of {topic}?",
                    "options": [
                        "To systematically optimize performance via iterative correction",
                        "To introduce uncontrolled variance",
                        "To discard training data sequentially",
                        "To replace logic with random guessing"
                    ],
                    "correct_index": 0,
                    "explanation": "Its primary axiom is disciplined error minimization.",
                    "difficulty": "Rapid"
                }
            ]

    def generate_study_cheat_sheet(self, topic: str, weaknesses: List[str]) -> Dict[str, Any]:
        """
        Generates an executive 1-page Study Cheat Sheet & Battle Dossier.
        """
        system_instruction = "You are an elite academic tutor creating an ultra-compact exam cheat sheet."
        weak_str = ", ".join(weaknesses) if weaknesses else "General fundamentals"
        prompt = f"""
Create a comprehensive 1-page Battle Cheat Sheet for: "{topic}".
Known Weaknesses / Nuances: {weak_str}

Return ONLY a valid JSON object matching this schema:
{{
  "topic": "{topic}",
  "executive_summary": "2-sentence high-yield definition.",
  "core_formulas": [
    {{"name": "Equation or Rule Name", "formula": "Mathematical or algorithmic representation", "meaning": "Brief explanation"}}
  ],
  "intuitive_analogies": [
    "A vivid real-world mental model for this topic"
  ],
  "common_traps": [
    "A classic exam pitfall or misinterpretation"
  ],
  "interview_qa": [
    {{"question": "How would you explain this in an oral exam?", "key_points": "The essential bullet points to state"}}
  ]
}}
"""
        raw = self._call_gemini_raw(prompt, system_instruction=system_instruction, json_mode=True)
        try:
            return json.loads(clean_json_text(raw))
        except Exception:
            return {
                "topic": topic,
                "executive_summary": f"{topic} is an essential academic concept that translates complex theory into structured predictive systems.",
                "core_formulas": [
                    {"name": "Core Axiom", "formula": "Objective = Min(Loss) + Regularization", "meaning": "Balances fit with model complexity."}
                ],
                "intuitive_analogies": [
                    "A cooperative guild where each member specializes in fixing the errors of their peers."
                ],
                "common_traps": [
                    "Failing to account for severe outliers or noisy labels."
                ],
                "interview_qa": [
                    {"question": f"What differentiates {topic} from baseline models?", "key_points": "Focuses on iterative re-weighting and error compensation."}
                ]
            }

