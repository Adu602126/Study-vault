import sqlite3
import json
import os
import shutil
import hashlib
from typing import Dict, Any, List, Optional
import dossier_manager

_BASE_DIR = os.path.dirname(__file__)
_DATA_DIR = os.environ.get("STUDY_DATA_DIR", "").strip()
if _DATA_DIR:
    os.makedirs(_DATA_DIR, exist_ok=True)
    _SEEDED_DB = os.path.join(_BASE_DIR, "study_arena.db")
    DB_FILE = os.path.join(_DATA_DIR, "study_arena.db")
    if not os.path.exists(DB_FILE) and os.path.exists(_SEEDED_DB):
        shutil.copy2(_SEEDED_DB, DB_FILE)
else:
    DB_FILE = os.path.join(_BASE_DIR, "study_arena.db")

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # User Cards Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        card_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        title TEXT NOT NULL,
        stage INTEGER DEFAULT 1,
        progress INTEGER DEFAULT 0, -- Starts at 0, NO upper limit (infinite growth!)
        rarity TEXT DEFAULT 'EPIC',
        suit_type TEXT DEFAULT 'ML Suit',
        armor_name TEXT DEFAULT 'Hyper Caesar Armor',
        ability_title TEXT DEFAULT 'Elemental Mastery',
        ability_desc TEXT DEFAULT 'Adapts across multiple academic domains with flexible problem-solving.',
        special_move_title TEXT DEFAULT 'Thunder Ice Spear',
        special_move_desc TEXT DEFAULT 'Unleashes high-velocity cognitive synthesis that cuts through complex formulas.',
        signature_power_title TEXT DEFAULT 'Time-Space Dominion',
        passive_ability_title TEXT DEFAULT 'Temporal Shift',
        passive_ability_desc TEXT DEFAULT 'Retains memory connections and rapid concept recall during high-pressure tests.',
        quote TEXT DEFAULT 'One suit. Five elements. Infinite possibilities.',
        power INTEGER DEFAULT 95,
        defense INTEGER DEFAULT 90,
        intelligence INTEGER DEFAULT 92,
        cooldown INTEGER DEFAULT 2,
        image_url TEXT DEFAULT '/static/assets/cards/hyper_caesar_user_card.jpg',
        is_active BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Seed default user cards if none exist
    cursor.execute("SELECT COUNT(*) FROM user_cards")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO user_cards (
            card_id, name, title, stage, progress, rarity, suit_type, armor_name,
            ability_title, ability_desc, special_move_title, special_move_desc,
            signature_power_title, passive_ability_title, passive_ability_desc, quote,
            power, defense, intelligence, cooldown, image_url, is_active
        ) VALUES (
            'hyper_caesar', 'Hyper Caesar', 'The Time-Space Conqueror', 1, 0, 'EPIC', 'ML', 'Hyper Caesar Armor',
            'Elemental Mastery', 'Fights against Fire, Water, Earth & Sky with adaptive combat skills.',
            'Thunder Ice Spear', 'Unleashes a lightning-infused spear that freezes and shocks enemies.',
            'Time-Space Dominion', 'Temporal Shift', 'Swap with the beast during battle to reverse cognitive strain.',
            'One suit. Five elements. Infinite possibilities.',
            95, 90, 92, 2, '/static/assets/cards/hyper_caesar_user_card.jpg', 1
        )
        """)

        cursor.execute("""
        INSERT INTO user_cards (
            card_id, name, title, stage, progress, rarity, suit_type, armor_name,
            ability_title, ability_desc, special_move_title, special_move_desc,
            signature_power_title, passive_ability_title, passive_ability_desc, quote,
            power, defense, intelligence, cooldown, image_url, is_active
        ) VALUES (
            'cyber_valkyrie', 'Astraea Void', 'The Quantum Architect', 1, 0, 'LEGENDARY', 'Deep Learning', 'Neural Lattice Armor',
            'Matrix Intuition', 'Instantly perceives high-dimensional relationships and loss gradients.',
            'Backprop Pulse', 'Sends an inverse pulse through model weights to eliminate errors.',
            'Universal Approximation', 'Gradient Descent', 'Passively optimizes cognitive retention after every study duel.',
            'From input noise to pure signal.',
            88, 94, 98, 1, '', 0
        )
        """)

    # Topic Cards Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic_name TEXT UNIQUE NOT NULL,
        monster_name TEXT NOT NULL,
        monster_title TEXT NOT NULL,
        stage INTEGER DEFAULT 2,
        rarity TEXT DEFAULT 'EPIC',
        category TEXT DEFAULT 'Machine Learning',
        max_hp INTEGER DEFAULT 200,
        current_hp INTEGER DEFAULT 200,
        difficulty TEXT DEFAULT 'Intermediate',
        ability_title TEXT DEFAULT 'Adaptive Boost',
        ability_desc TEXT DEFAULT 'Focuses more on hard-to-predict samples.',
        special_move_title TEXT DEFAULT 'Boosting Wave',
        special_move_desc TEXT DEFAULT 'Combines weak learners sequentially.',
        signature_power_title TEXT DEFAULT 'Adaptive Ensemble',
        signature_power_desc TEXT DEFAULT 'Turns weak learners into a strong predictor.',
        passive_ability_title TEXT DEFAULT 'Error Reduction',
        passive_ability_desc TEXT DEFAULT 'Minimizes training error step by step.',
        quote TEXT DEFAULT 'Learn harder, predict better.',
        power INTEGER DEFAULT 80,
        defense INTEGER DEFAULT 70,
        intelligence INTEGER DEFAULT 90,
        cooldown INTEGER DEFAULT 2,
        image_url TEXT DEFAULT '',
        weaknesses_json TEXT DEFAULT '["Weak Learners", "Sequential Weighting", "Stumps", "Exponential Loss"]',
        lore TEXT DEFAULT 'An ancient mystic owl beast that channels sequential ensemble power.',
        is_defeated BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Seed AdaBoost Regression
    cursor.execute("SELECT COUNT(*) FROM topics WHERE topic_name = 'AdaBoost Regression'")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO topics (
            topic_name, monster_name, monster_title, stage, rarity, category,
            max_hp, current_hp, difficulty,
            ability_title, ability_desc, special_move_title, special_move_desc,
            signature_power_title, signature_power_desc, passive_ability_title, passive_ability_desc,
            quote, power, defense, intelligence, cooldown, image_url, weaknesses_json, lore
        ) VALUES (
            'AdaBoost Regression', 'AdaBoost Regression', 'The Adaptive Booster', 2, 'EPIC', 'Machine Learning',
            250, 250, 'Master',
            'Adaptive Boost', 'Focuses more on hard-to-predict samples.',
            'Boosting Wave', 'Combines weak learners sequentially.',
            'Adaptive Ensemble', 'Turns weak learners into a strong predictor.',
            'Error Reduction', 'Minimizes training error step by step.',
            'Learn harder, predict better.',
            80, 70, 90, 2,
            '/static/assets/cards/adaboost_topic_card.jpg',
            '["Sequential Weight Updating", "Decision Stumps", "Weighted Median Loss", "Learning Rate shrinkage"]',
            'A legendary guardian beast that harnesses weak learners into an unstoppable predictive cyclone.'
        )
        """)

    # Asked Questions Table (No repetition per topic)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS asked_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic_id INTEGER NOT NULL,
        question_hash TEXT UNIQUE NOT NULL,
        question_text TEXT NOT NULL,
        options_json TEXT NOT NULL,
        correct_index INTEGER NOT NULL,
        explanation TEXT NOT NULL,
        difficulty TEXT DEFAULT 'Medium',
        asked_count INTEGER DEFAULT 1,
        last_asked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (topic_id) REFERENCES topics (id)
    )
    """)

    # Battle Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS battle_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_card_id TEXT NOT NULL,
        topic_id INTEGER NOT NULL,
        mode TEXT NOT NULL,
        score INTEGER NOT NULL,
        damage_dealt INTEGER NOT NULL,
        progress_gained INTEGER NOT NULL,
        feedback_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Schema Migrations for Enhanced Features (Pillars 2, 3, 4)
    # Topics table additions
    topic_columns = [
        ("last_battle_at", "TIMESTAMP"),
        ("mastery_level", "INTEGER DEFAULT 1"),
        ("decay_status", "TEXT DEFAULT 'fresh'"),
        ("active_debuff", "TEXT DEFAULT ''"),
        ("debuff_desc", "TEXT DEFAULT ''")
    ]
    for col_name, col_def in topic_columns:
        try:
            cursor.execute(f"ALTER TABLE topics ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    # Ensure last_battle_at has timestamp
    try:
        cursor.execute("UPDATE topics SET last_battle_at = CURRENT_TIMESTAMP WHERE last_battle_at IS NULL")
    except Exception:
        pass

    # User cards table additions
    user_columns = [
        ("ascension_tier", "INTEGER DEFAULT 0"),
        ("special_unlocked", "BOOLEAN DEFAULT 1")
    ]
    for col_name, col_def in user_columns:
        try:
            cursor.execute(f"ALTER TABLE user_cards ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    conn.commit()
    conn.close()

    # Also init dossier file for AdaBoost
    ada_topic = get_topic_by_name("AdaBoost Regression")
    if ada_topic:
        dossier_manager.init_topic_dossier(ada_topic)

# ----------------- User Card Helpers -----------------

def get_all_user_cards() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_cards ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_active_user_card() -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_cards WHERE is_active = 1 LIMIT 1")
    row = cursor.fetchone()
    if not row:
        cursor.execute("SELECT * FROM user_cards LIMIT 1")
        row = cursor.fetchone()
    conn.close()
    return dict(row) if row else {}

def set_active_user_card(card_id: str) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE user_cards SET is_active = 0")
    cursor.execute("UPDATE user_cards SET is_active = 1 WHERE card_id = ?", (card_id,))
    conn.commit()
    conn.close()
    return get_active_user_card()

def get_user_card_by_name_or_id(query: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    q = query.strip().lower()
    cursor.execute("SELECT * FROM user_cards WHERE LOWER(card_id) = ? OR LOWER(name) LIKE ? LIMIT 1", (q, f"%{q}%"))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_user_card_progress(card_id: str, progress_gain: int, stat_boost: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    """
    Card-Count Progress Model:
    Tracks the COUNT of completed/defeated boss cards (NOT arbitrary EXP numbers!).
    Progress = number of conquered topics (e.g. 0/16, 1/16, etc.)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_cards WHERE card_id = ?", (card_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return {}

    card = dict(row)

    # Count defeated topics
    cursor.execute("SELECT COUNT(*) FROM topics WHERE is_defeated = 1")
    conquered_count = cursor.fetchone()[0]

    # Stage advances every 3 conquered cards
    new_stage = 1 + int(conquered_count // 3)
    stage_unlocked = new_stage > card.get("stage", 1)

    p_boost = stat_boost.get("power", 0) if stat_boost else 1
    d_boost = stat_boost.get("defense", 0) if stat_boost else 1
    i_boost = stat_boost.get("intelligence", 0) if stat_boost else 1

    cursor.execute("""
    UPDATE user_cards
    SET progress = ?, stage = ?, power = power + ?, defense = defense + ?, intelligence = intelligence + ?
    WHERE card_id = ?
    """, (conquered_count, new_stage, p_boost, d_boost, i_boost, card_id))
    conn.commit()

    cursor.execute("SELECT * FROM user_cards WHERE card_id = ?", (card_id,))
    updated = dict(cursor.fetchone())
    conn.close()
    updated["stage_unlocked"] = stage_unlocked
    updated["conquered_cards"] = conquered_count
    return updated

    cursor.execute("SELECT * FROM user_cards WHERE card_id = ?", (card_id,))
    updated = dict(cursor.fetchone())
    conn.close()
    updated["stage_unlocked"] = stage_unlocked
    return updated

def create_custom_user_card(data: Dict[str, Any]) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    card_id = "user_" + hashlib.md5(data.get("name", "custom").encode()).hexdigest()[:8]
    cursor.execute("""
    INSERT INTO user_cards (
        card_id, name, title, stage, progress, rarity, suit_type, armor_name,
        ability_title, ability_desc, special_move_title, special_move_desc,
        signature_power_title, passive_ability_title, passive_ability_desc, quote,
        power, defense, intelligence, cooldown, image_url, is_active
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
    """, (
        card_id,
        data.get("name", "Custom Hero"),
        data.get("title", "The Avid Seeker"),
        data.get("stage", 1),
        data.get("progress", 0), # Starts at 0
        data.get("rarity", "EPIC"),
        data.get("suit_type", data.get("suit_type", "Scholar Suit")),
        data.get("armor_name", data.get("armor_name", "Armored Mind")),
        data.get("ability_title", data.get("ability_title", "Analytical Vision")),
        data.get("ability_desc", data.get("ability_desc", "Breaks down concepts into intuitive axioms.")),
        data.get("special_move_title", "Concept Burst"),
        data.get("special_move_desc", "Synthesizes theory with practical examples."),
        data.get("signature_power_title", "Cognitive Flow"),
        data.get("passive_ability_title", "Active Recall"),
        data.get("passive_ability_desc", "Recovers focus while teaching topics."),
        data.get("quote", data.get("quote", "Curiosity conquers ignorance.")),
        data.get("power", 80),
        data.get("defense", 80),
        data.get("intelligence", 85),
        2,
        data.get("image_url", "")
    ))
    conn.commit()
    cursor.execute("SELECT * FROM user_cards WHERE card_id = ?", (card_id,))
    new_card = dict(cursor.fetchone())
    conn.close()
    return new_card

# ----------------- Topic / Monster Helpers -----------------

def get_all_topics() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics ORDER BY COALESCE(step_order, id) ASC")
    rows = cursor.fetchall()
    conn.close()
    topics = []
    for r in rows:
        d = dict(r)
        d["weaknesses"] = json.loads(d["weaknesses_json"]) if d.get("weaknesses_json") else []
        topics.append(d)
    return topics

def get_topic_by_name(topic_name: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE LOWER(topic_name) = LOWER(?)", (topic_name.strip(),))
    row = cursor.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["weaknesses"] = json.loads(d["weaknesses_json"]) if d.get("weaknesses_json") else []
        return d
    return None

def save_or_update_topic(data: Dict[str, Any]) -> Dict[str, Any]:
    existing = get_topic_by_name(data["topic_name"])
    if existing:
        return existing

    conn = get_connection()
    cursor = conn.cursor()
    weaknesses_str = json.dumps(data.get("weaknesses", []))

    cursor.execute("""
    INSERT INTO topics (
        topic_name, monster_name, monster_title, stage, rarity, category,
        max_hp, current_hp, difficulty,
        ability_title, ability_desc, special_move_title, special_move_desc,
        signature_power_title, signature_power_desc, passive_ability_title, passive_ability_desc,
        quote, power, defense, intelligence, cooldown, image_url, weaknesses_json, lore
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["topic_name"].strip(),
        data.get("monster_name", f"{data['topic_name']} Titan"),
        data.get("monster_title", data.get("monster_title", "The Topic Guardian")),
        data.get("stage", data.get("stage", 1)),
        data.get("rarity", data.get("rarity", "EPIC")),
        data.get("category", data.get("category", "General")),
        data.get("max_hp", 200),
        data.get("max_hp", 200),
        data.get("difficulty", "Intermediate"),
        data.get("ability_title", data.get("ability_title", "Concept Barrier")),
        data.get("ability_desc", data.get("ability_desc", "Resists superficial understanding.")),
        data.get("special_move_title", data.get("special_move_title", "Paradox Wave")),
        data.get("special_move_desc", data.get("special_move_desc", "Tests student with complex edge cases.")),
        data.get("signature_power_title", data.get("signature_power_title", "Axiomatic Dominion")),
        data.get("signature_power_desc", data.get("signature_power_desc", "Requires deep theoretical clarity to overcome.")),
        data.get("passive_ability_title", data.get("passive_ability_title", "Entropy Shield")),
        data.get("passive_ability_desc", data.get("passive_ability_desc", "Demands rigorous logical consistency.")),
        data.get("quote", data.get("quote", "Only true understanding pierces my armor.")),
        data.get("power", data.get("power", 80)),
        data.get("defense", data.get("defense", 75)),
        data.get("intelligence", data.get("intelligence", 85)),
        data.get("cooldown", 2),
        data.get("image_url", ""),
        weaknesses_str,
        data.get("lore", data.get("lore", "A mighty entity forged from abstract concepts."))
    ))
    conn.commit()
    topic_id = cursor.lastrowid
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    new_row = dict(cursor.fetchone())
    conn.close()
    new_row["weaknesses"] = json.loads(new_row["weaknesses_json"])

    # Auto-create the dedicated dossier file on disk!
    dossier_manager.init_topic_dossier(new_row)

    return new_row

def apply_monster_damage(topic_id: int, damage: int) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return {}

    topic = dict(row)
    new_hp = max(0, topic["current_hp"] - damage)
    is_defeated = 1 if new_hp == 0 else topic.get("is_defeated", 0)

    cursor.execute("UPDATE topics SET current_hp = ?, is_defeated = ? WHERE id = ?", (new_hp, is_defeated, topic_id))

    # Progress model: Updates count of completed cards (NO EXP!)
    cursor.execute("SELECT COUNT(*) FROM topics WHERE is_defeated = 1")
    conquered_count = cursor.fetchone()[0]
    cursor.execute("UPDATE user_cards SET progress = ? WHERE is_active = 1", (conquered_count,))

    conn.commit()
    conn.close()

    return {
        "topic_id": topic_id,
        "previous_hp": topic["current_hp"],
        "current_hp": new_hp,
        "max_hp": topic["max_hp"],
        "damage_dealt": damage,
        "is_defeated": bool(is_defeated),
        "conquered_count": conquered_count
    }

def reset_monster_hp(topic_id: int) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT max_hp FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    max_hp = row["max_hp"] if row else 200
    cursor.execute("UPDATE topics SET current_hp = ?, is_defeated = 0 WHERE id = ?", (max_hp, topic_id))

    # Recalculate conquered count
    cursor.execute("SELECT COUNT(*) FROM topics WHERE is_defeated = 1")
    conquered_count = cursor.fetchone()[0]
    cursor.execute("UPDATE user_cards SET progress = ? WHERE is_active = 1", (conquered_count,))

    conn.commit()
    conn.close()
    return {"current_hp": max_hp, "is_defeated": False, "conquered_count": conquered_count}

# ----------------- Question Bank (Non-Repetition) -----------------

def get_asked_questions(topic_id: int) -> List[str]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT question_text FROM asked_questions WHERE topic_id = ?", (topic_id,))
    rows = cursor.fetchall()
    conn.close()
    return [r["question_text"] for r in rows]

def store_asked_questions(topic_id: int, questions: List[Dict[str, Any]]):
    conn = get_connection()
    cursor = conn.cursor()
    for q in questions:
        q_text = q.get("question", "").strip()
        q_hash = hashlib.md5(q_text.lower().encode("utf-8")).hexdigest()
        options_str = json.dumps(q.get("options", []))

        cursor.execute("""
        INSERT INTO asked_questions (
            topic_id, question_hash, question_text, options_json, correct_index, explanation, difficulty
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(question_hash) DO UPDATE SET
            asked_count = asked_count + 1,
            last_asked_at = CURRENT_TIMESTAMP
        """, (
            topic_id,
            q_hash,
            q_text,
            options_str,
            q.get("correct_index", 0),
            q.get("explanation", ""),
            q.get("difficulty", "Medium")
        ))
    conn.commit()
    conn.close()

def log_battle(user_card_id: str, topic_id: int, mode: str, score: int, damage_dealt: int, progress_gained: int, feedback: Dict[str, Any]):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO battle_logs (user_card_id, topic_id, mode, score, damage_dealt, progress_gained, feedback_json)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_card_id, topic_id, mode, score, damage_dealt, progress_gained, json.dumps(feedback)))
    conn.commit()
    conn.close()

# ----------------- Spaced Repetition, Decay & Ascension Helpers -----------------

def get_topic_decay_status(topic_id: int) -> Dict[str, Any]:
    """
    Computes scientific memory decay (Ebbinghaus Forgetting Curve) for a topic.
    Returns retention percentage, decay status ('fresh', 'warning', 'ghost'), and hours elapsed.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, topic_name, last_battle_at, mastery_level, decay_status, active_debuff, debuff_desc, max_hp, current_hp FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"retention_percent": 100, "decay_status": "fresh", "is_ghost": False}

    t = dict(row)
    mastery = t.get("mastery_level") or 1

    # Calculate hours since last battle using SQLite datetime
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT (julianday('now') - julianday(COALESCE(last_battle_at, 'now'))) * 24.0 AS hours_elapsed FROM topics WHERE id = ?", (topic_id,))
    h_row = cursor.fetchone()
    conn.close()
    hours_elapsed = float(h_row["hours_elapsed"] or 0) if h_row else 0.0

    # Retention rate: Decay slowed down by mastery level (each mastery level adds resilience)
    decay_rate = 1.2 / max(1, mastery)
    retention = max(15, min(100, int(100.0 - (hours_elapsed * decay_rate))))

    # Status classification
    if hours_elapsed > 48 or retention < 50:
        status = "ghost"
    elif hours_elapsed > 20 or retention < 75:
        status = "warning"
    else:
        status = "fresh"

    # Update in DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE topics SET decay_status = ? WHERE id = ?", (status, topic_id))
    conn.commit()
    conn.close()

    return {
        "topic_id": topic_id,
        "topic_name": t["topic_name"],
        "mastery_level": mastery,
        "hours_elapsed": round(hours_elapsed, 1),
        "retention_percent": retention,
        "decay_status": status,
        "is_ghost": (status == "ghost"),
        "active_debuff": t.get("active_debuff") or "",
        "debuff_desc": t.get("debuff_desc") or ""
    }

def update_topic_mastery_and_decay(topic_id: int, score: int):
    """Refreshes study timestamp and increases mastery level if score is high."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT mastery_level FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    current_mastery = row["mastery_level"] if (row and row["mastery_level"]) else 1
    new_mastery = min(5, current_mastery + (1 if score >= 70 else 0))

    cursor.execute("""
    UPDATE topics
    SET last_battle_at = CURRENT_TIMESTAMP,
        decay_status = 'fresh',
        mastery_level = ?
    WHERE id = ?
    """, (new_mastery, topic_id))
    conn.commit()
    conn.close()

def cure_topic_decay(topic_id: int) -> Dict[str, Any]:
    """Cures Ghost Boss state and restores 100% neural retention."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE topics
    SET last_battle_at = CURRENT_TIMESTAMP,
        decay_status = 'fresh',
        active_debuff = '',
        debuff_desc = ''
    WHERE id = ?
    """, (topic_id,))
    conn.commit()
    conn.close()
    return get_topic_decay_status(topic_id)

def set_topic_debuff(topic_id: int, debuff_name: str, debuff_desc: str):
    """Inflicts a tactical Boss debuff on the arena."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE topics
    SET active_debuff = ?, debuff_desc = ?
    WHERE id = ?
    """, (debuff_name, debuff_desc, topic_id))
    conn.commit()
    conn.close()

def ascend_user_card(card_id: str) -> Dict[str, Any]:
    """
    Ascension System: Evolves Hero card into higher spiritual tiers based on Conquered Boss Cards:
    - Tier 1 (3+ Conquered Cards): LEGENDARY tier, +15 stats, Ascended title
    - Tier 2 (8+ Conquered Cards): MYTHIC tier, +20 stats, Apex title
    - Tier 3 (13+ Conquered Cards): CELESTIAL tier, +25 stats, Eternal Sovereign title
    """
    card = get_user_card_by_name_or_id(card_id)
    if not card:
        return {"success": False, "message": "Hero Card not found."}

    current_tier = card.get("ascension_tier") or 0
    conquered = card.get("progress") or 0

    tier_thresholds = {0: 5, 1: 15, 2: 28, 3: 41}
    required_cards = tier_thresholds.get(current_tier, 41)

    if conquered < required_cards:
        return {
            "success": False,
            "message": f"Requires {required_cards} Conquered Cards for Tier {current_tier + 1} Ascension! Current Conquered: {conquered}.",
            "required_conquered": required_cards,
            "current_conquered": conquered
        }

    new_tier = current_tier + 1
    new_rarity = "LEGENDARY" if new_tier == 1 else ("MYTHIC" if new_tier == 2 else "CELESTIAL")
    
    title_suffix = "The Mind Ascendant"
    if new_tier == 1:
        title_suffix = "The Chrono Adept"
    elif new_tier == 2:
        title_suffix = "The Apex Sovereign"
    elif new_tier >= 3:
        title_suffix = "The Eternal Mind"

    base_name = card["name"]
    new_title = f"{card['title']} [{title_suffix}]"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE user_cards
    SET ascension_tier = ?,
        rarity = ?,
        title = ?,
        power = power + 15,
        defense = defense + 15,
        intelligence = intelligence + 20
    WHERE card_id = ?
    """, (new_tier, new_rarity, new_title, card_id))
    conn.commit()
    cursor.execute("SELECT * FROM user_cards WHERE card_id = ?", (card_id,))
    updated = dict(cursor.fetchone())
    conn.close()

    return {
        "success": True,
        "new_tier": new_tier,
        "new_rarity": new_rarity,
        "card": updated,
        "message": f"✨ Hero Ascended to Tier {new_tier} ({new_rarity})! Stats increased by +15 Power, +15 Defense, +20 Intelligence!"
    }

def use_hero_special_ability(user_card_id: str, topic_id: int) -> Dict[str, Any]:
    """
    Executes Hero's Special Move (e.g. Thunder Ice Spear / Backprop Pulse):
    - Cleanses any active Boss Debuff
    - Strikes Boss for 35 direct damage
    - Grants +15 EXP
    """
    card = get_user_card_by_name_or_id(user_card_id)
    if not card:
        return {"success": False, "message": "Hero Card not found"}

    move_title = card.get("special_move_title", "Hero Strike")
    move_desc = card.get("special_move_desc", "Unleashes concentrated intellectual power.")

    # Damage Boss
    damage = 35
    hp_res = apply_monster_damage(topic_id, damage)

    # Cleanse Debuff on Topic
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE topics SET active_debuff = '', debuff_desc = '' WHERE id = ?", (topic_id,))
    conn.commit()
    conn.close()

    # Reward progress
    prog_res = update_user_card_progress(user_card_id, 15, {"power": 1, "intelligence": 2})

    return {
        "success": True,
        "move_title": move_title,
        "move_desc": move_desc,
        "damage_dealt": damage,
        "progress_gained": 15,
        "cleansed_debuff": True,
        "hp_status": hp_res,
        "user_card": prog_res,
        "message": f"⚡ {card['name']} unleashed '{move_title}'! Cleansed all active curses and dealt {damage} DMG!"
    }
