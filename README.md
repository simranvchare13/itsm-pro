# ITSM-Pro: IT Service Management System

A modern, responsive, and robust IT Service Management (ITSM) web application built using **Python Flask**, **SQLAlchemy**, **SQLite**, and **Tailwind CSS**. Designed to streamline enterprise IT support operations, eliminate unstructured email/chat issue reporting, enforce ticket lifecycle governance, and provide total transparency across the organization.

---

## 🚀 Key Features

### 1. Authentication & Security
- **Employee Registration**: Mandatory unique `Employee ID` and unique `Email`, department selection, and password confirmation.
- **Secure Authentication**: Encrypted password storage using Werkzeug PBKDF2:SHA256 salted hashes.
- **Flexible Login**: Sign in using either **Work Email** or **Employee ID**.
- **Password Recovery**: Secure token-based reset workflow (`itsdangerous` timed URL serialization).
- **Role-Based Access Control**: Role decorators (`employee`, `engineer`, `admin`) restricting sensitive admin actions and data views.

### 2. Employee Support Portal
- **Dashboard**: Live counters for Total Raised, Open, In Progress, and Resolved/Closed tickets, plus recent tickets and helpdesk quick links.
- **Raise New Ticket**: Guided form with smart categories, priority levels, rich issue descriptions, and auto-generated tracking numbers (e.g. `ITSM-20261114-XXXX`).
- **Ticket Tracking**: Interactive visual pipeline tracker (Submitted ➔ Assigned ➔ In Progress ➔ Resolved ➔ Closed).
- **Communication Thread**: Direct messaging between employees and assigned IT support engineers on each ticket.
- **Safe Ticket Deletion**: Enforces strict business rule — employees can delete their own tickets **only** when status is `Open` and **unassigned**. Once an IT engineer is assigned or work commences, deletion is locked.

### 3. IT Administrator & Engineer Command Center
- **Executive Dashboard**: High-level SLA metrics, Open vs. In Progress vs. Resolved counters, Unassigned alerts, priority distributions, and category breakdowns.
- **Master Ticket Desk**: Search by Ticket ID, Title, Description, Employee Name, or Employee ID, with multi-dimensional filtering by status, priority, category, and staff assignment.
- **Ticket Management**: Change ticket workflow status, assign/reassign to Support Engineers, update priority, and document root cause & resolution notes.
- **Internal vs. Public Notes**: IT staff can post internal notes (hidden from employees) or public replies.
- **User & Role Administration**: Manage all employees, promote users to Support Engineers or Admins, and activate/deactivate accounts.
- **Full Audit Trail**: Chronological event logs for creation, status transitions, staff assignments, and updates.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.10+, Flask 3.1 |
| **ORM / Database** | SQLAlchemy 2.0, Flask-SQLAlchemy 3.1, SQLite 3 |
| **Authentication** | Flask-Login 0.6, Werkzeug Password Hashing |
| **Forms & Validation** | Flask-WTF, WTForms, Email-Validator |
| **Security** | CSRF Protection, URLSafeTimedSerializer tokens |
| **Frontend** | Jinja2 Templates, HTML5, Tailwind CSS, FontAwesome 6 |

---

## 📋 Enforced Business Rules

1. **Unique Identifiers**: Every Employee ID and Email address is validated for organization-wide uniqueness.
2. **Encrypted Passwords**: Passwords are never stored in plaintext; salted hashes are verified with constant-time comparisons.
3. **Data Privacy**: Employees are restricted to viewing only their own submitted tickets.
4. **Governed Deletion**: Employees can delete a ticket **only** while its status is `Open` and it remains **unassigned**. Once assigned to an IT technician or in-progress, employees cannot delete it.
5. **Admin Oversight**: Administrators maintain organization-wide oversight to reassign, resolve, or audit any ticket.
6. **Automatic Numbering**: Unique human-readable ticket numbers (`ITSM-YYYYMMDD-XXXX`) are assigned upon creation.

---

## 🏁 Quick Start & Installation

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Navigate to Project
```bash
cd "C:\Users\deepa\.gemini\antigravity\scratch\itsm-pro"
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Initialize & Seed Database
A pre-configured seed script populates the database with realistic sample tickets, activity logs, and demo users:
```bash
python seed.py
```

### 5. Run the Application
```bash
python run.py
```
Open your browser at **`http://127.0.0.1:5000`**.

---

## 🔑 Pre-Configured Demo Accounts

Use these accounts to test both Employee and Admin flows immediately:

| Role | Email | Employee ID | Password | Access Scope |
|---|---|---|---|---|
| **IT Administrator** | `admin@itsmpro.local` | `EMP-ADMIN01` | `Admin@123` | Full admin dashboard, ticket management, user & role controls |
| **Support Engineer** | `engineer@itsmpro.local` | `EMP-ENG01` | `Eng@123` | Support desk, ticket updates, internal engineering notes |
| **Employee (Sarah)** | `employee@itsmpro.local` | `EMP-1001` | `Emp@123` | Raise tickets, view personal tickets, test deletion rules |
| **Employee (Michael)**| `michael@itsmpro.local` | `EMP-1002` | `Emp@123` | View resolved and closed tickets |

> **Pro-Tip**: The login page includes a **1-Click Quick Fill** button for instant testing of all roles!

---

## 🧪 Running Automated Tests

Run the complete test suite verifying authentication, unique checks, auto-numbering, deletion business rules, and admin operations:

```bash
python -m unittest tests/test_itsm.py
```
All tests should pass with `OK`.
