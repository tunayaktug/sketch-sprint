import {paint, prefixLines, setupBoard} from "./board.js";
import {setupGallery} from "./gallery.js";

const element = id => document.getElementById(id);
const SECONDS = 30;
const STREAK_STEP = 3;
const STREAK_MIN = 12;
const FRACTIONS = [.25, .5, .75, 1];
const percent = new Intl.NumberFormat("tr-TR", {style: "percent", maximumFractionDigits: 1});
const screens = ["welcome", "modes", "prompt", "game", "result", "experiment", "gallery"];
const headings = {welcome: "player-name", modes: "modes-title", prompt: "prompt-title", game: "target",
                  result: "result-title", experiment: "experiment-title", gallery: "gallery-title"};
const modelNames = {trained: "Eğitilmiş model", pilot: "Pilot model", none: "Model bekleniyor"};
const gallery = setupGallery();
const galleryHash = "#ornekler";
const playerInput = element("player-name");
const playerStorageKey = "cizgi.player-name";
const voiceStorageKey = "cizgi.voice-language";
const voiceOptions = ["tr", "en", "off"];
const voiceSelectors = [element("mode-audio"), element("audio")];
const synthesizer = "SpeechSynthesisUtterance" in window ? window.speechSynthesis : undefined;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const categoryTranslations = new Map();

let screen = "welcome";
let previousScreen = "welcome";
let galleryReturn = "welcome";
let categories = [];
let galleryCategories = [];
let model = "none";
let playerName = "";
let challenge;
let viewedResult;
let target;
let deadline;
let clock;
let round = 0;
let drawingRevision = 0;
let pendingPrediction;
let lastPredictionAt = 0;
let predictionTimer;
let speechTimer;
let lastSpoken = "";
let currentGuess;
let celebrated = false;
let celebrationTimer;
let voiceLanguage = synthesizer ? "tr" : "off";

function categoryLabel(name) {
  const label = document.createElement("span");
  label.className = "category-label";
  const english = document.createElement("span");
  english.lang = "en";
  english.textContent = name;
  label.append(english);
  const translation = categoryTranslations.get(name);
  if (translation) {
    const turkish = document.createElement("span");
    turkish.className = "category-translation";
    turkish.lang = "tr";
    turkish.textContent = `(${translation})`;
    label.append(" ", turkish);
  }
  return label;
}

function show(next, focus = true) {
  if (screen === "modes" && next !== "modes") cancelSpeech();
  screen = next;
  for (const id of screens) element(id).hidden = id !== next;
  if (next === "gallery" && window.location.hash !== galleryHash) {
    window.history.replaceState(null, "", galleryHash);
  } else if (next !== "gallery" && window.location.hash === galleryHash) {
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
  }
  if (next === "gallery") element("gallery-link").setAttribute("aria-current", "page");
  else element("gallery-link").removeAttribute("aria-current");
  document.body.classList.toggle("playing", next === "game");
  if (focus) element(headings[next]).focus({preventScroll: true});
  window.scrollTo(0, 0);
}

function showGallery() {
  if (!galleryCategories.length || screen === "gallery" || screen === "game") return;
  galleryReturn = screen;
  show("gallery");
  gallery.load(galleryCategories, new Set(categories.map(category => category.slug)));
}

function closeGallery() {
  if (galleryReturn === "result") renderResult();
  show(galleryReturn);
}

function shuffle(items) {
  const sorted = [...items];
  for (let i = sorted.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [sorted[i], sorted[j]] = [sorted[j], sorted[i]];
  }
  return sorted;
}

function startChallenge(mode, count) {
  if (mode === "free") {
    challenge = {mode, targets: [null], results: []};
    showPrompt();
    return;
  }
  if (categories.length < count) return;
  const targets = shuffle(categories);
  challenge = {mode, targets: mode === "streak" ? targets : targets.slice(0, count), results: []};
  showPrompt();
}

function showModes() {
  element("modes-title").textContent = `${playerName}, hangi oyunu oynayalım?`;
  show("modes");
}

function roundSeconds() {
  return challenge.mode === "streak" ? Math.max(STREAK_MIN, SECONDS - STREAK_STEP * challenge.results.length) : SECONDS;
}

function roundLabel(number) {
  if (challenge.mode === "free") return "SÜRESİZ";
  if (challenge.mode === "streak") return `SERİ · ${number}. ÇİZİM`;
  const label = challenge.mode === "early" ? "ERKEN BİL" : "ÇİZİM";
  return `${label} ${number}/${challenge.targets.length}`;
}

function showPrompt() {
  if (challengeFinished(challenge) || awaitingScore(challenge)) return;
  const index = challenge.results.length;
  target = challenge.targets[index];
  if (!target) {
    startRound();
    return;
  }
  element("prompt-counter").textContent = roundLabel(index + 1);
  element("prompt-duration").textContent = `${roundSeconds()} saniyen`;
  element("prompt-title").replaceChildren(categoryLabel(target.name));
  show("prompt");
}

function syncFullscreenButton() {
  const active = Boolean(document.fullscreenElement);
  const button = element("fullscreen");
  button.textContent = active ? "Tam ekrandan çık" : "Tam ekran";
  button.setAttribute("aria-pressed", String(active));
}

async function toggleFullscreen() {
  const status = element("fullscreen-status");
  status.hidden = true;
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    status.textContent = "Tarayıcı tam ekranı açamadı.";
    status.hidden = false;
  }
}

function exitFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
}

function updateClock() {
  const remaining = Math.max(0, (deadline - performance.now()) / 1000);
  const whole = Math.ceil(remaining);
  const timer = element("timer");
  timer.textContent = `00:${String(whole).padStart(2, "0")}`;
  timer.dateTime = `PT${whole}S`;
  timer.classList.toggle("urgent", whole <= 5);
  element("time-bar").value = remaining;
  if (!remaining) finishRound();
}

function setTool(value) {
  board.setTool(value);
  for (const id of ["pen", "eraser"]) element(id).setAttribute("aria-pressed", String(id === value));
}

function cancelSpeech() {
  window.clearTimeout(speechTimer);
  synthesizer?.cancel();
}

function voiceRank(voice, locale) {
  const natural = /natural|neural|premium|enhanced|wavenet/i.test(voice.name);
  const online = /google|online/i.test(voice.name);
  return (natural ? 8 : 0) + (online ? 4 : 0) + (voice.lang.toLowerCase() === locale ? 2 : 0) + Number(Boolean(voice.default));
}

function preferredVoice(language) {
  if (!synthesizer || language === "off") return;
  const locale = language === "tr" ? "tr-tr" : "en-us";
  return synthesizer.getVoices()
    .filter(voice => voice.lang.toLowerCase().split(/[-_]/)[0] === language)
    .sort((a, b) => voiceRank(b, locale) - voiceRank(a, locale))[0];
}

function syncVoiceControls() {
  const selected = preferredVoice(voiceLanguage);
  for (const select of voiceSelectors) {
    select.value = voiceLanguage;
    select.disabled = !synthesizer;
  }
  element("voice-preview").disabled = !selected;
  let message = "";
  if (!synthesizer) message = "Bu tarayıcı seslendirmeyi desteklemiyor.";
  else if (voiceLanguage !== "off" && !selected) {
    message = voiceLanguage === "tr" ? "Bu cihazda Türkçe ses bulunamadı." : "Bu cihazda İngilizce ses bulunamadı.";
  }
  for (const id of ["mode-voice-status", "game-voice-status"]) {
    const status = element(id);
    status.textContent = message;
    status.hidden = !message;
  }
}

function speak(text, language) {
  const voice = preferredVoice(language);
  if (!voice) return false;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = voice.lang;
  utterance.voice = voice;
  utterance.rate = language === "tr" ? .96 : 1;
  synthesizer.cancel();
  synthesizer.speak(utterance);
  return true;
}

function guessCopy(guess) {
  const turkish = categoryTranslations.get(guess.name);
  if (voiceLanguage !== "en" && turkish) {
    return {language: "tr", text: `Sanırım bu ${turkish.toLocaleLowerCase("tr-TR")}.`, caption: guess.name};
  }
  return {language: "en", text: guess.speech, caption: turkish};
}

function sayWhenStable(guess) {
  if (currentGuess?.name === guess.name) return;
  currentGuess = guess;
  window.clearTimeout(speechTimer);
  if (!synthesizer || voiceLanguage === "off" || guess.name === lastSpoken) return;
  const playWhenReady = () => {
    if (screen !== "game" || voiceLanguage === "off" || currentGuess?.name !== guess.name) return;
    if (synthesizer.speaking) {
      speechTimer = window.setTimeout(playWhenReady, 180);
      return;
    }
    const {text, language} = guessCopy(guess);
    if (speak(text, language)) lastSpoken = guess.name;
  };
  speechTimer = window.setTimeout(playWhenReady, 580);
}

function refreshSpokenGuess() {
  if (screen !== "game" || !currentGuess) return;
  const guess = currentGuess;
  currentGuess = undefined;
  lastSpoken = "";
  renderLiveGuess(guess);
  sayWhenStable(guess);
}

function clearCelebration() {
  window.clearTimeout(celebrationTimer);
  const burst = element("board-celebration");
  burst.hidden = true;
  burst.replaceChildren();
}

function celebrateGuess() {
  celebrated = true;
  if (reducedMotion.matches) return;

  const burst = element("board-celebration");
  const stamp = document.createElement("span");
  stamp.className = "celebration-stamp";
  stamp.textContent = "✓ Model bildi!";
  const pieces = Array.from({length: 12}, (_, index) => {
    const piece = document.createElement("i");
    const angle = 2 * Math.PI * index / 12;
    const radius = index % 2 ? 64 : 81;
    piece.className = "celebration-piece";
    piece.style.setProperty("--dx", `${Math.cos(angle) * radius}px`);
    piece.style.setProperty("--dy", `${Math.sin(angle) * radius * .66}px`);
    piece.style.setProperty("--turn", `${index * 51 - 120}deg`);
    return piece;
  });
  burst.replaceChildren(...pieces, stamp);
  burst.hidden = false;
  celebrationTimer = window.setTimeout(clearCelebration, 1400);
}

function renderLiveGuess(guess, message = "Çizimini bekliyorum.") {
  const main = element("prediction-main");
  const sentence = element("prediction-sentence");
  const translation = element("prediction-translation");
  const {text, language, caption} = guess ? guessCopy(guess) : {text: message, language: "tr"};
  const captionText = caption ? `(${caption})` : "";
  main.lang = language;
  main.classList.toggle("has-guess", Boolean(guess));
  translation.lang = language === "tr" ? "en" : "tr";
  if (translation.textContent !== captionText) translation.textContent = captionText;
  translation.hidden = !captionText;
  if (sentence.textContent === text) return;
  sentence.textContent = text;
  if (guess && !reducedMotion.matches) {
    main.animate([{opacity: .5, transform: "translateY(3px)"}, {opacity: 1, transform: "none"}],
                 {duration: 180, easing: "ease-out"});
  }
}

function updatePredictions(predictions, message) {
  const list = element("prediction-list");
  const guess = predictions[0];
  renderLiveGuess(guess, message);
  const matched = Boolean(guess && target && guess.name === target.name);
  element("prediction-match").hidden = !matched;
  element("prediction-panel").classList.toggle("is-correct", matched);
  list.replaceChildren();
  if (!guess) {
    currentGuess = undefined;
    lastSpoken = "";
    cancelSpeech();
    return;
  }
  for (const prediction of predictions) {
    const row = document.createElement("li");
    const header = document.createElement("div");
    const value = document.createElement("span");
    value.textContent = percent.format(prediction.score);
    header.append(categoryLabel(prediction.name), value);
    const bar = document.createElement("progress");
    bar.max = 1;
    bar.value = prediction.score;
    bar.setAttribute("aria-label", `${prediction.name} model skoru`);
    row.append(header, bar);
    list.append(row);
  }
  if (matched && !celebrated) celebrateGuess();
  sayWhenStable(guess);
}

async function predict(lines, stages, signal) {
  const response = await fetch("/api/predict", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({lines, stages}),
    signal,
  });
  if (!response.ok) throw new Error("Tahmin alınamadı.");
  return response.json();
}

function cancelPrediction() {
  window.clearTimeout(predictionTimer);
  predictionTimer = undefined;
  pendingPrediction?.abort();
  pendingPrediction = undefined;
}

function schedulePrediction() {
  if (predictionTimer || pendingPrediction || screen !== "game" || model === "none" || !board.lines.length) return;
  predictionTimer = window.setTimeout(async () => {
    predictionTimer = undefined;
    if (screen !== "game" || !board.lines.length) return;
    lastPredictionAt = performance.now();
    const session = round;
    const revision = drawingRevision;
    const controller = new AbortController();
    pendingPrediction = controller;
    try {
      const result = await predict(board.lines, false, controller.signal);
      if (screen === "game" && round === session && !controller.signal.aborted) {
        updatePredictions(result.stages[0]?.predictions ?? []);
      }
    } catch (error) {
      if (screen === "game" && !controller.signal.aborted) updatePredictions([], "Tahmin alınamadı.");
    } finally {
      if (pendingPrediction === controller) pendingPrediction = undefined;
      if (round === session && drawingRevision !== revision) schedulePrediction();
    }
  }, Math.max(0, 220 - (performance.now() - lastPredictionAt)));
}

const board = setupBoard(element("drawing"), lines => {
  drawingRevision++;
  element("clear").disabled = !lines.length;
  element("canvas-hint").hidden = Boolean(lines.length);
  if (!lines.length) {
    cancelPrediction();
    clearCelebration();
    updatePredictions([]);
  } else {
    schedulePrediction();
  }
});

function startRound() {
  const free = challenge?.mode === "free";
  if (free ? screen !== "modes" : screen !== "prompt" || !target) return;
  round++;
  celebrated = false;
  element("fullscreen-status").hidden = true;
  setTool("pen");
  board.clear();
  element("game-counter").textContent = roundLabel(challenge.results.length + 1);
  element("game-player").textContent = playerName;
  element("target").replaceChildren(free ? "Serbest çizim" : categoryLabel(target.name));
  element("round-time").hidden = free;
  show("game");
  board.enable(true);
  if (free) return;
  const duration = roundSeconds();
  element("time-bar").max = duration;
  deadline = performance.now() + duration * 1000;
  updateClock();
  clock = window.setInterval(updateClock, 80);
}

function stopRound() {
  board.enable(false);
  window.clearInterval(clock);
  cancelPrediction();
  cancelSpeech();
  clearCelebration();
  round++;
}

function stageCard(fraction) {
  const card = document.createElement("article");
  card.className = "stage";
  const title = document.createElement("h2");
  title.textContent = `%${Math.round(fraction * 100)}`;
  card.append(title);
  return card;
}

function firstCorrectStage(result) {
  if (result.status !== "complete" || !result.category) return;
  return result.scores.find(stage => stage.predictions[0]?.name === result.category.name);
}

function finalGuessCorrect(result) {
  return Boolean(result.category && result.status === "complete" &&
    result.scores.at(-1).predictions[0]?.name === result.category.name);
}

function earlyPoints(result) {
  const first = firstCorrectStage(result);
  return first ? FRACTIONS.length - FRACTIONS.indexOf(first.fraction) : 0;
}

function awaitingScore({mode, results}) {
  return (mode === "early" || mode === "streak") && results.at(-1)?.status === "pending";
}

function challengeFinished({mode, targets, results}) {
  if (results.length === targets.length) return true;
  const last = results.at(-1);
  return mode === "streak" && Boolean(last && last.status !== "pending" && !finalGuessCorrect(last));
}

function drawResultStages(result, firstMatch) {
  const list = element("round-stages");
  list.replaceChildren();
  const {lines, scores, frame, category, status} = result;
  if (!lines.length) return;
  for (const [index, fraction] of FRACTIONS.entries()) {
    const card = stageCard(fraction);
    const preview = document.createElement("canvas");
    preview.width = 240;
    preview.height = 150;
    preview.setAttribute("aria-hidden", "true");
    paint(preview, prefixLines(lines, fraction), frame);
    const guess = scores?.[index]?.predictions[0];
    const text = document.createElement("strong");
    text.append(guess ? categoryLabel(guess.name) : "—");
    const match = document.createElement("small");
    const correct = Boolean(category && guess?.name === category.name);
    const first = fraction === firstMatch?.fraction;
    card.classList.toggle("is-correct", correct);
    card.classList.toggle("is-first-match", first);
    if (first) match.textContent = "✓ İlk doğru tahmin";
    else if (correct) match.textContent = "✓ Doğru tahmin";
    else if (guess) match.textContent = category ? "Farklı tahmin" : "İlk tahmin";
    else match.textContent = status === "pending" ? "Tahmin bekleniyor" : "Tahmin yok";
    card.append(preview, text, match);
    list.append(card);
  }
}

function renderChallengeSummary(finished) {
  const {mode, targets, results} = challenge;
  const summary = element("challenge-summary");
  summary.hidden = mode === "free" || (mode === "classic" && (!finished || targets.length === 1));
  if (summary.hidden) return;

  const score = element("challenge-score");
  const correct = results.filter(finalGuessCorrect).length;
  if (results.some(result => result.status === "pending")) {
    score.textContent = "Son tahminler hesaplanıyor…";
  } else if (mode === "early") {
    const points = results.reduce((sum, result) => sum + earlyPoints(result), 0);
    score.textContent = `Toplam ${points} / ${FRACTIONS.length * targets.length} puan`;
  } else if (mode === "streak") {
    score.textContent = `Seri · ${correct} doğru çizim`;
  } else {
    score.textContent = results.some(result => result.status === "complete") ?
      `Tam çizimlerde toplam ${targets.length} görevden ${correct} doğru tahmin.` : "Bu oyunda değerlendirilebilen çizim yok.";
  }

  const drawings = element("challenge-drawings");
  const focused = drawings.contains(document.activeElement);
  drawings.hidden = !finished || results.length < 2;
  drawings.replaceChildren();
  if (drawings.hidden) return;
  results.forEach((result, index) => {
    const button = document.createElement("button");
    button.className = "tool";
    button.type = "button";
    button.setAttribute("aria-pressed", String(result === viewedResult));
    button.append(`${index + 1}. `, categoryLabel(result.category.name));
    button.addEventListener("click", () => {
      viewedResult = result;
      renderResult();
    });
    drawings.append(button);
    if (focused && result === viewedResult) button.focus({preventScroll: true});
  });
}

function renderResult() {
  const {mode, targets, results} = challenge;
  const finished = challengeFinished(challenge);
  const waiting = awaitingScore(challenge);
  element("result-counter").textContent = `${roundLabel(results.length)} · ${playerName}`;
  let title = "Çizim tamamlandı.";
  if (finished && mode === "streak") title = "Seri tamamlandı.";
  else if (finished && targets.length > 1) title = "Oyun tamamlandı.";
  element("result-title").textContent = title;
  element("next-round").hidden = finished || waiting;
  element("again").hidden = !finished || waiting;
  renderChallengeSummary(finished);

  const {category, lines, status} = viewedResult;
  const firstMatch = firstCorrectStage(viewedResult);
  const note = element("round-note");
  note.replaceChildren();
  const separator = category ? " · " : "";
  if (category) {
    const name = document.createElement("strong");
    name.append(categoryLabel(category.name));
    note.append("Hedef · ", name);
  }
  if (!lines.length) note.append(`${separator}Çizim yok`);
  else if (status === "no-model") note.append(`${separator}Model bekleniyor`);
  else if (status === "error") note.append(`${separator}Tahminler alınamadı`);
  else if (model === "pilot") note.append(`${separator}Pilot model`);
  if (firstMatch) {
    const success = document.createElement("span");
    success.className = "result-match";
    success.textContent = `✓ İlk doğru tahmin · ${percent.format(firstMatch.fraction)}`;
    if (mode === "early") success.append(` · +${earlyPoints(viewedResult)} puan`);
    note.append(" ", success);
  } else if (mode === "early" && status !== "pending") {
    note.append(" · 0 puan");
  }
  note.hidden = !note.textContent;
  drawResultStages(viewedResult, firstMatch);
}

async function finishRound() {
  if (screen !== "game") return;
  stopRound();
  const game = challenge;
  const lines = board.lines;
  const result = {category: target, lines, frame: board.frame,
                  status: !lines.length ? "empty" : model === "none" ? "no-model" : "pending"};
  game.results.push(result);
  viewedResult = result;
  renderResult();
  show("result");
  if (challengeFinished(game)) exitFullscreen();
  if (result.status !== "pending") return;
  try {
    const response = await predict(lines, true);
    result.scores = response.stages;
    result.status = response.stages.length === FRACTIONS.length ? "complete" : "error";
  } catch {
    result.status = "error";
  }
  if (challenge === game && screen === "result") {
    renderResult();
    if (challengeFinished(game)) exitFullscreen();
  }
}

async function showExperiment() {
  previousScreen = screen;
  show("experiment");
  const status = element("experiment-status");
  const cards = element("experiment-stages");
  cards.replaceChildren();
  status.textContent = "Test sonuçları yükleniyor…";
  try {
    const response = await fetch("/api/evaluation");
    if (!response.ok) throw new Error();
    const report = await response.json();
    if (screen !== "experiment") return;
    status.textContent = report ? `${report.results[0].drawings.toLocaleString("tr-TR")} test çizimi` :
      "Kaggle test raporu hazır olduğunda doğruluk değerleri burada görünecek.";
    for (const fraction of FRACTIONS) {
      const stage = stageCard(fraction);
      const row = report?.results.find(item => item.fraction === fraction);
      for (const [metric, label] of [["top1", "İlk tahmin"], ["top3", "İlk üç tahmin"]]) {
        const caption = document.createElement("p");
        caption.textContent = `${label} · ${row ? percent.format(row[metric]) : "—"}`;
        stage.append(caption);
        if (row) {
          const bar = document.createElement("progress");
          bar.max = 1;
          bar.value = row[metric];
          bar.setAttribute("aria-label", label);
          stage.append(bar);
        }
      }
      cards.append(stage);
    }
  } catch {
    status.textContent = "Deney sonuçları okunamadı.";
  }
}

function drawHero() {
  const context = element("hero-sketch").getContext("2d");
  context.strokeStyle = "#263d31";
  context.lineJoin = context.lineCap = "round";
  context.lineWidth = 5.5;
  // The illustration is a drawing of a folded paper airplane.
  context.beginPath();
  context.moveTo(123, 222);
  context.quadraticCurveTo(255, 155, 477, 92);
  context.quadraticCurveTo(452, 192, 411, 296);
  context.lineTo(312, 245);
  context.lineTo(261, 282);
  context.lineTo(251, 257);
  context.closePath();
  context.moveTo(251, 257);
  context.quadraticCurveTo(352, 184, 477, 92);
  context.lineTo(312, 245);
  context.stroke();
  context.lineWidth = 3.5;
  context.setLineDash([8, 11]);
  context.beginPath();
  context.moveTo(49, 298);
  context.bezierCurveTo(117, 306, 181, 319, 206, 276);
  context.stroke();
  context.setLineDash([]);
  context.strokeStyle = "#bc503c";
  context.beginPath();
  context.moveTo(173, 103);
  context.lineTo(175, 140);
  context.moveTo(155, 127);
  context.lineTo(193, 119);
  context.moveTo(490, 229);
  context.lineTo(490, 255);
  context.moveTo(477, 242);
  context.lineTo(503, 242);
  context.stroke();
}

element("home-link").addEventListener("click", () => {
  if (screen === "game") stopRound();
  exitFullscreen();
  challenge = undefined;
  show("welcome");
});
try {
  playerInput.value = (localStorage.getItem(playerStorageKey) ?? "").slice(0, playerInput.maxLength);
  const savedVoice = localStorage.getItem(voiceStorageKey);
  if (synthesizer && voiceOptions.includes(savedVoice)) voiceLanguage = savedVoice;
} catch {
  // Preferences still work for the current page when storage is blocked.
}
playerInput.addEventListener("input", () => playerInput.setCustomValidity(""));
element("player-form").addEventListener("submit", event => {
  event.preventDefault();
  if (element("play").disabled) return;
  const name = playerInput.value.trim();
  if (!name) {
    playerInput.setCustomValidity("Oyuna başlamak için adını yaz.");
    playerInput.reportValidity();
    return;
  }
  playerName = name;
  playerInput.value = name;
  try {
    localStorage.setItem(playerStorageKey, name);
  } catch {
    // The name still appears until this page closes.
  }
  showModes();
});
element("modes-back").addEventListener("click", () => show("welcome"));
for (const button of document.querySelectorAll("[data-mode]")) {
  button.addEventListener("click", () => startChallenge(button.dataset.mode, Number(button.dataset.rounds ?? 1)));
}
element("again").addEventListener("click", showModes);
element("next-round").addEventListener("click", showPrompt);
element("prompt-back").addEventListener("click", () => {
  exitFullscreen();
  show("modes");
});
element("game-exit").addEventListener("click", () => {
  stopRound();
  exitFullscreen();
  challenge = undefined;
  show("modes");
});
element("fullscreen").hidden = !document.fullscreenEnabled || !document.documentElement.requestFullscreen;
element("fullscreen").addEventListener("click", toggleFullscreen);
document.addEventListener("fullscreenchange", syncFullscreenButton);
element("start").addEventListener("click", startRound);
element("done").addEventListener("click", finishRound);
element("clear").addEventListener("click", () => board.clear());
element("pen").addEventListener("click", () => setTool("pen"));
element("eraser").addEventListener("click", () => setTool("eraser"));
element("experiment-link").addEventListener("click", () => {
  if (screen !== "experiment") showExperiment();
});
element("gallery-link").addEventListener("click", showGallery);
element("gallery-back").addEventListener("click", closeGallery);
window.addEventListener("hashchange", () => {
  if (window.location.hash === galleryHash) showGallery();
  else if (screen === "gallery") closeGallery();
});
element("result-experiment").addEventListener("click", showExperiment);
element("experiment-back").addEventListener("click", () => {
  if (previousScreen === "result") renderResult();
  show(previousScreen);
});
for (const select of voiceSelectors) {
  select.addEventListener("change", () => {
    voiceLanguage = select.value;
    try {
      localStorage.setItem(voiceStorageKey, voiceLanguage);
    } catch {
      // The selected language still applies while the page is open.
    }
    cancelSpeech();
    syncVoiceControls();
    refreshSpokenGuess();
  });
}
element("voice-preview").addEventListener("click", () => {
  const sample = voiceLanguage === "tr" ? "Sanırım bu bir uçak. Hadi çizelim!" : "I think it is an airplane. Let's draw!";
  speak(sample, voiceLanguage);
});
synthesizer?.addEventListener("voiceschanged", () => {
  syncVoiceControls();
  if (currentGuess?.name !== lastSpoken && preferredVoice(voiceLanguage)) refreshSpokenGuess();
});
document.addEventListener("keydown", event => {
  if (screen !== "game" || event.ctrlKey || event.altKey || event.metaKey || event.target.closest?.("select")) return;
  if (event.key.toLowerCase() === "k") setTool("pen");
  if (event.key.toLowerCase() === "s") setTool("eraser");
});
syncVoiceControls();
drawHero();

try {
  const response = await fetch("/api/config");
  if (!response.ok) throw new Error();
  ({categories, gallery_categories: galleryCategories, model} = await response.json());
  for (const {name, label_tr} of categories) categoryTranslations.set(name, label_tr);
  element("model-status").textContent = modelNames[model];
  element("playable-count").textContent = `${categories.length} oyun görevi`;
  element("overview-gallery").textContent = `Galeride ${galleryCategories.length} nesne`;
  element("gallery-description").textContent = `Quick, Draw! oyuncularından ${galleryCategories.length} nesne için gerçek çizim örnekleri.` +
    (galleryCategories.length > categories.length ? ` Yüklü modelle ${categories.length} nesne oynanabilir.` : "");
  element("play").disabled = !categories.length;
  element("gallery-link").disabled = !galleryCategories.length;
  for (const button of document.querySelectorAll('[data-mode="early"], [data-mode="streak"]')) {
    button.disabled = model === "none";
  }
  if (window.location.hash === galleryHash) showGallery();
} catch {
  const message = element("setup-error");
  message.hidden = false;
  message.textContent = "Uygulamayı açmak için yerel sunucuyu başlat.";
}
