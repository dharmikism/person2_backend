# Course Approval Workflow API

A Django REST Framework backend for a college course workflow. The Head of Department (HOD) assigns courses to faculty, faculty submit course material, and the HOD reviews each submission with a full action log.

## Features

- Departments, courses and faculty course assignments
- Submission workflow with statuses and HOD approve or reject decisions
- Audit log of every approval action
- HOD dashboard summary endpoint
- Session and basic authentication, authenticated-only by default

## Main endpoints

All under `/api/`:

| Endpoint | Purpose |
| --- | --- |
| `hod/assignments/`, `hod/assignments/assign/` | List and create faculty assignments |
| `hod/review/submitted/`, `hod/review/pending/`, `hod/review/history/` | Review queues |
| `hod/review/<id>/decision/` | Approve or reject a submission |
| `hod/review/<id>/logs/` | Action log for a submission |
| `hod/dashboard/summary/` | Dashboard counts |

## Run it

```bash
cd person2_backend
pip install django djangorestframework
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

For anything beyond local development set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false` and `DJANGO_ALLOWED_HOSTS`.
