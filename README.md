# Personal Finance Tracker

A comprehensive expense tracking application with budgeting, analytics, and tag management. Built with Node.js (Express), SQLite, and vanilla JavaScript.

## Features

- **Transaction Management** - Track income, expenses, and transfers
- **Multiple Accounts** - Manage checking, savings, credit cards, cash, and investments
- **Categories** - Organize transactions by customizable categories
- **Tags** - Add multiple tags to transactions for flexible organization
- **Merchants** - Track spending by merchant
- **Budgets** - Create and monitor budgets with category-level tracking
- **Analytics** - Visualize spending patterns with charts and reports
- **Dashboard** - Real-time overview of finances
- **Spending Trends** - Daily, monthly, and category-based analysis
- **Account Balance Tracking** - Automatic balance updates
- **Budget Progress** - Visual budget tracking with alerts

## Database Schema

### Tables
1. **users** - User accounts with authentication
2. **accounts** - Bank accounts, credit cards, cash, etc.
3. **categories** - Income and expense categories
4. **tags** - Flexible tagging system
5. **merchants** - Vendor/merchant tracking
6. **transactions** - All financial transactions
7. **transaction_tags** - Many-to-many relationship for tags
8. **budgets** - Budget definitions
9. **budget_items** - Budget allocations by category/tag

### Key Indexes
- `idx_transactions_user_date` - Fast date-based queries
- `idx_transactions_category` - Category filtering
- `idx_transactions_merchant` - Merchant analysis
- `idx_budgets_user` - Budget lookups
- `idx_budget_items_budget` - Budget item queries

## Quick Start

### Prerequisites
- Node.js 14+
- npm

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd expense-tracker
```

2. **Install dependencies**
```bash
npm install
```

3. **Start the server**
```bash
npm start
```

Access the app at: **http://localhost:3001**

### Default Login
- **Email:** test@example.com
- **Password:** password

## Project Structure

```
expense-tracker/
├── server.js           # Express server
├── database.py         # Database operations
├── schema.sql          # Database schema
├── budgeting.db        # SQLite database
├── package.json        # Node.js dependencies
├── public/
│   ├── index.html      # Main HTML
│   ├── app.js          # Frontend JavaScript
│   └── styles.css      # Styling
└── README.md           # This file
```

## Tags

Organize transactions with flexible tagging:
- Business, Personal, Urgent, Recurring
- Tax Deductible, Gift, Travel, Health
- Education, Investment, Entertainment, Food

Add multiple tags to each transaction for better organization and filtering.

## Budgets

Create and monitor budgets:
- Set budget name, period, and total amount
- Allocate amounts by category
- Track spending vs budget in real-time
- Visual progress bars with color-coded alerts

## Security

- Parameterized queries prevent SQL injection
- Password hashing with bcrypt
- Foreign key constraints ensure data integrity
- User isolation on all queries

## Analytics

- Spending by category with charts
- Monthly trends and comparisons
- Top merchants analysis
- Daily spending breakdown
- Tag-based filtering
- Account balance tracking

## Tech Stack

- **Backend:** Node.js + Express
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Database:** SQLite3
- **Security:** Parameterized queries, bcrypt hashing

## License

MIT License - feel free to use this project for personal or commercial purposes.

---

**Built with Node.js and SQLite**
