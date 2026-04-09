// ============================================================
//  AgriDetect — Shared Chatbot (all pages)
//  Features: persistent history, draggable button, voice
// ============================================================

(function () {

  // ── Inject CSS ──────────────────────────────────────────
  const style = document.createElement('style');
  style.textContent = `
    #chat-wrapper {
      position: fixed; bottom: 24px; right: 24px;
      z-index: 9999; font-family: sans-serif;
      user-select: none;
    }

    #float-btn {
      width: 56px; height: 56px; border-radius: 50%;
      background: #1D9E75; border: none; cursor: grab;
      display: flex; align-items: center; justify-content: center;
      font-size: 24px; box-shadow: 0 4px 16px rgba(0,0,0,0.25);
      animation: floatBob 3s ease-in-out infinite;
      position: relative; touch-action: none;
    }
    #float-btn:active { cursor: grabbing; }
    #float-btn.open   { animation: none; background: #e24b4a; cursor: pointer; }
    #float-btn.dragging { animation: none; box-shadow: 0 8px 24px rgba(0,0,0,0.35); }

    @keyframes floatBob {
      0%,100% { transform: translateY(0); }
      50%      { transform: translateY(-8px); }
    }

    .chat-badge {
      position: absolute; top: -4px; right: -4px;
      width: 18px; height: 18px; border-radius: 50%;
      background: #e24b4a; color: white; font-size: 10px;
      display: flex; align-items: center; justify-content: center;
      border: 2px solid white; pointer-events: none;
    }

    #chat-panel {
      position: fixed;
      width: 340px; height: 500px;
      border: 1px solid #ddd; border-radius: 16px;
      background: white; display: flex; flex-direction: column;
      box-shadow: 0 8px 40px rgba(0,0,0,0.18);
      transform-origin: bottom right;
      transform: scale(0); opacity: 0; pointer-events: none;
      transition: transform 0.25s cubic-bezier(0.34,1.56,0.64,1), opacity 0.2s;
      z-index: 9998;
    }
    #chat-panel.open {
      transform: scale(1); opacity: 1; pointer-events: all;
    }

    #chat-header {
      background: #f5f5f5; border-bottom: 1px solid #eee;
      padding: 10px 14px; border-radius: 16px 16px 0 0;
      display: flex; align-items: center; gap: 8px;
      flex-shrink: 0;
    }

    #voice-toggle {
      width: 28px; height: 28px; border-radius: 50%;
      border: 1px solid #ccc; background: transparent;
      cursor: pointer; font-size: 14px;
      display: flex; align-items: center; justify-content: center;
      flex-shrink: 0;
    }
    #voice-toggle.active { background: #d4edda; }

    #speaking-bar {
      display: none; padding: 4px 12px; flex-shrink: 0;
      background: #d4edda; font-size: 11px; color: #3B6D11;
      align-items: center; gap: 6px;
    }
    #speaking-bar.show { display: flex; }

    .wave { display: flex; gap: 2px; align-items: center; }
    .wave span {
      width: 3px; border-radius: 2px; background: #3B6D11;
      animation: wave 0.8s infinite;
    }
    .wave span:nth-child(1){height:8px;animation-delay:0s}
    .wave span:nth-child(2){height:14px;animation-delay:0.1s}
    .wave span:nth-child(3){height:10px;animation-delay:0.2s}
    .wave span:nth-child(4){height:16px;animation-delay:0.3s}
    .wave span:nth-child(5){height:8px;animation-delay:0.4s}
    @keyframes wave{0%,100%{transform:scaleY(0.5)}50%{transform:scaleY(1)}}

    #chat-messages {
      flex: 1; overflow-y: auto; padding: 12px;
      display: flex; flex-direction: column; gap: 8px;
    }

    .chat-msg { display: flex; gap: 6px; max-width: 90%; }
    .chat-msg.user { align-self: flex-end; flex-direction: row-reverse; }

    .chat-av {
      width: 24px; height: 24px; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 11px; flex-shrink: 0; margin-top: 2px;
    }
    .chat-av.bot  { background: #d4edda; }
    .chat-av.user { background: #cce5ff; }

    .chat-bubble {
      padding: 8px 12px; border-radius: 14px;
      font-size: 13px; line-height: 1.5;
    }
    .chat-msg.bot  .chat-bubble { background: #f0f0f0; border-top-left-radius: 3px; color: #333; }
    .chat-msg.user .chat-bubble { background: #1D9E75; color: white; border-top-right-radius: 3px; }

    .chat-typing {
      display: flex; gap: 4px; align-items: center;
      padding: 10px 12px; background: #f0f0f0;
      border-radius: 14px; border-top-left-radius: 3px;
    }
    .chat-dot {
      width: 5px; height: 5px; border-radius: 50%;
      background: #999; animation: chatBounce 1.2s infinite;
    }
    .chat-dot:nth-child(2){animation-delay:.2s}
    .chat-dot:nth-child(3){animation-delay:.4s}
    @keyframes chatBounce{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-4px)}}

    #chat-quick-btns {
      padding: 6px 12px; border-top: 1px solid #eee;
      display: flex; gap: 5px; flex-wrap: wrap; flex-shrink: 0;
    }
    .chat-quick-btn {
      font-size: 10px; padding: 3px 9px; border-radius: 20px;
      border: 1px solid #ccc; background: transparent;
      color: #666; cursor: pointer;
    }
    .chat-quick-btn:hover { background: #f5f5f5; }

    #chat-input-area {
      border-top: 1px solid #eee; padding: 10px 12px;
      display: flex; gap: 6px; align-items: center; flex-shrink: 0;
      border-radius: 0 0 16px 16px;
    }
    #chat-user-input {
      flex: 1; border: 1px solid #ddd; border-radius: 18px;
      padding: 7px 12px; font-size: 13px; outline: none;
      background: #f9f9f9; font-family: sans-serif;
    }
    #chat-mic-btn {
      width: 32px; height: 32px; border-radius: 50%;
      background: #f0f0f0; border: 1px solid #ddd;
      cursor: pointer; font-size: 15px; flex-shrink: 0;
      display: flex; align-items: center; justify-content: center;
    }
    #chat-mic-btn.listening {
      background: #ffe0e0; border-color: #e24b4a;
      animation: chatPulse 1s infinite;
    }
    @keyframes chatPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.1)}}

    #chat-send-btn {
      width: 32px; height: 32px; border-radius: 50%;
      background: #1D9E75; border: none; cursor: pointer;
      color: white; font-size: 16px; flex-shrink: 0;
      display: flex; align-items: center; justify-content: center;
    }

    #chat-history-bar {
      padding: 4px 12px; border-top: 1px solid #eee;
      display: flex; align-items: center; justify-content: space-between;
      font-size: 10px; color: #999; flex-shrink: 0;
    }

    #chat-clear-btn {
      font-size: 10px; color: #e24b4a; background: none;
      border: none; cursor: pointer; padding: 2px 6px;
      border-radius: 6px;
    }
    #chat-clear-btn:hover { background: #fef2f2; }
  `;
  document.head.appendChild(style);

  // ── Inject HTML ─────────────────────────────────────────
  const wrapper = document.createElement('div');
  wrapper.id = 'chat-wrapper';
  wrapper.innerHTML = `
    <div id="chat-panel">
      <div id="chat-header">
        <span style="font-size:20px;">🌾</span>
        <div style="flex:1">
          <div style="font-size:14px;font-weight:600;">Rice Leaf Assistant</div>
          <div style="font-size:11px;color:#3B6D11;">Online · Powered by AI</div>
        </div>
        <button id="voice-toggle" onclick="chatToggleSpeak()" title="Toggle voice">🔇</button>
      </div>

      <div id="speaking-bar">
        <div class="wave"><span></span><span></span><span></span><span></span><span></span></div>
        <span>Speaking...</span>
        <span onclick="chatStopSpeaking()" style="margin-left:auto;cursor:pointer;">⏹</span>
      </div>

      <div id="chat-messages"></div>

      <div id="chat-history-bar">
        <span id="chat-msg-count">0 messages</span>
        <button id="chat-clear-btn" onclick="chatClearHistory()">🗑️ Clear chat</button>
      </div>

      <div id="chat-quick-btns">
        <button class="chat-quick-btn" onclick="chatQuickAsk('Common rice diseases?')">Common diseases</button>
        <button class="chat-quick-btn" onclick="chatQuickAsk('How to treat Bacterial Blight?')">Bacterial Blight</button>
        <button class="chat-quick-btn" onclick="chatQuickAsk('How to prevent Blast?')">Prevent Blast</button>
      </div>

      <div id="chat-input-area">
        <input id="chat-user-input" type="text" placeholder="Type or press 🎤 to speak..."/>
        <button id="chat-mic-btn" onclick="chatToggleMic()">🎤</button>
        <button id="chat-send-btn" onclick="chatSend()">➤</button>
      </div>
    </div>

    <button id="float-btn" onclick="chatToggle()">
      <span id="btn-icon">🌾</span>
      <div class="chat-badge" id="chat-badge">1</div>
    </button>
  `;
  document.body.appendChild(wrapper);

  // ── Build language selector ──────────────────────────────
  const LANGS = [
    { code: 'en-US', name: 'English',   flag: '🇺🇸' },
    { code: 'te-IN', name: 'Telugu',    flag: '🇮🇳' },
    { code: 'hi-IN', name: 'Hindi',     flag: '🇮🇳' },
    { code: 'ta-IN', name: 'Tamil',     flag: '🇮🇳' },
    { code: 'kn-IN', name: 'Kannada',   flag: '🇮🇳' },
    { code: 'ml-IN', name: 'Malayalam', flag: '🇮🇳' },
    { code: 'mr-IN', name: 'Marathi',   flag: '🇮🇳' },
    { code: 'bn-IN', name: 'Bengali',   flag: '🇮🇳' },
  ];
  let currentLang = LANGS[0];

  const sel = document.createElement('select');
  sel.style.cssText = 'font-size:11px;border:1px solid #ccc;border-radius:8px;padding:2px 4px;background:white;cursor:pointer;max-width:90px;';
  LANGS.forEach((l, i) => {
    const opt = document.createElement('option');
    opt.value = i;
    opt.textContent = l.flag + ' ' + l.name;
    sel.appendChild(opt);
  });
  sel.addEventListener('change', e => {
    currentLang = LANGS[e.target.value];
    chatStopSpeaking();
  });
  document.getElementById('chat-header').insertBefore(sel, document.getElementById('voice-toggle'));

  // ── Persistent chat history via localStorage ─────────────
  const STORAGE_KEY = 'agri_chat_history';

  function saveHistory(msgs) {
    // Keep last 50 messages only
    const trimmed = msgs.slice(-50);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
  }

  function loadHistory() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    } catch { return []; }
  }

  let msgs = loadHistory();

  function updateMsgCount() {
    document.getElementById('chat-msg-count').textContent =
      msgs.length === 0 ? '0 messages' : `${msgs.length} message${msgs.length > 1 ? 's' : ''} saved`;
  }

  // ── Render saved messages on load ────────────────────────
  function renderSavedMessages() {
    const el = document.getElementById('chat-messages');
    el.innerHTML = '';
    if (msgs.length === 0) {
      addBubble('assistant', 'Hello! I am your Rice Leaf Assistant. Your chat history is saved across all pages. Select language, then type or use mic!', false);
      return;
    }
    msgs.forEach(m => addBubble(m.role, m.content, false));
    el.scrollTop = el.scrollHeight;
  }

  // ── Add message bubble ───────────────────────────────────
  function addBubble(role, text, save = true) {
    if (save) {
      msgs.push({ role, content: text });
      saveHistory(msgs);
      updateMsgCount();
    }

    const el = document.getElementById('chat-messages');
    const d  = document.createElement('div');
    d.className = `chat-msg ${role === 'user' ? 'user' : 'bot'}`;

    const av = document.createElement('div');
    av.className = `chat-av ${role === 'user' ? 'user' : 'bot'}`;
    av.textContent = role === 'user' ? '👤' : '🌾';

    const b = document.createElement('div');
    b.className = 'chat-bubble';
    b.innerHTML = text.replace(/\n/g, '<br>').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    d.appendChild(av);
    d.appendChild(b);
    el.appendChild(d);
    el.scrollTop = el.scrollHeight;
  }

  function showTypingIndicator() {
    const el = document.getElementById('chat-messages');
    const d  = document.createElement('div');
    d.className = 'chat-msg bot'; d.id = 'chat-typing';
    const av = document.createElement('div');
    av.className = 'chat-av bot'; av.textContent = '🌾';
    const b = document.createElement('div');
    b.className = 'chat-typing';
    b.innerHTML = '<div class="chat-dot"></div><div class="chat-dot"></div><div class="chat-dot"></div>';
    d.appendChild(av); d.appendChild(b);
    el.appendChild(d); el.scrollTop = el.scrollHeight;
  }

  // ── Clear chat history ───────────────────────────────────
  window.chatClearHistory = function () {
    if (!confirm('Clear all chat history?')) return;
    msgs = [];
    saveHistory(msgs);
    updateMsgCount();
    document.getElementById('chat-messages').innerHTML = '';
    addBubble('assistant', 'Chat cleared! How can I help you?', false);
  };

  // ── Send message ─────────────────────────────────────────
  window.chatSend = async function () {
    const input = document.getElementById('chat-user-input');
    const text  = input.value.trim();
    if (!text) return;
    input.value = '';
    addBubble('user', text);
    showTypingIndicator();
    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: msgs.slice(-20),  // send last 20 for context
          detectedDisease: window.detectedDisease || '',
          language: currentLang.name
        })
      });
      const data = await res.json();
      const typing = document.getElementById('chat-typing');
      if (typing) typing.remove();
      addBubble('assistant', data.reply);
      chatSpeak(data.reply);
    } catch (e) {
      const typing = document.getElementById('chat-typing');
      if (typing) typing.remove();
      addBubble('assistant', 'Connection error. Please try again.');
    }
  };

  window.chatQuickAsk = function (q) {
    document.getElementById('chat-user-input').value = q;
    chatSend();
  };

  document.getElementById('chat-user-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') chatSend();
  });

  // ── Toggle chat open/close ────────────────────────────────
  let isOpen = false;

  window.chatToggle = function () {
    if (isDragging) return;
    isOpen = !isOpen;
    document.getElementById('chat-panel').classList.toggle('open', isOpen);
    document.getElementById('float-btn').classList.toggle('open', isOpen);
    document.getElementById('btn-icon').textContent = isOpen ? '✕' : '🌾';
    document.getElementById('chat-badge').style.display = 'none';
    if (isOpen) {
      positionPanel();
      document.getElementById('chat-user-input').focus();
    }
  };

  // ── Position panel relative to button ────────────────────
  function positionPanel() {
    const btn   = document.getElementById('float-btn');
    const panel = document.getElementById('chat-panel');
    const btnRect = btn.getBoundingClientRect();
    const pw = 340, ph = 500;

    let left = btnRect.left - pw + btnRect.width;
    let top  = btnRect.top  - ph - 10;

    // Keep inside viewport
    if (left < 8) left = 8;
    if (top  < 8) top  = 8;
    if (left + pw > window.innerWidth  - 8) left = window.innerWidth  - pw - 8;
    if (top  + ph > window.innerHeight - 8) top  = window.innerHeight - ph - 8;

    panel.style.left = left + 'px';
    panel.style.top  = top  + 'px';
    panel.style.bottom = 'auto';
    panel.style.right  = 'auto';
  }

  // ── Draggable button ─────────────────────────────────────
  let isDragging  = false;
  let dragStartX  = 0;
  let dragStartY  = 0;
  let btnStartX   = 0;
  let btnStartY   = 0;
  let hasMoved    = false;

  const floatBtn  = document.getElementById('float-btn');
  const chatWrap  = document.getElementById('chat-wrapper');

  // Load saved position
  const savedPos = JSON.parse(localStorage.getItem('agri_chat_pos') || 'null');
  if (savedPos) {
    chatWrap.style.position = 'fixed';
    chatWrap.style.right    = 'auto';
    chatWrap.style.bottom   = 'auto';
    chatWrap.style.left     = savedPos.left + 'px';
    chatWrap.style.top      = savedPos.top  + 'px';
  }

  function onDragStart(e) {
    isDragging = true;
    hasMoved   = false;
    floatBtn.classList.add('dragging');

    const touch = e.touches ? e.touches[0] : e;
    dragStartX  = touch.clientX;
    dragStartY  = touch.clientY;

    const rect  = chatWrap.getBoundingClientRect();
    btnStartX   = rect.left;
    btnStartY   = rect.top;

    // Convert to fixed position if not already
    chatWrap.style.right  = 'auto';
    chatWrap.style.bottom = 'auto';
    chatWrap.style.left   = btnStartX + 'px';
    chatWrap.style.top    = btnStartY + 'px';

    e.preventDefault();
  }

  function onDragMove(e) {
    if (!isDragging) return;
    const touch = e.touches ? e.touches[0] : e;
    const dx    = touch.clientX - dragStartX;
    const dy    = touch.clientY - dragStartY;

    if (Math.abs(dx) > 3 || Math.abs(dy) > 3) hasMoved = true;

    let newLeft = btnStartX + dx;
    let newTop  = btnStartY + dy;

    // Keep button inside viewport
    newLeft = Math.max(8, Math.min(newLeft, window.innerWidth  - 64));
    newTop  = Math.max(8, Math.min(newTop,  window.innerHeight - 64));

    chatWrap.style.left = newLeft + 'px';
    chatWrap.style.top  = newTop  + 'px';

    if (isOpen) positionPanel();
    e.preventDefault();
  }

  function onDragEnd(e) {
    if (!isDragging) return;
    isDragging = false;
    floatBtn.classList.remove('dragging');

    // Save position
    const rect = chatWrap.getBoundingClientRect();
    localStorage.setItem('agri_chat_pos', JSON.stringify({
      left: rect.left,
      top:  rect.top
    }));
  }

  // Mouse events
  floatBtn.addEventListener('mousedown',  onDragStart);
  document.addEventListener('mousemove',  onDragMove);
  document.addEventListener('mouseup',    onDragEnd);

  // Touch events
  floatBtn.addEventListener('touchstart', onDragStart, { passive: false });
  document.addEventListener('touchmove',  onDragMove,  { passive: false });
  document.addEventListener('touchend',   onDragEnd);

  // ── Voice ────────────────────────────────────────────────
  let autoSpeak   = false;
  let recognition = null;
  let isListening = false;
  const synth     = window.speechSynthesis;

  window.chatToggleSpeak = function () {
    autoSpeak = !autoSpeak;
    const btn = document.getElementById('voice-toggle');
    btn.classList.toggle('active', autoSpeak);
    btn.textContent = autoSpeak ? '🔊' : '🔇';
    if (!autoSpeak) chatStopSpeaking();
  };

  window.chatStopSpeaking = function () {
    synth.cancel();
    document.getElementById('speaking-bar').classList.remove('show');
  };

  function chatSpeak(text) {
    if (!autoSpeak || !synth) return;
    chatStopSpeaking();
    const utt = new SpeechSynthesisUtterance(text.replace(/[*#]/g, '').substring(0, 400));
    utt.lang  = currentLang.code;
    utt.rate  = 0.95;
    utt.onstart = () => document.getElementById('speaking-bar').classList.add('show');
    utt.onend   = () => document.getElementById('speaking-bar').classList.remove('show');
    utt.onerror = () => document.getElementById('speaking-bar').classList.remove('show');
    synth.speak(utt);
  }

  window.chatToggleMic = function () {
    if (isListening) { stopMicChat(); return; }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { alert('Use Google Chrome for voice support!'); return; }
    recognition = new SR();
    recognition.continuous    = false;
    recognition.interimResults = true;
    recognition.lang          = currentLang.code;
    recognition.onresult = e => {
      const t = Array.from(e.results).map(x => x[0].transcript).join('');
      document.getElementById('chat-user-input').value = t;
      if (e.results[e.results.length - 1].isFinal) { stopMicChat(); chatSend(); }
    };
    recognition.onend   = stopMicChat;
    recognition.onerror = stopMicChat;
    isListening = true;
    document.getElementById('chat-mic-btn').classList.add('listening');
    document.getElementById('chat-mic-btn').textContent = '🔴';
    document.getElementById('chat-user-input').placeholder = 'Listening in ' + currentLang.name + '...';
    recognition.start();
  };

  function stopMicChat() {
    isListening = false;
    document.getElementById('chat-mic-btn').classList.remove('listening');
    document.getElementById('chat-mic-btn').textContent = '🎤';
    document.getElementById('chat-user-input').placeholder = 'Type or press 🎤 to speak...';
    try { recognition.stop(); } catch(e) {}
  }

  // ── Init ─────────────────────────────────────────────────
  renderSavedMessages();
  updateMsgCount();

})();