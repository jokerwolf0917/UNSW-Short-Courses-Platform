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
  <img src="./images/architecture.png" width="100%" alt="System Architecture Diagram">
</p>

* **Frontend (Presentation Layer):** Built with React and Vite, utilizing Axios for API communication (served via Nginx on port 5173).
* **Backend (Application Layer):** Developed using FastAPI (port 8000), providing RESTful endpoints for user authentication, course tracking, and secure PDF credential generation.
* **Data Layer:** Utilizes a repository-pattern abstraction, supporting structured JSON-based persistence for rapid prototyping and a PostgreSQL/SQLite integration for structured data storage.

---

## ✨ Key Features & UI Showcases

### 1. Secure Authentication Flow
A clean, UNSW-branded portal for seamless access. It features custom stateless token authentication to ensure secure sessions without the overhead of backend session storage. Includes complete sign-up validation and login routing.

<p align="center">
  <img src="./images/login.png" width="100%" alt="Login Page">
  <img src="./images/register.png" width="100%" alt="Account Creation">
</p>

> **💡 Live Demo Access:**
> Want to skip registration? Use our test credentials:
> * **Username:** `test_user`
> * **Password:** `password123`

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
Keeps learners informed with real-time system alerts, payment updates, and upcoming academic deadlines. Includes a built-in feedback submission mechanism for continuous platform improvement.

<p align="center">
  <img src="./images/notifications.png" width="100%" alt="Notifications & Support">
</p>

### 6. Digital Credentials System
An integrated module allowing students and administrators to generate PDF certificates directly via the backend API, or upload existing credentials for centralized management.

<p align="center">
  <img src="./images/credentials.png" width="100%" alt="Credentials System">
</p>

---

## 🚀 Technical Highlights
* **Stateless Token Authentication:** Engineered a lightweight, cryptographically signed token mechanism to handle secure API communication, bypassing the heavy overhead of traditional session storage while ensuring robust access control.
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