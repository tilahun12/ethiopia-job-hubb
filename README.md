# Ethiopia Job Hub

Production-oriented job discovery and recruitment platform for Ethiopia. This repository is a deployable foundation with a working FastAPI backend, Next.js frontend, PostgreSQL support, account roles, job publishing, search/filtering, saved jobs, CV text extraction, skills-based recommendations, permitted RSS/JSON feed ingestion, crawler logs, and deployment configuration.

## Included functionality

- Job seeker and employer registration; admin account bootstrap.
- JWT authentication and role-based access control.
- Job listing, keyword search, location/category/employment filters, sorting and job detail pages.
- Employer job posting.
- Saved jobs and application tracking entries.
- PDF/DOCX CV text extraction and rule-based skills extraction.
- Skills-overlap job recommendations (not a trained AI model).
- RSS/Atom and authorized JSON feed collection with deduplication.
- Scheduled crawler and expired-job deactivation.
- Admin statistics and crawler-source management APIs.
- Render API/database blueprint and Vercel frontend configuration.
- Windows setup/start scripts. No Docker.

## Important production scope notes

This is a substantial working first release, not a claim that every item in the original vision is already complete. In particular:
- No preconfigured third-party job-site crawlers are enabled. Add only feeds/APIs or pages for which you have permission and have checked each site's terms and robots policy.
- Search currently uses indexed SQL `ILIKE` matching. Elasticsearch/OpenSearch and semantic vector search are planned integration points, not included as running services.
- CV matching is explainable keyword/skills matching, not an LLM-based semantic model.
- Email notifications, OAuth, employer applicant management, full moderation, analytics charts, Amharic/Afaan Oromoo translations, and production-grade malware scanning are not yet implemented.
- Demo seed records are explicitly marked unverified and point to example.com. Do not present them as real vacancies.
- For reliable production CV storage, use private object storage, antivirus scanning, retention rules and access audit trails.
- The built-in APScheduler runs inside the API process. For multi-instance production, move scheduled jobs to a separate worker service to prevent duplicate runs.

## Requirements

- Python 3.11+
- Node.js 20+
- PostgreSQL 15+ for production (SQLite is used by default for local development)
- No Docker required

## Local setup (Windows)

1. Run `scripts\setup-windows.bat`.
2. Edit `backend\.env`; set a strong unique `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`.
3. For local development, leave the default SQLite `DATABASE_URL` or configure PostgreSQL.
4. Copy `frontend\.env.example` to `frontend\.env.local` and set `NEXT_PUBLIC_API_URL=http://localhost:8000`.
5. Run `scripts\start-windows.bat`.
6. API docs: http://localhost:8000/docs ; web app: http://localhost:3000.
7. Optional demo data: run `scripts\seed-demo-windows.bat`.

## Production deployment

### Backend + PostgreSQL (Render)

1. Push this repository to a GitHub repository you own.
2. In Render, create a Blueprint deployment and select `backend/render.yaml` (or create a Python web service with root directory `backend`).
3. Set `FRONTEND_ORIGIN` to the deployed frontend URL.
4. Set `ADMIN_EMAIL` and a unique strong `ADMIN_PASSWORD`.
5. Keep the generated `SECRET_KEY`. Configure persistent private storage for uploaded CVs before enabling CV uploads in production.
6. Confirm `/health` returns `{"status":"ok","service":"ethiopia-job-hub-api"}`.

### Frontend (Vercel)

1. Import the same GitHub repository into Vercel.
2. Set Root Directory to `frontend`.
3. Set `NEXT_PUBLIC_API_URL` to the Render API URL.
4. Deploy. Vercel provides a free `*.vercel.app` subdomain subject to its current plan terms.
5. Update the backend `FRONTEND_ORIGIN` environment variable to the Vercel URL and redeploy the backend.

## Admin operations

- Create the initial admin user from `ADMIN_EMAIL` and `ADMIN_PASSWORD` environment variables at first startup.
- Obtain a token using `POST /api/auth/login` with form fields `username` (email) and `password`.
- Use Swagger UI at `/docs` to manage authorized source feeds.
- `POST /api/admin/sources` requires multipart fields `name`, `url`, `source_type` (`rss` or `json`) and `terms_confirmed=true`.
- Only add sources after confirming you are authorized to collect their feed data.
- Admin stats: `GET /api/admin/stats`.
- Manually run a source: `POST /api/admin/sources/{source_id}/run`.

## API overview

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/jobs`, `GET /api/jobs/{id}`, `POST /api/jobs`
- `POST /api/jobs/{id}/save`, `GET /api/me/saved-jobs`, `POST /api/jobs/{id}/apply`
- `POST /api/me/cv`, `GET /api/me/recommendations`, `POST /api/me/alerts`
- `POST /api/employer/profile`
- `GET /api/admin/stats`, `GET /api/admin/sources`, `POST /api/admin/sources`

## Security checklist before public launch

- Rotate all secrets and use a managed secret store.
- Configure HTTPS and restrictive CORS.
- Use managed PostgreSQL backups and test restoration.
- Move CVs to private object storage; enforce retention and deletion.
- Add antivirus/file scanning and strict download authorization.
- Add rate limiting/WAF at the edge.
- Separate crawler worker from API and add retries/monitoring.
- Add database migrations (Alembic) before schema changes.
- Configure email provider and verify SPF/DKIM/DMARC if sending mail.
- Complete privacy policy, terms, data retention and consent flows.
- Conduct dependency, penetration, load and accessibility testing.
