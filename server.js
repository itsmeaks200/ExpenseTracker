const express = require('express');
const cors = require('cors');
const sqlite3 = require('sqlite3').verbose();
const path = require('path');

const app = express();
const PORT = 3001;

app.use(cors());
app.use(express.json());
app.use(express.static('public'));

const db = new sqlite3.Database('budgeting.db');

const DEFAULT_USER_ID = 1;

function dbAll(query, params = []) {
  return new Promise((resolve, reject) => {
    db.all(query, params, (err, rows) => {
      if (err) reject(err);
      else resolve(rows);
    });
  });
}

function dbGet(query, params = []) {
  return new Promise((resolve, reject) => {
    db.get(query, params, (err, row) => {
      if (err) reject(err);
      else resolve(row);
    });
  });
}

function dbRun(query, params = []) {
  return new Promise((resolve, reject) => {
    db.run(query, params, function(err) {
      if (err) reject(err);
      else resolve({ lastID: this.lastID, changes: this.changes });
    });
  });
}

app.get('/api/dashboard', async (req, res) => {
  try {
    const today = new Date();
    const year = today.getFullYear();
    const month = today.getMonth() + 1;

    const accounts = await dbAll('SELECT * FROM accounts WHERE user_id = ?', [DEFAULT_USER_ID]);
    const totalBalance = accounts.reduce((sum, acc) => sum + acc.balance, 0);

    const monthlySummary = await dbAll(`
      SELECT txn_type, SUM(amount) as total
      FROM transactions
      WHERE user_id = ? AND strftime('%Y', txn_date) = ? AND strftime('%m', txn_date) = ?
      GROUP BY txn_type
    `, [DEFAULT_USER_ID, year.toString(), month.toString().padStart(2, '0')]);

    let monthlyIncome = 0;
    let monthlyExpense = 0;

    monthlySummary.forEach(row => {
      if (row.txn_type === 'income') monthlyIncome = row.total;
      if (row.txn_type === 'expense') monthlyExpense = row.total;
    });

    const spendingByCategory = await dbAll(`
      SELECT c.name, SUM(t.amount) as total
      FROM transactions t
      JOIN categories c ON t.category_id = c.category_id
      WHERE t.user_id = ? AND t.txn_type = 'expense'
        AND strftime('%Y-%m', t.txn_date) = ?
      GROUP BY c.category_id, c.name
      ORDER BY total DESC
    `, [DEFAULT_USER_ID, `${year}-${month.toString().padStart(2, '0')}`]);

    res.json({
      totalBalance,
      monthlyIncome,
      monthlyExpense,
      net: monthlyIncome - monthlyExpense,
      accounts,
      spendingByCategory
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/transactions', async (req, res) => {
  try {
    const { type, limit = 50 } = req.query;
    
    let query = `
      SELECT t.*, 
             a.name as account_name,
             c.name as category_name,
             m.name as merchant_name
      FROM transactions t
      LEFT JOIN accounts a ON t.account_id = a.account_id
      LEFT JOIN categories c ON t.category_id = c.category_id
      LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
      WHERE t.user_id = ?
    `;
    
    const params = [DEFAULT_USER_ID];
    
    if (type && type !== 'all') {
      query += ' AND t.txn_type = ?';
      params.push(type);
    }
    
    query += ' ORDER BY t.txn_date DESC, t.transaction_id DESC LIMIT ?';
    params.push(parseInt(limit));
    
    const transactions = await dbAll(query, params);
    
    for (let txn of transactions) {
      const tags = await dbAll(`
        SELECT t.* FROM tags t
        JOIN transaction_tags tt ON t.tag_id = tt.tag_id
        WHERE tt.transaction_id = ?
      `, [txn.transaction_id]);
      txn.tags = tags;
    }
    
    res.json(transactions);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/transactions', async (req, res) => {
  try {
    const { account_id, txn_type, amount, txn_date, category_id, merchant_id, description, notes, tag_ids } = req.body;
    
    const result = await dbRun(`
      INSERT INTO transactions (user_id, account_id, txn_type, amount, txn_date, category_id, merchant_id, description, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `, [DEFAULT_USER_ID, account_id, txn_type, amount, txn_date, category_id || null, merchant_id || null, description || null, notes || null]);
    
    const transactionId = result.lastID;
    
    if (tag_ids && Array.isArray(tag_ids)) {
      for (const tagId of tag_ids) {
        await dbRun('INSERT INTO transaction_tags (transaction_id, tag_id) VALUES (?, ?)', [transactionId, tagId]);
      }
    }
    
    const multiplier = txn_type === 'expense' ? -1 : 1;
    await dbRun('UPDATE accounts SET balance = balance + ? WHERE account_id = ?', [amount * multiplier, account_id]);
    
    res.json({ transaction_id: transactionId, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/transactions/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const txn = await dbGet('SELECT * FROM transactions WHERE transaction_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!txn) {
      return res.status(404).json({ error: 'Transaction not found' });
    }
    
    const multiplier = txn.txn_type === 'expense' ? 1 : -1;
    await dbRun('UPDATE accounts SET balance = balance + ? WHERE account_id = ?', [txn.amount * multiplier, txn.account_id]);
    
    await dbRun('DELETE FROM transactions WHERE transaction_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/accounts', async (req, res) => {
  try {
    const accounts = await dbAll('SELECT * FROM accounts WHERE user_id = ?', [DEFAULT_USER_ID]);
    res.json(accounts);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/accounts', async (req, res) => {
  try {
    const { name, type, balance, currency } = req.body;
    
    const result = await dbRun(`
      INSERT INTO accounts (user_id, name, type, balance, currency)
      VALUES (?, ?, ?, ?, ?)
    `, [DEFAULT_USER_ID, name, type, balance || 0, currency || 'INR']);
    
    res.json({ account_id: result.lastID, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/accounts/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const account = await dbGet('SELECT * FROM accounts WHERE account_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!account) {
      return res.status(404).json({ error: 'Account not found' });
    }
    
    const txnCount = await dbGet('SELECT COUNT(*) as count FROM transactions WHERE account_id = ?', [id]);
    
    if (txnCount.count > 0) {
      return res.status(400).json({ error: 'Cannot delete account with existing transactions' });
    }
    
    await dbRun('DELETE FROM accounts WHERE account_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/categories', async (req, res) => {
  try {
    const { kind } = req.query;
    let query = 'SELECT * FROM categories WHERE user_id = ?';
    const params = [DEFAULT_USER_ID];
    
    if (kind) {
      query += ' AND kind = ?';
      params.push(kind);
    }
    
    query += ' ORDER BY name';
    const categories = await dbAll(query, params);
    res.json(categories);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/categories', async (req, res) => {
  try {
    const { name, kind } = req.body;
    
    const result = await dbRun(`
      INSERT INTO categories (user_id, name, kind)
      VALUES (?, ?, ?)
    `, [DEFAULT_USER_ID, name, kind]);
    
    res.json({ category_id: result.lastID, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/categories/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const category = await dbGet('SELECT * FROM categories WHERE category_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!category) {
      return res.status(404).json({ error: 'Category not found' });
    }
    
    const txnCount = await dbGet('SELECT COUNT(*) as count FROM transactions WHERE category_id = ?', [id]);
    
    if (txnCount.count > 0) {
      return res.status(400).json({ error: 'Cannot delete category with existing transactions' });
    }
    
    await dbRun('DELETE FROM categories WHERE category_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/merchants', async (req, res) => {
  try {
    const merchants = await dbAll('SELECT * FROM merchants WHERE user_id = ? ORDER BY name', [DEFAULT_USER_ID]);
    res.json(merchants);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/analytics', async (req, res) => {
  try {
    const { start_date, end_date } = req.query;
    
    const transactions = await dbAll(`
      SELECT t.*, 
             c.name as category_name,
             m.name as merchant_name
      FROM transactions t
      LEFT JOIN categories c ON t.category_id = c.category_id
      LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
      WHERE t.user_id = ? AND t.txn_date BETWEEN ? AND ?
      ORDER BY t.txn_date DESC
    `, [DEFAULT_USER_ID, start_date, end_date]);
    
    let totalIncome = 0;
    let totalExpense = 0;
    const categorySpending = {};
    const merchantSpending = {};
    const dailySpending = {};
    
    transactions.forEach(txn => {
      if (txn.txn_type === 'income') {
        totalIncome += txn.amount;
      } else if (txn.txn_type === 'expense') {
        totalExpense += txn.amount;
        
        if (txn.category_name) {
          categorySpending[txn.category_name] = (categorySpending[txn.category_name] || 0) + txn.amount;
        }
        
        if (txn.merchant_name) {
          merchantSpending[txn.merchant_name] = (merchantSpending[txn.merchant_name] || 0) + txn.amount;
        }
        
        const date = txn.txn_date.split(' ')[0];
        dailySpending[date] = (dailySpending[date] || 0) + txn.amount;
      }
    });
    
    res.json({
      totalIncome,
      totalExpense,
      net: totalIncome - totalExpense,
      categorySpending: Object.entries(categorySpending).map(([name, amount]) => ({ name, amount })).sort((a, b) => b.amount - a.amount),
      merchantSpending: Object.entries(merchantSpending).map(([name, amount]) => ({ name, amount })).sort((a, b) => b.amount - a.amount).slice(0, 10),
      dailySpending: Object.entries(dailySpending).map(([date, amount]) => ({ date, amount })).sort((a, b) => a.date.localeCompare(b.date))
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/budgets', async (req, res) => {
  try {
    const { is_active } = req.query;
    let query = 'SELECT * FROM budgets WHERE user_id = ?';
    const params = [DEFAULT_USER_ID];
    
    if (is_active !== undefined) {
      query += ' AND is_active = ?';
      params.push(is_active === 'true' ? 1 : 0);
    }
    
    query += ' ORDER BY start_date DESC';
    const budgets = await dbAll(query, params);
    res.json(budgets);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/budgets/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const budget = await dbGet('SELECT * FROM budgets WHERE budget_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!budget) {
      return res.status(404).json({ error: 'Budget not found' });
    }
    
    const items = await dbAll(`
      SELECT bi.*, c.name as category_name, t.name as tag_name
      FROM budget_items bi
      LEFT JOIN categories c ON bi.category_id = c.category_id
      LEFT JOIN tags t ON bi.tag_id = t.tag_id
      WHERE bi.budget_id = ?
    `, [id]);
    
    const itemsWithSpending = await Promise.all(items.map(async (item) => {
      let spent = 0;
      
      if (item.category_id) {
        const result = await dbGet(`
          SELECT COALESCE(SUM(amount), 0) as spent
          FROM transactions
          WHERE user_id = ? AND category_id = ? 
          AND txn_type = 'expense'
          AND txn_date BETWEEN ? AND ?
        `, [DEFAULT_USER_ID, item.category_id, budget.start_date, budget.end_date || new Date().toISOString().split('T')[0]]);
        spent = result.spent;
      } else if (item.tag_id) {
        const result = await dbGet(`
          SELECT COALESCE(SUM(t.amount), 0) as spent
          FROM transactions t
          JOIN transaction_tags tt ON t.transaction_id = tt.transaction_id
          WHERE t.user_id = ? AND tt.tag_id = ? 
          AND t.txn_type = 'expense'
          AND t.txn_date BETWEEN ? AND ?
        `, [DEFAULT_USER_ID, item.tag_id, budget.start_date, budget.end_date || new Date().toISOString().split('T')[0]]);
        spent = result.spent;
      }
      
      return {
        ...item,
        spent,
        remaining: item.amount - spent,
        percentage: item.amount > 0 ? (spent / item.amount * 100) : 0
      };
    }));
    
    const totalBudgeted = items.reduce((sum, item) => sum + (item.amount || 0), 0);
    const totalSpent = itemsWithSpending.reduce((sum, item) => sum + (item.spent || 0), 0);
    
    res.json({
      budget,
      items: itemsWithSpending,
      total_budgeted: totalBudgeted,
      total_spent: totalSpent,
      total_remaining: totalBudgeted - totalSpent
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/budgets', async (req, res) => {
  try {
    const { name, period, start_date, end_date, amount, currency } = req.body;
    
    const result = await dbRun(`
      INSERT INTO budgets (user_id, name, period, start_date, end_date, amount, currency)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `, [DEFAULT_USER_ID, name, period, start_date, end_date || null, amount, currency || 'INR']);
    
    res.json({ budget_id: result.lastID, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.put('/api/budgets/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const { name, amount, is_active } = req.body;
    
    const updates = [];
    const params = [];
    
    if (name !== undefined) {
      updates.push('name = ?');
      params.push(name);
    }
    if (amount !== undefined) {
      updates.push('amount = ?');
      params.push(amount);
    }
    if (is_active !== undefined) {
      updates.push('is_active = ?');
      params.push(is_active ? 1 : 0);
    }
    
    if (updates.length > 0) {
      updates.push('updated_at = CURRENT_TIMESTAMP');
      params.push(id, DEFAULT_USER_ID);
      
      await dbRun(`UPDATE budgets SET ${updates.join(', ')} WHERE budget_id = ? AND user_id = ?`, params);
      res.json({ success: true });
    } else {
      res.status(400).json({ error: 'No fields to update' });
    }
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/budgets/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const budget = await dbGet('SELECT * FROM budgets WHERE budget_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!budget) {
      return res.status(404).json({ error: 'Budget not found' });
    }
    
    await dbRun('DELETE FROM budgets WHERE budget_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/budgets/:id/items', async (req, res) => {
  try {
    const { id } = req.params;
    const { category_id, tag_id, amount } = req.body;
    
    const result = await dbRun(`
      INSERT INTO budget_items (budget_id, category_id, tag_id, amount)
      VALUES (?, ?, ?, ?)
    `, [id, category_id || null, tag_id || null, amount]);
    
    res.json({ budget_item_id: result.lastID, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/budget-items/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    await dbRun('DELETE FROM budget_items WHERE budget_item_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/api/tags', async (req, res) => {
  try {
    const tags = await dbAll('SELECT * FROM tags WHERE user_id = ? ORDER BY name', [DEFAULT_USER_ID]);
    res.json(tags);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/api/tags', async (req, res) => {
  try {
    const { name } = req.body;
    
    const result = await dbRun(`
      INSERT INTO tags (user_id, name)
      VALUES (?, ?)
    `, [DEFAULT_USER_ID, name]);
    
    res.json({ tag_id: result.lastID, success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.delete('/api/tags/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const tag = await dbGet('SELECT * FROM tags WHERE tag_id = ? AND user_id = ?', [id, DEFAULT_USER_ID]);
    
    if (!tag) {
      return res.status(404).json({ error: 'Tag not found' });
    }
    
    const txnCount = await dbGet('SELECT COUNT(*) as count FROM transaction_tags WHERE tag_id = ?', [id]);
    
    if (txnCount.count > 0) {
      return res.status(400).json({ error: 'Cannot delete tag with existing transactions' });
    }
    
    await dbRun('DELETE FROM tags WHERE tag_id = ?', [id]);
    
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
