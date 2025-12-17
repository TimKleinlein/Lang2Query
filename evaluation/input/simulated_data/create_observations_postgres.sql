-- PostgreSQL DDL for observations table
CREATE TABLE IF NOT EXISTS public.observations (
    patient_id TEXT NOT NULL,
    ontology_id TEXT NOT NULL,
    value TEXT NOT NULL,
    "timestamp" DATE NOT NULL
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_observations_patient ON public.observations (patient_id);
CREATE INDEX IF NOT EXISTS idx_observations_time ON public.observations ("timestamp");
CREATE INDEX IF NOT EXISTS idx_observations_ontology ON public.observations (ontology_id);

-- Load data (option 1: from server-side path)
-- COPY public.observations (patient_id, ontology_id, value, "timestamp")
-- FROM '/absolute/path/to/synthetic_observations.csv' WITH (FORMAT csv, HEADER true);

-- Load data (option 2: from local machine) using psql:
-- \copy public.observations (patient_id, ontology_id, value, "timestamp")
-- FROM '/Users/timkleinlein/FedDB/QueryGeneration/EvaluationEntirePipeline/InputFiles/Evaluation/daibetes/simulated_data/synthetic_observations.csv' WITH (FORMAT csv, HEADER true);
