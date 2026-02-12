Spotify Summary Songs

Overview
- Fetch tracks for a given Spotify artist or album
- Retrieve lyrics (best-effort) via the public LRCLIB API
- Summarize each song using OpenAI or a local LLM (LM Studio), with a simple heuristic fallback
- Persist artists, albums, tracks, lyrics, and summaries in Postgres

Important note about lyrics
Spotify’s Web API does not provide lyrics. This project uses LRCLIB (a public lyrics API) as a best-effort source for lyrics. Availability and accuracy may vary by song and region. Please make sure your usage complies with LRCLIB’s terms and any relevant copyright laws in your jurisdiction.

Tech stack
- Python 3.12
- uv for dependency management and running the app
- Spotipy (Spotify Web API client)
- SQLAlchemy + psycopg2 (Postgres)
- Typer (CLI)
- OpenAI or Local LLM via LM Studio (optional, for higher-quality summaries)
- Docker Compose (Postgres database)

Project layout
- spotify_summary_songs/
  - cli.py: Typer CLI entrypoints
  - pipeline.py: ingestion + processing pipeline
  - clients.py: Spotify client wrapper
  - services/lyrics.py: LRCLIB lyrics fetcher
  - services/summarizer.py: OpenAI or local fallback summarizer
  - db.py, models.py: SQLAlchemy setup and models
  - config.py: settings loaded from .env

Prerequisites
- Docker and Docker Compose
- Python 3.12
- uv installed
  - macOS: brew install uv
  - or follow: https://docs.astral.sh/uv/getting-started/installation

Setup
1) Copy environment file and fill in values
   cp .env.example .env
   - Get Spotify credentials by creating an app at: https://developer.spotify.com/dashboard
   - OPENAI_API_KEY is optional. If omitted, a simple local fallback summarizer will be used.

2) Start Postgres via Docker Compose
   docker compose up -d

3) Create a virtual environment and install dependencies with uv
   uv venv
   uv sync

4) Initialize the database schema (using uv run and the CLI entrypoint)
   uv run spotify-summary-songs init-db

Usage (via uv run)
- Run the full pipeline for an artist by name (searches Spotify, ingests albums/tracks, fetches lyrics, summarizes):
  uv run spotify-summary-songs pipeline-artist --name "Coldplay"

- Or run the pipeline for an artist by Spotify ID (positional):
  uv run spotify-summary-songs pipeline-artist <ARTIST_ID>

- Run the full pipeline for a specific album by Spotify ID:
  uv run spotify-summary-songs pipeline-album <ALBUM_ID>

- If you want to control steps manually:
  # 1) Only ingest
  uv run spotify-summary-songs ingest-artist --name "Coldplay"
  uv run spotify-summary-songs ingest-album <ALBUM_ID> # 0VgV2hz9fHoJBLKbqtj9cn -> Cowboys de la A3

  # 2) Fetch lyrics for tracks missing lyrics
  uv run spotify-summary-songs fetch-lyrics --limit 100

  # 3) Summarize tracks that have lyrics and no summary yet
  uv run spotify-summary-songs summarize --limit 50

Configuration
- Edit .env (or environment variables) to configure runtime:
  - SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET (required)
  - DATABASE_URL (defaults to postgresql+psycopg2://postgres:postgres@localhost:5432/spotify_summary)
  - SUMMARY_PROVIDER (openai|local). Set to 'local' to use a local LLM server.
  - OPENAI_API_KEY and OPENAI_MODEL (optional; enables GPT-based summaries when SUMMARY_PROVIDER=openai)
  - LOCAL_LLM_BASE_URL (default: http://127.0.0.1:1234)
  - LOCAL_LLM_MODEL (default: qwen/qwen3-vl-8b)
  - LOCAL_LLM_TEMPERATURE (default: 0.3)
  - LRCLIB_BASE_URL (default: https://lrclib.net/api)
  - LOG_LEVEL (default: INFO)

 Local LLM (LM Studio) usage
 - Start your LM Studio server exposing POST /api/v1/chat at LOCAL_LLM_BASE_URL.
 - Set in your .env:
     SUMMARY_PROVIDER=local
     LOCAL_LLM_BASE_URL=http://127.0.0.1:1234
     LOCAL_LLM_MODEL=qwen/qwen3-vl-8b
     LOCAL_LLM_TEMPERATURE=0.3
 - The app will route summarization requests to the local server with payload:
     {"model": "<LOCAL_LLM_MODEL>", "input": "<prompt>", "temperature": <LOCAL_LLM_TEMPERATURE>}
 - Fallback: if the local server fails or is unreachable, a lightweight heuristic summarizer is used.

Data model (tables)
- artists (spotify_id, name, popularity, genres_text)
- albums (spotify_id, name, album_type, release_date, artist_id)
- tracks (spotify_id, name, track_number, disc_number, duration_ms, explicit, artist_id, album_id)
- lyrics (track_id unique, provider, language, text)
- summaries (track_id unique, model, summary)

Common troubleshooting
- Can’t connect to DB: ensure Docker is running and port 5432 is free. If you already have Postgres running on 5432,
  either stop it or change the docker-compose port mapping (e.g., 5433:5432) and update DATABASE_URL accordingly.
- No lyrics found: not all songs are available in LRCLIB; try another track/artist.
- OpenAI errors: ensure OPENAI_API_KEY is set; otherwise, the local fallback is used.

Development notes
- This project uses python -m build rules via Hatchling in pyproject.toml and uv for environment/dependency management.
- You can run any command with the project venv using uv run <command>.
- If you prefer module-style invocation instead of the console script, you can also run:
  uv run -m spotify_summary_songs.cli <command>

License and attribution
- This project is for educational and personal use. Make sure you respect Spotify’s and LRCLIB’s terms, and applicable copyright laws.

