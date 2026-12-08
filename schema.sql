CREATE TABLE IF NOT EXISTS papers (
    arxiv_id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    abstract TEXT NOT NULL,
    publicated_at DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    pdf_url VARCHAR(255) NOT NULL,
    authors TEXT NOT NULL,
    primary_category TEXT NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    search_vector TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(abstract, ''))
    ) STORED
);

CREATE INDEX idx_papers_search ON papers USING GIN (search_vector);
CREATE INDEX idx_papers_publicated ON papers(publicated_at DESC);

create table if not exists ingest_runs (
    id SERIAL PRIMARY KEY,
    category VARCHAR(255) NOT NULL,
    starrted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) NOT NULL default 'running'
        check (status in ('running', 'completed', 'failed')),
    fetched INT NOT NULL default 0,
    inserted INT NOT NULL default 0,
    updated INT NOT NULL default 0,
    rejected INT NOT NULL default 0,
    error TEXT

);

CREATE TABLE IF NOT EXISTS rejected_records (
    id         SERIAL PRIMARY KEY,
    run_id     INT NOT NULL REFERENCES ingest_runs(id) ON DELETE CASCADE,
    arxiv_id   TEXT,                          
    reason     TEXT NOT NULL,
    raw        TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS paper_embeddings (
    arxiv_id   TEXT NOT NULL REFERENCES papers(arxiv_id) ON DELETE CASCADE,
    model      TEXT NOT NULL,
    embedding  DOUBLE PRECISION[] NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (arxiv_id, model)
);