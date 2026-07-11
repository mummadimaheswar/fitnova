# FitNova Sales Intelligence

Minimal prototype for analyzing sales calls end to end.

## What It Does

- Upload audio
- Transcribe speech
- Diarize speakers
- Analyze the transcript with Gemini
- Score the call
- Show results in Streamlit

## Structure

- `app/database.py` - PostgreSQL session management
- `app/models.py` - SQLAlchemy models
- `app/schemas.py` - Pydantic schemas
- `app/utils.py` - Shared helpers
- `app/prompts.py` - Gemini prompts
- `app/transcription.py` - Faster-Whisper transcription
- `app/diarization.py` - Speaker diarization
- `app/analysis.py` - Gemini analysis
- `app/pipeline.py` - Processing flow
- `app/api.py` - FastAPI app
- `dashboard/dashboard.py` - Streamlit dashboard
- `run.py` - API entrypoint
- `streamlit_app.py` - Streamlit entrypoint

## Install

```bash
pip install -r requirements.txt
```

## Environment

Create `.env` with:

```env
DATABASE_URL=postgresql://postgres:root@localhost:5432/fitnova
GEMINI_API_KEY=your_key_here
```

## Run

```bash
python run.py
```

```bash
streamlit run streamlit_app.py
```

## Notes

- PostgreSQL must be running locally.
- Gemini is optional; mock fallback is used if the key is missing.
- The code is intentionally compact for an internship take-home prototype.