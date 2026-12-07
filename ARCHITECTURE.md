# Architecture

```text
Browser / Mobile
      |
      v
Next.js frontend (Vercel)
      |
      | HTTPS REST API
      v
FastAPI backend (Render)
  |       |          |
  |       |          +-- APScheduler: expiry + permitted feed collection
  |       +------------- CV parsing / skills matching
  +--------------------- SQLAlchemy ORM
      |
      v
Managed PostgreSQL (Render)

Future production extensions:
- OpenSearch for advanced full-text ranking
- Vector database / pgvector for semantic search
- Separate Celery/Redis worker deployment
- Private S3-compatible CV storage + malware scanning
- SMTP/transactional email provider
```

The current implementation deliberately keeps deployment simple and Docker-free. For horizontal scaling, move scheduled work into a dedicated worker before running multiple API instances.
