# 🏛️ GovForm Assistant — AI-Powered Civic Form Chatbot

An intelligent, full-stack conversational application designed to guide citizens through understanding, filling out, validating, and generating official government applications.

GovForm Assistant replaces rigid static web forms with an interactive chatbot interface that collects details progressively, validates citizen data in real time, and produces standardized, downloadable PDF application packages.

---

## 📌 Table of Contents
- [Overview](#-overview)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Directory Layout](#-directory-layout)
- [Tech Stack](#-tech-stack)
- [Installation & Setup](#-installation--setup)
- [Database Initialization](#-database-initialization)
- [Running the Application](#-running-the-application)
- [Running Automated Tests](#-running-automated-tests)
- [License](#-license)

---

## 🔍 Overview

Complex civic paperwork, dense regulatory jargon, and input errors frequently lead to rejected applications and backlogs in public services. 

**GovForm Assistant** streamlines this process:
1. **Interactive Citizen Intake:** Asks clear, contextual questions field-by-field.
2. **Immediate Data Verification:** Catches formatting mistakes (phone numbers, national IDs, email addresses) before submission.
3. **Application Lifecycle Tracking:** Allows applicants to preview draft applications, check real-time statuses, and export completed forms as PDFs.
4. **Administrative Oversight:** Grants administrators tools to define form schemas, inspect registered users, and track platform-wide submission metrics.

---

## ✨ Key Features

* **🤖 Conversational Form-Filling:** Interactive bot (`controllers/chatbot_controller.py`) powered by an AI service backend for seamless data collection.
* **🛡️ Built-in Input Validation:** Pre-submission validation rules (`services/validation_service.py`) for phone numbers, identity numbers, and custom field constraints.
* **📄 Automated PDF Generation:** Direct-to-PDF pipeline (`services/pdf_service.py`) built with ReportLab, FPDF, and PyPDF2 to compile validated inputs into official documents.
* **🔒 Authentication & Role Security:** JWT and session-based authentication (`controllers/auth_controller.py`, `middleware/auth_middleware.py`) with role checks for regular citizens and system admins.
* **📊 Administrative Dashboard:** Comprehensive management suite (`templates/admin/`) to add/edit forms, configure dynamic fields, review users, and analyze completion rates.
* **🌐 Multilingual Readiness:** Integrated translation layer (`deep-translator`) designed to assist applicants across regional languages.

---

## 🏛️ System Architecture

```text
                  +-----------------------------------+
                  |         Citizen / Admin           |
                  |     (Web Browser & Chat UI)       |
                  +-----------------+-----------------+
                                    |
                                    v
                  +-----------------------------------+
                  |        Flask Application          |
                  |  - Auth & Security Middleware     |
                  |  - Routing & REST Controllers     |
                  +--------+-----------------+--------+
                           |                 |
             +-------------+                 +-------------+
             v                                             v
+------------------------+                     +------------------------+
|  AI & Validation Engine|                     |      Data & Storage    |
| - OpenAI / LLM Service |                     | - MySQL / SQLAlchemy   |
| - Validation Pipeline  |                     | - Static Uploads & Logs|
+------------+-----------+                     +------------+-----------+
             |                                              |
             +----------------------+-----------------------+
                                    |
                                    v
                     +-----------------------------+
                     |    PDF Export Pipeline      |
                     |  (ReportLab / FPDF / PyPDF2)|
                     +-----------------------------+







gov-form-chatbot/
├── app.py                      # Core Flask application entry point
├── config.py                   # Environment and database configuration
├── create_dirs.py              # Directory bootstrap utility (logs, uploads, PDFs)
├── setup_database.py           # Interactive database & table initialisation script
├── fix_users_table.py          # Database schema migration patch
├── requirements.txt            # Project dependencies
├── requirements_py314.txt      # Compatibility dependencies for Python 3.14+
├── controllers/                # Request & response controllers
│   ├── auth_controller.py      # Login, registration, and session logic
│   └── chatbot_controller.py   # Chatbot conversation state and intent handling
├── database/                   # Raw SQL assets
│   ├── schema.sql              # Core database schema
│   └── seed_data.sql           # Initial form configurations and dummy records
├── middleware/                 # Security & token verification middleware
├── models/                     # SQLAlchemy ORM models (User, Form, Application)
├── services/                   # Business logic layer
│   ├── ai_service.py           # NLP extraction & LLM integrations
│   ├── pdf_service.py          # Document compilation and export
│   └── validation_service.py   # Field constraint & regex validation
├── static/                     # CSS, client-side JS, uploaded documents, generated PDFs
├── templates/                  # Jinja2 views (Public forms, chat view, and admin panels)
├── tests/                      # Pytest test suite for controllers, models, and forms
└── utils/                      # Helper routines, logging, and security functions




🛠️ Tech Stack
Backend: Python 3.10+ / 3.14, Flask, Flask-SQLAlchemy, Flask-Login, Flask-JWT-Extended

Database & ORM: MySQL, PyMySQL, SQLAlchemy, Alembic

Frontend: HTML5, CSS3, JavaScript (ES6), Jinja2 templates

Document Processing: ReportLab, PyPDF2, FPDF

AI & Language Services: OpenAI API, Deep-Translator

Testing: Pytest
