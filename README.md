# CivicPulse

CivicPulse is a complaint management platform for reporting, tracking, and resolving civic issues.

## Features

- Submit and track complaints
- View complaint status and priority
- Upload repair proof images
- Manage analytics and reporting
- Separate citizen and staff workflows

## Tech Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: Django, Django REST Framework
- Database: PostgreSQL
- Containerization: Docker Compose

## Local Development

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173`.

### Backend

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API runs at `http://localhost:8000`.

### PostgreSQL with Docker

```bash
docker compose up -d db
```
