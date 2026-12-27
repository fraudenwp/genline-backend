# Genline Backend

API for Genline, a visual builder for image and video generation. You connect
blocks on a canvas (a prompt, a style, an image model, a video model) and run
the whole chain with one click or from a webhook.

> **Hackathon project.** Built in February 2026 for a hackathon and left mostly
> as it was at the deadline. Expect rough edges, and read the
> [security note](#before-you-deploy) before putting it on a server.

The web app is in [genline-frontend](https://github.com/fraudenwp/genline-frontend).

## How it works

An automation is a graph of blocks. When it runs, every block without an
incoming connection starts first. Each finished block passes its output to the
blocks connected to it, and every block runs as its own background task.

| Block | What it does |
|---|---|
| Input | Holds the starting text or image |
| Prompt enhancer | Rewrites the prompt with GPT-5 Nano |
| Style | Adds a visual style to the prompt |
| Image generator | Qwen Image or Nano Banana Pro |
| Background remove | Cuts out the subject |
| Video generator | Kling V2.6 or Google Veo 3.1 |

All models are called through [Wiro AI](https://wiro.ai). Results are stored in
Cloudflare R2.

A run can also be started from outside. Each automation has its own webhook secret:

```bash
curl -X POST "http://localhost:8004/automation/<id>/webhook" \
  -H "Authorization: Bearer <webhook_secret>" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "a red bicycle in the rain"}'
```

## Stack

FastAPI, SQLModel, PostgreSQL 17, Alembic, Taskiq on Valkey, Cloudflare R2, Docker.

## Running locally

You need Docker, a Wiro AI key and an R2 bucket.

```bash
cp .env.example .env
docker compose -f docker-compose.dev.yml up --build -d
```

Fill in the `R2_*` values and add these two lines to `.env`, they are not in the
example file:

```
WIROAI_API_KEY=
WIROAI_API_SECRET=
```

The web container waits for a debugger on port 5678 and does not answer until
one attaches. `.vscode/launch.json` has a configuration for it. Then create the
tables:

```bash
docker compose -f docker-compose.dev.yml exec web alembic upgrade head
```

The API is on http://localhost:8004 and its docs on http://localhost:8004/docs.

After changing a model:

```bash
docker compose -f docker-compose.dev.yml exec web alembic revision --autogenerate -m "what changed"
```

## Layout

```
src/
├── controller/   endpoints
├── crud/         database queries
├── models/       tables and request/response models
├── services/     Wiro AI client
├── tasks/        background tasks: running automations, seeding templates
└── constants/    environment variables
migrations/       Alembic
```

## Before you deploy

`SECRET_KEY`, `SECRET_KEY_ENCRYPTION` and `JWT_SECRET_KEY` have default values
that are public in this repository. Anyone who knows them can sign their own
login tokens, so always set your own:

```bash
python -c "import secrets; print(secrets.token_hex(32))"                                      # SECRET_KEY, JWT_SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"     # SECRET_KEY_ENCRYPTION
```

The production setup is described in [DEPLOYMENT.md](DEPLOYMENT.md) and
[PRODUCTION_SETUP.md](PRODUCTION_SETUP.md).
