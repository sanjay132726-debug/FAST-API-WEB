# Blog API (FastAPI)

A REST API built with FastAPI, SQLAlchemy, SQLite, and JWT authentication.

## Features
- User register & JWT login
- Role-based access (Admin & User)
- Blog CRUD with pagination
- Avatar image upload
- Pytest tests & Docker support

## Run Locally
1. `pip install -r requirements.txt`
2. `py -m uvicorn main:app --reload`
3. Open `http://127.0.0.1:8000/docs`

## Run Tests
`py -m pytest`