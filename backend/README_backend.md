# Lang2Query Backend

This repository contains the backend for the **Lang2Query** tool.  
It is a Django application that implements a multi-step pipeline for turning natural language into executable queries.

## Overview

The backend provides endpoints for the following steps:

1. **Schema upload & embedding generation** (`generate_embeddings`)  
   Upload a database schema and generate vector embeddings for later retrieval.

2. **Query generation from natural language** (`generate_query`)  
   Take a natural language question or description and generate a structured query in the intermediate query language.

3. **Translation to SQL** (`translate_query`)  
   Translate the generated intermediate query into an executable SQL query.

All of this is wrapped inside a standard Django project so it can be run and extended like any typical Django application.

## Query Language Specification

The syntax and semantics of the custom query language used in this pipeline are documented here:

- `var/query_creation/query-generation-task.md`

This file is the main reference for how queries are structured and interpreted throughout the system.

## Environment Variables

The application uses an LLM endpoint for several steps in the pipeline.  
You must set the appropriate environment variables for:

- The LLM **endpoint URL**
- The corresponding **API key(s)**

These are read at runtime and **must not** be hard-coded in the codebase.

Example (shell):

```bash
export API_URL="https://your-llm-endpoint.example.com"
export API_TOKEN="sk-..."
```

## Running the backend
Make sure your virtual environment is active, dependencies are installed, and the environment variables are set.
Then you can start the Django development server from the project root with:

```python
python manage.py runserver
```