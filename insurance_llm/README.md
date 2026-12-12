# KnowledgeHub Day 32 starter

This is the requested **folder scaffold**, not the completed ingestion implementation.

Copy the trainer-provided PDF/TXT documents into `data/raw/policies`, `data/raw/sops`, and `data/raw/historical_claims`.

## Run the starter API

```powershell
conda env create -f environment.yml
conda activate insurance_env
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs`. The starter exposes only `/health`; ingestion endpoints and tests are to be added during Day 32.
