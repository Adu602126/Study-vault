# ⚔️ Study Arena: Duel of Minds (RPG Card-Based AI Learning Platform)

**Study Arena** transforms your academic study sessions into high-stakes RPG card battles. Concepts and algorithms materialize as **Topic Boss Cards** (e.g. *AdaBoost Regression - The Adaptive Booster*), while you duel them using your **User Hero Card** (e.g. *Hyper Caesar - The Time-Space Conqueror*).

---

## 🌟 Key Features

### 1. 🃏 Dual Card RPG System
* **Topic Boss Card (The Concept to Master):**
  * Summoned only when you select or ask for that topic.
  * Manifests with real academic traits: Stage, Rarity, HP Bar, Abilities, Special Moves, Passive Rules, Conceptual Weaknesses, and Battle Lore.
  * Sample included: **AdaBoost Regression** (*The Adaptive Booster*).
* **User Hero Card (Your Personal Academic Avatar):**
  * Tracks your personal progress dynamically (e.g., **30% progress**, Stage 1, Power, Defense, Intelligence, Cooldown).
  * Multiple user cards supported: switch between heroes or create your own custom card with custom progress!

---

### 2. 🎥 Oral Presentation Examiner (Zero-Appearance Bias)
* Click **Open Camera & Mic** and present your topic verbally.
* **Strict Anti-Bias Filter:**
  * Gemini evaluates **100% strictly on intellectual substance, conceptual depth, technical terminology, and logical structure**.
  * Explicitly **ignores looks, clothing, attractiveness, background room, camera quality, gender, age, or accent**.
* Deals massive damage to the Topic Boss Card upon a solid presentation and boosts your card's progress!

---

### 3. 🗣️ Feynman Mirror (Self-Explanation Mode)
* Explain the topic to yourself in simple terms (as if teaching a beginner).
* Gemini's pedagogical brain analyzes your explanation:
  * **Jargon Detector:** Flags technical terms you used without simple definitions.
  * **Real-World Analogies:** Recommends intuitive physical or everyday analogies.
  * **Logic Gap Identification:** Spots missing conceptual links.
  * Strikes the Boss with simplicity damage!

---

### 4. 🎯 Non-Repetitive MCQ Dungeon
* Generates fresh, challenging Multiple Choice Questions for the topic.
* **Guaranteed Anti-Repetition:**
  * Every question asked is recorded in SQLite database (`study_arena.db`).
  * Gemini is commanded with previous question memory so **questions will NEVER repeat under the same topic**.
  * Instant feedback with deep explanations.

---

### 5. ⚡ Socratic Cross-Examination & Boss Counter-Attacks
* When an evaluation completes, the Boss doesn't just grade you—it **Counter-Attacks** with a sharp, incisive follow-up question probing conceptual edge cases or boundary conditions.
* Listen to the Boss challenge via Voice Text-To-Speech (TTS).
* Defend your position using your microphone or text to execute a **Parry Strike**, dealing bonus damage (+35 HP) and earning extra EXP!

---

### 6. 🎮 RPG Depth: Hero Ascension & Special Abilities
* **Hero Ascension System:** Evolve your Hero Card across spiritual tiers (Stage 1 Initiate $\to$ Tier 1 Legendary Adept $\to$ Tier 2 Mythic Sovereign $\to$ Tier 3 Celestial Mind). Each ascension dramatically boosts Power, Defense, and Intelligence!
* **Tactical Special Moves:** Trigger your Hero's signature ability (e.g. *Thunder Ice Spear* or *Backprop Pulse*) to cleanse tactical Boss curses (like *Overfitting Curse* or *Jargon Fog*) and deal direct burst damage.

---

### 7. 🧠 Spaced Repetition (Anki) & Ghost Boss Resurrections
* **Ebbinghaus Forgetting Curve Engine:** The platform tracks the time since your last study session and calculates real-time neural retention.
* **Ghost Boss Mode:** If a concept is neglected, the Boss awakens as an ethereal **Ghost Boss** surrounded by spectral cyan/violet smoke!
* **2-Minute Recall Blitz:** A high-intensity 3-question diagnostic quiz designed to rapidly banish memory decay and restore 100% Neural Mastery!

---

### 8. ✨ 3D Holographic Tilt, Synth SFX & Physical Trading Cards
* **3D Holographic Card Physics:** Hovering over any card calculates real-time mouse vectors, applying realistic 3D perspective tilt and an iridescent foil shimmer glare across the artwork.
* **Web Audio Synth Engine:** Custom audio oscillators generate interactive sound effects (card hover chimes, metallic parry clangs, critical hit explosions, and victory fanfares) with zero external audio file dependencies.
* **1-Page Exam Cheat Sheet:** Generates an executive study guide summarizing Core Mathematical Axioms, Intuitive Mental Models, Critical Traps, and Oral Defense Talking Points.
* **Printable Physical Trading Cards:** Format your Hero and Boss cards into authentic standard 2.5" x 3.5" collectible cards ready for physical printing.

---

### 9. 🔑 Free-Tier Gemini API Integration
* Compatible with Google AI Studio free tier keys (`gemini-2.5-flash` / `gemini-1.5-flash`).
* Enter your key directly in the app's Settings modal; it is safely stored in your browser's local storage.

---

## 🚀 How to Run

### Method 1: One-Click Windows Launcher
Double-click `run.bat` in this folder. It will launch the backend server and open `http://localhost:8000` in your browser.

### Method 2: Manual Terminal
```bash
python main.py
```
Then open [http://localhost:8000](http://localhost:8000) in Chrome or Edge.
