# Quote App — 2-Tier Docker Application

A simple two-tier application:

- **Tier 1 — App/API tier** (`app/`): a Flask web server that renders the UI and
  exposes a JSON API. Built from its own `Dockerfile`.
- **Tier 2 — Data tier** (`db/`): a PostgreSQL database that stores the quotes.
  Built from its own `Dockerfile` (based on the official `postgres:16-alpine`
  image).

The two tiers are wired together with `docker-compose.yml`. The app tier talks
to the data tier only — there is no direct browser-to-database access, which
is the point of separating them into tiers.

```
quote-app/
├── app/                  # Tier 1: Flask app + API
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py
│   ├── templates/index.html
│   └── static/style.css
├── db/                   # Tier 2: PostgreSQL
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Running it

1. (Optional) Copy `.env.example` to `.env` and change the credentials.
2. Build and start both tiers:

   ```bash
   docker compose up --build
   ```

3. Open the app: http://localhost:5000

The app tier will retry the database connection until Postgres is ready, and
`docker-compose`'s healthcheck ensures `web` doesn't start until `db` reports
healthy. On first boot, the app automatically creates the `quotes` table and
seeds it with a handful of starter quotes.

To stop everything:

```bash
docker compose down
```

To also remove the stored data volume:

```bash
docker compose down -v
```

## Building each tier individually

You can also build/run each Dockerfile on its own, e.g. for testing:

```bash
# App tier
docker build -t quote-app-web ./app
docker run -p 5000:5000 --env DB_HOST=<db-host> quote-app-web

# Data tier
docker build -t quote-app-db ./db
docker run -p 5432:5432 quote-app-db
```

## API

| Method | Endpoint             | Description                     |
|--------|-----------------------|----------------------------------|
| GET    | `/api/quotes`         | List all quotes                 |
| POST   | `/api/quotes`         | Add a quote `{text, author}`    |
| GET    | `/api/quote/random`   | Get one random quote            |
| GET    | `/api/health`         | Health check                    |

## Notes

- Data persists across restarts via the `db_data` named volume.
- Change credentials by editing `.env` (compose reads it automatically) —
  don't use the default password in production.
