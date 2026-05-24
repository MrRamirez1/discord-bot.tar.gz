let currentUser = null;
let currentPage = 'home';
let selectedBetType = 'color';
let selectedBetValue = null;

// ===== NAVIGATION =====
function navigate(page) {
  if ((page === 'slots' || page === 'roulette' || page === 'history') && !currentUser) {
    showAuth('login');
    return;
  }

  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));

  const pageEl = document.getElementById('page-' + page);
  if (pageEl) {
    pageEl.classList.add('active');
    pageEl.classList.add('fade-in');
  }

  const navLink = document.querySelector(`.nav-link[data-page="${page}"]`);
  if (navLink) navLink.classList.add('active');

  currentPage = page;

  if (page === 'history' && currentUser) {
    loadHistory();
  }

  if (page === 'roulette') {
    switchBetType('color');
  }
}

// ===== AUTH =====
function showAuth(type) {
  hideAuth();
  document.getElementById(type + '-overlay').classList.add('active');
}

function hideAuth() {
  document.querySelectorAll('.auth-overlay').forEach(o => o.classList.remove('active'));
  document.querySelectorAll('.auth-error').forEach(e => { e.style.display = 'none'; e.textContent = ''; });
}

function showAuthError(formType, msg) {
  const el = document.getElementById(formType + '-error');
  el.textContent = msg;
  el.style.display = 'block';
}

async function handleLogin(e) {
  e.preventDefault();
  const username = document.getElementById('login-username').value.trim();
  const password = document.getElementById('login-password').value;

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    currentUser = data.user;
    updateUI();
    hideAuth();
    showToast('Добро пожаловать, ' + currentUser.username + '!', 'success');
  } catch (err) {
    showAuthError('login', err.message);
  }
}

async function handleRegister(e) {
  e.preventDefault();
  const username = document.getElementById('register-username').value.trim();
  const email = document.getElementById('register-email').value.trim();
  const password = document.getElementById('register-password').value;

  try {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    currentUser = data.user;
    updateUI();
    hideAuth();
    showToast('Аккаунт создан! Ваш баланс: 10 000 ₽', 'success');
  } catch (err) {
    showAuthError('register', err.message);
  }
}

async function logout() {
  await fetch('/api/auth/logout', { method: 'POST' });
  currentUser = null;
  updateUI();
  navigate('home');
  showToast('Вы вышли из аккаунта', 'success');
}

async function checkAuth() {
  try {
    const res = await fetch('/api/user/me');
    if (res.ok) {
      const data = await res.json();
      currentUser = data.user;
      updateUI();
    }
  } catch (err) {
    // Not logged in
  }
}

function updateUI() {
  const loggedIn = !!currentUser;
  document.getElementById('btn-login').style.display = loggedIn ? 'none' : '';
  document.getElementById('btn-register').style.display = loggedIn ? 'none' : '';
  document.getElementById('btn-logout').style.display = loggedIn ? '' : 'none';
  document.getElementById('balance-display').style.display = loggedIn ? '' : 'none';
  document.getElementById('username-display').style.display = loggedIn ? '' : 'none';

  if (loggedIn) {
    document.getElementById('user-balance').textContent = formatNumber(currentUser.balance);
    document.getElementById('username-display').textContent = currentUser.username;
  }
}

function updateBalance(newBalance) {
  currentUser.balance = newBalance;
  document.getElementById('user-balance').textContent = formatNumber(newBalance);
}

function formatNumber(n) {
  return new Intl.NumberFormat('ru-RU').format(Math.round(n * 100) / 100);
}

// ===== TOAST =====
function showToast(msg, type) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = 'toast ' + type;
  toast.textContent = msg;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// ===== SLOTS =====
const SYMBOLS = ['🍒', '🍋', '🍊', '🍇', '🔔', '⭐', '💎', '7️⃣'];

function setSlotBet(amount) {
  document.getElementById('slot-bet').value = amount;
}

async function playSlotsGame() {
  if (!currentUser) { showAuth('login'); return; }

  const bet = parseFloat(document.getElementById('slot-bet').value);
  if (!bet || bet <= 0) { showToast('Введите ставку', 'error'); return; }
  if (bet > currentUser.balance) { showToast('Недостаточно средств', 'error'); return; }

  const spinBtn = document.getElementById('btn-spin');
  spinBtn.disabled = true;
  spinBtn.textContent = '⏳';

  // Animate spinning
  const reelsContainer = document.getElementById('slot-reels');
  reelsContainer.classList.add('spinning');

  const spinInterval = setInterval(() => {
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 3; j++) {
        document.getElementById('s' + i + j).textContent = SYMBOLS[Math.floor(Math.random() * SYMBOLS.length)];
      }
    }
  }, 80);

  try {
    const res = await fetch('/api/games/slots', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bet })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);

    // Stop spinning and show result
    setTimeout(() => {
      clearInterval(spinInterval);
      reelsContainer.classList.remove('spinning');

      for (let i = 0; i < 3; i++) {
        for (let j = 0; j < 3; j++) {
          document.getElementById('s' + i + j).textContent = data.reels[i][j];
        }
      }

      updateBalance(data.balance);

      const resultEl = document.getElementById('slot-result');
      if (data.isWin) {
        resultEl.className = 'slot-result win';
        resultEl.textContent = '🎉 Вы выиграли ' + formatNumber(data.win) + ' ₽!';
        reelsContainer.classList.add('win-pulse');
        setTimeout(() => reelsContainer.classList.remove('win-pulse'), 3000);
      } else {
        resultEl.className = 'slot-result lose';
        resultEl.textContent = '😔 Не повезло. Попробуйте ещё!';
      }

      spinBtn.disabled = false;
      spinBtn.textContent = 'КРУТИТЬ';
    }, 1500);
  } catch (err) {
    clearInterval(spinInterval);
    reelsContainer.classList.remove('spinning');
    showToast(err.message, 'error');
    spinBtn.disabled = false;
    spinBtn.textContent = 'КРУТИТЬ';
  }
}

// ===== ROULETTE =====
const RED_NUMBERS = [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36];

function setRouletteBet(amount) {
  document.getElementById('roulette-bet').value = amount;
}

function switchBetType(type) {
  selectedBetType = type;
  selectedBetValue = null;

  document.querySelectorAll('.bet-type-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.bet-type-tab').forEach(t => {
    if (t.textContent.toLowerCase().includes(getBetTypeLabel(type).toLowerCase())) {
      t.classList.add('active');
    }
  });
  // Fix: use onclick attribute match
  document.querySelectorAll('.bet-type-tab').forEach(t => {
    const onclick = t.getAttribute('onclick');
    if (onclick && onclick.includes("'" + type + "'")) {
      t.classList.add('active');
    } else {
      t.classList.remove('active');
    }
  });

  renderBetOptions(type);
}

function getBetTypeLabel(type) {
  const labels = { color: 'Цвет', number: 'Число', even_odd: 'Чёт/Нечёт', half: 'Половина', dozen: 'Дюжина' };
  return labels[type] || type;
}

function renderBetOptions(type) {
  const container = document.getElementById('bet-options');
  container.innerHTML = '';

  switch (type) {
    case 'color':
      container.innerHTML = `
        <button class="bet-option red-opt" onclick="selectBetValue('red', this)">🔴 Красное (x2)</button>
        <button class="bet-option black-opt" onclick="selectBetValue('black', this)">⚫ Чёрное (x2)</button>
        <button class="bet-option green-opt" onclick="selectBetValue('green', this)">🟢 Зелёное (x35)</button>
      `;
      break;
    case 'number':
      let html = '<div class="number-grid">';
      html += '<div class="number-cell n-green" onclick="selectNumberBet(0, this)">0</div>';
      for (let i = 1; i <= 36; i++) {
        const isRed = RED_NUMBERS.includes(i);
        html += `<div class="number-cell ${isRed ? 'n-red' : 'n-black'}" onclick="selectNumberBet(${i}, this)">${i}</div>`;
      }
      html += '</div>';
      container.innerHTML = html;
      break;
    case 'even_odd':
      container.innerHTML = `
        <button class="bet-option" onclick="selectBetValue('even', this)">Чётное (x2)</button>
        <button class="bet-option" onclick="selectBetValue('odd', this)">Нечётное (x2)</button>
      `;
      break;
    case 'half':
      container.innerHTML = `
        <button class="bet-option" onclick="selectBetValue('1-18', this)">1-18 (x2)</button>
        <button class="bet-option" onclick="selectBetValue('19-36', this)">19-36 (x2)</button>
      `;
      break;
    case 'dozen':
      container.innerHTML = `
        <button class="bet-option" onclick="selectBetValue('1', this)">1-12 (x3)</button>
        <button class="bet-option" onclick="selectBetValue('2', this)">13-24 (x3)</button>
        <button class="bet-option" onclick="selectBetValue('3', this)">25-36 (x3)</button>
      `;
      break;
  }
}

function selectBetValue(value, el) {
  selectedBetValue = value;
  document.querySelectorAll('#bet-options .bet-option').forEach(o => o.classList.remove('selected'));
  el.classList.add('selected');
}

function selectNumberBet(num, el) {
  selectedBetValue = num.toString();
  selectedBetType = 'number';
  document.querySelectorAll('.number-cell').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

async function playRouletteGame() {
  if (!currentUser) { showAuth('login'); return; }
  if (selectedBetValue === null) { showToast('Выберите ставку', 'error'); return; }

  const bet = parseFloat(document.getElementById('roulette-bet').value);
  if (!bet || bet <= 0) { showToast('Введите ставку', 'error'); return; }
  if (bet > currentUser.balance) { showToast('Недостаточно средств', 'error'); return; }

  const spinBtn = document.getElementById('btn-roulette-spin');
  spinBtn.disabled = true;
  spinBtn.textContent = '⏳';

  const numDisplay = document.getElementById('roulette-number');

  // Animate
  let count = 0;
  const spinInterval = setInterval(() => {
    const rn = Math.floor(Math.random() * 37);
    numDisplay.textContent = rn;
    numDisplay.className = 'roulette-number ' + (rn === 0 ? 'green-num' : RED_NUMBERS.includes(rn) ? 'red-num' : 'black-num');
    count++;
  }, 80);

  try {
    const res = await fetch('/api/games/roulette', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bet, betType: selectedBetType, betValue: selectedBetValue })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);

    setTimeout(() => {
      clearInterval(spinInterval);

      numDisplay.textContent = data.winningNumber;
      numDisplay.className = 'roulette-number ' +
        (data.winningColor === 'green' ? 'green-num' : data.winningColor === 'red' ? 'red-num' : 'black-num');

      updateBalance(data.balance);

      const resultEl = document.getElementById('roulette-result');
      if (data.isWin) {
        resultEl.className = 'roulette-result-msg win';
        resultEl.textContent = '🎉 Выпало ' + data.winningNumber + ' (' + translateColor(data.winningColor) + '). Вы выиграли ' + formatNumber(data.win) + ' ₽!';
        numDisplay.classList.add('win-pulse');
        setTimeout(() => numDisplay.classList.remove('win-pulse'), 3000);
      } else {
        resultEl.className = 'roulette-result-msg lose';
        resultEl.textContent = '😔 Выпало ' + data.winningNumber + ' (' + translateColor(data.winningColor) + '). Не повезло!';
      }

      spinBtn.disabled = false;
      spinBtn.textContent = 'КРУТИТЬ';
    }, 2000);
  } catch (err) {
    clearInterval(spinInterval);
    showToast(err.message, 'error');
    spinBtn.disabled = false;
    spinBtn.textContent = 'КРУТИТЬ';
  }
}

function translateColor(color) {
  const colors = { red: 'красное', black: 'чёрное', green: 'зелёное' };
  return colors[color] || color;
}

// ===== HISTORY =====
async function loadHistory() {
  if (!currentUser) return;

  try {
    const res = await fetch('/api/user/history');
    if (!res.ok) return;
    const data = await res.json();

    const tbody = document.getElementById('history-tbody');
    if (data.history.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: var(--text-secondary); padding: 2rem;">Пока нет игр</td></tr>';
      return;
    }

    tbody.innerHTML = data.history.map(h => {
      const gameNames = { slots: '🎰 Слоты', roulette: '🎡 Рулетка' };
      const isWin = parseFloat(h.win_amount) > 0;
      const date = new Date(h.created_at).toLocaleString('ru-RU');
      return `<tr>
        <td>${gameNames[h.game] || h.game}</td>
        <td>${formatNumber(h.bet_amount)} ₽</td>
        <td class="${isWin ? 'amount-win' : 'amount-loss'}">${isWin ? '+' : ''}${formatNumber(h.win_amount)} ₽</td>
        <td>${date}</td>
      </tr>`;
    }).join('');
  } catch (err) {
    console.error('History error:', err);
  }
}

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
  checkAuth();
  switchBetType('color');
});
