# NetSage
Multi-agent RAG assistant for troubleshooting AWS networking (in progress).

## Run
1. Copy `.env.example` to `.env` and set `JWT_SECRET`.
   Generate one: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
2. `docker compose up --build`
3. Open http://localhost:8000/docs

## Test
`docker compose run --rm api python -m pytest -p no:cacheprovider`

## Make yourself admin (after registering)
`docker compose exec db psql -U netsage -c "UPDATE users SET role='admin' WHERE email='you@example.com';"`
