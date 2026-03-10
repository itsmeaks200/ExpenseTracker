import sqlite3
from contextlib import contextmanager
from datetime import datetime, date
import bcrypt

DB_NAME = "budgeting.db"

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        with open('schema.sql', 'r') as f:
            conn.executescript(f.read())
        
        # Check if test user exists
        cursor = conn.execute("SELECT user_id FROM users WHERE email = ?", ('test@example.com',))
        if not cursor.fetchone():
            # Insert sample data
            password_hash = bcrypt.hashpw('password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cursor = conn.execute(
                "INSERT INTO users (email, full_name, password_hash) VALUES (?, ?, ?)",
                ('test@example.com', 'Test User', password_hash)
            )
            user_id = cursor.lastrowid
            
            # Insert sample categories
            categories = [
                (user_id, 'Groceries', 'expense'),
                (user_id, 'Salary', 'income'),
                (user_id, 'Rent', 'expense'),
                (user_id, 'Utilities', 'expense'),
                (user_id, 'Entertainment', 'expense'),
                (user_id, 'Transportation', 'expense'),
                (user_id, 'Dining', 'expense'),
                (user_id, 'Shopping', 'expense'),
                (user_id, 'Healthcare', 'expense'),
                (user_id, 'Education', 'expense')
            ]
            conn.executemany("INSERT INTO categories (user_id, name, kind) VALUES (?, ?, ?)", categories)
            
            # Insert sample accounts
            accounts = [
                (user_id, 'Main Checking', 'checking', 5000.00, 'INR'),
                (user_id, 'Savings Account', 'savings', 15000.00, 'INR'),
                (user_id, 'Credit Card', 'credit_card', -1200.00, 'INR')
            ]
            conn.executemany(
                "INSERT INTO accounts (user_id, name, type, balance, currency) VALUES (?, ?, ?, ?, ?)",
                accounts
            )
            
            # Insert sample merchants
            merchants = [
                (user_id, 'Walmart'),
                (user_id, 'Amazon'),
                (user_id, 'Netflix'),
                (user_id, 'Electric Company'),
                (user_id, 'Local Supermarket'),
                (user_id, 'Gas Station'),
                (user_id, 'Restaurant'),
                (user_id, 'Pharmacy'),
                (user_id, 'Book Store'),
                (user_id, 'Employer Inc.')
            ]
            conn.executemany("INSERT INTO merchants (user_id, name) VALUES (?, ?)", merchants)
            
            # Insert sample tags
            tags = [
                (user_id, 'Business'),
                (user_id, 'Personal'),
                (user_id, 'Urgent'),
                (user_id, 'Recurring'),
                (user_id, 'Tax Deductible'),
                (user_id, 'Gift'),
                (user_id, 'Travel'),
                (user_id, 'Health'),
                (user_id, 'Education'),
                (user_id, 'Investment')
            ]
            conn.executemany("INSERT INTO tags (user_id, name) VALUES (?, ?)", tags)
            
            # Insert sample transactions
            from datetime import datetime, timedelta
            today = datetime.now().date()
            
            transactions = [
                (user_id, 1, 1, 5, 'expense', 150.50, 'INR', today - timedelta(days=2), 'Weekly grocery shopping'),
                (user_id, 1, 7, 7, 'expense', 45.75, 'INR', today - timedelta(days=5), 'Dinner with friends'),
                (user_id, 1, 2, 10, 'income', 3500.00, 'INR', today - timedelta(days=10), 'Monthly salary'),
                (user_id, 1, 4, 4, 'expense', 120.00, 'INR', today - timedelta(days=15), 'Electric bill'),
                (user_id, 1, 5, 3, 'expense', 15.99, 'INR', today - timedelta(days=20), 'Netflix subscription'),
                (user_id, 1, 6, 6, 'expense', 35.25, 'INR', today - timedelta(days=22), 'Gas fill-up'),
                (user_id, 1, 8, 2, 'expense', 89.99, 'INR', today - timedelta(days=25), 'Amazon purchase'),
                (user_id, 1, 9, 8, 'expense', 28.50, 'INR', today - timedelta(days=28), 'Prescription refill'),
                (user_id, 1, 3, None, 'expense', 1200.00, 'INR', today - timedelta(days=30), 'Monthly rent'),
            ]
            
            conn.executemany("""
                INSERT INTO transactions 
                (user_id, account_id, category_id, merchant_id, txn_type, amount, currency, txn_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, transactions)

# User operations
def get_user_by_email(email):
    with get_db() as conn:
        cursor = conn.execute("SELECT * FROM users WHERE email = ?", (email,))
        return cursor.fetchone()

# Account operations
def get_accounts(user_id):
    with get_db() as conn:
        cursor = conn.execute(
            "SELECT * FROM accounts WHERE user_id = ? ORDER BY name",
            (user_id,)
        )
        return cursor.fetchall()

def add_account(user_id, name, account_type, balance, currency='INR'):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO accounts (user_id, name, type, balance, currency) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, account_type, balance, currency)
        )
        return cursor.lastrowid

def delete_account(account_id, user_id):
    with get_db() as conn:
        # Check if account has transactions
        cursor = conn.execute(
            "SELECT COUNT(*) as count FROM transactions WHERE account_id = ?",
            (account_id,)
        )
        count = cursor.fetchone()['count']
        
        if count > 0:
            return False
        
        # Delete account
        conn.execute(
            "DELETE FROM accounts WHERE account_id = ? AND user_id = ?",
            (account_id, user_id)
        )
        return True

# Category operations
def get_categories(user_id, kind=None):
    with get_db() as conn:
        if kind:
            cursor = conn.execute(
                "SELECT * FROM categories WHERE user_id = ? AND kind = ? ORDER BY name",
                (user_id, kind)
            )
        else:
            cursor = conn.execute(
                "SELECT * FROM categories WHERE user_id = ? ORDER BY name",
                (user_id,)
            )
        return cursor.fetchall()

def add_category(user_id, name, kind='expense'):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO categories (user_id, name, kind) VALUES (?, ?, ?)",
            (user_id, name, kind)
        )
        return cursor.lastrowid

def delete_category(category_id, user_id):
    with get_db() as conn:
        # Check if category has transactions
        cursor = conn.execute(
            "SELECT COUNT(*) as count FROM transactions WHERE category_id = ?",
            (category_id,)
        )
        count = cursor.fetchone()['count']
        
        if count > 0:
            return False
        
        # Delete category
        conn.execute(
            "DELETE FROM categories WHERE category_id = ? AND user_id = ?",
            (category_id, user_id)
        )
        return True

# Tag operations
def get_tags(user_id):
    with get_db() as conn:
        cursor = conn.execute(
            "SELECT * FROM tags WHERE user_id = ? ORDER BY name",
            (user_id,)
        )
        return cursor.fetchall()

def add_tag(user_id, name):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO tags (user_id, name) VALUES (?, ?)",
            (user_id, name)
        )
        return cursor.lastrowid

def delete_tag(tag_id, user_id):
    with get_db() as conn:
        # Check if tag has transactions
        cursor = conn.execute(
            "SELECT COUNT(*) as count FROM transaction_tags WHERE tag_id = ?",
            (tag_id,)
        )
        count = cursor.fetchone()['count']
        
        if count > 0:
            return False
        
        # Delete tag
        conn.execute(
            "DELETE FROM tags WHERE tag_id = ? AND user_id = ?",
            (tag_id, user_id)
        )
        return True

def get_transaction_tags(transaction_id):
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT t.* FROM tags t
            JOIN transaction_tags tt ON t.tag_id = tt.tag_id
            WHERE tt.transaction_id = ?
        """, (transaction_id,))
        return cursor.fetchall()

def add_transaction_tag(transaction_id, tag_id):
    with get_db() as conn:
        try:
            conn.execute(
                "INSERT INTO transaction_tags (transaction_id, tag_id) VALUES (?, ?)",
                (transaction_id, tag_id)
            )
            return True
        except:
            return False

def remove_transaction_tag(transaction_id, tag_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM transaction_tags WHERE transaction_id = ? AND tag_id = ?",
            (transaction_id, tag_id)
        )
        return True

# Merchant operations
def get_merchants(user_id):
    with get_db() as conn:
        cursor = conn.execute(
            "SELECT * FROM merchants WHERE user_id = ? ORDER BY name",
            (user_id,)
        )
        return cursor.fetchall()

def add_merchant(user_id, name):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO merchants (user_id, name) VALUES (?, ?)",
            (user_id, name)
        )
        return cursor.lastrowid

# Transaction operations
def get_transactions(user_id, limit=100, offset=0):
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT t.*, a.name as account_name, c.name as category_name, m.name as merchant_name
            FROM transactions t
            LEFT JOIN accounts a ON t.account_id = a.account_id
            LEFT JOIN categories c ON t.category_id = c.category_id
            LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
            WHERE t.user_id = ?
            ORDER BY t.txn_date DESC, t.created_at DESC
            LIMIT ? OFFSET ?
        """, (user_id, limit, offset))
        transactions = cursor.fetchall()
        
        # Add tags to each transaction
        result = []
        for txn in transactions:
            txn_dict = dict(txn)
            tags = get_transaction_tags(txn['transaction_id'])
            txn_dict['tags'] = [dict(tag) for tag in tags]
            result.append(txn_dict)
        
        return result

def add_transaction(user_id, account_id, txn_type, amount, txn_date, 
                   category_id=None, merchant_id=None, description=None, notes=None, tag_ids=None):
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO transactions 
            (user_id, account_id, category_id, merchant_id, txn_type, amount, txn_date, description, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, account_id, category_id, merchant_id, txn_type, amount, txn_date, description, notes))
        
        transaction_id = cursor.lastrowid
        
        # Add tags if provided
        if tag_ids:
            for tag_id in tag_ids:
                conn.execute(
                    "INSERT INTO transaction_tags (transaction_id, tag_id) VALUES (?, ?)",
                    (transaction_id, tag_id)
                )
        
        # Update account balance
        if txn_type == 'expense':
            conn.execute("UPDATE accounts SET balance = balance - ? WHERE account_id = ?", (amount, account_id))
        elif txn_type == 'income':
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE account_id = ?", (amount, account_id))
        
        return transaction_id

def delete_transaction(transaction_id, user_id):
    with get_db() as conn:
        # Get transaction details to reverse balance
        cursor = conn.execute(
            "SELECT account_id, txn_type, amount FROM transactions WHERE transaction_id = ? AND user_id = ?",
            (transaction_id, user_id)
        )
        txn = cursor.fetchone()
        
        if txn:
            # Reverse the balance change
            if txn['txn_type'] == 'expense':
                conn.execute("UPDATE accounts SET balance = balance + ? WHERE account_id = ?", 
                           (txn['amount'], txn['account_id']))
            elif txn['txn_type'] == 'income':
                conn.execute("UPDATE accounts SET balance = balance - ? WHERE account_id = ?", 
                           (txn['amount'], txn['account_id']))
            
            # Delete transaction
            conn.execute("DELETE FROM transactions WHERE transaction_id = ? AND user_id = ?", 
                        (transaction_id, user_id))
            return True
        return False

# Analytics
def get_spending_by_category(user_id, start_date=None, end_date=None):
    with get_db() as conn:
        query = """
            SELECT c.name, SUM(t.amount) as total
            FROM transactions t
            JOIN categories c ON t.category_id = c.category_id
            WHERE t.user_id = ? AND t.txn_type = 'expense'
        """
        params = [user_id]
        
        if start_date:
            query += " AND t.txn_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND t.txn_date <= ?"
            params.append(end_date)
        
        query += " GROUP BY c.category_id, c.name ORDER BY total DESC"
        
        cursor = conn.execute(query, params)
        return cursor.fetchall()

def get_monthly_summary(user_id, year, month):
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT 
                txn_type,
                SUM(amount) as total
            FROM transactions
            WHERE user_id = ? 
            AND strftime('%Y', txn_date) = ? 
            AND strftime('%m', txn_date) = ?
            GROUP BY txn_type
        """, (user_id, str(year), f"{month:02d}"))
        return cursor.fetchall()

# Budget operations
def get_budgets(user_id, is_active=None):
    with get_db() as conn:
        if is_active is not None:
            cursor = conn.execute(
                "SELECT * FROM budgets WHERE user_id = ? AND is_active = ? ORDER BY start_date DESC",
                (user_id, is_active)
            )
        else:
            cursor = conn.execute(
                "SELECT * FROM budgets WHERE user_id = ? ORDER BY start_date DESC",
                (user_id,)
            )
        return cursor.fetchall()

def get_budget(budget_id, user_id):
    with get_db() as conn:
        cursor = conn.execute(
            "SELECT * FROM budgets WHERE budget_id = ? AND user_id = ?",
            (budget_id, user_id)
        )
        return cursor.fetchone()

def add_budget(user_id, name, period, start_date, amount, end_date=None, currency='INR'):
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO budgets (user_id, name, period, start_date, end_date, amount, currency)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, name, period, start_date, end_date, amount, currency))
        return cursor.lastrowid

def update_budget(budget_id, user_id, name=None, amount=None, is_active=None):
    with get_db() as conn:
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if amount is not None:
            updates.append("amount = ?")
            params.append(amount)
        if is_active is not None:
            updates.append("is_active = ?")
            params.append(is_active)
        
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.extend([budget_id, user_id])
            query = f"UPDATE budgets SET {', '.join(updates)} WHERE budget_id = ? AND user_id = ?"
            conn.execute(query, params)
            return True
        return False

def delete_budget(budget_id, user_id):
    with get_db() as conn:
        conn.execute("DELETE FROM budgets WHERE budget_id = ? AND user_id = ?", (budget_id, user_id))
        return True

def get_budget_items(budget_id):
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT bi.*, c.name as category_name, t.name as tag_name
            FROM budget_items bi
            LEFT JOIN categories c ON bi.category_id = c.category_id
            LEFT JOIN tags t ON bi.tag_id = t.tag_id
            WHERE bi.budget_id = ?
        """, (budget_id,))
        return cursor.fetchall()

def add_budget_item(budget_id, amount, category_id=None, tag_id=None):
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO budget_items (budget_id, category_id, tag_id, amount)
            VALUES (?, ?, ?, ?)
        """, (budget_id, category_id, tag_id, amount))
        return cursor.lastrowid

def delete_budget_item(budget_item_id):
    with get_db() as conn:
        conn.execute("DELETE FROM budget_items WHERE budget_item_id = ?", (budget_item_id,))
        return True

def get_budget_spending(budget_id, user_id):
    """Get actual spending for a budget period"""
    with get_db() as conn:
        # Get budget details
        budget = get_budget(budget_id, user_id)
        if not budget:
            return None
        
        # Get budget items
        items = get_budget_items(budget_id)
        
        # Calculate spending for each item
        result = []
        total_budgeted = 0
        total_spent = 0
        
        for item in items:
            # Get actual spending
            if item['category_id']:
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(amount), 0) as spent
                    FROM transactions
                    WHERE user_id = ? AND category_id = ? 
                    AND txn_type = 'expense'
                    AND txn_date BETWEEN ? AND ?
                """, (user_id, item['category_id'], budget['start_date'], 
                      budget['end_date'] or date.today()))
            elif item['tag_id']:
                cursor = conn.execute("""
                    SELECT COALESCE(SUM(t.amount), 0) as spent
                    FROM transactions t
                    JOIN transaction_tags tt ON t.transaction_id = tt.transaction_id
                    WHERE t.user_id = ? AND tt.tag_id = ? 
                    AND t.txn_type = 'expense'
                    AND t.txn_date BETWEEN ? AND ?
                """, (user_id, item['tag_id'], budget['start_date'], 
                      budget['end_date'] or date.today()))
            else:
                continue
            
            spent = cursor.fetchone()['spent']
            total_budgeted += item['amount']
            total_spent += spent
            
            result.append({
                'budget_item_id': item['budget_item_id'],
                'name': item['category_name'] or item['tag_name'],
                'budgeted': item['amount'],
                'spent': spent,
                'remaining': item['amount'] - spent,
                'percentage': (spent / item['amount'] * 100) if item['amount'] > 0 else 0
            })
        
        return {
            'budget': dict(budget),
            'items': result,
            'total_budgeted': total_budgeted,
            'total_spent': total_spent,
            'total_remaining': total_budgeted - total_spent
        }

# Query 9 - Analytics by Date Range
def get_transactions_by_date_range(user_id, start_date, end_date):
    """Query 9: Retrieve transactions for analytics between two dates"""
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT t.*,
                   c.name AS category_name,
                   m.name AS merchant_name
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.category_id
            LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
            WHERE t.user_id = ?
            AND t.txn_date BETWEEN ? AND ?
            ORDER BY t.txn_date DESC
        """, (user_id, start_date, end_date))
        return cursor.fetchall()

# Query 10 - Index-Supported Lookup
def get_transactions_by_category_and_date(user_id, category_id, start_date, end_date):
    """Query 10: Fast lookup of user transactions by date and category using indexes"""
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT * FROM transactions
            WHERE user_id = ?
            AND category_id = ?
            AND txn_date BETWEEN ? AND ?
            ORDER BY txn_date DESC
        """, (user_id, category_id, start_date, end_date))
        return cursor.fetchall()

# Additional analytics queries
def get_spending_by_merchant(user_id, start_date=None, end_date=None, limit=10):
    """Get top merchants by spending"""
    with get_db() as conn:
        query = """
            SELECT m.name, SUM(t.amount) as total
            FROM transactions t
            JOIN merchants m ON t.merchant_id = m.merchant_id
            WHERE t.user_id = ? AND t.txn_type = 'expense'
        """
        params = [user_id]
        
        if start_date:
            query += " AND t.txn_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND t.txn_date <= ?"
            params.append(end_date)
        
        query += " GROUP BY m.merchant_id, m.name ORDER BY total DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        return cursor.fetchall()

def get_daily_spending(user_id, start_date, end_date):
    """Get daily spending totals for trend analysis"""
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT txn_date, SUM(amount) as total
            FROM transactions
            WHERE user_id = ? 
            AND txn_type = 'expense'
            AND txn_date BETWEEN ? AND ?
            GROUP BY txn_date
            ORDER BY txn_date ASC
        """, (user_id, start_date, end_date))
        return cursor.fetchall()

def get_spending_by_tag(user_id, start_date=None, end_date=None):
    """Get spending grouped by tags"""
    with get_db() as conn:
        query = """
            SELECT t.name, SUM(tr.amount) as total
            FROM tags t
            JOIN transaction_tags tt ON t.tag_id = tt.tag_id
            JOIN transactions tr ON tt.transaction_id = tr.transaction_id
            WHERE tr.user_id = ? AND tr.txn_type = 'expense'
        """
        params = [user_id]
        
        if start_date:
            query += " AND tr.txn_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND tr.txn_date <= ?"
            params.append(end_date)
        
        query += " GROUP BY t.tag_id, t.name ORDER BY total DESC"
        
        cursor = conn.execute(query, params)
        return cursor.fetchall()

def get_account_balance_history(user_id, account_id, start_date, end_date):
    """Get account balance changes over time"""
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT txn_date, txn_type, amount, description,
                   SUM(CASE WHEN txn_type = 'income' THEN amount 
                            WHEN txn_type = 'expense' THEN -amount 
                            ELSE 0 END) OVER (ORDER BY txn_date, transaction_id) as running_balance
            FROM transactions
            WHERE user_id = ? AND account_id = ?
            AND txn_date BETWEEN ? AND ?
            ORDER BY txn_date ASC, transaction_id ASC
        """, (user_id, account_id, start_date, end_date))
        return cursor.fetchall()
