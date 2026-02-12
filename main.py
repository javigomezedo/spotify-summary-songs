"""
Programmatic entrypoints for the project so you can call functions directly, e.g.:

    import main
    main.pipeline_artist(name="Coldplay")
    main.ingest_album("<ALBUM_ID>")

If you prefer CLI usage, you can still run the Typer app from spotify_summary_songs/cli.py.
"""

from typing import Optional

from spotify_summary_songs.logger import setup_logging
from spotify_summary_songs.pipeline import (
    ensure_schema,
    ingest_artist_by_id,
    ingest_album_by_id,
    fetch_lyrics_for_missing,
    summarize_tracks_missing,
    run_pipeline_for_artist as _run_pipeline_for_artist,
    run_pipeline_for_album as _run_pipeline_for_album,
)
import main


setup_logging()


def init_db() -> None:
    """Create database tables if they do not exist."""
    ensure_schema()


def ingest_artist(artist_id: Optional[str] = None, name: Optional[str] = None) -> None:
    """Ingest an artist's albums and tracks.

    Provide either artist_id or name (to search on Spotify).
    """
    if not artist_id and not name:
        raise ValueError("Provide artist_id or name")
    if artist_id:
        ingest_artist_by_id(artist_id)
    else:
        _run_pipeline_for_artist(artist_name=name)  # includes lyrics+summary steps


def ingest_album(album_id: str) -> None:
    """Ingest a specific album's tracks by Spotify album ID."""
    if not album_id:
        raise ValueError("album_id is required")
    ingest_album_by_id(album_id)


def fetch_lyrics(limit: int = 100) -> int:
    """Fetch lyrics for tracks missing lyrics. Returns number of tracks processed."""
    return fetch_lyrics_for_missing(limit=limit)


def summarize(limit: int = 50) -> int:
    """Summarize tracks that have lyrics and no summary yet. Returns number of tracks processed."""
    return summarize_tracks_missing(limit=limit)


def pipeline_artist(
    artist_id: Optional[str] = None, name: Optional[str] = None
) -> None:
    """Run full pipeline for an artist (ingest -> lyrics -> summarize)."""
    _run_pipeline_for_artist(artist_id=artist_id, artist_name=name)


def pipeline_album(album_id: str) -> None:
    """Run full pipeline for an album (ingest -> lyrics -> summarize)."""
    _run_pipeline_for_album(album_id)


if __name__ == "__main__":
    # Intentionally do nothing to encourage direct function calls.
    # Examples:
    #   import main; main.init_db()
    #   import main; main.pipeline_artist(name="Coldplay")
    #   import main; main.ingest_album("<ALBUM_ID>")
    main.pipeline_album(
        "0VgV2hz9fHoJBLKbqtj9cn"
    )  # 0VgV2hz9fHoJBLKbqtj9cn -> Cowboys de la A3.
    pass
