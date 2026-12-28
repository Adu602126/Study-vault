// Study Arena - Frontend Client Engine
// Complete Client-side controller for Card Battles, Live Camera, Card Scanning, and Infinite Progress Tracking

class SoundFX {
  constructor() {
    this.ctx = null;
    this.enabled = localStorage.getItem('study_sound_enabled') !== 'false';
  }

  init() {
    if (!this.ctx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (AudioContext) {
        this.ctx = new AudioContext();
      }
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }

  playTone(freq, type, duration, gainVal = 0.1) {
    if (!this.enabled) return;
    try {
      this.init();
      if (!this.ctx) return;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, this.ctx.currentTime);
      gain.gain.setValueAtTime(gainVal, this.ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, this.ctx.currentTime + duration);
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start();
      osc.stop(this.ctx.currentTime + duration);
    } catch (e) {
      console.warn("SoundFX error", e);
    }
  }

  cardHover() {
    this.playTone(520, 'sine', 0.08, 0.03);
  }

  cardTilt() {
    this.playTone(680, 'sine', 0.04, 0.015);
  }

  hit() {
    this.playTone(120, 'triangle', 0.25, 0.2);
    setTimeout(() => this.playTone(80, 'sawtooth', 0.3, 0.15), 50);
  }

  criticalHit() {
    this.playTone(220, 'triangle', 0.15, 0.25);
    setTimeout(() => this.playTone(440, 'sine', 0.4, 0.3), 80);
    setTimeout(() => this.playTone(880, 'sine', 0.6, 0.35), 180);
  }

  parrySuccess() {
    this.playTone(900, 'square', 0.1, 0.15); // metallic ping
    setTimeout(() => this.playTone(1200, 'sine', 0.3, 0.2), 60);
    setTimeout(() => this.playTone(1600, 'sine', 0.4, 0.25), 150);
  }

  specialMove() {
    this.playTone(300, 'sawtooth', 0.2, 0.2);
    setTimeout(() => this.playTone(600, 'sine', 0.3, 0.25), 80);
    setTimeout(() => this.playTone(1200, 'triangle', 0.5, 0.3), 160);
  }

  ascensionFanfare() {
    const notes = [440, 554, 659, 880, 1108, 1318];
    notes.forEach((freq, idx) => {
      setTimeout(() => this.playTone(freq, 'sine', 0.5, 0.25), idx * 100);
    });
  }

  ghostRoar() {
    this.playTone(95, 'sawtooth', 0.6, 0.2);
    setTimeout(() => this.playTone(70, 'triangle', 0.8, 0.25), 200);
  }

  correctAnswer() {
    this.playTone(440, 'sine', 0.15, 0.15);
    setTimeout(() => this.playTone(660, 'sine', 0.25, 0.2), 100);
  }

  wrongAnswer() {
    this.playTone(180, 'sawtooth', 0.3, 0.15);
  }

  victory() {
    [523, 659, 784, 1046].forEach((freq, idx) => {
      setTimeout(() => this.playTone(freq, 'sine', 0.4, 0.2), idx * 120);
    });
  }

  toggleSound() {
    this.enabled = !this.enabled;
    localStorage.setItem('study_sound_enabled', this.enabled ? 'true' : 'false');
    if (this.enabled) {
      this.init();
      this.cardHover();
    }
    return this.enabled;
  }
}

const sfx = new SoundFX();

// State Object
const state = {
  activeUserCard: null,
  allUserCards: [],
  activeTopic: null,
  allTopics: [],
  apiKey: localStorage.getItem('gemini_api_key') || '',
  webcamStream: null,
  mediaRecorder: null,
  recordedChunks: [],
  speechRecognition: null,
  isRecording: false,
  timerInterval: null,
  secondsElapsed: 0,
  currentMCQs: [],
  selectedMCQAnswers: {},
  currentCounterQuestion: ""
};

// Initialize Application
document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) {
    window.lucide.createIcons();
  }

  const keyInput = document.getElementById("setting-api-key");
  if (keyInput) keyInput.value = state.apiKey;
  updateApiKeyStatusDot();

  initNavigationAndTabs();
  initModals();
  initCameraAndSpeech();
  initBattleModes();
  initCardScanningAndDownloads();
  initKnowledgeVaultAndSwitcher();
  
  // Pillars 2, 3, 4 Implementations:
  initSoundSystem();
  init3DCardTilt();
  initTacticalRPGMechanics();
  initSocraticCounterAttack();
  initSpacedRepetitionAndDecay();
  initCheatSheetAndPrinting();
  initRealmMap();

  fetchUserCards();
  fetchTopics();
});

// ----------------------------------------------------
// API Key Status
// ----------------------------------------------------
function updateApiKeyStatusDot() {
  const dot = document.getElementById("api-status-dot");
  if (!dot) return;
  if (state.apiKey && state.apiKey.length > 10) {
    dot.className = "w-2 h-2 rounded-full bg-emerald-500 shadow-sm shadow-emerald-500";
    dot.title = "Gemini Key Configured";
  } else {
    dot.className = "w-2 h-2 rounded-full bg-amber-500 shadow-sm shadow-amber-500";
    dot.title = "No Custom Gemini Key (Using Default/Free)";
  }
}

// ----------------------------------------------------
// Navigation & Tabs
// ----------------------------------------------------
function initNavigationAndTabs() {
  const tabPres = document.getElementById("tab-presentation");
  const tabFeyn = document.getElementById("tab-feynman");
  const tabMcq = document.getElementById("tab-mcq");
  const tabVault = document.getElementById("tab-vault");

  const panelPres = document.getElementById("panel-presentation");
  const panelFeyn = document.getElementById("panel-feynman");
  const panelMcq = document.getElementById("panel-mcq");
  const panelVault = document.getElementById("panel-vault");

  function switchTab(activeTab, activePanel) {
    [tabPres, tabFeyn, tabMcq, tabVault].forEach(t => {
      if (t) t.className = "flex-1 py-2 px-3 rounded-xl text-xs font-bold font-cinzel transition flex items-center justify-center gap-2 text-slate-400 hover:text-slate-200";
    });
    [panelPres, panelFeyn, panelMcq, panelVault].forEach(p => {
      if (p) p.classList.add("hidden");
    });

    activeTab.className = "flex-1 py-2 px-3 rounded-xl text-xs font-bold font-cinzel transition flex items-center justify-center gap-2 bg-gradient-to-r from-amber-500 to-amber-700 text-slate-950 shadow-md";
    activePanel.classList.remove("hidden");
    sfx.cardHover();
  }

  tabPres.addEventListener("click", () => switchTab(tabPres, panelPres));
  tabFeyn.addEventListener("click", () => switchTab(tabFeyn, panelFeyn));
  tabMcq.addEventListener("click", () => switchTab(tabMcq, panelMcq));
  if (tabVault) {
    tabVault.addEventListener("click", () => {
      switchTab(tabVault, panelVault);
      if (state.activeTopic) loadTopicVault(state.activeTopic.id);
    });
  }

  window.switchToVaultTab = () => {
    if (tabVault && panelVault) {
      switchTab(tabVault, panelVault);
      if (state.activeTopic) loadTopicVault(state.activeTopic.id);
    }
  };
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function switchRelativeTopic(delta) {
  if (!state.allTopics || state.allTopics.length === 0) return;
  const currentIdx = state.activeTopic
    ? state.allTopics.findIndex(t => t.id === state.activeTopic.id)
    : 0;
  const nextIdx = (currentIdx + delta + state.allTopics.length) % state.allTopics.length;
  const nextTopic = state.allTopics[nextIdx];
  if (nextTopic) {
    selectTopic(nextTopic.id);
    const hud = document.getElementById("battle-results-hud");
    if (hud) hud.classList.add("hidden");
    const mcqBox = document.getElementById("mcq-container");
    if (mcqBox) {
      mcqBox.innerHTML = '<div class="text-center py-8 text-slate-500 text-xs"><p>Click "Summon 5 Questions" for ' + escapeHtml(nextTopic.topic_name) + '.</p></div>';
    }
    const submitBar = document.getElementById("mcq-submit-bar");
    if (submitBar) submitBar.classList.add("hidden");
  }
}

async function loadTopicVault(topicId) {
  const listEl = document.getElementById("vault-entries-list");
  const labelEl = document.getElementById("vault-topic-label");
  const badgeEl = document.getElementById("vault-count-badge");
  if (!listEl) return;

  try {
    const res = await fetch(`/api/topic/${topicId}/dossier`);
    if (!res.ok) return;
    const data = await res.json();
    const dossier = data.dossier || {};
    if (labelEl) labelEl.textContent = dossier.topic_name || "this algorithm";
    const subs = dossier.submissions || [];
    if (badgeEl) badgeEl.textContent = `${subs.length} Saved`;
    renderTopicVault(subs);
  } catch (e) {
    console.warn("Failed to load topic vault", e);
  }
}

function renderTopicVault(submissions) {
  const listEl = document.getElementById("vault-entries-list");
  if (!listEl) return;

  if (!submissions || submissions.length === 0) {
    listEl.innerHTML = '<div class="text-center py-6 text-slate-500 text-xs">No saved presentations, notes, or quiz logs yet for this algorithm. Add a note above or complete a battle!</div>';
    return;
  }

  listEl.innerHTML = "";
  [...submissions].reverse().forEach((sub) => {
    const card = document.createElement("div");
    card.className = "bg-slate-900/90 border border-slate-700/80 rounded-xl p-3 text-xs space-y-1.5";
    const mode = (sub.mode || "session").toUpperCase();
    let badgeClass = "bg-amber-950 text-amber-300 border-amber-500/40";
    if (mode === "NOTE") badgeClass = "bg-emerald-950 text-emerald-300 border-emerald-500/40";
    else if (mode === "FEYNMAN") badgeClass = "bg-purple-950 text-purple-300 border-purple-500/40";
    else if (mode === "MCQ") badgeClass = "bg-cyan-950 text-cyan-300 border-cyan-500/40";

    let bodyHtml = "";
    if (sub.note_title || sub.note_content) {
      bodyHtml += `<div class="font-bold text-emerald-300">${escapeHtml(sub.note_title || "Study Note")}</div>`;
      bodyHtml += `<p class="text-slate-300 whitespace-pre-wrap leading-relaxed">${escapeHtml(sub.note_content)}</p>`;
    }
    if (sub.video_file) {
      const videoUrl = "/" + sub.video_file.replace(/^\/+/, "");
      bodyHtml += `<div class="mt-1"><video controls preload="metadata" class="w-full max-h-48 rounded-lg border border-slate-700 bg-black" src="${escapeHtml(videoUrl)}"></video></div>`;
    }
    if (sub.transcript) {
      bodyHtml += `<div class="text-slate-300 bg-slate-950/70 p-2 rounded-lg border border-slate-800"><span class="text-[10px] text-amber-400 font-bold block mb-0.5">Presentation Speech:</span>${escapeHtml(sub.transcript)}</div>`;
    }
    if (sub.explanation) {
      bodyHtml += `<div class="text-slate-300 bg-slate-950/70 p-2 rounded-lg border border-slate-800"><span class="text-[10px] text-purple-400 font-bold block mb-0.5">Feynman Explanation:</span>${escapeHtml(sub.explanation)}</div>`;
    }
    if (sub.eval_details && sub.eval_details.actionable_critique) {
      bodyHtml += `<div class="text-[11px] text-slate-400 italic">Feedback: ${escapeHtml(sub.eval_details.actionable_critique)}</div>`;
    }
    if (mode === "MCQ" && sub.eval_details) {
      bodyHtml += `<div class="text-slate-300">Correct: <strong>${sub.eval_details.correct_answers || 0} / ${sub.eval_details.total_questions || 0}</strong> (${sub.score || 0}%)</div>`;
    }

    card.innerHTML = `
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2">
          <span class="text-[10px] font-bold px-2 py-0.5 rounded border ${badgeClass}">${mode}</span>
          <span class="text-[10px] text-slate-400">${escapeHtml(sub.user_card_name || "Scholar")}</span>
        </div>
        <div class="flex items-center gap-2 text-[10px] text-slate-500">
          ${mode !== "NOTE" ? `<span class="text-amber-300 font-semibold">${sub.score || 0}%</span>` : ""}
          <span>${escapeHtml(sub.timestamp || "")}</span>
        </div>
      </div>
      ${bodyHtml}
    `;
    listEl.appendChild(card);
  });
}

function initKnowledgeVaultAndSwitcher() {
  const btnPrev = document.getElementById("btn-prev-topic");
  const btnNext = document.getElementById("btn-next-topic");
  const btnNextAfter = document.getElementById("btn-next-algo-after-battle");
  const btnVaultAfter = document.getElementById("btn-open-vault-after-battle");
  const btnSaveNote = document.getElementById("btn-save-vault-note");

  if (btnPrev) btnPrev.addEventListener("click", () => switchRelativeTopic(-1));
  if (btnNext) btnNext.addEventListener("click", () => switchRelativeTopic(1));
  if (btnNextAfter) btnNextAfter.addEventListener("click", () => switchRelativeTopic(1));
  if (btnVaultAfter) btnVaultAfter.addEventListener("click", () => {
    if (window.switchToVaultTab) window.switchToVaultTab();
  });

  if (btnSaveNote) {
    btnSaveNote.addEventListener("click", async () => {
      if (!state.activeTopic) return alert("Select a Topic Boss first!");
      const titleEl = document.getElementById("vault-note-title");
      const contentEl = document.getElementById("vault-note-content");
      const title = (titleEl?.value || "").trim() || "New Study Note";
      const content = (contentEl?.value || "").trim();
      if (!content) return alert("Please enter the new info or note you want to store.");

      btnSaveNote.disabled = true;
      btnSaveNote.textContent = "Saving...";
      try {
        const res = await fetch(`/api/topic/${state.activeTopic.id}/add-note`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ note_title: title, note_content: content })
        });
        const data = await res.json();
        if (res.ok) {
          if (titleEl) titleEl.value = "";
          if (contentEl) contentEl.value = "";
          const subs = data.dossier?.submissions || [];
          const badgeEl = document.getElementById("vault-count-badge");
          if (badgeEl) badgeEl.textContent = `${subs.length} Saved`;
          renderTopicVault(subs);
          sfx.correctAnswer();
        } else {
          alert("Could not save note: " + (data.detail || "Error"));
        }
      } catch (err) {
        alert("Network error saving note.");
      } finally {
        btnSaveNote.disabled = false;
        btnSaveNote.innerHTML = '<i data-lucide="save" class="w-3.5 h-3.5"></i> Save Info to Card Dossier';
        if (window.lucide) window.lucide.createIcons();
      }
    });
  }
}

// ----------------------------------------------------
// Card Scanning & OCR / Recall Progress
// ----------------------------------------------------
function initCardScanningAndDownloads() {
  const fileInput = document.getElementById("card-file-input");
  const banner = document.getElementById("scan-status-banner");
  const bannerText = document.getElementById("scan-status-text");

  fileInput.addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    banner.classList.remove("hidden");
    bannerText.textContent = `Scanning card image '${file.name}' with Gemini Vision...`;
    sfx.cardHover();

    const reader = new FileReader();
    reader.onload = async () => {
      const base64Data = reader.result;
      try {
        const res = await fetch("/api/card/scan-and-fetch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            image_base64: base64Data,
            mime_type: file.type || "image/jpeg",
            api_key: state.apiKey
          })
        });

        const data = await res.json();
        if (res.ok) {
          bannerText.textContent = data.message;
          sfx.victory();

          if (data.type === "user") {
            await fetchUserCards();
            selectUserCard(data.card.card_id);
          } else {
            await fetchTopics();
            selectTopic(data.topic.id);
          }
        } else {
          bannerText.textContent = "Scan error: " + (data.detail || "Could not analyze card");
          sfx.wrongAnswer();
        }
      } catch (err) {
        bannerText.textContent = "Network error communicating with scanner.";
        sfx.wrongAnswer();
      }
    };
    reader.readAsDataURL(file);
    fileInput.value = "";
  });

  // Download Topic Dossier (Markdown Report)
  const btnDownloadTopic = document.getElementById("btn-download-topic-md");
  btnDownloadTopic.addEventListener("click", () => {
    if (!state.activeTopic) return alert("Select a topic first!");
    window.location.href = `/api/topic/${state.activeTopic.id}/download-dossier?format=markdown`;
  });

  // Download Hero History
  const btnDownloadHero = document.getElementById("btn-download-hero-history");
  btnDownloadHero.addEventListener("click", () => {
    if (!state.activeUserCard) return alert("Select a hero card first!");
    window.location.href = `/api/user/${state.activeUserCard.card_id}/download-history`;
  });
}

// ----------------------------------------------------
// Modals
// ----------------------------------------------------
function initModals() {
  // Settings Modal
  const btnSettings = document.getElementById("btn-settings");
  const modalSettings = document.getElementById("modal-settings");
  const btnCloseSettings = document.getElementById("btn-close-settings");
  const btnSaveKey = document.getElementById("btn-save-key");
  const btnTestKey = document.getElementById("btn-test-key");
  const settingApiKey = document.getElementById("setting-api-key");
  const testKeyResult = document.getElementById("test-key-result");

  btnSettings.addEventListener("click", () => modalSettings.classList.remove("hidden"));
  btnCloseSettings.addEventListener("click", () => modalSettings.classList.add("hidden"));

  btnSaveKey.addEventListener("click", () => {
    const key = settingApiKey.value.trim();
    state.apiKey = key;
    localStorage.setItem("gemini_api_key", key);
    updateApiKeyStatusDot();
    modalSettings.classList.add("hidden");
  });

  btnTestKey.addEventListener("click", async () => {
    const key = settingApiKey.value.trim();
    testKeyResult.classList.remove("hidden");
    testKeyResult.textContent = "Testing connection to Gemini...";
    testKeyResult.className = "text-[11px] font-semibold text-center text-cyan-400";
    try {
      const res = await fetch("/api/test-key", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: key })
      });
      const data = await res.json();
      if (res.ok) {
        testKeyResult.textContent = "Connected! " + data.message;
        testKeyResult.className = "text-[11px] font-semibold text-center text-emerald-400";
        sfx.correctAnswer();
      } else {
        testKeyResult.textContent = "Error: " + (data.detail || "Invalid Key");
        testKeyResult.className = "text-[11px] font-semibold text-center text-rose-400";
        sfx.wrongAnswer();
      }
    } catch (err) {
      testKeyResult.textContent = "Network error connecting to server.";
      testKeyResult.className = "text-[11px] font-semibold text-center text-rose-400";
    }
  });

  // Summon Topic Modal
  const btnSummonModal = document.getElementById("btn-summon-modal");
  const modalSummon = document.getElementById("modal-summon");
  const btnCloseSummon = document.getElementById("btn-close-summon");
  const btnConfirmSummon = document.getElementById("btn-confirm-summon");
  const summonInput = document.getElementById("summon-topic-input");

  btnSummonModal.addEventListener("click", () => modalSummon.classList.remove("hidden"));
  btnCloseSummon.addEventListener("click", () => modalSummon.classList.add("hidden"));

  btnConfirmSummon.addEventListener("click", async () => {
    const topic = summonInput.value.trim();
    if (!topic) return;
    btnConfirmSummon.disabled = true;
    btnConfirmSummon.textContent = "Forging Boss Card & Dossier...";
    try {
      const res = await fetch("/api/topics/summon", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_name: topic, api_key: state.apiKey })
      });
      const data = await res.json();
      if (res.ok) {
        modalSummon.classList.add("hidden");
        summonInput.value = "";
        await fetchTopics();
        selectTopic(data.topic.id);
        sfx.criticalHit();
      } else {
        alert("Failed to summon: " + (data.detail || "Unknown error"));
      }
    } catch (e) {
      alert("Error summoning topic");
    } finally {
      btnConfirmSummon.disabled = false;
      btnConfirmSummon.innerHTML = '<i data-lucide="flame" class="w-4 h-4"></i> Summon into Arena';
      if (window.lucide) window.lucide.createIcons();
    }
  });

  // Create User Hero Card Modal
  const btnNewCard = document.getElementById("btn-new-card");
  const modalNewCard = document.getElementById("modal-new-card");
  const btnCloseNewCard = document.getElementById("btn-close-new-card");
  const btnConfirmNewCard = document.getElementById("btn-confirm-new-card");

  btnNewCard.addEventListener("click", () => modalNewCard.classList.remove("hidden"));
  btnCloseNewCard.addEventListener("click", () => modalNewCard.classList.add("hidden"));

  btnConfirmNewCard.addEventListener("click", async () => {
    const name = document.getElementById("new-card-name").value.trim();
    const title = document.getElementById("new-card-title").value.trim();
    const progress = parseInt(document.getElementById("new-card-progress").value || "0");

    if (!name) return alert("Please enter hero name");

    try {
      const res = await fetch("/api/user-card/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, title: title || "The Mind Seeker", progress: Math.max(0, progress) })
      });
      const data = await res.json();
      if (res.ok) {
        modalNewCard.classList.add("hidden");
        await fetchUserCards();
        selectUserCard(data.card.card_id);
        sfx.victory();
      }
    } catch (e) {
      alert("Error creating user card");
    }
  });

  document.getElementById("btn-close-results").addEventListener("click", () => {
    document.getElementById("battle-results-hud").classList.add("hidden");
  });
}

// ----------------------------------------------------
// User Cards & Topic Cards Data
// ----------------------------------------------------
async function fetchUserCards() {
  try {
    const res = await fetch("/api/user-cards");
    const data = await res.json();
    state.allUserCards = data.cards || [];
    state.activeUserCard = data.active_card;

    const select = document.getElementById("user-card-select");
    select.innerHTML = "";
    state.allUserCards.forEach(c => {
      const opt = document.createElement("option");
      opt.value = c.card_id;
      opt.textContent = `${c.name} (${c.progress || 0}/41 Conquered)`;
      if (state.activeUserCard && c.card_id === state.activeUserCard.card_id) {
        opt.selected = true;
      }
      select.appendChild(opt);
    });

    select.onchange = (e) => selectUserCard(e.target.value);
    renderUserCard(state.activeUserCard);
  } catch (e) {
    console.error("Failed to load user cards", e);
  }
}

async function selectUserCard(cardId) {
  try {
    const res = await fetch("/api/user-card/select", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ card_id: cardId })
    });
    const data = await res.json();
    state.activeUserCard = data.active_card;
    renderUserCard(state.activeUserCard);
    sfx.cardHover();
  } catch (e) {
    console.error("Select user card failed", e);
  }
}

function renderUserCard(card) {
  if (!card) return;
  document.getElementById("user-card-name").textContent = card.name;
  document.getElementById("user-card-title").textContent = card.title;
  
  // Calculate Conquered Cards Count (Strictly Cards Count, NO EXP!)
  const totalTopics = (state.allTopics && state.allTopics.length) || 41;
  const conquered = card.progress || 0;
  const calcStage = Math.min(6, Math.max(1, 1 + Math.floor(conquered / 7)));
  document.getElementById("user-card-stage").textContent = `${card.stage || calcStage}`;

  // Rarity styling
  const rarityEl = document.getElementById("user-card-rarity");
  const rar = (card.rarity || "EPIC").toUpperCase();
  rarityEl.textContent = rar;
  if (rar === "CELESTIAL") {
    rarityEl.className = "badge-celestial px-2.5 py-1 rounded-full text-[10px] font-cinzel font-bold";
  } else if (rar === "MYTHIC") {
    rarityEl.className = "badge-mythic px-2.5 py-1 rounded-full text-[10px] font-cinzel font-bold";
  } else if (rar === "LEGENDARY") {
    rarityEl.className = "badge-legendary px-2.5 py-1 rounded-full text-[10px] font-cinzel font-bold";
  } else {
    rarityEl.className = "badge-epic px-2.5 py-1 rounded-full text-[10px] font-cinzel font-bold";
  }

  // Cards Conquered Progress Display
  document.getElementById("user-progress-text").textContent = `${conquered} / ${totalTopics} Conquered`;
  
  const pct = Math.min(100, Math.round((conquered / totalTopics) * 100));
  document.getElementById("user-progress-bar").style.width = `${pct}%`;
  document.getElementById("user-next-stage-text").textContent = `${pct}% Conquered`;

  // Tier classification based on conquered boss cards (out of 41)
  let tier = "Initiate";
  if (conquered >= 41) tier = "Apex Sovereign";
  else if (conquered >= 28) tier = "Grandmaster";
  else if (conquered >= 15) tier = "Master";
  else if (conquered >= 5) tier = "Adept";
  document.getElementById("user-tier-label").textContent = tier;

  if (card.image_url) {
    document.getElementById("user-card-img").src = card.image_url;
  }

  document.getElementById("user-power").textContent = card.power;
  document.getElementById("user-defense").textContent = card.defense;
  document.getElementById("user-intel").textContent = card.intelligence;
  document.getElementById("user-cooldown").textContent = card.cooldown;

  document.getElementById("user-ability-title").textContent = card.ability_title;
  document.getElementById("user-ability-desc").textContent = card.ability_desc;
  document.getElementById("user-move-title").textContent = card.special_move_title;
  document.getElementById("user-move-desc").textContent = card.special_move_desc;
  document.getElementById("user-passive-title").textContent = card.passive_ability_title;
  document.getElementById("user-passive-desc").textContent = card.passive_ability_desc;
  document.getElementById("user-card-quote").textContent = card.quote;

  // Ascension Check & Button (Pillar 2: RPG Mechanics based on Conquered Cards)
  const currentTier = card.ascension_tier || 0;
  const tierThresholds = [5, 15, 28, 41];
  const nextTarget = tierThresholds[currentTier] || 41;
  const btnAscend = document.getElementById("btn-ascend-hero");
  const labelAscend = document.getElementById("label-ascend-hero");
  if (btnAscend && labelAscend) {
    if (conquered >= nextTarget) {
      btnAscend.classList.remove("opacity-60");
      btnAscend.classList.add("animate-pulse");
      labelAscend.textContent = `✨ ASCEND HERO (Tier ${currentTier + 1} Ready!) ✨`;
    } else {
      btnAscend.classList.remove("animate-pulse");
      btnAscend.classList.add("opacity-60");
      labelAscend.textContent = `Ascend Tier ${currentTier + 1}: (${conquered}/${nextTarget} Conquered)`;
    }
  }

  // Update Special Move Button Label
  const labelSpecial = document.getElementById("label-hero-special");
  if (labelSpecial) {
    labelSpecial.textContent = `Unleash: ${card.special_move_title || 'Special Strike'} (-35 HP & Cleanse)`;
  }
}

function applyBattleOutcomeHP(hpStatus, userCard) {
  if (hpStatus && state.activeTopic) {
    state.activeTopic.current_hp = hpStatus.current_hp;
    if (hpStatus.is_defeated || hpStatus.current_hp <= 0) {
      state.activeTopic.is_defeated = 1;
    }
    const idx = state.allTopics.findIndex(t => t.id === state.activeTopic.id);
    if (idx !== -1) {
      state.allTopics[idx].current_hp = state.activeTopic.current_hp;
      state.allTopics[idx].is_defeated = state.activeTopic.is_defeated;
    }

    // Sync select dropdown label
    const opt = document.querySelector(`#topic-select option[value="${state.activeTopic.id}"]`);
    if (opt) {
      const isDef = state.activeTopic.is_defeated == 1;
      opt.textContent = `${state.activeTopic.step_order ? state.activeTopic.step_order + '. ' : ''}${state.activeTopic.topic_name} ${isDef ? '💀 (SLAIN)' : `(HP: ${state.activeTopic.current_hp}/${state.activeTopic.max_hp})`}`;
    }

    renderTopicCard(state.activeTopic);
    updateRealmMapCounters();

    const mapModal = document.getElementById("modal-realm-map");
    if (mapModal && !mapModal.classList.contains("hidden")) {
      renderRealmMap(currentMapFilterRealm);
    }
  }

  if (userCard) {
    state.activeUserCard = userCard;
    renderUserCard(state.activeUserCard);
  }
}

async function fetchTopics() {
  try {
    const res = await fetch("/api/topics");
    const data = await res.json();
    state.allTopics = data.topics || [];

    const select = document.getElementById("topic-select");
    select.innerHTML = "";
    state.allTopics.forEach(t => {
      const opt = document.createElement("option");
      opt.value = t.id;
      const isDef = t.is_defeated == 1;
      opt.textContent = `${t.step_order ? t.step_order + '. ' : ''}${t.topic_name} ${isDef ? '💀 (SLAIN)' : `(HP: ${t.current_hp}/${t.max_hp})`}`;
      select.appendChild(opt);
    });

    select.onchange = (e) => selectTopic(parseInt(e.target.value));

    updateRealmMapCounters();

    if (state.allTopics.length > 0) {
      selectTopic(state.allTopics[0].id);
    }
  } catch (e) {
    console.error("Failed to load topics", e);
  }
}

function selectTopic(topicId) {
  const topic = state.allTopics.find(t => t.id === topicId);
  if (!topic) return;
  state.activeTopic = topic;

  const select = document.getElementById("topic-select");
  if (select && select.value != topicId) {
    select.value = topicId;
  }

  renderTopicCard(topic);
  sfx.cardHover();
}

function renderTopicCard(topic) {
  if (!topic) return;
  document.getElementById("topic-card-name").textContent = topic.monster_name || topic.topic_name;
  document.getElementById("topic-card-title").textContent = topic.monster_title;
  document.getElementById("topic-card-stage").textContent = topic.stage || 2;
  document.getElementById("topic-card-rarity").textContent = topic.rarity || "EPIC";

  const hpPercent = Math.max(0, Math.min(100, (topic.current_hp / topic.max_hp) * 100));
  document.getElementById("topic-hp-text").textContent = `${topic.current_hp} / ${topic.max_hp} HP`;
  const hpBar = document.getElementById("topic-hp-bar");
  hpBar.style.width = `${hpPercent}%`;

  if (hpPercent < 25) {
    hpBar.className = "bg-rose-600 h-2.5 rounded-full hp-bar-fill";
  } else if (hpPercent < 60) {
    hpBar.className = "bg-amber-500 h-2.5 rounded-full hp-bar-fill";
  } else {
    hpBar.className = "bg-gradient-to-r from-rose-600 via-red-500 to-amber-500 h-2.5 rounded-full hp-bar-fill";
  }

  document.getElementById("topic-card-img").src = topic.image_url || "/static/assets/cards/adaboost_topic_card.jpg";

  document.getElementById("topic-power").textContent = topic.power || 80;
  document.getElementById("topic-defense").textContent = topic.defense || 70;
  document.getElementById("topic-intel").textContent = topic.intelligence || 90;
  document.getElementById("topic-cooldown").textContent = topic.cooldown || 2;

  document.getElementById("topic-ability-title").textContent = topic.ability_title;
  document.getElementById("topic-ability-desc").textContent = topic.ability_desc;
  document.getElementById("topic-move-title").textContent = topic.special_move_title;
  document.getElementById("topic-move-desc").textContent = topic.special_move_desc;
  document.getElementById("topic-signature-title").textContent = topic.signature_power_title;
  document.getElementById("topic-signature-desc").textContent = topic.signature_power_desc;
  document.getElementById("topic-passive-title").textContent = topic.passive_ability_title;
  document.getElementById("topic-passive-desc").textContent = topic.passive_ability_desc;
  document.getElementById("topic-card-quote").textContent = topic.quote;

  const weakContainer = document.getElementById("topic-weaknesses-list");
  weakContainer.innerHTML = "";
  (topic.weaknesses || []).forEach(w => {
    const badge = document.createElement("span");
    badge.className = "text-[9px] px-1.5 py-0.5 rounded bg-purple-950/80 border border-purple-500/40 text-purple-300";
    badge.textContent = w;
    weakContainer.appendChild(badge);
  });

  // Fetch Spaced Repetition Memory Decay & Debuffs (Pillar 3)
  fetchTopicDecay(topic.id);
  loadTopicVault(topic.id);
}

// ----------------------------------------------------
// Camera & Web Speech Recognition
// ----------------------------------------------------
function handlePresentationSuccess(data, transcriptInput) {
  if (data.evaluation && data.evaluation.transcript && transcriptInput && !transcriptInput.value.trim()) {
    transcriptInput.value = data.evaluation.transcript;
  }
  showEvaluationResults(data.evaluation, "presentation");
  applyDamageAnimation(data.hp_status.damage_dealt, data.evaluation.is_critical_hit);
  applyBattleOutcomeHP(data.hp_status, data.user_card);
  if (state.activeTopic) loadTopicVault(state.activeTopic.id);
}

function handleEvaluationError(detail) {
  const msg = detail || "Server error";
  alert("Evaluation error: " + msg);
  if (msg.toLowerCase().includes("api key")) {
    const modal = document.getElementById("modal-settings");
    if (modal) modal.classList.remove("hidden");
  }
}

async function parseJsonSafe(res) {
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch (e) {
    return { detail: text || `HTTP ${res.status}` };
  }
}

async function submitVideoPresentation(videoBlobOrFile, filename, transcriptText, transcriptInput) {
  const formData = new FormData();
  formData.append("topic_id", state.activeTopic.id);
  formData.append("file", videoBlobOrFile, filename);
  formData.append("transcript", transcriptText || "");
  formData.append("api_key", state.apiKey || "");

  const res = await fetch("/api/presentation/upload-video", {
    method: "POST",
    body: formData
  });
  const data = await parseJsonSafe(res);
  if (res.ok) {
    handlePresentationSuccess(data, transcriptInput);
  } else {
    handleEvaluationError(data.detail || `Server error (${res.status})`);
  }
}

function initCameraAndSpeech() {
  const btnToggleCamera = document.getElementById("btn-toggle-camera");
  const btnStartPres = document.getElementById("btn-start-presentation");
  const btnStopPres = document.getElementById("btn-stop-presentation");
  const webcamFeed = document.getElementById("webcam-feed");
  const placeholder = document.getElementById("camera-off-placeholder");
  const recordBadge = document.getElementById("recording-badge");
  const timerDisplay = document.getElementById("presentation-timer");
  const transcriptInput = document.getElementById("transcript-input");
  const videoFileInput = document.getElementById("video-pres-input");
  const uploadLabel = document.getElementById("label-upload-video");

  btnToggleCamera.addEventListener("click", async () => {
    if (state.webcamStream) {
      state.webcamStream.getTracks().forEach(track => track.stop());
      state.webcamStream = null;
      webcamFeed.srcObject = null;
      placeholder.classList.remove("hidden");
      document.getElementById("label-camera-toggle").textContent = "Open Camera & Mic";
      btnStartPres.disabled = true;
    } else {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        state.webcamStream = stream;
        webcamFeed.srcObject = stream;
        placeholder.classList.add("hidden");
        document.getElementById("label-camera-toggle").textContent = "Close Camera";
        btnStartPres.disabled = false;
        sfx.playTone(600, 'sine', 0.2);
      } catch (err) {
        alert("Camera or Microphone permission denied: " + err.message);
      }
    }
  });

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRec) {
    state.speechRecognition = new SpeechRec();
    state.speechRecognition.continuous = true;
    state.speechRecognition.interimResults = true;
    state.speechRecognition.lang = "en-US";

    state.speechRecognition.onresult = (event) => {
      let finalTranscript = "";
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript + " ";
        }
      }
      if (finalTranscript) {
        transcriptInput.value += finalTranscript;
        transcriptInput.scrollTop = transcriptInput.scrollHeight;
      }
    };
  }

  btnStartPres.addEventListener("click", () => {
    state.isRecording = true;
    recordBadge.classList.remove("hidden");
    timerDisplay.classList.remove("hidden");
    btnStartPres.disabled = true;
    btnStopPres.disabled = false;
    transcriptInput.value = "";
    state.secondsElapsed = 0;
    state.recordedChunks = [];

    if (state.webcamStream && window.MediaRecorder) {
      try {
        state.mediaRecorder = new MediaRecorder(state.webcamStream);
        state.mediaRecorder.ondataavailable = (e) => {
          if (e.data && e.data.size > 0) state.recordedChunks.push(e.data);
        };
        state.mediaRecorder.start(1000);
      } catch (e) {
        state.mediaRecorder = null;
      }
    }

    state.timerInterval = setInterval(() => {
      state.secondsElapsed++;
      const mins = String(Math.floor(state.secondsElapsed / 60)).padStart(2, '0');
      const secs = String(state.secondsElapsed % 60).padStart(2, '0');
      timerDisplay.textContent = `${mins}:${secs}`;
    }, 1000);

    if (state.speechRecognition) {
      try { state.speechRecognition.start(); } catch (e) {}
    }
    sfx.playTone(440, 'triangle', 0.3);
  });

  btnStopPres.addEventListener("click", async () => {
    state.isRecording = false;
    recordBadge.classList.add("hidden");
    clearInterval(state.timerInterval);
    btnStartPres.disabled = false;
    btnStopPres.disabled = true;

    if (state.speechRecognition) {
      try { state.speechRecognition.stop(); } catch (e) {}
    }

    // Wait for MediaRecorder to flush final chunk if active
    if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
      await new Promise((resolve) => {
        state.mediaRecorder.onstop = resolve;
        state.mediaRecorder.stop();
      });
    }

    const transcript = transcriptInput.value.trim();
    const hasVideo = state.recordedChunks && state.recordedChunks.length > 0;

    if (!transcript && !hasVideo) {
      alert("No speech transcript or video recorded. Please speak, record video, or paste your points.");
      return;
    }

    btnStopPres.textContent = "Arbiter Evaluating & Saving...";
    try {
      if (hasVideo) {
        const videoBlob = new Blob(state.recordedChunks, { type: "video/webm" });
        await submitVideoPresentation(videoBlob, "live_presentation.webm", transcript, transcriptInput);
      } else {
        const res = await fetch("/api/presentation/evaluate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            topic_id: state.activeTopic.id,
            transcript: transcript,
            api_key: state.apiKey
          })
        });
        const data = await res.json();
        if (res.ok) {
          handlePresentationSuccess(data, transcriptInput);
        } else {
          handleEvaluationError(data.detail);
        }
      }
    } catch (e) {
      alert("Network error evaluating presentation");
    } finally {
      btnStopPres.innerHTML = '<i data-lucide="square" class="w-4 h-4"></i> Finish & Submit to Arbiter';
      if (window.lucide) window.lucide.createIcons();
    }
  });

  if (videoFileInput) {
    videoFileInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      if (!state.activeTopic) {
        alert("Please select a Topic Boss first!");
        videoFileInput.value = "";
        return;
      }

      const sizeMB = (file.size / (1024 * 1024)).toFixed(1);
      uploadLabel.textContent = `Uploading (${sizeMB} MB)...`;
      try {
        await submitVideoPresentation(file, file.name, transcriptInput.value.trim(), transcriptInput);
      } catch (err) {
        alert("Upload failed: " + (err && err.message ? err.message : "Connection reset or timeout. Try a smaller/compressed video."));
      } finally {
        uploadLabel.textContent = "Upload Video";
        videoFileInput.value = "";
      }
    });
  }
}

// ----------------------------------------------------
// Battle Modes: Feynman & MCQs
// ----------------------------------------------------
function initBattleModes() {
  const btnFeynman = document.getElementById("btn-submit-feynman");
  const feynmanInput = document.getElementById("feynman-input");

  btnFeynman.addEventListener("click", async () => {
    const text = feynmanInput.value.trim();
    if (!text) return alert("Please type your intuitive self-explanation!");

    btnFeynman.disabled = true;
    btnFeynman.textContent = "Analyzing Simplicity & Jargon...";
    try {
      const res = await fetch("/api/feynman/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic_id: state.activeTopic.id,
          explanation: text,
          api_key: state.apiKey
        })
      });

      const data = await res.json();
      if (res.ok) {
        showEvaluationResults(data.evaluation, "feynman");
        applyDamageAnimation(data.hp_status.damage_dealt, false);
        applyBattleOutcomeHP(data.hp_status, data.user_card);
        if (state.activeTopic) loadTopicVault(state.activeTopic.id);
      } else {
        handleEvaluationError(data.detail || "Feynman review failed");
      }
    } catch (e) {
      alert("Error submitting Feynman explanation");
    } finally {
      btnFeynman.disabled = false;
      btnFeynman.innerHTML = '<i data-lucide="sparkles" class="w-4 h-4"></i> Evaluate Simplicity & Strike Boss';
      if (window.lucide) window.lucide.createIcons();
    }
  });

  const btnGenMCQ = document.getElementById("btn-generate-mcq");
  btnGenMCQ.addEventListener("click", async () => {
    if (!state.activeTopic) return alert("Select a topic first!");
    btnGenMCQ.disabled = true;
    btnGenMCQ.textContent = "Summoning 5 Fresh MCQs...";
    try {
      const res = await fetch("/api/mcq/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic_id: state.activeTopic.id,
          count: 5,
          api_key: state.apiKey
        })
      });
      const data = await res.json();
      if (res.ok) {
        state.currentMCQs = data.questions || [];
        state.selectedMCQAnswers = {};
        renderMCQs(state.currentMCQs);
        sfx.cardHover();
      } else {
        handleEvaluationError(data.detail || "MCQ generation failed");
      }
    } catch (e) {
      alert("Network error generating MCQs");
    } finally {
      btnGenMCQ.disabled = false;
      btnGenMCQ.innerHTML = '<i data-lucide="refresh-cw" class="w-3.5 h-3.5"></i> Summon 5 Questions';
      if (window.lucide) window.lucide.createIcons();
    }
  });

  const btnSubmitMCQ = document.getElementById("btn-submit-mcq");
  btnSubmitMCQ.addEventListener("click", async () => {
    let correctCount = 0;
    state.currentMCQs.forEach((q, idx) => {
      const userChoice = state.selectedMCQAnswers[idx];
      const cardEl = document.getElementById(`mcq-card-${idx}`);
      const explEl = document.getElementById(`mcq-expl-${idx}`);
      if (!cardEl) return;

      explEl.classList.remove("hidden");
      if (userChoice === q.correct_index) {
        correctCount++;
        cardEl.classList.add("border-emerald-500", "bg-emerald-950/20");
      } else {
        cardEl.classList.add("border-rose-500", "bg-rose-950/20");
      }
    });

    document.getElementById("mcq-score").textContent = `${correctCount} / ${state.currentMCQs.length}`;
    if (correctCount > 0) sfx.victory(); else sfx.wrongAnswer();

    try {
      const res = await fetch("/api/mcq/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic_id: state.activeTopic.id,
          correct_count: correctCount,
          total_count: state.currentMCQs.length
        })
      });
      const data = await res.json();
      if (res.ok) {
        applyDamageAnimation(data.damage_dealt, correctCount === state.currentMCQs.length);
        applyBattleOutcomeHP(data.hp_status, data.user_card);
      }
    } catch (e) {}
  });

  document.getElementById("btn-reset-boss").addEventListener("click", async () => {
    if (!state.activeTopic) return;
    try {
      const res = await fetch("/api/battle/reset-boss", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_id: state.activeTopic.id })
      });
      const data = await res.json();
      applyBattleOutcomeHP(data, data.user_card);
      sfx.playTone(350, 'sine', 0.2);
    } catch (e) {}
  });
}

function renderMCQs(questions) {
  const container = document.getElementById("mcq-container");
  const submitBar = document.getElementById("mcq-submit-bar");
  container.innerHTML = "";

  if (!questions || questions.length === 0) {
    container.innerHTML = '<p class="text-xs text-slate-500 text-center py-4">No questions available.</p>';
    submitBar.classList.add("hidden");
    return;
  }

  submitBar.classList.remove("hidden");
  document.getElementById("mcq-score").textContent = `0 / ${questions.length}`;

  questions.forEach((q, qIdx) => {
    const card = document.createElement("div");
    card.id = `mcq-card-${qIdx}`;
    card.className = "bg-slate-900/90 border border-slate-700/80 rounded-xl p-3.5 flex flex-col gap-2 transition";

    const header = document.createElement("div");
    header.className = "flex justify-between items-start text-xs font-semibold text-slate-200";
    header.innerHTML = `<span><strong class="text-amber-400">Q${qIdx + 1}:</strong> ${q.question}</span>
                        <span class="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">${q.difficulty || 'Medium'}</span>`;
    card.appendChild(header);

    const optsContainer = document.createElement("div");
    optsContainer.className = "space-y-1.5 mt-1";

    q.options.forEach((opt, optIdx) => {
      const btn = document.createElement("button");
      btn.id = `mcq-opt-${qIdx}-${optIdx}`;
      btn.className = "w-full text-left text-xs p-2 rounded-lg bg-slate-950/70 hover:bg-slate-800 border border-slate-800 transition flex items-center gap-2";
      btn.innerHTML = `<span class="w-5 h-5 rounded-full bg-slate-800 flex items-center justify-center font-bold text-[10px] text-amber-300">${String.fromCharCode(65 + optIdx)}</span> <span>${opt}</span>`;

      btn.addEventListener("click", () => {
        q.options.forEach((_, i) => {
          const b = document.getElementById(`mcq-opt-${qIdx}-${i}`);
          if (b) b.classList.remove("border-amber-400", "bg-amber-950/40");
        });
        btn.classList.add("border-amber-400", "bg-amber-950/40");
        state.selectedMCQAnswers[qIdx] = optIdx;
        sfx.cardHover();
      });

      optsContainer.appendChild(btn);
    });

    card.appendChild(optsContainer);

    const expl = document.createElement("div");
    expl.id = `mcq-expl-${qIdx}`;
    expl.className = "hidden mt-2 p-2 rounded-lg bg-slate-950 border border-cyan-500/30 text-[11px] text-slate-300";
    expl.innerHTML = `<strong class="text-cyan-400 block mb-0.5">Correct: Option ${String.fromCharCode(65 + q.correct_index)}</strong>${q.explanation}`;
    card.appendChild(expl);

    container.appendChild(card);
  });
}

// ----------------------------------------------------
// Results & Damage VFX
// ----------------------------------------------------
function showEvaluationResults(evalData, mode) {
  const hud = document.getElementById("battle-results-hud");
  hud.classList.remove("hidden");

  if (mode === "presentation") {
    document.getElementById("result-title").textContent = "Academic Presentation Evaluation";
    document.getElementById("result-subtitle").textContent = "Ratings purely on intellect & conceptual clarity (zero appearance bias)";
    document.getElementById("result-score").textContent = `${evalData.overall_score || 80}%`;
  } else {
    document.getElementById("result-title").textContent = "Feynman Technique Breakdown";
    document.getElementById("result-subtitle").textContent = "Simplicity, Jargon & Intuitive Synthesis";
    document.getElementById("result-score").textContent = `${evalData.simplicity_score || 80}%`;
  }

  document.getElementById("result-damage").textContent = `-${evalData.damage_dealt || 50} HP`;
  document.getElementById("result-progress").textContent = `+${evalData.progress_gained || 25} EXP`;

  const rubricGrid = document.getElementById("rubric-grid");
  rubricGrid.innerHTML = "";
  if (evalData.concept_breakdown) {
    const cb = evalData.concept_breakdown;
    const items = [
      { label: "Accuracy", val: cb.accuracy_score },
      { label: "Depth", val: cb.depth_score },
      { label: "Terminology", val: cb.terminology_score },
      { label: "Structure", val: cb.structure_score }
    ];
    items.forEach(it => {
      const d = document.createElement("div");
      d.className = "bg-slate-900 p-1.5 rounded-lg border border-slate-800";
      d.innerHTML = `<div class="text-[9px] text-slate-400">${it.label}</div><div class="font-bold text-amber-300">${it.val || 80}%</div>`;
      rubricGrid.appendChild(d);
    });
  }

  const strList = document.getElementById("result-strengths");
  strList.innerHTML = "";
  (evalData.strengths || ["Demonstrated solid core understanding"]).forEach(s => {
    const li = document.createElement("li");
    li.textContent = s;
    strList.appendChild(li);
  });

  const misList = document.getElementById("result-missed");
  misList.innerHTML = "";
  if (evalData.missed_concepts && evalData.missed_concepts.length > 0) {
    evalData.missed_concepts.forEach(m => {
      const li = document.createElement("li");
      li.textContent = m;
      misList.appendChild(li);
    });
  } else if (evalData.jargon_detected && evalData.jargon_detected.length > 0) {
    evalData.jargon_detected.forEach(j => {
      const li = document.createElement("li");
      li.textContent = `Jargon: "${j.term}" - ${j.issue}`;
      misList.appendChild(li);
    });
  } else {
    misList.innerHTML = "<li>No critical blindspots detected. Great job!</li>";
  }

  document.getElementById("result-critique").textContent =
    evalData.actionable_critique || evalData.suggested_analogy || evalData.mastery_summary || "Keep challenging yourself with deeper edge cases.";

  document.getElementById("result-boss-quote").textContent =
    evalData.boss_dialogue || evalData.boss_reaction || "Gah! Your intellect strikes true!";

  // Socratic Boss Counter-Attack HUD (Pillar 1 & 2)
  const counterHud = document.getElementById("boss-counter-attack-hud");
  if (counterHud) {
    if (evalData.boss_counter_question) {
      counterHud.classList.remove("hidden");
      document.getElementById("counter-question-text").textContent = `"${evalData.boss_counter_question}"`;
      document.getElementById("parry-reply-input").value = "";
      document.getElementById("parry-result-msg").classList.add("hidden");
      state.currentCounterQuestion = evalData.boss_counter_question;
    } else {
      counterHud.classList.add("hidden");
    }
  }

  // Refresh topic decay and status
  if (state.activeTopic) {
    fetchTopicDecay(state.activeTopic.id);
  }

  hud.scrollIntoView({ behavior: "smooth" });
}

function applyDamageAnimation(damage, isCritical) {
  if (isCritical) {
    sfx.criticalHit();
  } else {
    sfx.hit();
  }

  const topicCard = document.getElementById("topic-card");
  topicCard.classList.add("shake-active");
  setTimeout(() => topicCard.classList.remove("shake-active"), 500);

  const popup = document.createElement("div");
  popup.className = "damage-popup absolute top-1/3 left-1/2 -translate-x-1/2 text-2xl font-black text-rose-500 z-50 pointer-events-none";
  popup.textContent = `-${damage} HP ${isCritical ? '⚡ CRIT!' : ''}`;
  topicCard.appendChild(popup);
  setTimeout(() => popup.remove(), 1200);
}

// ====================================================
// PILLAR 4: AUDIO-VISUAL & CARD AESTHETICS
// ====================================================

function initSoundSystem() {
  const btnToggleSound = document.getElementById("btn-toggle-sound");
  const soundLabel = document.getElementById("sound-label");
  const soundIcon = document.getElementById("sound-icon");

  function updateSoundUI() {
    if (sfx.enabled) {
      soundLabel.textContent = "Audio: ON";
      btnToggleSound.classList.remove("opacity-60");
      soundIcon.className = "w-4 h-4 text-amber-400";
    } else {
      soundLabel.textContent = "Audio: OFF";
      btnToggleSound.classList.add("opacity-60");
      soundIcon.className = "w-4 h-4 text-slate-500";
    }
  }

  updateSoundUI();

  btnToggleSound.addEventListener("click", () => {
    sfx.toggleSound();
    updateSoundUI();
  });
}

function init3DCardTilt() {
  const cards = [document.getElementById("user-card"), document.getElementById("topic-card")];

  cards.forEach(card => {
    if (!card) return;

    card.addEventListener("mouseenter", () => {
      sfx.cardHover();
    });

    card.addEventListener("mousemove", (e) => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      const centerX = rect.width / 2;
      const centerY = rect.height / 2;

      const deltaX = (x - centerX) / centerX;
      const deltaY = (y - centerY) / centerY;

      const tiltX = -deltaY * 10;
      const tiltY = deltaX * 10;

      card.style.transform = `perspective(1000px) rotateX(${tiltX.toFixed(2)}deg) rotateY(${tiltY.toFixed(2)}deg) scale3d(1.02, 1.02, 1.02)`;

      const glareX = (x / rect.width) * 100;
      const glareY = (y / rect.height) * 100;
      card.style.setProperty("--mouse-x", `${glareX.toFixed(1)}%`);
      card.style.setProperty("--mouse-y", `${glareY.toFixed(1)}%`);
    });

    card.addEventListener("mouseleave", () => {
      card.style.transform = "perspective(1000px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)";
    });
  });
}

// ====================================================
// PILLAR 2: RPG & GAMIFICATION DEPTH
// ====================================================

function initTacticalRPGMechanics() {
  const btnAscend = document.getElementById("btn-ascend-hero");
  if (btnAscend) {
    btnAscend.addEventListener("click", async () => {
      if (!state.activeUserCard) return;
      btnAscend.disabled = true;
      try {
        const res = await fetch("/api/user-card/ascend", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ card_id: state.activeUserCard.card_id })
        });
        const data = await res.json();
        if (data.success) {
          sfx.ascensionFanfare();
          state.activeUserCard = data.card;
          renderUserCard(state.activeUserCard);

          const userCardEl = document.getElementById("user-card");
          userCardEl.classList.add("hero-ascended-active");
          setTimeout(() => userCardEl.classList.remove("hero-ascended-active"), 4000);

          alert(data.message);
        } else {
          alert(data.message || "Ascension requirements not met yet.");
        }
      } catch (e) {
        alert("Error processing ascension: " + e.message);
      } finally {
        btnAscend.disabled = false;
      }
    });
  }

  const btnSpecial = document.getElementById("btn-hero-special");
  if (btnSpecial) {
    btnSpecial.addEventListener("click", async () => {
      if (!state.activeUserCard || !state.activeTopic) return alert("Select hero and topic first!");
      btnSpecial.disabled = true;
      try {
        sfx.specialMove();
        const res = await fetch("/api/hero/use-special", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_card_id: state.activeUserCard.card_id,
            topic_id: state.activeTopic.id
          })
        });
        const data = await res.json();
        if (data.success) {
          applyDamageAnimation(data.damage_dealt, true);
          applyBattleOutcomeHP(data.hp_status, data.user_card);
          alert(data.message);
        }
      } catch (e) {
        alert("Error executing special ability");
      } finally {
        btnSpecial.disabled = false;
      }
    });
  }
}

// Socratic Boss Counter-Attack System
function initSocraticCounterAttack() {
  const btnSpeak = document.getElementById("btn-speak-counter-question");
  const qText = document.getElementById("counter-question-text");
  if (btnSpeak) {
    btnSpeak.addEventListener("click", () => {
      const text = qText.textContent.replace(/"/g, '').trim();
      if (!text) return;
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.rate = 1.0;
        utter.pitch = 0.9;
        window.speechSynthesis.speak(utter);
      }
    });
  }

  const btnParryMic = document.getElementById("btn-parry-mic");
  const parryInput = document.getElementById("parry-reply-input");
  if (btnParryMic && state.speechRecognition) {
    btnParryMic.addEventListener("click", () => {
      try {
        state.speechRecognition.start();
        btnParryMic.innerHTML = '<span class="w-2 h-2 rounded-full bg-rose-500 animate-ping inline-block"></span> Listening...';
        state.speechRecognition.onresult = (event) => {
          let str = "";
          for (let i = event.resultIndex; i < event.results.length; ++i) {
            if (event.results[i].isFinal) str += event.results[i][0].transcript + " ";
          }
          if (str) parryInput.value += str;
        };
        state.speechRecognition.onend = () => {
          btnParryMic.innerHTML = '<i data-lucide="mic" class="w-3 h-3"></i> Speak Answer';
          if (window.lucide) window.lucide.createIcons();
        };
      } catch (e) {}
    });
  }

  const btnSubmitParry = document.getElementById("btn-submit-parry");
  const parryResultMsg = document.getElementById("parry-result-msg");
  if (btnSubmitParry) {
    btnSubmitParry.addEventListener("click", async () => {
      const reply = parryInput.value.trim();
      if (!reply) return alert("Please type or speak your counter defense!");
      btnSubmitParry.disabled = true;
      btnSubmitParry.textContent = "Arbiter Evaluating Parry...";
      try {
        const res = await fetch("/api/socratic/parry", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            topic_id: state.activeTopic.id,
            user_card_id: state.activeUserCard.card_id,
            counter_question: state.currentCounterQuestion || qText.textContent,
            reply: reply,
            api_key: state.apiKey
          })
        });
        const data = await res.json();
        if (res.ok) {
          sfx.parrySuccess();
          applyDamageAnimation(data.hp_status.damage_dealt, true);
          applyBattleOutcomeHP(data.hp_status, data.user_card);

          parryResultMsg.classList.remove("hidden");
          parryResultMsg.innerHTML = `
            <div class="flex items-center gap-1.5 text-emerald-400 font-bold mb-1">
              <i data-lucide="shield-check" class="w-4 h-4"></i> Parry Successful! Score: ${data.parry_result.parry_score}% (+${data.parry_result.damage_dealt} DMG)
            </div>
            <p class="text-slate-300 italic text-[11px] mb-1">"${data.parry_result.boss_reaction}"</p>
            <p class="text-slate-400 text-[10px]">${data.parry_result.critique}</p>
          `;
          if (window.lucide) window.lucide.createIcons();
        } else {
          alert("Parry failed: " + (data.detail || "Server error"));
        }
      } catch (e) {
        alert("Error submitting parry");
      } finally {
        btnSubmitParry.disabled = false;
        btnSubmitParry.innerHTML = '<i data-lucide="swords" class="w-4 h-4"></i> Parry Strike (+35 Bonus DMG)';
        if (window.lucide) window.lucide.createIcons();
      }
    });
  }
}

// ====================================================
// PILLAR 3: SMART REVISION & SPACED REPETITION (ANKI)
// ====================================================

async function fetchTopicDecay(topicId) {
  try {
    const res = await fetch(`/api/topic/${topicId}/decay-status`);
    const status = await res.json();

    const retentionText = document.getElementById("topic-retention-text");
    const decayLabel = document.getElementById("topic-decay-label");
    const topicCardEl = document.getElementById("topic-card");
    const debuffBanner = document.getElementById("topic-debuff-banner");

    retentionText.textContent = `${status.retention_percent}%`;
    decayLabel.textContent = `(${status.decay_status.toUpperCase()})`;

    if (status.is_ghost) {
      retentionText.className = "text-rose-400 font-bold";
      topicCardEl.classList.add("ghost-boss-active");
      sfx.ghostRoar();
    } else if (status.decay_status === "warning") {
      retentionText.className = "text-amber-400 font-bold";
      topicCardEl.classList.remove("ghost-boss-active");
    } else {
      retentionText.className = "text-emerald-400 font-bold";
      topicCardEl.classList.remove("ghost-boss-active");
    }

    if (status.active_debuff) {
      debuffBanner.classList.remove("hidden");
      document.getElementById("debuff-name-text").textContent = status.active_debuff;
      document.getElementById("debuff-desc-text").textContent = status.debuff_desc || "";
    } else {
      debuffBanner.classList.add("hidden");
    }
  } catch (e) {
    console.error("Failed to load topic decay", e);
  }
}

function initSpacedRepetitionAndDecay() {
  const btnTriggerBlitz = document.getElementById("btn-trigger-blitz");
  const modalBlitz = document.getElementById("modal-recall-blitz");
  const btnCloseBlitz = document.getElementById("btn-close-blitz");
  const blitzContainer = document.getElementById("blitz-container");
  const btnSubmitBlitz = document.getElementById("btn-submit-blitz");
  const scoreIndicator = document.getElementById("blitz-score-indicator");

  let blitzQuestions = [];
  let userBlitzAnswers = {};

  btnTriggerBlitz.addEventListener("click", async () => {
    if (!state.activeTopic) return alert("Select a topic first!");
    modalBlitz.classList.remove("hidden");
    blitzContainer.innerHTML = '<div class="text-center py-6 text-cyan-300">Summoning 3 rapid memory recall questions...</div>';
    sfx.cardHover();

    try {
      const res = await fetch(`/api/topic/${state.activeTopic.id}/recall-blitz`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_id: state.activeTopic.id, api_key: state.apiKey })
      });
      const data = await res.json();
      blitzQuestions = data.questions || [];
      userBlitzAnswers = {};
      renderBlitzQuestions(blitzQuestions);
    } catch (e) {
      blitzContainer.innerHTML = '<p class="text-rose-400">Error loading blitz quiz.</p>';
    }
  });

  btnCloseBlitz.addEventListener("click", () => modalBlitz.classList.add("hidden"));

  function renderBlitzQuestions(questions) {
    blitzContainer.innerHTML = "";
    scoreIndicator.textContent = `0 / ${questions.length}`;

    questions.forEach((q, qIdx) => {
      const box = document.createElement("div");
      box.className = "bg-slate-900 p-3 rounded-xl border border-slate-700 flex flex-col gap-1.5";
      box.innerHTML = `<span class="font-bold text-cyan-300">Q${qIdx + 1}: ${q.question}</span>`;

      const optGroup = document.createElement("div");
      optGroup.className = "space-y-1 mt-1";

      q.options.forEach((opt, optIdx) => {
        const btn = document.createElement("button");
        btn.id = `blitz-opt-${qIdx}-${optIdx}`;
        btn.className = "w-full text-left p-1.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-cyan-500 text-[11px] transition";
        btn.textContent = `${String.fromCharCode(65 + optIdx)}) ${opt}`;

        btn.addEventListener("click", () => {
          q.options.forEach((_, i) => {
            const b = document.getElementById(`blitz-opt-${qIdx}-${i}`);
            if (b) b.classList.remove("border-cyan-400", "bg-cyan-950/40");
          });
          btn.classList.add("border-cyan-400", "bg-cyan-950/40");
          userBlitzAnswers[qIdx] = optIdx;
          sfx.cardHover();
        });

        optGroup.appendChild(btn);
      });

      box.appendChild(optGroup);
      blitzContainer.appendChild(box);
    });
  }

  btnSubmitBlitz.addEventListener("click", async () => {
    let correct = 0;
    blitzQuestions.forEach((q, idx) => {
      if (userBlitzAnswers[idx] === q.correct_index) correct++;
    });

    try {
      const res = await fetch(`/api/topic/${state.activeTopic.id}/recall-blitz-submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic_id: state.activeTopic.id,
          correct_count: correct,
          total_count: blitzQuestions.length
        })
      });
      const data = await res.json();
      if (res.ok) {
        sfx.victory();
        modalBlitz.classList.add("hidden");
        applyDamageAnimation(data.damage_dealt, true);
        applyBattleOutcomeHP(data.hp_status, data.user_card);
        alert(`🎉 Memory Recall Blitz Cleared! Restored 100% Neural Mastery and dealt ${data.damage_dealt} DMG to the Boss!`);
      }
    } catch (e) {
      alert("Error submitting blitz results");
    }
  });
}

// 1-Page Exam Cheat Sheet & Printable Physical Trading Cards
function initCheatSheetAndPrinting() {
  const btnOpenCheat = document.getElementById("btn-open-cheat-sheet");
  const modalCheat = document.getElementById("modal-cheat-sheet");
  const btnCloseCheat = document.getElementById("btn-close-cheat-sheet");
  const btnPrintCheat = document.getElementById("btn-print-cheat-sheet");
  const cheatBody = document.getElementById("cheat-sheet-body");
  const cheatTitle = document.getElementById("cheat-sheet-title");

  btnOpenCheat.addEventListener("click", async () => {
    if (!state.activeTopic) return alert("Select a topic first!");
    modalCheat.classList.remove("hidden");
    cheatTitle.textContent = `${state.activeTopic.topic_name} - Exam Revision Cheat Sheet`;
    cheatBody.innerHTML = '<div class="text-center py-10 text-cyan-300">Synthesizing 1-Page Battle Dossier via Gemini...</div>';
    sfx.cardHover();

    try {
      const res = await fetch(`/api/topic/${state.activeTopic.id}/cheat-sheet?api_key=${state.apiKey}`);
      const data = await res.json();
      renderCheatSheet(data.cheat_sheet);
    } catch (e) {
      cheatBody.innerHTML = '<p class="text-rose-400">Failed to generate cheat sheet.</p>';
    }
  });

  btnCloseCheat.addEventListener("click", () => modalCheat.classList.add("hidden"));
  btnPrintCheat.addEventListener("click", () => window.print());

  function renderCheatSheet(sheet) {
    if (!sheet) return;
    cheatBody.innerHTML = `
      <div class="p-3 rounded-xl bg-slate-900 border border-slate-700">
        <h4 class="font-bold text-amber-300 uppercase tracking-wider text-[11px] mb-1">Executive Definition</h4>
        <p class="text-slate-200 text-xs leading-relaxed">${sheet.executive_summary || ''}</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div class="p-3 rounded-xl bg-slate-900 border border-slate-700">
          <h4 class="font-bold text-cyan-400 uppercase tracking-wider text-[11px] mb-2 flex items-center gap-1">
            <i data-lucide="function-square" class="w-3.5 h-3.5"></i> Core Mathematical Axioms & Rules
          </h4>
          <div class="space-y-2">
            ${(sheet.core_formulas || []).map(f => `
              <div class="p-2 rounded bg-slate-950 border border-slate-800">
                <span class="font-bold text-amber-200">${f.name}:</span>
                <code class="block font-mono text-cyan-300 text-[11px] my-0.5 bg-slate-900 p-1 rounded">${f.formula}</code>
                <span class="text-slate-400 text-[10px]">${f.meaning}</span>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="p-3 rounded-xl bg-slate-900 border border-slate-700">
          <h4 class="font-bold text-purple-400 uppercase tracking-wider text-[11px] mb-2 flex items-center gap-1">
            <i data-lucide="lightbulb" class="w-3.5 h-3.5"></i> Intuitive Mental Models
          </h4>
          <ul class="list-disc list-inside space-y-1 text-slate-300 text-xs">
            ${(sheet.intuitive_analogies || []).map(a => `<li>${a}</li>`).join('')}
          </ul>
        </div>
      </div>

      <div class="p-3 rounded-xl bg-rose-950/30 border border-rose-500/30">
        <h4 class="font-bold text-rose-400 uppercase tracking-wider text-[11px] mb-1 flex items-center gap-1">
          <i data-lucide="alert-triangle" class="w-3.5 h-3.5"></i> Critical Traps & Edge Cases
        </h4>
        <ul class="list-disc list-inside space-y-1 text-slate-300 text-xs">
          ${(sheet.common_traps || []).map(t => `<li>${t}</li>`).join('')}
        </ul>
      </div>

      <div class="p-3 rounded-xl bg-slate-900 border border-slate-700">
        <h4 class="font-bold text-amber-300 uppercase tracking-wider text-[11px] mb-1">Oral Exam Defense Talking Points</h4>
        <div class="space-y-2">
          ${(sheet.interview_qa || []).map(qa => `
            <div>
              <strong class="text-slate-200 block text-[11px]">Q: ${qa.question}</strong>
              <p class="text-slate-400 text-[10px]">${qa.key_points}</p>
            </div>
          `).join('')}
        </div>
      </div>
    `;
    if (window.lucide) window.lucide.createIcons();
  }

  // Physical Trading Card Preview
  const btnPrintUser = document.getElementById("btn-print-user-card");
  const btnPrintTopic = document.getElementById("btn-print-topic-card");
  const modalPrintCard = document.getElementById("modal-print-card");
  const btnClosePrintCard = document.getElementById("btn-close-print-card");
  const previewContainer = document.getElementById("printable-card-preview");
  const btnExecutePrint = document.getElementById("btn-trigger-browser-print");

  function openPrintCardModal(card, isTopic) {
    modalPrintCard.classList.remove("hidden");
    previewContainer.innerHTML = `
      <div class="flex justify-between items-center border-b border-amber-500/40 pb-1">
        <span class="text-[9px] font-bold text-amber-400">STAGE ${card.stage || 1}</span>
        <span class="font-bold text-amber-200 text-xs">${card.name || card.topic_name}</span>
        <span class="text-[9px] px-1 rounded bg-purple-900 text-purple-200">${card.rarity || 'EPIC'}</span>
      </div>
      <div class="w-full h-32 rounded bg-slate-900 overflow-hidden my-1 flex items-center justify-center border border-amber-500/30">
        ${card.image_url ? `<img src="${card.image_url}" class="w-full h-full object-cover">` : `<div class="text-xs text-amber-400/60 font-cinzel">${card.name || card.topic_name}</div>`}
      </div>
      <div class="grid grid-cols-4 gap-1 text-center text-[9px] bg-slate-900 p-1 rounded border border-slate-800">
        <div><strong>POW:</strong> ${card.power || 80}</div>
        <div><strong>DEF:</strong> ${card.defense || 70}</div>
        <div><strong>INT:</strong> ${card.intelligence || 90}</div>
        <div><strong>CD:</strong> ${card.cooldown || 2}</div>
      </div>
      <div class="text-[9px] text-slate-300 space-y-0.5">
        <div><strong class="text-amber-400">Ability:</strong> ${card.ability_title || ''}</div>
        <div><strong class="text-cyan-400">Move:</strong> ${card.special_move_title || ''}</div>
      </div>
      <div class="text-[8px] text-center italic text-amber-300/80 border-t border-slate-800 pt-1 mt-auto">
        "${card.quote || 'Knowledge is power.'}"
      </div>
    `;
    sfx.cardHover();
  }

  if (btnPrintUser) {
    btnPrintUser.addEventListener("click", () => {
      if (!state.activeUserCard) return;
      openPrintCardModal(state.activeUserCard, false);
    });
  }

  if (btnPrintTopic) {
    btnPrintTopic.addEventListener("click", () => {
      if (!state.activeTopic) return;
      openPrintCardModal(state.activeTopic, true);
    });
  }

  if (btnClosePrintCard) {
    btnClosePrintCard.addEventListener("click", () => modalPrintCard.classList.add("hidden"));
  }

  if (btnExecutePrint) {
    btnExecutePrint.addEventListener("click", () => {
      const stage = document.getElementById("printable-card-stage");
      stage.innerHTML = previewContainer.innerHTML;
      stage.className = "trading-card-print";
      window.print();
    });
  }
}

// ====================================================
// PILLAR 5: INTERACTIVE CAMPAIGN REALM MAP
// ====================================================

let currentMapFilterRealm = "all";

function initRealmMap() {
  const btnOpenMap = document.getElementById("btn-open-realm-map");
  const modalMap = document.getElementById("modal-realm-map");
  const btnCloseMap = document.getElementById("btn-close-realm-map");
  const tabsContainer = document.getElementById("realm-filter-tabs");

  if (btnOpenMap && modalMap) {
    btnOpenMap.addEventListener("click", () => {
      modalMap.classList.remove("hidden");
      renderRealmMap(currentMapFilterRealm);
      sfx.cardFlip();
    });
  }

  if (btnCloseMap && modalMap) {
    btnCloseMap.addEventListener("click", () => {
      modalMap.classList.add("hidden");
      sfx.cardHover();
    });
  }

  if (modalMap) {
    modalMap.addEventListener("click", (e) => {
      if (e.target === modalMap) {
        modalMap.classList.add("hidden");
      }
    });
  }

  // Escape key closes map modal
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modalMap && !modalMap.classList.contains("hidden")) {
      modalMap.classList.add("hidden");
    }
  });

  // Realm filter tabs
  if (tabsContainer) {
    const tabBtns = tabsContainer.querySelectorAll(".realm-tab-btn");
    tabBtns.forEach(btn => {
      btn.addEventListener("click", () => {
        tabBtns.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentMapFilterRealm = btn.getAttribute("data-realm") || "all";
        renderRealmMap(currentMapFilterRealm);
        sfx.cardHover();
      });
    });
  }
}

function updateRealmMapCounters() {
  const total = state.allTopics.length || 41;
  const defeatedCount = state.allTopics.filter(t => t.is_defeated == 1 || t.current_hp <= 0).length;
  const pct = total > 0 ? Math.round((defeatedCount / total) * 100) : 0;

  const headerBadge = document.getElementById("header-map-count");
  if (headerBadge) headerBadge.textContent = `${defeatedCount}/${total}`;

  const countEl = document.getElementById("map-progress-count");
  if (countEl) countEl.textContent = `${defeatedCount} / ${total}`;

  const pctEl = document.getElementById("map-progress-pct");
  if (pctEl) pctEl.textContent = `${pct}%`;

  const barEl = document.getElementById("map-progress-bar");
  if (barEl) barEl.style.width = `${pct}%`;

  if (state.activeUserCard) {
    renderUserCard(state.activeUserCard);
  }
}

function renderRealmMap(filterRealm = "all") {
  updateRealmMapCounters();

  const container = document.getElementById("realm-map-nodes");
  if (!container) return;

  container.innerHTML = "";

  const topics = filterRealm === "all" 
    ? state.allTopics 
    : state.allTopics.filter(t => t.realm === filterRealm);

  if (topics.length === 0) {
    container.innerHTML = `<div class="col-span-full py-12 text-center text-slate-500 font-cinzel">No Bosses found in this realm.</div>`;
    return;
  }

  topics.forEach((t, index) => {
    const isDefeated = (t.is_defeated == 1 || t.current_hp <= 0);
    const hpPct = Math.max(0, Math.min(100, Math.round((t.current_hp / t.max_hp) * 100)));

    const node = document.createElement("div");
    node.className = `map-boss-node p-3 flex flex-col justify-between ${isDefeated ? 'map-node-defeated' : 'map-node-active'}`;
    node.title = `${t.topic_name} — Click to Battle`;

    node.innerHTML = `
      ${!isDefeated ? '<div class="node-aura"></div>' : ''}
      ${isDefeated ? '<div class="defeated-stamp">SLAIN</div>' : ''}

      <!-- Top Row: Step & Status -->
      <div class="flex items-center justify-between z-10 mb-1.5">
        <span class="text-[10px] font-cinzel font-bold text-amber-300 bg-slate-900/90 border border-amber-500/40 px-2 py-0.5 rounded-full">
          Step ${t.step_order || index + 1}
        </span>
        ${isDefeated 
          ? `<span class="px-2 py-0.5 rounded text-[9px] font-bold bg-red-950/90 text-red-400 border border-red-800/60 flex items-center gap-1">
               <i data-lucide="skull" class="w-3 h-3"></i> Conquered
             </span>`
          : `<span class="px-2 py-0.5 rounded text-[9px] font-bold bg-emerald-950/90 text-emerald-300 border border-emerald-500/50 flex items-center gap-1">
               <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span> Active Threat
             </span>`
        }
      </div>

      <!-- Card Art Image -->
      <div class="relative w-full aspect-[4/3] rounded-lg overflow-hidden border border-amber-500/25 my-1 bg-slate-950 z-10 group">
        <img src="${t.image_url || '/static/assets/cards/perceptron.jpg'}" alt="${t.topic_name}" class="w-full h-full object-cover object-top transition duration-300 group-hover:scale-105">
        <div class="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-transparent to-transparent"></div>
        <div class="absolute bottom-1 left-1.5 right-1.5 flex justify-between items-end text-[9px]">
          <span class="badge-stage px-1.5 py-0.2 rounded text-[9px] font-cinzel font-bold text-amber-300">
            Stage ${t.stage || 2}/6
          </span>
          <span class="text-amber-300 font-cinzel font-bold drop-shadow">
            ${t.rarity || 'EPIC'}
          </span>
        </div>
      </div>

      <!-- Title & Lore -->
      <div class="z-10 my-1">
        <h4 class="font-cinzel text-xs font-bold text-amber-200 truncate" title="${t.topic_name}">
          ${t.monster_name || t.topic_name}
        </h4>
        <div class="flex items-center justify-between text-[10px] text-slate-400">
          <span class="truncate italic max-w-[130px]">${t.species || t.monster_title || 'Machine Learning'}</span>
          <span class="text-[9px] text-cyan-400 font-mono">${t.realm || ''}</span>
        </div>
      </div>

      <!-- Boss HP Bar -->
      <div class="z-10 my-1 bg-slate-900/90 p-1.5 rounded-lg border ${isDefeated ? 'border-red-900/30' : 'border-rose-500/30'}">
        <div class="flex justify-between text-[9px] font-bold ${isDefeated ? 'text-slate-500' : 'text-rose-300'} mb-0.5">
          <span>HP</span>
          <span>${t.current_hp} / ${t.max_hp}</span>
        </div>
        <div class="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
          <div class="${isDefeated ? 'bg-slate-700' : 'bg-gradient-to-r from-rose-600 to-amber-500'} h-1.5 rounded-full transition-all duration-300" style="width: ${hpPct}%;"></div>
        </div>
      </div>

      <!-- Action Button -->
      <button class="z-10 w-full mt-1.5 py-1.5 px-2 rounded-lg text-[10px] font-bold flex items-center justify-center gap-1.5 transition ${
        isDefeated 
          ? 'bg-slate-900 hover:bg-slate-800 text-slate-400 border border-slate-700' 
          : 'bg-gradient-to-r from-emerald-600 via-teal-600 to-cyan-600 hover:brightness-110 text-white shadow-md'
      }">
        <i data-lucide="${isDefeated ? 'check-circle' : 'swords'}" class="w-3 h-3"></i>
        <span>${isDefeated ? 'Review Conquered Beast' : 'Engage Battle'}</span>
      </button>
    `;

    node.addEventListener("click", () => {
      selectTopic(t.id);
      const modal = document.getElementById("modal-realm-map");
      if (modal) modal.classList.add("hidden");
      document.querySelector("main").scrollIntoView({ behavior: "smooth" });
      sfx.attack();
    });

    container.appendChild(node);
  });

  if (window.lucide) {
    window.lucide.createIcons();
  }
}
