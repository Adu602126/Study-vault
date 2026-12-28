import os
import uvicorn
import base64
import hashlib
import shutil
import tempfile
from fastapi import FastAPI, HTTPException, Header, Request, Query, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional, Literal

import database
import dossier_manager
from gemini_service import GeminiService

app = FastAPI(title="Study Arena - Battle of Minds", version="2.5.0")

# Initialize SQLite database & clean up any orphaned partial uploads
database.init_db()
dossier_manager.cleanup_orphan_videos()

# Mount static files
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/records/presentations", StaticFiles(directory=dossier_manager.PRESENTATIONS_DIR), name="presentations")

# ----------------- Models -----------------

class SelectCardRequest(BaseModel):
    card_id: str

class CreateCardRequest(BaseModel):
    name: str
    title: str
    stage: int = 1
    progress: int = 0
    rarity: str = "EPIC"
    suit_type: str = "Scholar Suit"
    armor_name: str = "Cognitive Armor"
    ability_title: str = "Deep Focus"
    ability_desc: str = "Absorbs core concepts with accelerated retention."
    quote: str = "Mastery through disciplined inquiry."
    image_url: str = ""

class SummonTopicRequest(BaseModel):
    topic_name: str
    api_key: Optional[str] = None

class ScanCardRequest(BaseModel):
    image_base64: str
    mime_type: Optional[str] = "image/jpeg"
    api_key: Optional[str] = None

class PresentationEvalRequest(BaseModel):
    topic_id: int
    transcript: str
    notes: Optional[str] = ""
    api_key: Optional[str] = None

class FeynmanEvalRequest(BaseModel):
    topic_id: int
    explanation: str
    api_key: Optional[str] = None

class MCQGenerateRequest(BaseModel):
    topic_id: int
    count: int = 5
    api_key: Optional[str] = None

class MCQSubmitRequest(BaseModel):
    topic_id: int
    correct_count: int
    total_count: int

class ResetBossRequest(BaseModel):
    topic_id: int

class TestKeyRequest(BaseModel):
    api_key: str

class AscendCardRequest(BaseModel):
    card_id: str

class HeroSpecialRequest(BaseModel):
    user_card_id: str
    topic_id: int

class SocraticParryRequest(BaseModel):
    topic_id: int
    user_card_id: str
    counter_question: str
    reply: str
    api_key: Optional[str] = None

class RecallBlitzRequest(BaseModel):
    topic_id: int
    api_key: Optional[str] = None

class RecallBlitzSubmitRequest(BaseModel):
    topic_id: int
    correct_count: int
    total_count: int

class TopicNoteRequest(BaseModel):
    note_title: str = "New Study Note"
    note_content: str

# ----------------- Helper -----------------

def get_service(api_key: Optional[str]) -> GeminiService:
    key = api_key or os.environ.get("GEMINI_API_KEY", "")
    return GeminiService(api_key=key)

# ----------------- Routes -----------------

@app.get("/")
def serve_index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Study Arena Backend Running."}

@app.get("/api/user-cards")
def get_user_cards():
    cards = database.get_all_user_cards()
    active = database.get_active_user_card()
    return {"cards": cards, "active_card": active}

@app.post("/api/user-card/select")
def select_user_card(req: SelectCardRequest):
    card = database.set_active_user_card(req.card_id)
    return {"active_card": card}

@app.post("/api/user-card/create")
def create_user_card(req: CreateCardRequest):
    new_card = database.create_custom_user_card(req.model_dump())
    return {"card": new_card}

@app.get("/api/topics")
def get_topics():
    topics = database.get_all_topics()
    return {"topics": topics}

@app.post("/api/topics/summon")
def summon_topic(req: SummonTopicRequest):
    topic_name = req.topic_name.strip()
    if not topic_name:
        raise HTTPException(status_code=400, detail="Topic name is required")

    existing = database.get_topic_by_name(topic_name)
    if existing:
        return {"topic": existing, "is_new": False}

    # Summon via Gemini
    try:
        service = get_service(req.api_key)
        card_data = service.summon_topic_card(topic_name)
        new_topic = database.save_or_update_topic(card_data)
        dossier_manager.init_topic_dossier(new_topic)
        return {"topic": new_topic, "is_new": True}
    except Exception as e:
        fallback_data = {
            "topic_name": topic_name,
            "monster_name": f"{topic_name} Behemoth",
            "monster_title": f"The Sovereign of {topic_name}",
            "stage": 1,
            "rarity": "EPIC",
            "category": "Core Knowledge",
            "max_hp": 200,
            "difficulty": "Intermediate",
            "ability_title": "Core Mechanism",
            "ability_desc": f"Tests essential principles of {topic_name}.",
            "special_move_title": "Conceptual Wave",
            "special_move_desc": "Probes deep understanding of mechanisms.",
            "signature_power_title": "Axiomatic Barrier",
            "signature_power_desc": "Breaks down only under thorough explanation.",
            "passive_ability_title": "Entropy Guard",
            "passive_ability_desc": "Penalizes superficial recitations.",
            "quote": "Knowledge is power.",
            "power": 80,
            "defense": 70,
            "intelligence": 85,
            "cooldown": 2,
            "weaknesses": ["First Principles", "Formulas", "Edge Cases", "Real-world Applications"],
            "lore": f"A mighty entity forged from the challenges of {topic_name}."
        }
        new_topic = database.save_or_update_topic(fallback_data)
        dossier_manager.init_topic_dossier(new_topic)
        return {"topic": new_topic, "is_new": True, "note": f"Created with baseline profile: {str(e)}"}

# ----------------- Card Scanning & OCR (Recall Progress) -----------------

@app.post("/api/card/scan-and-fetch")
def scan_card_image(req: ScanCardRequest):
    """
    Scans an uploaded card image using Gemini Vision:
    - Extracts Name, Title, Type, Abilities, Stats.
    - If it's an existing card: RECALLS and displays old progress!
    - If it's a new card: sets up progress = 0 and creates dedicated dossier file.
    """
    if not req.image_base64:
        raise HTTPException(status_code=400, detail="No image provided")

    # Clean base64 string
    clean_b64 = req.image_base64
    if "," in clean_b64:
        clean_b64 = clean_b64.split(",", 1)[1]

    # Save uploaded image locally so it can be served as card artwork
    img_bytes = base64.b64decode(clean_b64)
    img_hash = hashlib.md5(img_bytes).hexdigest()[:10]
    saved_img_name = f"scan_{img_hash}.jpg"
    saved_img_path = os.path.join(STATIC_DIR, "assets", "cards", saved_img_name)
    os.makedirs(os.path.dirname(saved_img_path), exist_ok=True)
    with open(saved_img_path, "wb") as f:
        f.write(img_bytes)
    relative_img_url = f"/static/assets/cards/{saved_img_name}"

    try:
        service = get_service(req.api_key)
        scanned_data = service.scan_card_image(clean_b64, mime_type=req.mime_type or "image/jpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Card scanning error: {str(e)}")

    card_type = scanned_data.get("card_type", "user").lower()
    card_name = scanned_data.get("name", "Scanned Card").strip()

    if card_type == "user" or "suit" in scanned_data or "conqueror" in card_name.lower() or "caesar" in card_name.lower():
        # Check if user card already exists
        existing_user = database.get_user_card_by_name_or_id(card_name)
        if existing_user:
            # Set active & recall progress!
            active = database.set_active_user_card(existing_user["card_id"])
            return {
                "type": "user",
                "status": "recalled",
                "message": f"Welcome back! Recalled existing progress of {active['progress']} EXP for {active['name']}.",
                "card": active
            }
        else:
            # Create new user card with initial progress = 0
            new_user_data = {
                "name": card_name,
                "title": scanned_data.get("title", "Hero"),
                "stage": scanned_data.get("stage", 1),
                "progress": 0, # Starting progress is 0
                "rarity": scanned_data.get("rarity", "EPIC"),
                "suit_type": scanned_data.get("category", "ML Suit"),
                "armor_name": scanned_data.get("armor_name", "Hero Armor"),
                "ability_title": scanned_data.get("ability_title", "Focus"),
                "ability_desc": scanned_data.get("ability_desc", "Deep cognitive retention."),
                "special_move_title": scanned_data.get("special_move_title", "Synthesis"),
                "special_move_desc": scanned_data.get("special_move_desc", "Cuts through complex topics."),
                "signature_power_title": scanned_data.get("signature_power_title", "Dominion"),
                "passive_ability_title": scanned_data.get("passive_ability_title", "Recall"),
                "passive_ability_desc": scanned_data.get("passive_ability_desc", "Sustains mastery."),
                "quote": scanned_data.get("quote", "Knowledge is power."),
                "power": scanned_data.get("power", 90),
                "defense": scanned_data.get("defense", 85),
                "intelligence": scanned_data.get("intelligence", 90),
                "image_url": relative_img_url
            }
            new_card = database.create_custom_user_card(new_user_data)
            database.set_active_user_card(new_card["card_id"])
            return {
                "type": "user",
                "status": "created",
                "message": f"Forged new Hero card '{card_name}' with 0 starting progress.",
                "card": new_card
            }
    else:
        # Topic / Boss card
        existing_topic = database.get_topic_by_name(card_name)
        if existing_topic:
            return {
                "type": "topic",
                "status": "recalled",
                "message": f"Summoned existing Topic Boss: {existing_topic['topic_name']}.",
                "topic": existing_topic
            }
        else:
            new_topic_data = {
                "topic_name": card_name,
                "monster_name": card_name,
                "monster_title": scanned_data.get("title", "The Topic Guardian"),
                "stage": scanned_data.get("stage", 2),
                "rarity": scanned_data.get("rarity", "EPIC"),
                "category": scanned_data.get("category", "General"),
                "max_hp": 250,
                "ability_title": scanned_data.get("ability_title", "Adaptive Surge"),
                "ability_desc": scanned_data.get("ability_desc", "Tests fundamental axioms."),
                "special_move_title": scanned_data.get("special_move_title", "Concept Wave"),
                "special_move_desc": scanned_data.get("special_move_desc", "Combines sequential principles."),
                "signature_power_title": scanned_data.get("signature_power_title", "Adaptive Ensemble"),
                "signature_power_desc": scanned_data.get("signature_power_desc", "Unlocks strong predictive power."),
                "passive_ability_title": scanned_data.get("passive_ability_title", "Error Reduction"),
                "passive_ability_desc": scanned_data.get("passive_ability_desc", "Minimizes error step by step."),
                "quote": scanned_data.get("quote", "Learn harder, predict better."),
                "power": scanned_data.get("power", 80),
                "defense": scanned_data.get("defense", 70),
                "intelligence": scanned_data.get("intelligence", 90),
                "cooldown": scanned_data.get("cooldown", 2),
                "weaknesses": scanned_data.get("weaknesses", ["First Principles", "Definitions", "Edge Cases"]),
                "image_url": relative_img_url,
                "lore": f"A formidable manifestation of {card_name}."
            }
            new_topic = database.save_or_update_topic(new_topic_data)
            return {
                "type": "topic",
                "status": "created",
                "message": f"Created new Topic Boss card '{card_name}' and initialized dossier file.",
                "topic": new_topic
            }

# ----------------- Evaluation Routes (Appending to Files) -----------------

def _fetch_topic_or_404(topic_id: int) -> Dict[str, Any]:
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    return dict(t_row)

def _record_presentation_outcome(
    topic: Dict[str, Any],
    eval_result: Dict[str, Any],
    transcript: str,
    video_file: str = ""
) -> Dict[str, Any]:
    """Persists presentation evaluation across SQLite, mastery/decay, topic dossier, and user history."""
    active_user = database.get_active_user_card()
    damage = eval_result.get("damage_dealt", 40)
    progress_gain = eval_result.get("progress_gained", 25)
    score = eval_result.get("overall_score", 70)

    hp_status = database.apply_monster_damage(topic["id"], damage)
    user_status = database.update_user_card_progress(
        active_user["card_id"],
        progress_gain,
        {"power": 2, "defense": 1, "intelligence": 3}
    )

    database.log_battle(
        active_user["card_id"],
        topic["id"],
        "presentation",
        score,
        damage,
        progress_gain,
        eval_result
    )

    database.update_topic_mastery_and_decay(topic["id"], score)
    if eval_result.get("boss_debuff") and score < 75:
        debuff = eval_result["boss_debuff"]
        database.set_topic_debuff(topic["id"], debuff.get("name", "Cognitive Distortion"), debuff.get("desc", ""))

    submission_record = {
        "mode": "presentation",
        "user_card_id": active_user["card_id"],
        "user_card_name": active_user["name"],
        "score": score,
        "damage_dealt": damage,
        "progress_gained": progress_gain,
        "new_total_progress": user_status.get("progress", 0),
        "transcript": transcript,
        "eval_details": eval_result
    }
    if video_file:
        submission_record["video_file"] = video_file

    dossier_manager.append_topic_submission(topic["topic_name"], submission_record)
    dossier_manager.append_user_submission(active_user["card_id"], active_user["name"], submission_record)

    return {
        "evaluation": eval_result,
        "hp_status": hp_status,
        "user_card": user_status,
        "video_file": video_file
    }

@app.post("/api/presentation/evaluate")
def evaluate_presentation(req: PresentationEvalRequest):
    if not req.transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript is empty.")

    topic = _fetch_topic_or_404(req.topic_id)
    service = get_service(req.api_key)

    try:
        eval_result = service.evaluate_presentation(topic["topic_name"], req.transcript, req.notes or "")
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")

    return _record_presentation_outcome(topic, eval_result, req.transcript)

@app.post("/api/presentation/upload-video")
async def upload_video_presentation(
    topic_id: int = Form(...),
    file: UploadFile = File(...),
    transcript: str = Form(""),
    notes: str = Form(""),
    api_key: str = Form("")
):
    """Streams an uploaded or recorded video presentation to temp storage, evaluates via Gemini, and persists results."""
    topic = _fetch_topic_or_404(topic_id)
    _, ext = os.path.splitext(file.filename or "")
    if not ext:
        ext = ".webm" if "webm" in (file.content_type or "") else ".mp4"

    mime_type = file.content_type or ("video/webm" if ext == ".webm" else "video/mp4")
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext)
    os.close(tmp_fd)

    try:
        total_bytes = 0
        with open(tmp_path, "wb") as out_f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                out_f.write(chunk)
                total_bytes += len(chunk)

        if total_bytes == 0:
            raise HTTPException(status_code=400, detail="Uploaded video file is empty.")

        service = get_service(api_key or None)
        try:
            eval_result = service.evaluate_video_presentation(
                topic["topic_name"],
                mime_type=mime_type,
                user_notes=transcript or notes,
                video_path=tmp_path
            )
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
            if transcript.strip():
                eval_result = service.evaluate_presentation(topic["topic_name"], transcript, notes)
            else:
                raise HTTPException(status_code=500, detail=f"Gemini evaluation failed: {str(e)}")

        # Save video file to persistent volume only if safe disk headroom remains
        saved_video_path = dossier_manager.save_presentation_video_from_path(topic["topic_name"], tmp_path, ext=ext)
        note_suffix = "" if saved_video_path else " (Video evaluated by Gemini; skipped storing raw file to protect database disk space)"
        final_transcript = eval_result.get("transcript") or transcript or f"[Video Presentation{note_suffix}]"
        return _record_presentation_outcome(topic, eval_result, final_transcript, video_file=saved_video_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass

@app.post("/api/feynman/evaluate")
def evaluate_feynman(req: FeynmanEvalRequest):
    if not req.explanation.strip():
        raise HTTPException(status_code=400, detail="Explanation text cannot be empty.")

    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    topic = dict(t_row)

    active_user = database.get_active_user_card()
    service = get_service(req.api_key)

    try:
        feynman_res = service.evaluate_feynman(topic["topic_name"], req.explanation)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feynman review failed: {str(e)}")

    damage = feynman_res.get("damage_dealt", 50)
    progress_gain = feynman_res.get("progress_gained", 20)

    hp_status = database.apply_monster_damage(req.topic_id, damage)
    user_status = database.update_user_card_progress(
        active_user["card_id"],
        progress_gain,
        {"power": 1, "defense": 2, "intelligence": 4}
    )

    database.log_battle(
        active_user["card_id"],
        req.topic_id,
        "feynman",
        feynman_res.get("simplicity_score", 75),
        damage,
        progress_gain,
        feynman_res
    )

    # Update Mastery & Debuff
    f_score = feynman_res.get("simplicity_score", 75)
    database.update_topic_mastery_and_decay(req.topic_id, f_score)
    if feynman_res.get("boss_debuff") and f_score < 75:
        debuff = feynman_res["boss_debuff"]
        database.set_topic_debuff(req.topic_id, debuff.get("name", "Jargon Fog"), debuff.get("desc", ""))

    submission_record = {
        "mode": "feynman",
        "user_card_id": active_user["card_id"],
        "user_card_name": active_user["name"],
        "score": feynman_res.get("simplicity_score", 75),
        "damage_dealt": damage,
        "progress_gained": progress_gain,
        "new_total_progress": user_status["progress"],
        "explanation": req.explanation,
        "eval_details": feynman_res
    }
    dossier_manager.append_topic_submission(topic["topic_name"], submission_record)
    dossier_manager.append_user_submission(active_user["card_id"], active_user["name"], submission_record)

    return {
        "evaluation": feynman_res,
        "hp_status": hp_status,
        "user_card": user_status
    }

@app.post("/api/mcq/generate")
def generate_mcqs(req: MCQGenerateRequest):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    topic = dict(t_row)

    previously_asked = database.get_asked_questions(req.topic_id)

    service = get_service(req.api_key)
    try:
        questions = service.generate_mcqs(topic["topic_name"], previously_asked, count=req.count)
        if not questions:
            raise ValueError("No questions generated.")
        
        database.store_asked_questions(req.topic_id, questions)

        return {
            "questions": questions,
            "total_questions_in_bank": len(previously_asked) + len(questions)
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MCQ Generation failed: {str(e)}")

@app.post("/api/mcq/submit")
def submit_mcqs(req: MCQSubmitRequest):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    topic = dict(t_row)

    active_user = database.get_active_user_card()
    
    damage = req.correct_count * 20
    progress_gain = req.correct_count * 10

    hp_status = database.apply_monster_damage(req.topic_id, damage)
    user_status = database.update_user_card_progress(
        active_user["card_id"],
        progress_gain,
        {"power": req.correct_count, "defense": req.correct_count, "intelligence": req.correct_count * 2}
    )

    score_pct = int((req.correct_count / max(1, req.total_count)) * 100)

    database.log_battle(
        active_user["card_id"],
        req.topic_id,
        "mcq",
        score_pct,
        damage,
        progress_gain,
        {"correct": req.correct_count, "total": req.total_count}
    )

    database.update_topic_mastery_and_decay(req.topic_id, score_pct)

    submission_record = {
        "mode": "mcq",
        "user_card_id": active_user["card_id"],
        "user_card_name": active_user["name"],
        "score": score_pct,
        "damage_dealt": damage,
        "progress_gained": progress_gain,
        "new_total_progress": user_status["progress"],
        "eval_details": {
            "correct_answers": req.correct_count,
            "total_questions": req.total_count,
            "score_percent": score_pct
        }
    }
    dossier_manager.append_topic_submission(topic["topic_name"], submission_record)
    dossier_manager.append_user_submission(active_user["card_id"], active_user["name"], submission_record)

    return {
        "damage_dealt": damage,
        "progress_gain": progress_gain,
        "hp_status": hp_status,
        "user_card": user_status
    }

@app.post("/api/battle/reset-boss")
def reset_boss(req: ResetBossRequest):
    result = database.reset_monster_hp(req.topic_id)
    result["user_card"] = database.get_active_user_card()
    return result

# ----------------- File Download & Knowledge Vault Endpoints -----------------

@app.get("/api/topic/{topic_id}/dossier")
def get_topic_dossier(topic_id: int):
    """Returns all stored submissions, presentations, videos, and custom notes for any topic."""
    topic = _fetch_topic_or_404(topic_id)
    dossier = dossier_manager.get_topic_dossier_data(topic["topic_name"], topic_meta=topic)
    return {"topic": topic, "dossier": dossier}

@app.post("/api/topic/{topic_id}/add-note")
def add_topic_note(topic_id: int, req: TopicNoteRequest):
    """Appends custom study notes or newly learned info onto any ML algorithm (new or previously conquered)."""
    content = req.note_content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Note content cannot be empty.")

    topic = _fetch_topic_or_404(topic_id)
    active_user = database.get_active_user_card()
    title = (req.note_title or "New Study Info").strip()

    submission_record = {
        "mode": "note",
        "user_card_id": active_user.get("card_id", "hyper_caesar"),
        "user_card_name": active_user.get("name", "Scholar"),
        "score": 100,
        "damage_dealt": 0,
        "progress_gained": 0,
        "new_total_progress": active_user.get("progress", 0),
        "note_title": title,
        "note_content": content,
        "eval_details": {
            "strengths": [f"Added personal note: {title}"]
        }
    }

    dossier_manager.append_topic_submission(topic["topic_name"], submission_record)
    dossier_manager.append_user_submission(
        active_user.get("card_id", "hyper_caesar"),
        active_user.get("name", "Scholar"),
        {"topic_name": topic["topic_name"], **submission_record}
    )
    database.log_battle(
        active_user.get("card_id", "hyper_caesar"),
        topic_id,
        "note",
        100,
        0,
        0,
        {"note_title": title, "note_content": content}
    )
    database.update_topic_mastery_and_decay(topic_id, 85)

    updated_dossier = dossier_manager.get_topic_dossier_data(topic["topic_name"], topic_meta=topic)
    return {"status": "saved", "dossier": updated_dossier}

@app.get("/api/topic/{topic_id}/download-dossier")
def download_topic_dossier(topic_id: int, format: Literal["markdown", "json"] = Query("markdown")):
    """Allows user to download the dedicated topic submission file anytime."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT topic_name FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Topic not found")

    topic_name = row["topic_name"]
    paths = dossier_manager.get_topic_file_paths(topic_name)
    file_path = paths["markdown"] if format == "markdown" else paths["json"]

    if not os.path.exists(file_path):
        dossier_manager.init_topic_dossier({"topic_name": topic_name})

    media_type = "text/markdown" if format == "markdown" else "application/json"
    filename = os.path.basename(file_path)

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=filename
    )

@app.get("/api/user/{card_id}/download-history")
def download_user_history(card_id: str):
    """Allows user to download their hero card's complete history file."""
    paths = dossier_manager.get_user_file_paths(card_id)
    file_path = paths["json"]

    if not os.path.exists(file_path):
        active = database.get_user_card_by_name_or_id(card_id)
        name = active["name"] if active else "hero"
        dossier_manager.append_user_submission(card_id, name, {"mode": "init", "new_total_progress": 0})

    return FileResponse(
        path=file_path,
        media_type="application/json",
        filename=os.path.basename(file_path)
    )

@app.post("/api/test-key")
def test_key(req: TestKeyRequest):
    if not req.api_key.strip():
        raise HTTPException(status_code=400, detail="API Key cannot be blank.")
    try:
        service = GeminiService(api_key=req.api_key.strip())
        res = service._call_gemini_raw("Verify test connection with JSON {'status': 'ok'}.", json_mode=True)
        return {"status": "success", "message": "API Key is active and connected!"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ----------------- Enhanced RPG & Spaced Repetition Endpoints -----------------

@app.post("/api/user-card/ascend")
def ascend_card(req: AscendCardRequest):
    """Ascends hero card to higher spiritual tiers upon reaching EXP milestones."""
    result = database.ascend_user_card(req.card_id)
    return result

@app.post("/api/hero/use-special")
def use_special_move(req: HeroSpecialRequest):
    """Executes the hero's special move, cleansing debuffs and dealing burst damage."""
    result = database.use_hero_special_ability(req.user_card_id, req.topic_id)
    return result

@app.post("/api/socratic/parry")
def socratic_parry(req: SocraticParryRequest):
    """Evaluates student's answer to the Boss Socratic Counter-Attack."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    topic = dict(t_row)

    service = get_service(req.api_key)
    try:
        eval_res = service.evaluate_socratic_parry(topic["topic_name"], req.counter_question, req.reply)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parry eval failed: {str(e)}")

    damage = eval_res.get("damage_dealt", 35)
    progress = eval_res.get("progress_gained", 15)

    hp_status = database.apply_monster_damage(req.topic_id, damage)
    user_status = database.update_user_card_progress(req.user_card_id, progress, {"intelligence": 3, "power": 1})
    database.update_topic_mastery_and_decay(req.topic_id, eval_res.get("parry_score", 80))

    return {
        "parry_result": eval_res,
        "hp_status": hp_status,
        "user_card": user_status
    }

@app.get("/api/topic/{topic_id}/decay-status")
def get_decay_status(topic_id: int):
    """Returns retention rate, memory decay status, and Ghost Boss condition."""
    status = database.get_topic_decay_status(topic_id)
    return status

@app.post("/api/topic/{topic_id}/recall-blitz")
def generate_blitz(topic_id: int, req: RecallBlitzRequest):
    """Generates 3 rapid-recall diagnostic questions to cure memory decay."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT topic_name FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Topic not found")

    service = get_service(req.api_key)
    try:
        questions = service.generate_blitz_questions(row["topic_name"], count=3)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recall blitz failed: {str(e)}")
    return {"questions": questions}

@app.post("/api/topic/{topic_id}/recall-blitz-submit")
def submit_blitz(topic_id: int, req: RecallBlitzSubmitRequest):
    """Submits blitz results, restores 100% mastery, banishes Ghost Boss."""
    decay_res = database.cure_topic_decay(topic_id)
    active_user = database.get_active_user_card()
    progress_gain = req.correct_count * 15
    damage = req.correct_count * 25
    hp_status = database.apply_monster_damage(topic_id, damage)
    user_status = database.update_user_card_progress(active_user["card_id"], progress_gain, {"power": 2, "intelligence": 3})
    return {
        "cured": True,
        "decay_status": decay_res,
        "damage_dealt": damage,
        "progress_gained": progress_gain,
        "hp_status": hp_status,
        "user_card": user_status
    }

@app.get("/api/topic/{topic_id}/cheat-sheet")
def get_cheat_sheet(topic_id: int, api_key: Optional[str] = None):
    """Generates an executive 1-page Study Cheat Sheet & Battle Dossier."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    t_row = cursor.fetchone()
    conn.close()
    if not t_row:
        raise HTTPException(status_code=404, detail="Topic not found")
    topic = dict(t_row)
    weaknesses = json.loads(topic["weaknesses_json"]) if topic.get("weaknesses_json") else []

    service = get_service(api_key)
    try:
        sheet = service.generate_study_cheat_sheet(topic["topic_name"], weaknesses)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cheat sheet generation failed: {str(e)}")
    return {"cheat_sheet": sheet, "topic": topic}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    uvicorn.run(app, host=host, port=port)
