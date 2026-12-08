# Smart Parking API

[![CI](https://github.com/Bogdy0404/smart-parking-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Bogdy0404/smart-parking-api/actions/workflows/ci.yml)

REST API built with FastAPI, SQLAlchemy, and Pydantic for managing parking lot access, real-time spot availability, whitelisted vehicles, and automated fee calculation.

## Features

- **Entry & Exit Management:** Tracks active and completed parking sessions, prevents duplicate active entries (`409 Conflict`), and enforces parking capacity limits.
- **Automated Fee Calculation:** Configurable grace period (default: 15 min), hourly billing rounded up per started hour, and automatic free access for whitelisted plates.
- **Whitelist CRUD:** Add, list, and remove authorized vehicles with automatic plate normalization (`b-123-abc` → `B123ABC`).
- **Database Agnostic:** Uses SQLAlchemy 2.0 (SQLite out of the box, configurable via `DATABASE_URL` for MySQL/PostgreSQL).
- **Production-Ready Tooling:** Managed with `uv`, containerized with Docker, linted with `ruff`, tested with `pytest` (isolated in-memory SQLite), and verified via GitHub Actions CI.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |
| `GET` | `/parking/status` | Total, occupied, available spots and active plates |
| `POST` | `/parking/entry` | Register a vehicle entering the lot |
| `POST` | `/parking/exit` | Close active session and calculate parking fee |
| `GET` | `/parking/sessions` | List session history (`?active_only=true&limit=50`) |
| `POST` | `/whitelist` | Add a plate to the free-access whitelist |
| `GET` | `/whitelist` | List whitelisted plates |
| `DELETE` | `/whitelist/{plate_number}` | Remove a plate from the whitelist |

## Project Structure

```text
smart-parking-api/
├── .github/workflows/ci.yml
├── src/smart_parking_api/
│   ├── config.py       # Environment-based settings
│   ├── database.py     # SQLAlchemy engine & session dependency
│   ├── main.py         # FastAPI app & route definitions
│   ├── models.py       # ORM tables (WhitelistEntry, ParkingSession)
│   ├── schemas.py      # Pydantic request/response schemas & plate normalization
│   └── service.py      # Business logic (entry, exit, fee calculation)
├── tests/
│   ├── conftest.py     # In-memory SQLite test client fixture
│   ├── test_api.py     # Endpoint integration tests
│   └── test_service.py # Unit tests for billing & normalization
├── Dockerfile
├── .env.example
└── pyproject.toml
```

## Quickstart

### Run locally with `uv`

Requires Python 3.12 and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone [https://github.com/Bogdy0404/smart-parking-api.git](https://github.com/Bogdy0404/smart-parking-api.git)
cd smart-parking-api
uv sync
uv run uvicorn smart_parking_api.main:app --reload
```

Open interactive Swagger documentation at `http://127.0.0.1:8000/docs`.

### Run with Docker

```bash
docker build -t smart-parking-api .
docker run -p 8000:8000 smart-parking-api
```

## Example Usage

```bash
# Add vehicle to whitelist
curl -X POST [http://127.0.0.1:8000/whitelist](http://127.0.0.1:8000/whitelist) \
  -H "Content-Type: application/json" \
  -d '{"plate_number": "B 123 ABC", "owner_name": "Ion Popescu"}'

# Register entry
curl -X POST [http://127.0.0.1:8000/parking/entry](http://127.0.0.1:8000/parking/entry) \
  -H "Content-Type: application/json" \
  -d '{"plate_number": "b-123-abc"}'

# Check occupancy
curl [http://127.0.0.1:8000/parking/status](http://127.0.0.1:8000/parking/status)

# Register exit & compute fee
curl -X POST [http://127.0.0.1:8000/parking/exit](http://127.0.0.1:8000/parking/exit) \
  -H "Content-Type: application/json" \
  -d '{"plate_number": "B 123 ABC"}'
```

## Development

```bash
uv run ruff check src tests
uv run pytest -v
```

## License

MIT
