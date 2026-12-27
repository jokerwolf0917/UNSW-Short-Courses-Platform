# 🎓 UNSW Short Courses Learner Dashboard

<p align="left">
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React">
  <img src="https://img.shields.io/badge/Vite-B73BFE?style=for-the-badge&logo=vite&logoColor=FFD62E" alt="Vite">
  <img src="https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
</p>

## 📖 Project Overview
The UNSW Short Courses Learner Dashboard is a full-stack, comprehensive visualization and management platform designed to empower lifelong learners. It provides students with a unified portal to track their academic progress, manage course enrolments and payments, and handle digital credentials. Developed as a capstone project (COMP9900), this application demonstrates a robust agile transition from prototype to a scalable microservices architecture.

## 🏗️ System Architecture
The application employs a modern three-tier architecture ensuring a strict separation of concerns among the UI, server logic, and data implementation.

<p align="center">
  <img src="./images/architecture.png" width="80%" alt="System Architecture Diagram">
</p>

* **Frontend (Presentation Layer):** Built with React and Vite, utilizing Axios for API communication (served via Nginx on port 5173).
* **Backend (Application Layer):** Developed using FastAPI (port 8000), providing RESTful endpoints for user authentication, course tracking, and secure PDF credential generation.
* **Data Layer:** Utilizes a repository-pattern abstraction, supporting structured JSON-based persistence for rapid prototyping and a PostgreSQL/SQLite integration for structured data storage.

---

## ✨ Key Features & UI Showcases

### 1. Secure Authentication Flow
A clean, UNSW-branded portal for seamless access. It uses expiring, random bearer tokens with server-side session storage and revocation. Includes complete sign-up validation and login routing.

<p align="center">
  <img src="./images/login.png" width="100%" alt="Login Page">
  <img src="./images/register.png" width="100%" alt="Account Creation">
</p>

> **Local demo access:** Register a disposable synthetic learner account rather than using shared login credentials.

### 2. Centralized Dashboard
Provides an immediate overview of a student's learning status, displaying dynamic summary cards, course progress bars, and an intelligent recommendation panel based on completed courses.

<p align="center">
  <img src="./images/dashboard.png" width="100%" alt="Dashboard Overview">
</p>

### 3. Identity & Profile Management (JSON-Based Persistence)
* **Independent File Storage:** Instead of relying on a heavy database for simple auth, user accounts, session tokens, and profile data are securely stored in independent, structured JSON files. 
* **Real-time CRUD Operations:** The Profile page allows users to update their personal and contact information dynamically. The FastAPI backend processes these changes using Python file I/O, writing the data back to the JSON entries to ensure persistence across sessions.

<p align="center">
  <img src="./images/profile.png" width="100%" alt="Profile Management">
</p>

### 4. Comprehensive Course & Payment Management
Tracks detailed academic status (Complete, In progress, Enrolled) alongside a robust payment portal that monitors pending, completed, and failed transactions.

<p align="center">
  <img src="./images/courses.png" width="100%" alt="Course Management">
</p>
<br>
<p align="center">
  <img src="./images/payments.png" width="100%" alt="Payment Management">
</p>

### 5. Notifications & Support
The notification center gives each learner an account-scoped inbox with unread counts, read/unread actions, mark-all-read, search by title or course code, category filters, and server-side pagination. Payment reminders are derived from the signed-in learner's pending payments (overdue and the next 14 days), not hard-coded academic dates.

Learners can record categorized support requests with an optional course, then see numbered receipts and their message history. This is a **local demo workflow**: recording a request does not contact UNSW, send email, or imply an external ticket has been opened.

The original notification screen is preserved below for comparison; the current interface includes the new inbox filters, live reminders and support history.

<p align="center">
  <img src="./images/notifications.png" width="100%" alt="Original capstone notification screen">
</p>

### 6. Digital Credentials System
An integrated module allowing students and administrators to generate PDF certificates directly via the backend API, or upload existing credentials for centralized management.

<p align="center">
  <img src="./images/credentials.png" width="100%" alt="Credentials System">
</p>

---

## 🚀 Technical Highlights
* **Bearer Token Authentication:** Uses randomly generated, expiring tokens stored server-side, with logout revocation and password hashing.
* **Resilient Frontend Architecture:** Implemented React Error Boundaries to isolate component-level failures. If a single API endpoint experiences downtime, the core dashboard remains fully interactive without full-page crashes.
* **Dockerized Microservices:** Fully containerized the application stack using Docker Compose. Seamlessly orchestrated Nginx, FastAPI, and PostgreSQL containers to guarantee consistent behavior across development and deployment environments.

---

## 🛠️ Installation & Run Guide

**Prerequisites:** * Docker Desktop installed on Windows, macOS, or Linux (includes Docker Compose v2).
* Ports required: `5173` (Frontend/Nginx), `8000` (FastAPI), `5432` (PostgreSQL).

**1. Clone & Start the Stack**
```bash
# Build the images
docker-compose build

# Start the containers in detached mode
docker-compose up -d
```

Open the frontend at http://localhost:5173 and the backend health endpoint at
http://localhost:8000/health. The backend creates missing database tables on
startup for fresh demo installations.

### Backend configuration

- Browser origins default to `http://localhost:5173` and
  `http://127.0.0.1:5173`. Set `UNSW_CORS_ORIGINS` to a comma-separated list of
  explicit frontend origins when hosting the frontend elsewhere. The Compose
  configuration forwards the same variable to the backend. PostgreSQL is
  bound to the local host by default.
- Login and bearer tokens are required by default. An explicitly isolated local
  developer instance may set `UNSW_ENABLE_DEV_AUTH=1` to enable the old developer
  authentication and seed endpoints for existing users. Never enable it on a
  public instance.
- Certificate PDFs are available only through their authenticated download
  endpoint. The JSON data and file storage are not publicly served.
- This repository is a capstone demo, not an audited production deployment.
  Do not put real student data, certificates, reusable credentials or database
  files into the public repository.

### Backend regression tests

From the repository root, using Python 3.10+:

```bash
python -m pip install -r backend/requirements.txt
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s backend/tests -v
```

Tests use isolated temporary files and a fresh SQLite database rather than
modifying the repository's sample data.


### Notification center API

All routes below use the signed-in learner's bearer token. They never take an
account identifier from a request body or filter.

| Endpoint | Contract |
| --- | --- |
| `GET /notification/inbox?state=unread&kind=course&q=COMP&offset=0&limit=20` | Newest-first filtered items, matching total, page details, complete-inbox counts and available categories. State is `all`, `read`, or `unread`; filters are optional. |
| `POST /notification/mark-read` | `{"id": 1, "read": false}` sets unread; omitted `read` preserves legacy mark-read behaviour. IDs and read state are validated. |
| `POST /notification/mark-all-read` | Marks all unread alerts in the current account; returns the number changed. |
| `GET /notification/deadlines?days=14` | Pending payment records only, with normalized UTC `due_at`, oldest overdue first and then upcoming. Completed/failed or malformed-date records are excluded. |
| `POST /notification/feedback` | `{"message": "...", "category": "technical", "course_code": null}` records a local receipt and an inbox alert. Message length is 1–2000 characters. Category is course/payment/credentials/technical/other; optional course must belong to the learner. |
| `GET /notification/support/history?offset=0&limit=20` | Local receipts, newest first, with matching total and page details. |

Existing list, recent and upcoming-deadline endpoints remain available. New
notification IDs are not reused after deletion. Account bundle writes
(notification, support, courses, payments and profiles) run as a locked
read/modify/write with atomic file replacement. Existing bundles are read
without schema migration; new support fields are created on submission.
The file lock is process-local: use one application worker for this JSON demo,
and migrate to transactional database persistence before running multiple
backend workers or deploying a real student service.

Run the backend regression suite above and build the React frontend with
`cd frontend && npm ci && npm run build`. The tests include cross-account
isolation, paging/search, read-state idempotency, payment deadline derivation,
support receipts, and concurrent bundle mutations with synthetic data.

### Optional local browser smoke test

The smoke test uses a separate ASGI fixture with disposable SQLite and JSON
storage, validates that fixture before creating a synthetic account, and
checks login, read/unread and mark-all, search, payment reminders, recording a
support receipt, refresh persistence, and the mobile viewport. No actual
learner account is needed.

Run these three commands in separate terminals from the repository root
(after installing the backend requirements):

```bash
PYTHONDONTWRITEBYTECODE=1 python -m uvicorn backend.tests.smoke_app:app --host 127.0.0.1 --port 18455
```

```bash
cd frontend
npm ci
VITE_API_BASE_URL=http://127.0.0.1:18455 npm run dev -- --host 127.0.0.1 --port 18456
```

```bash
cd frontend
npm install --no-save --package-lock=false playwright-core
npx playwright-core install chromium
node tests/notification-smoke.cjs
```

If Chromium is already available, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`
to its executable before running the smoke test instead of downloading a
browser. The smoke-test browser driver is optional and is not needed to run the
application.
