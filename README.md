# Finance Data Processing Backend

## Overview
This is a backend system for managing financial records with role-based access control.

## Tech Stack
- FastAPI
- SQLAlchemy
- SQLite

## Features
- User management (Admin only)
- Role-based access control (Viewer, Analyst, Admin)
- Financial transaction CRUD
- Dashboard APIs (summary, category-wise)
- Soft delete

## Roles
| Role    | Permissions |
|--------|------------|
| Viewer | Read only |
| Analyst| Read + Dashboard |
| Admin  | Full access |

## Setup Instructions

```bash
pip install -r requirements.txt
uvicorn main:app --reload