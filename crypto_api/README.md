# Crypto Wallet API

A small simulated BTC wallet API built with LenAPI. It supports account registration, JWT authentication, wallet management, simulated deposits, transfers between a user's wallets, and transaction history.

This project does **not** connect to a real blockchain, exchange, payment gateway, or external cryptocurrency API. A simulated deposit only changes this application's database balance.

## Technology

- Python 3.14 or newer
- LenAPI 0.1.4.10
- SQLAlchemy and MySQL (`pymysql` + `asyncmy`)
- Pydantic and Alembic
- JWT authentication
- uv and pytest

## Architecture

The project uses a **layered architecture** organized by **domain sector** under `crypto_api/apps/`:

- `crypto_api/core/`: shared infrastructure (`LenAPIUnitOfWork`, transport-agnostic `DomainError` hierarchy, HTTP boundary exception mapping, and decimal formatting types).
- `crypto_api/apps/auth/`: account registration sector (`schemas.py`, `services.py`, `router.py`).
- `crypto_api/apps/wallets/`: wallet management sector (`models.py`, `repositories.py`, `schemas.py`, `services.py`, `router.py`).
- `crypto_api/apps/transactions/`: deposits, transfers, and ledger history sector (`models.py`, `repositories.py`, `schemas.py`, `services.py`, `router.py`).
- `crypto_api/app/models.py`: framework model registry re-exporting all sector models for LenAPI CLI and Alembic discovery.
- `crypto_api/main.py`: composition root wiring repositories, Unit of Work, services, and sector routers.

## Setup

Install dependencies from the repository root:

```bash
uv sync --frozen
```

The application loads `API_KEY`, `SECRET_KEY`, and `DATABASE_URL` from the root `.env` file. If you do not already have one, copy `.env.example` to `.env`, replace the secret placeholders, and point `DATABASE_URL` to your MySQL database (e.g. `mysql+pymysql://crypto_user:password@127.0.0.1:3306/crypto_wallet`). Keep `.env` private; it is ignored by Git.

Create the target MySQL database first (`CREATE DATABASE crypto_wallet CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`), then apply migrations from `crypto_api/`:

```bash
cd crypto_api && PYTHONPATH=.. uv run python -m crypto_api.lenora migrate --app crypto_api.main:app
```

## Run the application

```bash
cd crypto_api && PYTHONPATH=.. uv run python -m crypto_api.lenora run --no-reload --host 127.0.0.1 --port 8009 --app crypto_api.main:app
```

The API is available at `http://127.0.0.1:8009`.

## Swagger UI

Swagger is protected by LenAPI's admin login. After applying migrations, create an admin account:

```bash
cd crypto_api && PYTHONPATH=.. uv run python -m crypto_api.lenora admin --app crypto_api.main:app
```

Open `http://127.0.0.1:8009/docs/`; unauthenticated requests are redirected to the admin login page. The API schema is at `/openapi.json` after login.

## Authentication

Register a user:

```bash
curl -X POST http://127.0.0.1:8009/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"correct-horse-123","confirm_password":"correct-horse-123"}'
```

Log in to receive an access token and refresh token:

```bash
curl -X POST http://127.0.0.1:8009/auth/token \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"correct-horse-123"}'
```

Use the returned access token as `Authorization: Bearer <ACCESS_TOKEN>` for all `/api/v1` endpoints. Refresh it with `POST /auth/refresh` and body `{"refresh_token":"<REFRESH_TOKEN>"}`. Wallet ownership always comes from the verified token; clients must not submit an owner ID.

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/auth/register` | Register a user |
| `POST` | `/auth/token` | Log in and obtain JWT tokens |
| `POST` | `/auth/refresh` | Refresh JWT tokens |
| `POST` | `/api/v1/wallets` | Create a zero-balance BTC wallet |
| `GET` | `/api/v1/wallets` | List the authenticated user's wallets |
| `GET` | `/api/v1/wallets/{wallet_id}` | Get wallet details |
| `GET` | `/api/v1/wallets/{wallet_id}/balance` | Get a wallet balance |
| `POST` | `/api/v1/wallets/{wallet_id}/deposit` | Record a simulated deposit |
| `POST` | `/api/v1/transfers` | Transfer between the user's wallets |
| `GET` | `/api/v1/wallets/{wallet_id}/transactions` | Get a wallet's transaction history |

All wallet endpoints require a bearer access token. A wallet owned by another user is reported as `404` to avoid revealing that it exists. Amounts are decimal strings with up to eight fractional digits.

Create a wallet (no request body is needed):

```bash
curl -X POST http://127.0.0.1:8009/api/v1/wallets \
  -H 'Authorization: Bearer <ACCESS_TOKEN>'
```

Example response (`201 Created`):

```json
{
  "wallet_id": "5e09311f-39e8-4ed1-83f8-c1a82413f909",
  "currency": "BTC",
  "balance": "0.00000000",
  "created_at": "2026-12-07T16:05:00"
}
```

Simulate a deposit:

```bash
curl -X POST "http://127.0.0.1:8009/api/v1/wallets/<WALLET_ID>/deposit" \
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{"amount":"0.25000000"}'
```

Example response (`200 OK`):

```json
{
  "message": "Simulated deposit recorded",
  "transaction_id": "e97f77fb-79a1-45f4-9a7b-8eb4322fb32a",
  "transaction_type": "deposit",
  "amount": "0.25000000",
  "balance": "0.25000000"
}
```

Transfer between two wallets belonging to the same user:

```bash
curl -X POST http://127.0.0.1:8009/api/v1/transfers \
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \
  -H 'Content-Type: application/json' \
  -d '{"source_wallet_id":"<SOURCE_WALLET_ID>","destination_wallet_id":"<DESTINATION_WALLET_ID>","amount":"0.10000000"}'
```

Example response (`200 OK`):

```json
{
  "transaction_id": "e42c50dd-00ae-410c-859a-3262afcad871",
  "transaction_type": "transfer",
  "amount": "0.10000000",
  "source_balance": "0.65000000",
  "destination_balance": "0.10000000"
}
```

## Tests

Run the unit, architecture, and ASGI contract tests from the repository root:

```bash
uv run pytest -q
```

To also run the live MySQL HTTP integration tests against a dedicated MySQL test schema, set `TEST_MYSQL_URL`:

```bash
TEST_MYSQL_URL="mysql+pymysql://crypto_user:password@127.0.0.1:3306/crypto_wallet_test" uv run pytest -q
```

## Limitations

- BTC is the only supported currency.
- Deposits are simulations; no coins are received or sent.
- Transfers are internal database updates, not blockchain transactions.
- Requests do not currently support idempotency keys, so a client retry can create another operation.
- Transfers lock source and destination wallet rows with `SELECT ... FOR UPDATE` in deterministic UUID order inside MySQL InnoDB transactions to prevent concurrent balance races and deadlocks.
- Changing the configured JWT issuer invalidates tokens issued with the previous issuer; users must log in again.
