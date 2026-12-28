import os
import json
import re
import shutil
from datetime import datetime
from typing import Dict, Any, List, Optional

_BASE_DIR = os.path.dirname(__file__)
_DATA_DIR = os.environ.get("STUDY_DATA_DIR", "").strip()
if _DATA_DIR:
    os.makedirs(_DATA_DIR, exist_ok=True)
    _SEEDED_RECORDS = os.path.join(_BASE_DIR, "records")
    RECORDS_DIR = os.path.join(_DATA_DIR, "records")
    if not os.path.exists(RECORDS_DIR) and os.path.exists(_SEEDED_RECORDS):
        shutil.copytree(_SEEDED_RECORDS, RECORDS_DIR)
else:
    RECORDS_DIR = os.path.join(_BASE_DIR, "records")

TOPICS_DIR = os.path.join(RECORDS_DIR, "topics")
USERS_DIR = os.path.join(RECORDS_DIR, "users")
PRESENTATIONS_DIR = os.path.join(RECORDS_DIR, "presentations")

os.makedirs(TOPICS_DIR, exist_ok=True)
os.makedirs(USERS_DIR, exist_ok=True)
os.makedirs(PRESENTATIONS_DIR, exist_ok=True)


MIN_RESERVED_BYTES = 80 * 1024 * 1024  # Reserve 80 MB for SQLite & JSON/MD dossiers


def cleanup_orphan_videos() -> int:
    """Deletes unreferenced video files left in PRESENTATIONS_DIR by failed/aborted uploads."""
    referenced = set()
    if os.path.exists(TOPICS_DIR):
        for fname in os.listdir(TOPICS_DIR):
            if not fname.endswith("_dossier.json"):
                continue
            try:
                with open(os.path.join(TOPICS_DIR, fname), "r", encoding="utf-8") as f:
                    d = json.load(f)
                for sub in d.get("submissions", []):
                    vf = sub.get("video_file", "")
                    if vf:
                        referenced.add(os.path.basename(vf))
            except Exception:
                pass

    removed = 0
    if os.path.exists(PRESENTATIONS_DIR):
        for fname in os.listdir(PRESENTATIONS_DIR):
            if fname not in referenced:
                try:
                    os.remove(os.path.join(PRESENTATIONS_DIR, fname))
                    removed += 1
                except Exception:
                    pass
    return removed


def save_presentation_video_from_path(topic_name: str, src_path: str, ext: str = ".webm") -> str:
    """Copies a temp video into records/presentations/ if enough free disk space remains."""
    if not os.path.exists(src_path):
        return ""
    file_size = os.path.getsize(src_path)
    cleanup_orphan_videos()

    try:
        free_bytes = shutil.disk_usage(PRESENTATIONS_DIR).free
    except Exception:
        free_bytes = 0

    if free_bytes < (file_size + MIN_RESERVED_BYTES):
        return ""

    file_slug = sanitize_filename(topic_name) or "presentation"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_ext = ext if ext.startswith(".") else f".{ext}"
    filename = f"{file_slug}_{ts}{safe_ext}"
    full_path = os.path.join(PRESENTATIONS_DIR, filename)

    try:
        shutil.copyfile(src_path, full_path)
        return os.path.join("records", "presentations", filename).replace("\\", "/")
    except OSError:
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass
        return ""


def save_presentation_video(topic_name: str, video_bytes: bytes, ext: str = ".webm") -> str:
    """Saves a recorded or uploaded presentation video under records/presentations/ and returns relative path."""
    cleanup_orphan_videos()
    try:
        free_bytes = shutil.disk_usage(PRESENTATIONS_DIR).free
        if free_bytes < (len(video_bytes) + MIN_RESERVED_BYTES):
            return ""
    except Exception:
        pass

    file_slug = sanitize_filename(topic_name) or "presentation"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_ext = ext if ext.startswith(".") else f".{ext}"
    filename = f"{file_slug}_{ts}{safe_ext}"
    full_path = os.path.join(PRESENTATIONS_DIR, filename)
    try:
        with open(full_path, "wb") as f:
            f.write(video_bytes)
        return os.path.join("records", "presentations", filename).replace("\\", "/")
    except OSError:
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass
        return ""

def sanitize_filename(name: str) -> str:
    """Turn a topic or card name into a safe file path segment."""
    safe = re.sub(r'[^\w\s-]', '', name).strip().lower()
    return re.sub(r'[-\s]+', '_', safe)

def init_topic_dossier(topic_data: Dict[str, Any]) -> str:
    """Creates a dedicated dossier file for a new topic card."""
    topic_name = topic_data.get("topic_name", "Unknown Topic")
    file_slug = sanitize_filename(topic_name)
    json_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.json")
    md_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.md")

    if not os.path.exists(json_path):
        initial_data = {
            "topic_name": topic_name,
            "monster_name": topic_data.get("monster_name", topic_name),
            "monster_title": topic_data.get("monster_title", ""),
            "category": topic_data.get("category", "General"),
            "stage": topic_data.get("stage", 1),
            "rarity": topic_data.get("rarity", "EPIC"),
            "weaknesses": topic_data.get("weaknesses", []),
            "abilities": {
                "ability": topic_data.get("ability_title", ""),
                "special_move": topic_data.get("special_move_title", ""),
                "signature_power": topic_data.get("signature_power_title", ""),
                "passive_ability": topic_data.get("passive_ability_title", "")
            },
            "created_at": datetime.now().isoformat(),
            "total_submissions": 0,
            "submissions": []
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(initial_data, f, indent=2, ensure_ascii=False)

        # Generate initial Markdown view
        sync_topic_markdown(file_slug)

    return json_path

def append_topic_submission(topic_name: str, submission: Dict[str, Any]):
    """Appends an evaluation, Feynman note, or MCQ session into this topic's dedicated file."""
    file_slug = sanitize_filename(topic_name)
    json_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.json")

    # If file doesn't exist, init it
    if not os.path.exists(json_path):
        init_topic_dossier({"topic_name": topic_name})

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    submission_entry = {
        "id": f"sub_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        **submission
    }

    data["submissions"].append(submission_entry)
    data["total_submissions"] = len(data["submissions"])

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # Sync human-readable markdown
    sync_topic_markdown(file_slug)

def sync_topic_markdown(file_slug: str):
    """Generates a clean, readable Markdown study report for downloading."""
    json_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.json")
    md_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.md")
    if not os.path.exists(json_path):
        return

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    md = []
    md.append(f"# 📜 Study Dossier: {data.get('topic_name', 'Topic')}")
    md.append(f"**Boss Monster:** {data.get('monster_name', '')} ({data.get('monster_title', '')})  ")
    md.append(f"**Category:** {data.get('category', 'General')} | **Rarity:** {data.get('rarity', 'EPIC')} | **Stage:** {data.get('stage', 1)}  ")
    md.append(f"**Total Submissions Recorded:** {data.get('total_submissions', 0)}  ")
    md.append(f"**Created:** {data.get('created_at', '')}\n")
    md.append("---\n")

    md.append("## 🛡️ Conceptual Weaknesses")
    for w in data.get("weaknesses", []):
        md.append(f"- **{w}**")
    md.append("\n---\n")

    md.append("## 📝 Submission & Battle History\n")
    submissions = data.get("submissions", [])
    if not submissions:
        md.append("*No submissions recorded yet for this topic.*\n")
    else:
        for idx, sub in enumerate(reversed(submissions), 1):
            md.append(f"### Submission #{len(submissions) - idx + 1}: {sub.get('mode', 'Session').upper()} ({sub.get('timestamp')})")
            md.append(f"- **Student Card:** {sub.get('user_card_name', 'Scholar')}")
            md.append(f"- **Score / Simplicity:** `{sub.get('score', 0)}%`")
            md.append(f"- **Damage Dealt:** `-{sub.get('damage_dealt', 0)} HP` | **Progress Gained:** `+{sub.get('progress_gained', 0)} EXP`")

            if sub.get("note_title") or sub.get("note_content"):
                md.append(f"**📌 Added Study Note — {sub.get('note_title', 'Key Insight')}:**")
                md.append(f"\n> {sub.get('note_content', '')}\n")

            if sub.get("video_file"):
                md.append(f"- **Saved Video:** `{sub.get('video_file')}`")

            if sub.get("transcript"):
                md.append(f"\n> **Spoken Presentation:**\n> {sub.get('transcript')}\n")

            if sub.get("explanation"):
                md.append(f"\n> **Feynman Self-Explanation:**\n> {sub.get('explanation')}\n")

            eval_data = sub.get("eval_details", {})
            if eval_data:
                if eval_data.get("strengths"):
                    md.append("**Intellectual Strengths:**")
                    for s in eval_data["strengths"]:
                        md.append(f"- ✅ {s}")
                if eval_data.get("missed_concepts"):
                    md.append("\n**Blindspots / Missed Concepts:**")
                    for m in eval_data["missed_concepts"]:
                        md.append(f"- ⚠️ {m}")
                if eval_data.get("jargon_detected"):
                    md.append("\n**Jargon Detected:**")
                    for j in eval_data["jargon_detected"]:
                        md.append(f"- 🔍 `{j.get('term')}`: {j.get('issue')}")
                if eval_data.get("suggested_analogy"):
                    md.append(f"\n💡 **Suggested Analogy:** {eval_data.get('suggested_analogy')}")
                if eval_data.get("actionable_critique"):
                    md.append(f"\n🎯 **Academic Coaching:** {eval_data.get('actionable_critique')}")

            md.append("\n---\n")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))

def append_user_submission(card_id: str, card_name: str, submission: Dict[str, Any]):
    """Appends to a user card's individual persistent history file."""
    file_slug = sanitize_filename(card_id)
    json_path = os.path.join(USERS_DIR, f"{file_slug}_history.json")

    user_data = {
        "card_id": card_id,
        "name": card_name,
        "total_progress": submission.get("new_total_progress", 0),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "history": []
    }

    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            try:
                user_data = json.load(f)
            except Exception:
                pass

    user_data["total_progress"] = submission.get("new_total_progress", user_data.get("total_progress", 0))
    user_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user_data["history"].append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        **submission
    })

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(user_data, f, indent=2, ensure_ascii=False)

def get_topic_dossier_data(topic_name: str, topic_meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Reads the full persisted dossier JSON for a topic, initializing it if needed."""
    file_slug = sanitize_filename(topic_name)
    json_path = os.path.join(TOPICS_DIR, f"{file_slug}_dossier.json")
    if not os.path.exists(json_path):
        init_topic_dossier(topic_meta or {"topic_name": topic_name})
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_topic_file_paths(topic_name: str) -> Dict[str, str]:
    file_slug = sanitize_filename(topic_name)
    return {
        "json": os.path.join(TOPICS_DIR, f"{file_slug}_dossier.json"),
        "markdown": os.path.join(TOPICS_DIR, f"{file_slug}_dossier.md")
    }

def get_user_file_paths(card_id: str) -> Dict[str, str]:
    file_slug = sanitize_filename(card_id)
    return {
        "json": os.path.join(USERS_DIR, f"{file_slug}_history.json")
    }
