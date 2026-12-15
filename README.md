
# ArXiv Pulse
[![SentinelGTM CI](https://github.com/PruthvirajSatheOfficial/sentinel-gtm/actions/workflows/ci.yml/badge.svg)](https://github.com/PruthvirajSatheOfficial/sentinel-gtm/actions/workflows/ci.yml)

**An AI-powered research paper discovery and semantic search engine for arXiv.**

ArXiv Pulse is a Python-based research discovery platform that ingests academic papers from arXiv, stores their metadata in PostgreSQL, generates embeddings, and enables hybrid search and Retrieval-Augmented Generation (RAG).

Explore research papers, discover relevant work, and ask questions using AI-powered retrieval with paper citations.

## Features

- **Automated arXiv ingestion** — Fetch research papers by category.
- **Paginated ingestion** — Retrieve large result sets through multiple API requests.
- **XML parsing and validation** — Extract and validate paper metadata.
- **PostgreSQL storage** — Persist papers, embeddings, and ingestion history.
- **Hybrid search** — Combine semantic similarity and PostgreSQL full-text search.
- **Multiple AI providers** — Support Google Gemini and OpenAI.
- **Hash embedding fallback** — Run without a hosted embedding API.
- **RAG question answering** — Generate answers from retrieved research papers.
- **Paper citations** — Return relevant paper metadata and PDF links.
- **REST API** — Expose search, indexing, and RAG endpoints through FastAPI.
- **Docker support** — Run the application and database using Docker Compose.
- **Automated testing** — Run tests through GitHub Actions.

## Architecture

```text
                  ┌─────────────────────┐
                  │       arXiv         │
                  │      Atom API       │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │    Ingestion CLI    │
                  │   Fetch / Paginate   │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │     XML Parser      │
                  │  Validate / Clean   │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │     PostgreSQL      │
                  │ Papers / Embeddings │
                  │   Ingestion Runs    │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │  Embedding Service  │
                  │   Gemini / OpenAI   │
                  │    Hash Fallback    │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │      FastAPI        │
                  │    Search / RAG     │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │     API Clients     │
                  └─────────────────────┘
```

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| API | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| HTTP Client | HTTPX |
| Validation | Pydantic |
| Embeddings | Gemini / OpenAI |
| Search | PostgreSQL Full-Text Search + Semantic Similarity |
| Deployment | Docker / Docker Compose |
| Testing | Pytest |
| CI/CD | GitHub Actions |
| Data Source | arXiv API |

## Project Structure

```text
Arxiv-Pulse/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── app/
│   ├── core/
│   │   └── config.py
│   │
│   ├── db/
│   │   └── database.py
│   │
│   ├── ingest/
│   │   ├── arxiv_client.py
│   │   ├── cli.py
│   │   ├── load.py
│   │   └── parser.py
│   │
│   ├── routers/
│   │   └── papers.py
│   │
│   ├── services/
│   │   ├── llm.py
│   │   └── search.py
│   │
│   └── main.py
│
├── tests/
│   ├── fixtures/
│   │   └── arxiv_results.xml
│   ├── conftest.py
│   ├── test_load.py
│   └── test_parser.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── schema.sql
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL
- Git
- Docker and Docker Compose (optional)
- Gemini or OpenAI API key (optional)

### 1. Clone the repository

```bash
git clone https://github.com/PruthvirajSatheOfficial/Arxiv-Pulse.git

cd Arxiv-Pulse
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Development dependencies:

```bash
pip install -r requirements-dev.txt
```

### 4. Configure environment variables

Copy the example environment file.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
cp .env.example .env
```

Configure `.env`:

```env
POSTGRES_PASSWORD=change-me

DATABASE_URL=postgresql+psycopg://postgres:change-me@localhost:5432/arxivpulse

API_KEY=replace-with-a-secure-secret

EMBEDDING_PROVIDER=gemini

GEMINI_API_KEY=
OPENAI_API_KEY=
```

Keep `.env` private and never commit credentials.

### 5. Initialize PostgreSQL

Create the database:

```sql
CREATE DATABASE arxivpulse;
```

Initialize the schema:

```bash
psql -U postgres -d arxivpulse -f schema.sql
```

Ensure `DATABASE_URL` matches your PostgreSQL configuration.

## Run with Docker

Build and start services:

```bash
docker compose up --build -d
```

Check services:

```bash
docker compose ps
```

View API logs:

```bash
docker compose logs -f api
```

Stop services:

```bash
docker compose down
```

Remove containers and persistent database volume:

```bash
docker compose down -v
```

**Warning:** Removing the volume deletes stored database data.

## Run Locally

Start the API:

```bash
uvicorn app.main:app --reload
```

Application:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

Health check:

```text
http://localhost:8000/health
```

## Ingestion CLI

ArXiv Pulse provides a command-line interface for retrieving and storing papers.

### CLI help

```bash
python -m app.ingest.cli --help
```

### Ingest the default category

```bash
python -m app.ingest.cli
```

### Ingest a specific category

```bash
python -m app.ingest.cli --category cs.AI
```

### Fetch 100 papers

```bash
python -m app.ingest.cli --category cs.AI --max-results 100
```

### Configure pagination

```bash
python -m app.ingest.cli --category cs.AI --max-results 500 --page-size 50
```

### Ingest multiple categories

```bash
python -m app.ingest.cli --category cs.AI --category cs.LG --category cs.CL --max-results 100
```

### Schedule recurring ingestion

```bash
python -m app.ingest.cli --category cs.AI --max-results 100 --every-hours 24
```

| Argument | Description |
|---|---|
| `--category` | arXiv category; repeatable |
| `--max-results` | Maximum papers per category |
| `--page-size` | Papers per API request |
| `--every-hours` | Recurring ingestion interval |

## API Reference

Base URL:

```text
http://localhost:8000/api/v1
```

### Health Check

```http
GET /health
```

### Search Papers

```http
GET /api/v1/papers/search?q=transformer&limit=10
```

Filter by category:

```http
GET /api/v1/papers/search?q=machine+learning&limit=10&category=cs.LG
```

| Parameter | Description |
|---|---|
| `q` | Search query |
| `limit` | Result limit (1–50) |
| `category` | Optional arXiv category |

### Index Embeddings

```http
POST /api/v1/papers/index-embeddings?limit=500
```

Required header:

```http
X-API-Key: your-api-key
```

### RAG Question Answering

```http
POST /api/v1/papers/rag
```

Headers:

```http
Content-Type: application/json
X-API-Key: your-api-key
```

Example request:

```json
{
  "question": "What are the latest developments in retrieval augmented generation?",
  "top_k": 5,
  "category": "cs.AI"
}
```

The RAG endpoint retrieves relevant papers and generates an answer using the configured language model when available. Responses include relevant citations.

## AI Provider Configuration

### Google Gemini

```env
EMBEDDING_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
```

### OpenAI

```env
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key
```

### Hash Embedding Fallback

The application supports deterministic hash-based embeddings for development and testing when a hosted embedding provider is unavailable.

Hash embeddings are not equivalent to trained semantic embeddings.

## Search and RAG Pipeline

1. Fetch research papers from arXiv.
2. Parse and validate Atom XML metadata.
3. Store valid papers in PostgreSQL.
4. Generate embeddings for papers.
5. Combine semantic similarity with full-text search.
6. Retrieve relevant papers for a question.
7. Generate an answer using the configured language model.
8. Return the answer with supporting paper citations.

## Database Schema

The schema is defined in `schema.sql`.

| Table | Description |
|---|---|
| `papers` | Research paper metadata |
| `paper_embeddings` | Paper embedding vectors |
| `ingest_runs` | Ingestion execution history |
| `rejected_records` | Invalid or rejected records |

Embeddings are stored as PostgreSQL arrays. Semantic similarity is calculated by the application.

## Testing

Run tests:

```bash
pytest -v
```

Compile application and test modules:

```bash
python -m compileall app tests
```

Validate CLI:

```bash
python -m app.ingest.cli --help
```

## Security

- Protected endpoints require `X-API-Key`.
- API key comparison uses constant-time comparison.
- Credentials are configured through environment variables.
- `.env` must not be committed.
- Use HTTPS when deploying publicly.
- Configure appropriate access controls before exposing the API.

## Current Limitations

- Search uses a bounded collection of recent papers.
- Semantic similarity is calculated in application code.
- Hash embeddings are a development fallback.
- RAG quality depends on retrieved excerpts and the selected language model.
- Full-text PDF extraction is not currently implemented.
- API key authentication does not provide full user management.

## Roadmap

- Full-text PDF ingestion and extraction.
- pgvector integration.
- Improved search ranking and evaluation.
- Saved papers and user collections.
- Background ingestion scheduling.
- Research discovery frontend.
- Advanced filtering by author, date, and category.
- Expanded API and integration test coverage.

## Contributing

Contributions and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Run the test suite.
5. Submit a pull request.

## License

No license has been specified yet. All rights remain with the copyright holder unless a license is added to the repository.
