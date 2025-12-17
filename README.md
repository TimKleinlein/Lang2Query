# Lang2Query

Lang2Query is a full-stack application that transforms **natural language medical questions** into **structured queries** and finally into **SQL**.  
It consists of a Django backend that performs LLM-powered query generation and an Angular frontend that provides an interactive GUI for uploading schemas, creating queries, and translating them to SQL.

---

## 🚀 Starting the Application

You can run Lang2Query in two ways:

1. **Using a local virtual environment (Python + Node)**  
2. **Using Docker & Docker Compose**

Choose whichever fits your workflow.

---

## 📦 Prerequesites

Before running the application in **either mode**, you must download the **SapBERT model**.  
The repository does **not** include the model due to its size.

1. Create a directory for the model:

```bash
mkdir -p backend/var/models/sapbert_model
```

2. Download the model (`model.safetensors`) from  
   **HuggingFace SapBERT**: https://huggingface.co/cambridgeltl/SapBERT-from-PubMedBERT-fulltext  
   and place it into:

```
backend/var/models/sapbert_model/
```

---

# ▶️ Option 1: Run Locally (venv + npm)

## 1. Start the Backend

```bash
cd backend
export API_TOKEN="xxx"
export API_URL="https://your-llm-endpoint.example.com"
python manage.py runserver
```

## 2. Start the Frontend

```bash
cd frontend
npm start
```

Then open:

```
http://localhost:4200
```

---

# ▶️ Option 2: Run Using Docker

## 1. Edit environment variables in docker-compose.yml

```yaml
environment:
  API_TOKEN: "your-real-api-token"
  API_URL: "https://your-llm-endpoint.example.com"
```

Ensure the SapBERT model exists at:

```
backend/var/models/sapbert_model/
```

## 2. Build and start everything

```bash
docker-compose up --build
```

Services:
- Backend → http://localhost:8000  
- Frontend → http://localhost:4200  

---

## 📂 Repository Structure

- backend/ — Django application  
- frontend/ — Angular application  
- schema_example/ — Example schema  
- evaluation/ — Application performance evaluation  

---

## ℹ️ Notes

- Ensure API credentials and LLM endpoint are correctly set.  
- GUI Workflow: **Upload Schema → Generate Query → Control/Edit Query → Translate to SQL**  
- An example schema is included.

---

## 📚 Detailed Documentation

To keep the top-level README focused on setup and usage, the detailed documentation for the frontend and backend is provided in separate files:

### 🔵 Frontend Documentation  
Explains how to use the GUI, including schema upload, query generation, query editing, and visualization features.

➡️ **[Frontend Documentation](frontend/README_frontend.md)**

---

### 🟣 Backend Documentation  
Describes the API pipeline, environment variables, and the intermediate query language specification.

➡️ **[Backend Documentation](backend/README_backend.md)**

---

For details about the intermediate query language itself, see:

➡️ `backend/var/query_creation/query-generation-task.md`

