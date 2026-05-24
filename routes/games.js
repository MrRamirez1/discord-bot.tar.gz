const express = require('express');
const pool = require('../db/pool');
const { authenticateToken } = require('../middleware/auth');

const router = express.Router();

const SLOT_SYMBOLS = ['🍒', '🍋', '🍊', '🍇', '🔔', '⭐', '💎', '7️⃣'];
const SLOT_PAYOUTS = {
  '🍒': 2,
  '🍋': 3,
  '🍊': 4,
  '🍇': 5,
  '🔔': 8,
  '⭐': 10,
  '💎': 15,
  '7️⃣': 25
};

function spinReels() {
  const reels = [];
  for (let i = 0; i < 3; i++) {
    const row = [];
    for (let j = 0; j < 3; j++) {
      row.push(SLOT_SYMBOLS[Math.floor(Math.random() * SLOT_SYMBOLS.length)]);
    }
    reels.push(row);
  }
  return reels;
}

function calculateSlotWin(reels, bet) {
  const middleRow = [reels[0][1], reels[1][1], reels[2][1]];

  if (middleRow[0] === middleRow[1] && middleRow[1] === middleRow[2]) {
    return bet * SLOT_PAYOUTS[middleRow[0]];
  }

  if (middleRow[0] === middleRow[1] || middleRow[1] === middleRow[2]) {
    return bet * 1.5;
  }

  return 0;
}

router.post('/slots', authenticateToken, async (req, res) => {
  const { bet } = req.body;
  const userId = req.user.id;

  if (!bet || bet <= 0) {
    return res.status(400).json({ error: 'Неверная ставка' });
  }

  const client = await pool.connect();
  try {
    await client.query('BEGIN');

    const userResult = await client.query(
      'SELECT balance FROM users WHERE id = $1 FOR UPDATE',
      [userId]
    );

    const balance = parseFloat(userResult.rows[0].balance);
    if (bet > balance) {
      await client.query('ROLLBACK');
      return res.status(400).json({ error: 'Недостаточно средств' });
    }

    const reels = spinReels();
    const winAmount = calculateSlotWin(reels, bet);
    const newBalance = balance - bet + winAmount;

    await client.query(
      'UPDATE users SET balance = $1, updated_at = NOW() WHERE id = $2',
      [newBalance, userId]
    );

    await client.query(
      'INSERT INTO transactions (user_id, type, game, amount, balance_before, balance_after, details) VALUES ($1, $2, $3, $4, $5, $6, $7)',
      [userId, winAmount > 0 ? 'win' : 'loss', 'slots', winAmount > 0 ? winAmount : -bet, balance, newBalance, JSON.stringify({ reels })]
    );

    await client.query(
      'INSERT INTO game_history (user_id, game, bet_amount, win_amount, result) VALUES ($1, $2, $3, $4, $5)',
      [userId, 'slots', bet, winAmount, JSON.stringify({ reels, middleRow: [reels[0][1], reels[1][1], reels[2][1]] })]
    );

    await client.query('COMMIT');

    res.json({
      reels,
      bet,
      win: winAmount,
      balance: newBalance,
      isWin: winAmount > 0
    });
  } catch (err) {
    await client.query('ROLLBACK');
    console.error('Slots error:', err);
    res.status(500).json({ error: 'Ошибка сервера' });
  } finally {
    client.release();
  }
});

const ROULETTE_NUMBERS = {
  red: [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36],
  black: [2, 4, 6, 8, 10, 11, 13, 15, 17, 20, 22, 24, 26, 28, 29, 31, 33, 35],
  green: [0]
};

function getNumberColor(num) {
  if (num === 0) return 'green';
  if (ROULETTE_NUMBERS.red.includes(num)) return 'red';
  return 'black';
}

router.post('/roulette', authenticateToken, async (req, res) => {
  const { bet, betType, betValue } = req.body;
  const userId = req.user.id;

  if (!bet || bet <= 0 || !betType) {
    return res.status(400).json({ error: 'Неверная ставка' });
  }

  const validBetTypes = ['color', 'number', 'even_odd', 'half', 'dozen', 'column'];
  if (!validBetTypes.includes(betType)) {
    return res.status(400).json({ error: 'Неверный тип ставки' });
  }

  const client = await pool.connect();
  try {
    await client.query('BEGIN');

    const userResult = await client.query(
      'SELECT balance FROM users WHERE id = $1 FOR UPDATE',
      [userId]
    );

    const balance = parseFloat(userResult.rows[0].balance);
    if (bet > balance) {
      await client.query('ROLLBACK');
      return res.status(400).json({ error: 'Недостаточно средств' });
    }

    const winningNumber = Math.floor(Math.random() * 37);
    const winningColor = getNumberColor(winningNumber);

    let winAmount = 0;
    let isWin = false;

    switch (betType) {
      case 'color':
        if (betValue === winningColor) {
          winAmount = betValue === 'green' ? bet * 35 : bet * 2;
          isWin = true;
        }
        break;
      case 'number':
        if (parseInt(betValue) === winningNumber) {
          winAmount = bet * 35;
          isWin = true;
        }
        break;
      case 'even_odd':
        if (winningNumber !== 0) {
          const isEven = winningNumber % 2 === 0;
          if ((betValue === 'even' && isEven) || (betValue === 'odd' && !isEven)) {
            winAmount = bet * 2;
            isWin = true;
          }
        }
        break;
      case 'half':
        if (winningNumber !== 0) {
          if ((betValue === '1-18' && winningNumber <= 18) || (betValue === '19-36' && winningNumber >= 19)) {
            winAmount = bet * 2;
            isWin = true;
          }
        }
        break;
      case 'dozen':
        if (winningNumber !== 0) {
          const dozen = Math.ceil(winningNumber / 12);
          if (parseInt(betValue) === dozen) {
            winAmount = bet * 3;
            isWin = true;
          }
        }
        break;
      case 'column': {
        if (winningNumber !== 0) {
          const col = winningNumber % 3 === 0 ? 3 : winningNumber % 3;
          if (parseInt(betValue) === col) {
            winAmount = bet * 3;
            isWin = true;
          }
        }
        break;
      }
    }

    const newBalance = balance - bet + winAmount;

    await client.query(
      'UPDATE users SET balance = $1, updated_at = NOW() WHERE id = $2',
      [newBalance, userId]
    );

    await client.query(
      'INSERT INTO transactions (user_id, type, game, amount, balance_before, balance_after, details) VALUES ($1, $2, $3, $4, $5, $6, $7)',
      [userId, isWin ? 'win' : 'loss', 'roulette', isWin ? winAmount : -bet, balance, newBalance, JSON.stringify({ winningNumber, winningColor, betType, betValue })]
    );

    await client.query(
      'INSERT INTO game_history (user_id, game, bet_amount, win_amount, result) VALUES ($1, $2, $3, $4, $5)',
      [userId, 'roulette', bet, winAmount, JSON.stringify({ winningNumber, winningColor, betType, betValue })]
    );

    await client.query('COMMIT');

    res.json({
      winningNumber,
      winningColor,
      bet,
      betType,
      betValue,
      win: winAmount,
      balance: newBalance,
      isWin
    });
  } catch (err) {
    await client.query('ROLLBACK');
    console.error('Roulette error:', err);
    res.status(500).json({ error: 'Ошибка сервера' });
  } finally {
    client.release();
  }
});

module.exports = router;
