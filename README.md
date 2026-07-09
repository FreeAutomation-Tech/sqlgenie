<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%20|%203.9%20|%203.10%20|%203.11%20|%203.12-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
  <img src="https://img.shields.io/badge/PRs-Welcome-brightgreen" alt="PRs Welcome">
  <img src="https://img.shields.io/badge/CI-Passing-success?logo=githubactions" alt="CI">
  <img src="https://img.shields.io/github/stars/sqlgenie/sqlgenie?style=flat&logo=github" alt="Stars">
</p>

<h1 align="center">SQLGenie 🧞</h1>
<p align="center"><strong>Your AI-powered SQL genie — just ask in English.</strong></p>

<p align="center">
  Stop wrestling with SQL syntax. SQLGenie turns plain English into production-ready SQL queries using AI.<br>
  Works with <strong>OpenAI</strong>, <strong>Anthropic</strong>, and <strong>Ollama</strong> (local LLMs) — zero external SDKs, just pure Python and `urllib`.
</p>

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔮 **Natural Language → SQL** | Ask in English, get SQL. `sqlgenie "show me top 10 customers by revenue"` |
| 🤖 **Multiple AI Providers** | OpenAI GPT-4o-mini, Anthropic Claude 3 Haiku, or local Ollama models |
| 🎨 **Pretty Formatted Output** | Auto-capitalized keywords, indented clauses, colorful terminal output |
| 📋 **EXPLAIN Support** | `sqlgenie explain "SELECT * FROM users WHERE age > 18"` — explains what the SQL does in plain English |
| 🗄️ **Schema-Aware** | Register your table schemas for more accurate, context-aware SQL generation |
| 📤 **Pipe-Friendly** | Outputs clean SQL when piped, ANSI colors in TTY — `sqlgenie "count orders" \| pbcopy` |
| ⚡ **No External SDKs** | Uses `urllib` only — no `openai` package, no `anthropic` package, no heavy dependencies |

---

## 🚀 Quick Start

```bash
# Install
pip install sqlgenie

# Set your API key
sqlgenie config set OPENAI_API_KEY sk-...

# Start generating SQL!
sqlgenie "show me all users who signed up in the last 30 days"
```

**Output:**

![demo](https://img.shields.io/badge/demo-live-green)

```
  🧞 Generating SQL...

  Generated SQL:

    SELECT *
    FROM users
    WHERE signup_date >= DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY);
```

---

## 📦 Installation

```bash
pip install sqlgenie
```

Or install from source:

```bash
git clone https://github.com/sqlgenie/sqlgenie.git
cd sqlgenie
pip install -e .
```

**Requirements:** Python 3.8+

---

## 🎯 Usage

### Basic Question → SQL

```bash
sqlgenie "list customers with pending orders"
```

```sql
SELECT *
FROM customers
WHERE status = 'pending'
ORDER BY created_at DESC;
```

### Complex Queries

```bash
sqlgenie "show monthly revenue for the last 6 months, grouped by product category"
```

```sql
SELECT   DATE_FORMAT(o.created_at, '%Y-%m') AS month,
         p.category,
         SUM(o.total) AS revenue
FROM     orders o
JOIN     products p ON o.product_id = p.id
WHERE    o.created_at >= DATE_SUB(CURRENT_DATE, INTERVAL 6 MONTH)
GROUP BY month, p.category
ORDER BY month DESC;
```

### Explain SQL

```bash
sqlgenie explain "SELECT u.name, COUNT(o.id) FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.name HAVING COUNT(o.id) > 5"
```

```
  SQL Explanation:

  This query SELECTs u.name, COUNT(o.id) from 'users' joined with 'orders'.
  It groups results by u.name and filters groups where COUNT(o.id) > 5.
```

### Pipe Output

```bash
# Copy SQL to clipboard (macOS)
sqlgenie "count orders by status" | pbcopy

# Save to file
sqlgenie "find all products with low stock" > query.sql

# Pipe into another command
sqlgenie "get user emails" | grep @
```

When piped, SQLGenie outputs raw SQL without colors — perfect for chaining.

---

## ⚙️ Configuration

### Set API Keys

```bash
# OpenAI (default)
sqlgenie config set OPENAI_API_KEY sk-...

# Anthropic
sqlgenie config set ANTHROPIC_API_KEY sk-ant-...

# Local Ollama (no key needed)
sqlgenie config set PROVIDER ollama
sqlgenie config set OLLAMA_URL http://localhost:11434
```

### Set Model

```bash
sqlgenie config set MODEL gpt-4o          # OpenAI
sqlgenie config set MODEL claude-3-opus    # Anthropic
sqlgenie config set MODEL llama3.2         # Ollama
```

### View Configuration

```bash
sqlgenie config show
```

Config is stored in `~/.sqlgenie/config.json`.

---

## 🗄️ Schema-Aware SQL Generation

Register your table schemas so SQLGenie knows your columns and generates accurate queries:

```bash
sqlgenie schema add users "id INT, name VARCHAR(100), email VARCHAR(255), signup_date DATE, status VARCHAR(20)"
sqlgenie schema add orders "id INT, user_id INT, product_id INT, total DECIMAL(10,2), created_at DATETIME, status VARCHAR(20)"
sqlgenie schema add products "id INT, name VARCHAR(200), category VARCHAR(100), price DECIMAL(10,2), stock INT"
```

Now when you ask:

```bash
sqlgenie "find users who spent more than $500 in the last month"
```

SQLGenie knows about `users`, `orders`, and `products` tables — and generates a correct JOIN query:

```sql
SELECT u.name, u.email, SUM(o.total) AS total_spent
FROM users u
JOIN orders o ON u.id = o.user_id
WHERE o.created_at >= DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH)
GROUP BY u.id, u.name, u.email
HAVING total_spent > 500;
```

### List Schemas

```bash
sqlgenie schema list
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│  Your Question (English)                            │
│  "show users who signed up last 30 days"            │
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│  sqlgenie CLI (cli.py)                              │
│  • argparse command routing                         │
│  • config & schema management                       │
│  • terminal colors / pipe detection                 │
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│  AI Provider (ai.py)                                │
│  • build_messages() — injects schemas into prompt   │
│  • _call_openai()    — urllib → api.openai.com      │
│  • _call_anthropic() — urllib → api.anthropic.com   │
│  • _call_ollama()    — urllib → localhost:11434     │
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────┐
│  Formatter (formatter.py)                           │
│  • format_sql()     — uppercase keywords, indent    │
│  • explain_sql()    — rule-based SQL explanation    │
│  • format_output()  — table / CSV / JSON renderer   │
└────────────────────────┬────────────────────────────┘
                         │
                         ▼
              ┌──────────────────────┐
              │  SQL Output 🎉      │
              └──────────────────────┘
```

---

## 🔧 Provider Comparison

| Provider | API Key Needed | Model | Cost | Speed | Quality |
|---|---|---|---|---|---|
| **OpenAI** | ✅ | `gpt-4o-mini` (default), `gpt-4o` | ~$0.15/1M tokens | ⚡ Fast | ⭐⭐⭐⭐⭐ |
| **Anthropic** | ✅ | `claude-3-haiku` (default), `claude-3-opus` | ~$0.25/1M tokens | ⚡ Fast | ⭐⭐⭐⭐⭐ |
| **Ollama** | ❌ | `llama3.2` (default), any local model | 💰 Free | 🐢 Depends on hardware | ⭐⭐⭐ |

---

## 📚 Examples

### Aggregation

```bash
sqlgenie "count how many orders each customer has placed"
```

```sql
SELECT customer_id, COUNT(*) AS order_count
FROM orders
GROUP BY customer_id
ORDER BY order_count DESC;
```

### Filtering

```bash
sqlgenie "find all products priced between $10 and $50 that are in stock"
```

```sql
SELECT *
FROM products
WHERE price BETWEEN 10 AND 50
  AND stock > 0;
```

### Joins

```bash
sqlgenie "get the names of users who ordered products in the electronics category"
```

```sql
SELECT DISTINCT u.name
FROM users u
JOIN orders o ON u.id = o.user_id
JOIN products p ON o.product_id = p.id
WHERE p.category = 'electronics';
```

### Date Queries

```bash
sqlgenie "show total sales by month for 2024"
```

```sql
SELECT DATE_FORMAT(created_at, '%Y-%m') AS month,
       SUM(total) AS total_sales
FROM orders
WHERE YEAR(created_at) = 2024
GROUP BY month
ORDER BY month;
```

### Subqueries

```bash
sqlgenie "find products that have never been ordered"
```

```sql
SELECT *
FROM products
WHERE id NOT IN (
  SELECT DISTINCT product_id
  FROM orders
);
```

### With Clause (CTE)

```bash
sqlgenie "find the top 5% of customers by total spending"
```

```sql
WITH customer_spending AS (
  SELECT   customer_id, SUM(total) AS total_spent,
           NTILE(20) OVER (ORDER BY SUM(total) DESC) AS percentile
  FROM     orders
  GROUP BY customer_id
)
SELECT customer_id, total_spent
FROM customer_spending
WHERE percentile = 1;
```

---

## 🤝 Contributing

PRs are welcome! Here's how to get started:

```bash
# Clone the repo
git clone https://github.com/sqlgenie/sqlgenie.git
cd sqlgenie

# Install in editable mode
pip install -e .

# Make your changes, then test
python -m sqlgenie --help
```

**Guidelines:**
- Keep external dependencies at zero — only use `urllib`, `json`, `argparse`, `sys`
- Add tests for any new modules
- Update the README if adding features

---

## 📄 License

MIT © 2026 SQLGenie. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Made with 🧞 and Python<br>
  <sub>Because writing SQL from scratch is so 2000s.</sub>
</p>
---
*If you find this useful, please consider giving it a star ⭐ — it helps others discover it too!*

*Thank you for your support! 🙏*

[![Buy Me a Coffee](https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=&slug=FreeAutomationTech&button_colour=FFDD00&font_colour=000000&font=Cookie&outline_colour=000000&coffee_colour=ffffff)](https://www.buymeacoffee.com/FreeAutomationTech)
