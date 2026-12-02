/* Sensei AI — client-side application. */
const API = '/api';
const SUBJECTS = {
  ielts_writing: 'IELTS Writing',
  sat_math: 'SAT Math',
  english: 'Ingliz tili'
};
const LEVELS = {
  beginner: 'Boşlanğiç',
  intermediate: 'Örta',
  advanced: 'Yuqori',
  not_assessed: 'Aniqlanmagan'
};

const ENGLISH_KEEP = new Set([
  'IELTS','SAT','Writing','Math','English','Task','Essay','Reading','Listening','Speaking',
  'Grammar','Vocabulary','Feedback','Thesis','Introduction','Conclusion','API','JSON','YouTube',
  'Gemini','AI','Python','FastAPI','SQLAlchemy','SQLite','Google','Inter','Quiz','Test','Score',
  'Level','Streak','Prompt','Video','Option','Options','Band','Equation','Variable','Algebra',
  'Geometry','Derivative','Integral','Percentage','Sentence','Paragraph','Multiple Choice',
  'Present Simple','Past Simple','Present Perfect','Future Simple','Conditionals','Passive Voice',
  'Main Idea','Overview','Data','Chart','Table','Question','Questions','Answer','Answers','Correct',
  'Incorrect','Beginner','Intermediate','Advanced','Browser','Frontend','Backend','Database','CSS',
  'HTML','JavaScript','Markdown','API Key','Task 1','Task 2','Topic Sentence','Linking Words',
  'check','checks','checked','checking','choose','choosing','choice','school','schools','teacher',
  'teachers','each','which','much','such','show','shows','shown','short','should','share','shared',
  'shape','shapes','chapter','chemistry','character','machine','search','research','chat','channel',
  'challenge','children','child','schedule','schema','scheme','technical','technology','architecture',
  'approach','achieve','achievement','YouTube URL','SAT Math','IELTS Writing'
]);

function normalizeNewUzbek(value) {
  if (!value) return value;
  let text = String(value);
  const held = [];
  const escaped = [...ENGLISH_KEEP].sort((a, b) => b.length - a.length)
    .map(word => word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
  const protect = new RegExp(`(^|[^A-Za-z])(${escaped})(?=$|[^A-Za-z])`, 'gi');
  text = text.replace(protect, (match, prefix, term) => {
    const token = `ZXQKEEP${held.length}QXZ`;
    held.push(term);
    return prefix + token;
  });
  text = text.replace(/[ʻ‘’`]/g, "'");
  text = text.replace(/o'(?=[a-z])/gi, match => match[0] === 'O' ? 'Ö' : 'ö');
  text = text.replace(/g'(?=[a-z])/gi, match => match[0] === 'G' ? 'Ğ' : 'ğ');
  text = text.replace(/([\p{L}])'(?=[\p{L}])/gu, '$1ʼ');
  text = text.replace(/sh/gi, match => (match[0] === 'S' ? 'Ş' : 'ş'));
  text = text.replace(/ch/gi, match => (match[0] === 'C' ? 'Ç' : 'ç'));
  held.forEach((term, index) => { text = text.replace(`ZXQKEEP${index}QXZ`, term); });
  return text;
}

function normalizeDocumentText(root = document.body) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  nodes.forEach(node => {
    const parent = node.parentElement;
    if (!parent || ['SCRIPT', 'STYLE', 'CODE', 'PRE'].includes(parent.tagName)) return;
    node.nodeValue = normalizeNewUzbek(node.nodeValue);
  });
  root.querySelectorAll('[placeholder], [title], [aria-label], [alt]').forEach(el => {
    ['placeholder', 'title', 'aria-label', 'alt'].forEach(attr => {
      if (el.hasAttribute(attr)) el.setAttribute(attr, normalizeNewUzbek(el.getAttribute(attr)));
    });
  });
}

const state = {
  profile: null,
  mode: 'demo',
  assessmentQuestions: [],
  assessmentAnswers: ['', '', '', '', ''],
  assessmentStep: 0,
  activeQuiz: null,
  quizAnswers: [],
  chatStartedAt: Date.now(),
  pasted: false,
  daily: { chat: false, quiz: false, video: false },
  toastTimer: null
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function iconRefresh(root = document) {
  if (window.lucide?.createIcons) window.lucide.createIcons({ root });
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[char]));
}

function showToast(message, duration = 3200) {
  const toast = $('#toast');
  toast.textContent = normalizeNewUzbek(message);
  toast.classList.add('show');
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove('show'), duration);
}

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options
  });
  let data;
  try { data = await response.json(); } catch { data = {}; }
  if (!response.ok) {
    const detail = data.detail || 'So‘rovni bajarib bo‘lmadi. Qayta urinib ko‘r.';
    throw new Error(normalizeNewUzbek(detail));
  }
  return data;
}

function setBusy(button, busy, busyText = 'Kutilmoqda...') {
  if (!button) return;
  if (busy) {
    button.dataset.originalText = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="button-spinner"></span>${escapeHtml(normalizeNewUzbek(busyText))}`;
  } else {
    button.disabled = false;
    if (button.dataset.originalText) button.innerHTML = button.dataset.originalText;
    iconRefresh(button);
  }
}

function showScreen(screen) {
  $('#onboarding').classList.toggle('hidden', screen !== 'onboarding');
  $('#app-shell').classList.toggle('hidden', screen !== 'app');
  $('#assessment-modal').classList.add('hidden');
}

function showAssessment() {
  $('#assessment-modal').classList.remove('hidden');
  state.assessmentStep = 0;
  state.assessmentAnswers = ['', '', '', '', ''];
  renderAssessmentStep();
}

function profileInitial(name) {
  return normalizeNewUzbek(name || 'S').trim().charAt(0).toUpperCase() || 'S';
}

function updateProfileUI() {
  const p = state.profile;
  if (!p) return;
  const initial = profileInitial(p.name);
  $('#sidebar-name').textContent = p.name;
  $('#sidebar-level').textContent = p.level_label === 'Aniqlanmagan' ? 'Daraja aniqlanmagan' : `${p.level_label} daraja`;
  $('#sidebar-avatar').textContent = initial;
  $('#top-profile').textContent = initial;
  $('#profile-avatar').textContent = initial;
  $('#profile-name').textContent = p.name;
  $('#profile-subject').textContent = p.subject_label || SUBJECTS[p.subject];
  $('#sidebar-subject').textContent = p.subject_label || SUBJECTS[p.subject];
  $('#profile-level').textContent = p.level_label || LEVELS[p.level];
  $('#profile-level-copy').textContent = p.level_summary || 'Avval darajangni aniqlaymiz.';
  $('#level-ring-label').textContent = p.level === 'not_assessed' ? '?' : p.level_label.slice(0, 1);
  $('#level-ring').style.background = `radial-gradient(circle at 50%,#251046 59%,transparent 61%),conic-gradient(#c084fc ${p.accuracy || 18}%,rgba(255,255,255,.10) 0)`;
  $('#welcome-title').innerHTML = `Salom, <span>${escapeHtml(p.name)}!</span>`;
  $('#welcome-subtitle').textContent = p.level === 'not_assessed'
    ? 'Avval seni taniymiz. Keyin senga mos darsni boshlaymiz.'
    : `${p.subject_label || SUBJECTS[p.subject]} bo‘yicha bugungi qadamni tanlaymiz.`;
  $('#today-label').textContent = new Intl.DateTimeFormat('uz-UZ', { day: 'numeric', month: 'long' }).format(new Date());
  $('#mode-pill').innerHTML = `<span class="pulse-dot"></span>${state.mode === 'gemini' ? 'GEMINI AI' : 'DEMO REJIM'}`;
  if (p.level !== 'not_assessed') {
    $('#level-banner').classList.remove('hidden');
    $('#level-banner-title').textContent = `${p.level_label} daraja`;
    $('#level-banner-copy').textContent = p.level_summary || 'Senga mos shaxsiy o‘rganish rejasi tayyor.';
  } else {
    $('#level-banner').classList.add('hidden');
  }
  renderWeakTopics(p.weak_topics || []);
  renderDailyProgress();
}

function renderWeakTopics(topics) {
  const text = topics?.length
    ? topics.map(t => `<span class="weak-chip">${escapeHtml(t)}</span>`).join('')
    : '<span class="subtle-empty">Hali mavzular aniqlanmadi.</span>';
  $('#rail-weak-topics').innerHTML = text;
}

function renderDailyProgress() {
  const keys = ['chat', 'quiz', 'video'];
  const count = keys.filter(k => state.daily[k]).length;
  $('#daily-progress-fill').style.width = `${count / 3 * 100}%`;
  $('#daily-progress-text').textContent = `${count} / 3 qadam`;
  $('#daily-step-chat').classList.toggle('done', state.daily.chat);
  $('#daily-step-quiz').classList.toggle('done', state.daily.quiz);
  $('#daily-step-video').classList.toggle('done', state.daily.video);
}

function loadDailyState() {
  const key = `sensei-daily-${state.profile.id}-${new Date().toISOString().slice(0, 10)}`;
  try { state.daily = { ...state.daily, ...(JSON.parse(localStorage.getItem(key) || '{}')) }; } catch { /* ignore */ }
  state.dailyKey = key;
  renderDailyProgress();
}

function markDaily(key) {
  state.daily[key] = true;
  if (state.dailyKey) localStorage.setItem(state.dailyKey, JSON.stringify(state.daily));
  renderDailyProgress();
}

function renderMessage(role, content, flagged = false) {
  const wrap = $('#chat-messages');
  const empty = $('.empty-chat', wrap);
  if (empty) empty.remove();
  const row = document.createElement('div');
  row.className = `message-row ${role === 'user' ? 'user' : 'assistant'}`;
  const avatar = document.createElement('div');
  avatar.className = 'message-avatar';
  if (role === 'user') avatar.textContent = profileInitial(state.profile?.name);
  else avatar.innerHTML = '<div class="avatar-sphere"></div>';
  const body = document.createElement('div');
  const bubble = document.createElement('div');
  bubble.className = 'message-bubble';
  bubble.textContent = normalizeNewUzbek(content);
  const meta = document.createElement('div');
  meta.className = 'message-meta';
  meta.textContent = role === 'user' ? 'Sen' : `Sensei${flagged ? ' · Sensei eslatmasi' : ''}`;
  body.append(bubble, meta);
  row.append(avatar, body);
  wrap.append(row);
  wrap.scrollTop = wrap.scrollHeight;
  return bubble;
}

function renderEmptyChat() {
  $('#chat-messages').innerHTML = `<div class="empty-chat"><div class="empty-orb"><div class="avatar-sphere"></div></div><h3>Har bir bilim savoldan boshlanadi.</h3><p>Biror mavzuni yoz. Men senga javobni tayyor bermayman — uni o‘zing topishingga yordam beraman.</p><div class="starter-prompts"><button class="starter-chip" data-prompt="Bugun qaysi mavzudan boshlaymiz?">Bugun nimadan boshlaymiz?</button><button class="starter-chip" data-prompt="Menga osonroq mashq ber.">Osonroq mashq ber</button><button class="starter-chip" data-prompt="Oldingi xatomni tushuntirib ber.">Oldingi xatomni takrorlaymiz</button></div></div>`;
}

async function loadChatHistory() {
  const data = await api(`/chat/history/${state.profile.id}`);
  const wrap = $('#chat-messages');
  wrap.innerHTML = '';
  if (!data.messages.length) {
    renderEmptyChat();
    const greeting = `Salom, ${state.profile.name}! Men Sensei. Men senga tayyor javobni darrov bermayman — avval fikrlashingga yordam beraman. Qaysi mavzudan boshlaymiz?`;
    renderMessage('assistant', greeting);
  } else {
    data.messages.forEach(m => renderMessage(m.role, m.content, m.flagged));
  }
}

function renderAssessmentStep() {
  const step = state.assessmentStep;
  const q = state.assessmentQuestions[step];
  if (!q) return;
  $('#assessment-step').textContent = `${step + 1} / 5`;
  $('#assessment-progress-bar').style.width = `${(step + 1) * 20}%`;
  $('#assessment-questions').innerHTML = `<div class="assessment-question"><label for="assessment-answer">${escapeHtml(q)}</label><textarea id="assessment-answer" maxlength="1500" placeholder="Fikringni o‘z so‘zlaring bilan yoz...">${escapeHtml(state.assessmentAnswers[step])}</textarea><div class="question-hint">Mukammal javob shart emas. Qanday fikrlashingni bilishim kifoya.</div></div>`;
  normalizeDocumentText($('#assessment-questions'));
  $('#assessment-back').classList.toggle('hidden', step === 0);
  $('#assessment-next').classList.toggle('hidden', step === 4);
  $('#assessment-submit').classList.toggle('hidden', step !== 4);
  $('#assessment-answer').focus();
}

async function openAssessment() {
  try {
    const data = await api(`/assessment/questions?subject=${encodeURIComponent(state.profile.subject)}`);
    state.assessmentQuestions = data.questions;
    showAssessment();
  } catch (error) {
    showToast(error.message);
  }
}

async function createProfile(event) {
  event.preventDefault();
  const button = $('#profile-form button[type="submit"]');
  const name = $('#student-name').value.trim();
  const subject = $('input[name="subject"]:checked')?.value || 'ielts_writing';
  if (name.length < 2) return showToast('Ismingni kamida 2 ta harf bilan yoz.');
  setBusy(button, true, 'Profil tayyorlanmoqda...');
  try {
    const data = await api('/profile', { method: 'POST', body: JSON.stringify({ name, subject }) });
    state.profile = data.profile;
    state.mode = data.mode;
    localStorage.setItem('sensei-profile-id', state.profile.id);
    loadDailyState();
    updateProfileUI();
    showScreen('app');
    await openAssessment();
  } catch (error) {
    showToast(error.message);
  } finally {
    setBusy(button, false);
  }
}

async function submitAssessment(event) {
  event.preventDefault();
  const current = $('#assessment-answer')?.value.trim() || '';
  state.assessmentAnswers[state.assessmentStep] = current;
  if (state.assessmentAnswers.some(a => !a.trim())) {
    return showToast('Iltimos, 5 ta savolning barchasiga javob yoz.');
  }
  setBusy($('#assessment-submit'), true, 'Javoblar tahlil qilinmoqda...');
  try {
    const result = await api('/assessment/submit', {
      method: 'POST',
      body: JSON.stringify({ profile_id: state.profile.id, answers: state.assessmentAnswers })
    });
    state.profile = result.profile;
    state.mode = result.mode;
    updateProfileUI();
    $('#assessment-modal').classList.add('hidden');
    showScreen('app');
    await loadChatHistory();
    renderMessage('assistant', `${state.profile.name}, zör ishlading! Javoblaringga qarab hozirgi darajang ${state.profile.level_label.toLowerCase()}. ${result.assessment.advice} Endi birinchi mavzuni tanlaymiz.`, false);
    showToast('Darajang aniqlandi. Endi o‘rganishni boshlaymiz!');
  } catch (error) {
    showToast(error.message);
  } finally {
    setBusy($('#assessment-submit'), false);
  }
}

function appendToAssistant(bubble, text) {
  if (!bubble) return;
  bubble.textContent += text;
  $('#chat-messages').scrollTop = $('#chat-messages').scrollHeight;
}

async function sendChat(messageOverride = null) {
  const input = $('#chat-input');
  const message = (messageOverride ?? input.value).trim();
  if (!message || !state.profile) return;
  const elapsed = Math.max(0.2, (Date.now() - state.chatStartedAt) / 1000);
  const pasted = state.pasted;
  renderMessage('user', message);
  input.value = '';
  $('#char-count').textContent = '0 / 5000';
  state.chatStartedAt = Date.now();
  state.pasted = false;
  $('#typing-row').classList.remove('hidden');
  $('#send-button').disabled = true;
  let assistantBubble = null;
  let accumulated = '';
  try {
    const response = await fetch(`${API}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ profile_id: state.profile.id, message, elapsed_seconds: elapsed, pasted })
    });
    if (!response.ok || !response.body) {
      let detail = 'Javobni olishda xatolik yuz berdi.';
      try { detail = (await response.json()).detail || detail; } catch { /* ignore */ }
      throw new Error(detail);
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split('\n\n');
      buffer = blocks.pop() || '';
      for (const block of blocks) {
        const eventName = block.match(/^event:\s*(.+)$/m)?.[1]?.trim();
        const dataLine = block.match(/^data:\s*(.+)$/m)?.[1];
        if (!dataLine) continue;
        let data = {};
        try { data = JSON.parse(dataLine); } catch { continue; }
        if (eventName === 'chunk') {
          $('#typing-row').classList.add('hidden');
          if (!assistantBubble) assistantBubble = renderMessage('assistant', '');
          accumulated += data.text || '';
          appendToAssistant(assistantBubble, data.text || '');
        } else if (eventName === 'done') {
          if (data.flagged) {
            $('#mentor-note').classList.remove('hidden');
            $('#mentor-note-text').textContent = normalizeNewUzbek('Bu faqat signal, ayblov emas. Qiyin bo‘lgan joyini aytsang, uni kichikroq qadamdan birga o‘rganamiz.');
          }
          state.mode = data.mode || state.mode;
          $('#mode-pill').innerHTML = `<span class="pulse-dot"></span>${state.mode === 'gemini' ? 'GEMINI AI' : 'DEMO REJIM'}`;
        }
      }
    }
    if (!assistantBubble && accumulated === '') {
      assistantBubble = renderMessage('assistant', 'Men tayyorman. Savolingni yana bir marta yuborib ko‘r.');
    } else if (assistantBubble) {
      // Normalize the complete streamed response too: a digraph such as "sh"
      // may be split between two network chunks.
      assistantBubble.textContent = normalizeNewUzbek(accumulated);
    }
    markDaily('chat');
    await refreshProfile();
  } catch (error) {
    $('#typing-row').classList.add('hidden');
    renderMessage('assistant', 'Hozir javobni olishda kichik muammo bo‘ldi. Internet aloqasini tekshir va yana urinib ko‘r.');
    showToast(normalizeNewUzbek(error.message));
  } finally {
    $('#typing-row').classList.add('hidden');
    $('#send-button').disabled = false;
    input.focus();
  }
}

async function refreshProfile() {
  const data = await api(`/profile/${state.profile.id}`);
  state.profile = data.profile;
  state.mode = data.mode;
  updateProfileUI();
}

function switchView(name) {
  $$('.nav-item').forEach(btn => btn.classList.toggle('active', btn.dataset.view === name));
  $$('.view-panel').forEach(view => {
    const active = view.id === `view-${name}`;
    view.classList.toggle('hidden', !active);
    view.classList.toggle('active', active);
  });
  const names = { lesson: 'Dars', quiz: 'Quiz', video: 'Video konspekt', progress: 'Progress' };
  $('#current-section').textContent = names[name] || 'Dars';
  if (name === 'progress') loadProgress();
  if (name === 'lesson') $('#chat-input').focus();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function startQuiz() {
  setBusy($('#start-quiz'), true, 'Savollar tayyorlanmoqda...');
  try {
    const data = await api(`/quiz/generate?profile_id=${state.profile.id}`, { method: 'POST' });
    state.activeQuiz = data;
    state.quizAnswers = Array(data.questions.length).fill(-1);
    $('#quiz-intro').classList.add('hidden');
    $('#quiz-result').classList.add('hidden');
    renderQuiz();
    state.mode = data.mode;
    $('#mode-pill').innerHTML = `<span class="pulse-dot"></span>${state.mode === 'gemini' ? 'GEMINI AI' : 'DEMO REJIM'}`;
  } catch (error) {
    showToast(error.message);
  } finally {
    setBusy($('#start-quiz'), false);
  }
}

function renderQuiz() {
  const quiz = state.activeQuiz;
  if (!quiz) return;
  const letters = ['A', 'B', 'C', 'D'];
  let html = `<div class="quiz-top glass-card"><b>${escapeHtml(quiz.title)}</b><span>5 ta savol · ${state.profile.level_label}</span></div>` +
    quiz.questions.map((q, index) => `<div class="quiz-question-card glass-card"><div class="question-number">SAVOL ${String(index + 1).padStart(2, '0')} / 05</div><h3>${escapeHtml(q.question)}</h3><div class="quiz-options">${q.options.map((option, choice) => `<button type="button" class="quiz-option ${state.quizAnswers[index] === choice ? 'selected' : ''}" data-question="${index}" data-choice="${choice}"><span class="option-letter">${letters[choice]}</span><span>${escapeHtml(option)}</span></button>`).join('')}</div></div>`).join('') +
    `<div class="quiz-submit-row"><button id="submit-quiz" class="btn btn-primary">Natijani tekshirish <i data-lucide="check-check"></i></button></div>`;
  html = normalizeNewUzbek(html);
  $('#quiz-area').innerHTML = html;
  $('#quiz-area').classList.remove('hidden');
  iconRefresh($('#quiz-area'));
}

async function submitQuiz() {
  if (state.quizAnswers.some(a => a < 0)) return showToast('Davom etishdan avval barcha 5 ta savolni belgila.');
  setBusy($('#submit-quiz'), true, 'Javoblar tekshirilmoqda...');
  try {
    const result = await api('/quiz/submit', {
      method: 'POST',
      body: JSON.stringify({ profile_id: state.profile.id, quiz_id: state.activeQuiz.quiz_id, answers: state.quizAnswers })
    });
    state.profile = result.profile;
    updateProfileUI();
    markDaily('quiz');
    renderQuizResult(result);
    await loadProgress();
  } catch (error) {
    showToast(error.message);
  } finally {
    setBusy($('#submit-quiz'), false);
  }
}

function renderQuizResult(result) {
  $('#quiz-area').classList.add('hidden');
  const feedback = result.percent >= 80
    ? 'Ajoyib natija! Endi murakkabroq savollarga o‘tamiz.'
    : result.percent >= 60
      ? 'Yaxshi urinish. Bir nechta mavzuni yana mustahkamlaymiz.'
      : 'Bu ham o‘rganishning bir qismi. Xatolar keyingi darsimiz uchun yo‘l ko‘rsatadi.';
  const review = result.review.map((item, index) => `<div class="review-item ${item.is_correct ? 'correct' : 'wrong'}"><i data-lucide="${item.is_correct ? 'check-circle-2' : 'circle-help'}"></i><div><b>${index + 1}. ${escapeHtml(item.question)}</b><p>${escapeHtml(item.explanation)}</p></div></div>`).join('');
  const resultHtml = normalizeNewUzbek(`<div class="glass-card quiz-result"><div class="result-score"><div class="score-ring" style="--score:${result.percent * 3.6}deg"><b>${result.score}/5</b></div><div><h3>${result.score === 5 ? 'Mukammal!' : 'Quiz yakunlandi'}</h3><p>${feedback}</p></div></div><div class="review-list">${review}</div><div class="modal-actions"><button id="quiz-again" class="btn btn-primary">Yana quiz <i data-lucide="refresh-cw"></i></button><button id="quiz-to-lesson" class="btn btn-ghost">Darsga qaytish</button></div></div>`);
  $('#quiz-result').innerHTML = resultHtml;
  $('#quiz-result').classList.remove('hidden');
  iconRefresh($('#quiz-result'));
}

async function loadProgress() {
  if (!state.profile) return;
  try {
    const data = await api(`/progress/${state.profile.id}`);
    state.profile = data.profile;
    updateProfileUI();
    $('#progress-accuracy').textContent = `${data.profile.accuracy}%`;
    $('#progress-streak').textContent = `${data.profile.streak_days} kun`;
    $('#progress-quizzes').textContent = data.quiz_count;
    renderWeakTopics(data.weak_topics);
    $('#weak-topics').innerHTML = normalizeNewUzbek(data.weak_topics.length
      ? data.weak_topics.map(t => `<span class="weak-chip">${escapeHtml(t)}</span>`).join('')
      : '<div class="empty-weak">Hali zaif mavzu qayd etilmadi. Quiz bajarib ko‘r.</div>');
    if (!data.quiz_history.length) {
      $('#progress-chart').innerHTML = normalizeNewUzbek('<div class="chart-empty">Hozircha natija yo‘q. Birinchi quizni bajar.</div>');
    } else {
      $('#progress-chart').innerHTML = data.quiz_history.map((item, index) => `<div class="bar-column"><span class="bar-value">${item.percent}%</span><div class="bar-fill" style="height:${Math.max(8, item.percent)}%"></div><span class="bar-label">${index + 1}</span></div>`).join('');
    }
  } catch (error) {
    showToast(error.message);
  }
}

async function analyzeVideo(event) {
  event.preventDefault();
  const url = $('#youtube-url').value.trim();
  $('#video-result').classList.add('hidden');
  $('#video-loading').classList.remove('hidden');
  setBusy($('#video-submit'), true, 'Video tahlil qilinmoqda...');
  try {
    const data = await api('/video/summary', {
      method: 'POST',
      body: JSON.stringify({ profile_id: state.profile.id, youtube_url: url })
    });
    const summary = data.summary;
    const terms = summary.terms.map(term => `<div class="term-card"><b>${escapeHtml(term.term)}</b><p>${escapeHtml(term.meaning)}</p></div>`).join('');
    const quiz = summary.quiz.map((q, i) => `<div class="video-quiz"><b>${i + 1}. ${escapeHtml(q.question)}</b><small>${q.options.map((o, n) => `${String.fromCharCode(65 + n)}. ${escapeHtml(o)}`).join(' · ')}</small></div>`).join('');
    $('#video-result').innerHTML = normalizeNewUzbek(`<div class="glass-card video-result"><span class="eyebrow">SENSEI KONSPEKTI</span><h2>${escapeHtml(summary.title)}</h2><h3>Asosiy fikrlar</h3><ol>${summary.summary.map(x => `<li>${escapeHtml(x)}</li>`).join('')}</ol><h3>Asosiy atamalar</h3><div class="term-grid">${terms}</div><h3>O‘zingni tekshir</h3>${quiz}</div>`);
    $('#video-result').classList.remove('hidden');
    state.mode = data.mode;
    $('#mode-pill').innerHTML = `<span class="pulse-dot"></span>${state.mode === 'gemini' ? 'GEMINI AI' : 'DEMO REJIM'}`;
    markDaily('video');
    iconRefresh($('#video-result'));
  } catch (error) {
    showToast(error.message, 5200);
    $('#video-result').innerHTML = normalizeNewUzbek(`<div class="glass-card video-result"><div class="mentor-note-icon"><i data-lucide="alert-circle"></i></div><h2>Videoni tahlil qilib bo‘lmadi.</h2><p class="muted">${escapeHtml(error.message)}</p><p class="muted">Video ommaviy ekanini va Gemini API kaliti sozlanganini tekshir.</p></div>`);
    $('#video-result').classList.remove('hidden');
    iconRefresh($('#video-result'));
  } finally {
    $('#video-loading').classList.add('hidden');
    setBusy($('#video-submit'), false);
  }
}

function bindEvents() {
  $('#profile-form').addEventListener('submit', createProfile);
  $('#assessment-form').addEventListener('submit', submitAssessment);
  $('#assessment-next').addEventListener('click', () => {
    const answer = $('#assessment-answer').value.trim();
    if (!answer) return showToast('Avval fikringni yozib ko‘r.');
    state.assessmentAnswers[state.assessmentStep] = answer;
    state.assessmentStep = Math.min(4, state.assessmentStep + 1);
    renderAssessmentStep();
  });
  $('#assessment-back').addEventListener('click', () => {
    state.assessmentAnswers[state.assessmentStep] = $('#assessment-answer').value.trim();
    state.assessmentStep = Math.max(0, state.assessmentStep - 1);
    renderAssessmentStep();
  });
  $('#assessment-questions').addEventListener('input', event => {
    if (event.target.id === 'assessment-answer') state.assessmentAnswers[state.assessmentStep] = event.target.value;
  });
  $('#assessment-form').addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && event.target.id === 'assessment-answer') {
      event.preventDefault();
      if (state.assessmentStep < 4) $('#assessment-next').click();
      else $('#assessment-submit').click();
    }
  });

  $$('.subject-option input').forEach(input => input.addEventListener('change', () => {
    $$('.subject-option').forEach(option => option.classList.remove('selected'));
    input.closest('.subject-option').classList.add('selected');
  }));

  $('#chat-form').addEventListener('submit', event => { event.preventDefault(); sendChat(); });
  $('#chat-input').addEventListener('input', event => {
    $('#char-count').textContent = `${event.target.value.length} / 5000`;
    event.target.style.height = 'auto';
    event.target.style.height = `${Math.min(120, event.target.scrollHeight)}px`;
  });
  $('#chat-input').addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); $('#chat-form').requestSubmit(); }
  });
  $('#chat-input').addEventListener('focus', () => { state.chatStartedAt = Date.now(); });
  $('#chat-input').addEventListener('paste', () => { state.pasted = true; });
  $('#chat-messages').addEventListener('click', event => {
    const chip = event.target.closest('[data-prompt]');
    if (chip) sendChat(chip.dataset.prompt);
  });
  $('#close-mentor-note').addEventListener('click', () => $('#mentor-note').classList.add('hidden'));
  $('#clear-chat').addEventListener('click', async () => {
    if (!confirm('Chat tarixini tozalashni xohlaysanmi?')) return;
    try {
      await api(`/chat/clear/${state.profile.id}`, { method: 'DELETE' });
      renderEmptyChat();
      showToast('Chat tarixi tozalandi.');
    } catch (error) { showToast(error.message); }
  });

  $$('.nav-item').forEach(button => button.addEventListener('click', () => switchView(button.dataset.view)));
  $('#start-quiz').addEventListener('click', startQuiz);
  $('#quiz-area').addEventListener('click', event => {
    const option = event.target.closest('.quiz-option');
    if (option) {
      const q = Number(option.dataset.question);
      const choice = Number(option.dataset.choice);
      state.quizAnswers[q] = choice;
      $$('.quiz-option', $('#quiz-area')).forEach(el => {
        if (Number(el.dataset.question) === q) el.classList.toggle('selected', Number(el.dataset.choice) === choice);
      });
    }
    if (event.target.closest('#submit-quiz')) submitQuiz();
  });
  $('#quiz-result').addEventListener('click', event => {
    if (event.target.closest('#quiz-again')) { $('#quiz-result').classList.add('hidden'); $('#quiz-intro').classList.remove('hidden'); }
    if (event.target.closest('#quiz-to-lesson')) switchView('lesson');
  });
  $('#video-form').addEventListener('submit', analyzeVideo);
  $('#profile-assess').addEventListener('click', openAssessment);
  $('#retake-assessment').addEventListener('click', openAssessment);
  $('#change-subject').addEventListener('click', () => showToast('Fanni almashtirish uchun yangi profil yarat.'));
  $('#reset-profile').addEventListener('click', () => {
    localStorage.removeItem('sensei-profile-id');
    state.profile = null;
    showScreen('onboarding');
  });
  $('#top-profile').addEventListener('click', () => switchView('progress'));
  $('#profile-menu').addEventListener('click', () => showToast('Profil maʼlumotlari avtomatik saqlanadi.'));
}

async function restoreProfile() {
  const profileId = localStorage.getItem('sensei-profile-id');
  if (!profileId) return false;
  try {
    const data = await api(`/profile/${profileId}`);
    state.profile = data.profile;
    state.mode = data.mode;
    loadDailyState();
    updateProfileUI();
    showScreen('app');
    await loadChatHistory();
    if (state.profile.level === 'not_assessed') await openAssessment();
    return true;
  } catch {
    localStorage.removeItem('sensei-profile-id');
    return false;
  }
}

async function init() {
  normalizeDocumentText();
  iconRefresh();
  bindEvents();
  await new Promise(resolve => setTimeout(resolve, 1350));
  $('#splash').classList.add('hide');
  const restored = await restoreProfile();
  if (!restored) showScreen('onboarding');
}

document.addEventListener('DOMContentLoaded', init);
