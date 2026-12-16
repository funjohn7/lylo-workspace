const $ = id => document.getElementById(id);
const zh = () => localStorage.getItem('work-home-lang') !== 'en';
const t = (cn, en) => zh() ? cn : en;
let model;
let busy = false;

function line(role, text) {
  const row = document.createElement('div');
  row.className = `ai-line ${role}`;
  const label = document.createElement('strong');
  label.className = 'ai-line-label';
  label.textContent = role === 'user' ? t('你', 'You') : 'AI';
  const body = document.createElement('p');
  body.textContent = text;
  row.append(label, body);
  $('aiMessages').append(row);
  $('aiScroll').scrollTop = $('aiScroll').scrollHeight;
}

async function connect() {
  if (model) return model;
  if (location.origin !== 'https://funjohn7.github.io') {
    throw new Error(t('AI 请在公开网站使用：https://funjohn7.github.io/lylo-workspace/',
      'Use AI on the public site: https://funjohn7.github.io/lylo-workspace/'));
  }
  const [firebase, firebaseAI, firebaseCheck] = await Promise.all([
    import('https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js'),
    import('https://www.gstatic.com/firebasejs/13.5.1/firebase-ai.js'),
    import('https://www.gstatic.com/firebasejs/13.5.1/firebase-app-check.js'),
  ]);
  const response = await fetch(new URL('cloud-config.json', import.meta.url), { cache: 'no-store' });
  if (!response.ok) throw new Error('Firebase configuration unavailable');
  const config = await response.json();
  const siteKey = config.aiAppCheckSiteKey || '6Lfm-kcuAAAAAJXbiLcimOb2AUAvrJq57bin1stm';
  const app = firebase.getApps().some(item => item.name === 'work-home-ai') ? firebase.getApp('work-home-ai') : firebase.initializeApp({
    projectId: config.projectId, apiKey: config.apiKey, authDomain: config.authDomain,
    appId: '1:1038118723017:web:7003ebcd75cdb3a5241c18',
  }, 'work-home-ai');
  firebaseCheck.initializeAppCheck(app, {
    provider: new firebaseCheck.ReCaptchaEnterpriseProvider(siteKey),
    isTokenAutoRefreshEnabled: true,
  });
  const ai = firebaseAI.getAI(app, { backend: new firebaseAI.GoogleAIBackend() });
  model = firebaseAI.getGenerativeModel(ai, { model: 'gemini-3.5-flash-lite' });
  return model;
}

function translate() {
  $('openAI').setAttribute('aria-label', t('打开 AI 助手', 'Open AI assistant'));
  $('openAI').title = t('AI 助手 · 拖动以移动', 'AI assistant · drag to move');
  $('aiTitle').textContent = 'Work to Home AI';
  $('aiSubtitle').textContent = t('你的运营助手', 'Your operations assistant');
  $('aiWelcomeTitle').textContent = t('今天想处理什么？', 'What can I help with?');
  $('aiWelcomeText').textContent = t('可以问路线、行程分析，或让 AI 起草给司机的消息。',
    'Ask about routes, trip analysis, or a message to your driver.');
  $('aiNotice').textContent = t('由 Gemini 提供 · 请核对建议，勿输入敏感资料',
    'Powered by Gemini · Review suggestions and avoid sensitive details');
  $('aiPublicHelp').hidden = location.origin === 'https://funjohn7.github.io';
  $('aiPublicLink').textContent = t('在公开网站打开 AI 助手 ↗', 'Open the AI assistant on the public site ↗');
  $('aiIncludeDataLabel').textContent = t('将当前时段的司机姓名、行程时间和上下车地点一并发送给 Google Gemini（不含电话号码）',
    'Include driver names, trip times and pickup/drop-off places from the current window in the Google Gemini request (no phone numbers)');
  $('aiQuestion').placeholder = t('询问路线、行程分析或 WhatsApp 文案…', 'Ask about routes, trip analysis, or WhatsApp wording…');
  $('aiSend').title = t('发送', 'Send');
  $('aiClose').setAttribute('aria-label', t('关闭', 'Close'));
  document.querySelectorAll('.ai-line.user .ai-line-label').forEach(item => { item.textContent = t('你','You'); });
  document.querySelectorAll('[data-ai-example]').forEach((button) => {
    button.textContent = t(button.dataset.zh, button.dataset.en);
  });
}

async function ask(event) {
  event.preventDefault();
  const question = $('aiQuestion').value.trim();
  if (!question || busy) return;
  busy = true;
  $('aiSend').disabled = true;
  $('aiQuestion').value = '';
  line('user', question);
  $('aiDialog').classList.add('has-messages');
  const progress = t('思考中…', 'Thinking…');
  line('assistant', progress);
  const answer = $('aiMessages').lastElementChild.querySelector('p');
  try {
    const aiModel = await connect();
    const instruction = 'You are an assistant for Lylo Work to Home transport operations in Singapore. Answer in the language of the user. Help explain route planning tradeoffs, analyze information supplied in the question, and draft concise WhatsApp messages. You only know the question and any snapshot explicitly included below. You cannot query live Morpheus data or perform operational actions. Do not invent trip facts. State when more data is needed. Keep recommendations reviewable by Ops.\n\nUser question:\n';
    let context = '';
    if ($('aiIncludeData').checked) {
      const response = location.origin === 'https://funjohn7.github.io'
        ? await window.WorkHomeCloud.request('status') : await fetch('/api/work-home/status');
      if (!response.ok) throw new Error(t('读取当前时段失败', 'Could not read the current window'));
      const state = await response.json();
      const rows = (state.roster || []).filter(row => row.trips?.length).slice(0, 30).map(row => ({
        driver: row.name, trips: row.trips.slice(0, 10).map(trip => ({
          pickupTime: trip.at, dropoffTime: trip.drop_at, pickup: trip.pickup, dropoff: trip.dropoff,
        })),
      }));
      context = '\n\nCurrent Work to Home window (user explicitly included this data; no phone numbers):\n' +
        JSON.stringify({start: state.start, drivers: rows}) + '\n';
    }
    const result = await aiModel.generateContent(instruction + question + context);
    answer.textContent = result.response.text() || t('模型没有返回文字。', 'The model returned no text.');
  } catch (error) {
    answer.textContent = t('AI 暂时不可用：', 'AI unavailable: ') + (error?.message || String(error));
  } finally {
    busy = false;
    $('aiSend').disabled = false;
  }
}

const orb = $('openAI');
const orbPositionKey = 'work-home-ai-orb-position';
const clamp = (value, min, max) => Math.min(Math.max(value, min), max);
let orbPosition;
try { orbPosition = JSON.parse(localStorage.getItem(orbPositionKey)); } catch { /* Use the default position. */ }

function placeOrb(x = window.innerWidth - 80, y = window.innerHeight - 80) {
  const size = orb.getBoundingClientRect().width || 58;
  orbPosition = { x: clamp(x, 8, Math.max(8, window.innerWidth - size - 8)), y: clamp(y, 8, Math.max(8, window.innerHeight - size - 8)) };
  orb.style.left = `${orbPosition.x}px`;
  orb.style.top = `${orbPosition.y}px`;
  if ($('aiDialog').open) placeChat();
}

function placeChat() {
  const dialog = $('aiDialog');
  const width = dialog.offsetWidth;
  const height = dialog.offsetHeight;
  const size = orb.offsetWidth;
  const gap = 12;
  const rightSpace = window.innerWidth - orbPosition.x - size;
  const left = rightSpace >= width + gap ? orbPosition.x + size + gap
    : orbPosition.x >= width + gap ? orbPosition.x - width - gap
    : clamp(orbPosition.x, 8, Math.max(8, window.innerWidth - width - 8));
  const top = clamp(orbPosition.y + size - height, 8, Math.max(8, window.innerHeight - height - 8));
  dialog.style.left = `${left}px`;
  dialog.style.top = `${top}px`;
  dialog.style.right = 'auto';
  dialog.style.bottom = 'auto';
}

let dragging = null;
let suppressClick = false;
orb.addEventListener('pointerdown', event => {
  if (event.button !== 0) return;
  dragging = { id: event.pointerId, startX: event.clientX, startY: event.clientY, x: orbPosition.x, y: orbPosition.y, moved: false };
  orb.setPointerCapture(event.pointerId);
});
orb.addEventListener('pointermove', event => {
  if (!dragging || dragging.id !== event.pointerId) return;
  const dx = event.clientX - dragging.startX;
  const dy = event.clientY - dragging.startY;
  if (Math.hypot(dx, dy) > 5) dragging.moved = true;
  if (dragging.moved) placeOrb(dragging.x + dx, dragging.y + dy);
});
orb.addEventListener('pointerup', event => {
  if (!dragging || dragging.id !== event.pointerId) return;
  if (dragging.moved) {
    localStorage.setItem(orbPositionKey, JSON.stringify(orbPosition));
    suppressClick = true;
  }
  dragging = null;
});
orb.addEventListener('pointercancel', () => { dragging = null; });
window.addEventListener('resize', () => placeOrb(orbPosition.x, orbPosition.y));
placeOrb(orbPosition?.x, orbPosition?.y);

orb.addEventListener('click', () => {
  if (suppressClick) { suppressClick = false; return; }
  translate();
  const dialog = $('aiDialog');
  if (dialog.open) {
    dialog.close();
  } else {
    dialog.show();
    placeChat();
    $('aiQuestion').focus();
  }
});
$('aiClose').addEventListener('click', () => $('aiDialog').close());
$('aiDialog').addEventListener('close', () => orb.setAttribute('aria-expanded', 'false'));
$('aiDialog').addEventListener('toggle', () => orb.setAttribute('aria-expanded', String($('aiDialog').open)));
$('aiForm').addEventListener('submit', ask);
document.querySelectorAll('[data-ai-example]').forEach((button) => {
  button.addEventListener('click', () => { $('aiQuestion').value = t(button.dataset.zh, button.dataset.en); $('aiQuestion').focus(); });
});
new MutationObserver(translate).observe($('language'), { childList: true });
translate();
