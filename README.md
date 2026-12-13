# MoneyTracker

A personal finance tracker with psychology-positive savings approach, built with FastAPI and SQLite.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/release/python-3100/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-099245.svg)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57.svg)](https://www.sqlite.org/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.x-38BDF8.svg)](https://tailwindcss.com/)
[![Tests Passing 15/15](https://img.shields.io/badge/Tests%20Passing-15/15-green.svg)](/#)
[![License MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📊 Project Overview

**MoneyTracker** is a personal finance management application designed to help users develop conscious spending habits through psychology-positive savings tracking. Unlike traditional budgeting tools that focus on restriction, MoneyTracker emphasizes achievable savings goals and positive reinforcement, making financial management sustainable and encouraging.

### Core Philosophy

Most budgeting apps fail because they create friction through constant restriction. MoneyTracker takes a different approach: it tracks spending transparently while highlighting savings achievements, helping users build healthy financial habits through visibility and encouragement rather than deprivation.

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| **Fixed vs. One-Time Expenses** | Fixed expenses with recurring schedules and immutable temporal validity. One-time expenses for irregular spending. |
| **Interactive Monthly Calendar** | Monthly grid calendar (Monday-Sunday) visualizing daily expenses with category styling. |
| **Fintech-Style Category Panel** | Color-coded category panel similar to Revolut/Fintech apps for quick spending insights. |
| **Monthly Historical Charts** | Trend charts showing spending over the last 6 months with category breakdowns. |
| **Native Dark Mode** | Full dark mode support with local persistence in browser localStorage. |
| **Local Mobile Access** | Access the app from any device on the same Wi-Fi network, with a QR code generated in console for easy connection. |

### Fixed Expenses (Recurring)

Fixed expenses define regular, recurring costs with a start date and optional end date. Once created, their validity period is immutable - they cannot be moved to different months, ensuring predictable budgeting patterns.

### One-Time Expenses

Irregular, unexpected spending tracked per transaction with date, amount, and category.

## 🏗️ Architecture & Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer                           │
│  • Jinja2 templates with TailwindCSS                        │
│  • Dark mode via localStorage persistence                    │
│  • Responsive design for mobile/desktop                     │
├─────────────────────┬─────────────────────────────────────┤
│                     API Layer                               │
│  • FastAPI application with async endpoints                │
│  • Pydantic models for request/response validation         │
│  • Automatic OpenAPI documentation at /docs                 │
├─────────────────────┬─────────────────────────────────────┤
│                     Data Layer                              │
│  • SQLite database via aiosqlite                           │
│  • Automatic migrations on first run                       │
│  • Fixed expense temporal validity enforcement             │
└─────────────────────┴─────────────────────────────────────┘
```

- **Language**: Python 3.10+
- **Framework**: FastAPI 0.115.0
- **Database**: SQLite with aiosqlite async driver
- **Frontend**: Jinja2 templates, TailwindCSS
- **Testing**: pytest with 15/15 passing tests
- **QR Generation**: qrcode library for local network access

## 🚀 Installation & Local Execution

### Prerequisites

- Python 3.10 or later
- `pip` package manager

### Step 1: Clone and Navigate

```bash
git clone <repository-url>
cd moneytracker
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Initialize the Database

The database auto-initializes on first run via the FastAPI lifespan event. No manual setup required.

### Step 5: Run the Application

```bash
python main.py
```

### Step 6: Access the Application

- **Web Interface**: Open `http://localhost:8000` in your browser
- **API Documentation**: Visit `http://localhost:8000/docs` for interactive OpenAPI docs
- **Mobile Access**: Check the console QR code for local network access

### Step 7: Run the Test Suite

```bash
pytest
```

All 15 tests should pass, covering:
- Fixed expense CRUD operations
- One-time expense management
- Monthly limit configuration
- Monthly summary with fixed + one-time expenses
- Temporal validity enforcement
- Year/month validation
- Historical data respecting validity periods

## 📡 Mobile Access (Local Network)

MoneyTracker generates a QR code in the console when starting the server. To access from mobile:

1. Ensure your mobile device is on the same Wi-Fi network
2. Scan the QR code with your phone's camera
3. The phone will automatically redirect to the local URL
4. Full functionality is available as on desktop

This enables:
- Expense tracking on-the-go
- Family members can access the same instance
- No cloud dependencies - all data stays local

## 🛠️ Development

### Project Structure

```
moneytracker/
├── main.py              # FastAPI application + QR generation
├── database.py          # SQLite operations + migrations
├── tests/               # 15 pytest test functions
├── templates/           # Jinja2 HTML templates
├── assets/              # Images and static assets
│   └── screenshot.png   # App screenshot (add your own)
├── .gitignore           # Git ignore rules
├── LICENSE              # MIT license
└── README.md            # This file
```

### Adding New Features

All new features should follow the existing patterns:
1. Add Pydantic models in `main.py` if adding API endpoints
2. Add SQL operations in `database.py` 
3. Add test cases in `tests/test_backend.py`
4. Update templates in `templates/` for UI components

### Code Conventions

- Type hints used consistently (Python 3.10+ style)
- Async/await for all database operations
- Descriptive function and variable names
- Docstrings on all public functions

## 📝 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Iker

---

*MoneyTracker - Conscious finance tracking with psychology-positive savings approach.*