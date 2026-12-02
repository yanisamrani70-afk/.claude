# University Portal — Cloud Computing Project

A small Flask + PostgreSQL university information and announcements application.

## Features
- Home page with the latest announcements from PostgreSQL.
- Departments loaded from PostgreSQL.
- Public announcements page.
- Admin login and announcement Create / Read / Update / Delete operations.
- PostgreSQL data persistence with a Docker named volume.
- `/health` endpoint for a simple health check.

## Run locally with Docker Compose (Ubuntu VM)
1. Install Docker Engine and the Docker Compose plugin.
2. Copy `.env.example` to `.env` and change every example password/secret.
3. Start the services:

   ```bash
   docker compose up -d --build
   ```

4. Open `http://UBUNTU_VM_IP:5000` from the physical host.
5. Admin page: open `/login`. The default local username/password are `admin` / `admin123` only when not overridden in `.env`. Change them before use.
6. Check services and logs:

   ```bash
   docker compose ps
   docker compose logs -f web
   ```

## Demonstrate PostgreSQL persistence
Add an announcement in the admin page, then recreate only the database container while retaining the named volume:

```bash
docker compose stop db
docker compose rm -f db
docker compose up -d db
```

Wait until PostgreSQL is healthy, then refresh the announcements page. The data remains because it is stored in the `postgres_data` named volume. **Do not run `docker compose down -v`** during this test because `-v` deletes the volume.

## Deploy on Render
1. Push this project to a GitHub repository.
2. Create a PostgreSQL database on Render.
3. Create a Render Web Service from the same repository.
4. Runtime: Python. Build command: `pip install -r requirements.txt`.
5. Start command: `gunicorn app:app`.
6. Add environment variables to the Web Service:
   - `DATABASE_URL`: Render PostgreSQL **Internal Database URL** (when web service and database are in the same region).
   - `SECRET_KEY`: a long random secret.
   - `ADMIN_USERNAME`: chosen admin username.
   - `ADMIN_PASSWORD`: strong admin password.
7. Deploy and test `/`, `/departments`, `/announcements`, `/login`, and `/health`.

Check Render's current plan limits and database availability/retention before selecting a plan. Never commit `.env` or real credentials to GitHub.

## Database
The application creates the `departments` and `announcements` tables on startup. It inserts fictional departments only when the departments table is empty. Announcements are added and managed through the admin dashboard.

## Admin credentials
For local Docker Compose only, defaults are `admin` / `admin123`. Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` to different values in `.env` and in Render environment variables before sharing or deploying publicly.
