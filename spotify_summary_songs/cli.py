from __future__ import annotations

import typer
from typing import Optional

from .logger import setup_logging
from .pipeline import (
    ensure_schema,
    ingest_artist_by_id,
    ingest_album_by_id,
    fetch_lyrics_for_missing,
    summarize_tracks_missing,
    run_pipeline_for_artist,
    run_pipeline_for_album,
)


app = typer.Typer(
    help="Fetch Spotify data, get lyrics via LRCLIB, summarize, and store in Postgres."
)


@app.callback()
def _init() -> None:
    setup_logging()


@app.command("init-db")
def init_db() -> None:
    """Create database tables if they do not exist."""
    ensure_schema()
    typer.echo("Database initialized.")


@app.command("ingest-artist")
def ingest_artist(
    artist_id: Optional[str] = typer.Argument(
        None, help="Spotify artist ID (positional)"
    ),
    name: Optional[str] = typer.Option(None, "--name", help="Artist name to search"),
) -> None:
    """Ingest an artist's albums and tracks into the database."""
    if not artist_id and not name:
        typer.echo("Provide --artist-id or --name")
        raise typer.Exit(code=2)
    if artist_id:
        ingest_artist_by_id(artist_id)
    else:
        run_pipeline_for_artist(artist_name=name)  # includes lyrics+summary steps
    typer.echo("Artist ingestion complete.")


@app.command("ingest-album")
def ingest_album(album_id: str = typer.Argument(..., help="Spotify album ID")) -> None:
    """Ingest a specific album's tracks into the database."""
    ingest_album_by_id(album_id)
    typer.echo("Album ingestion complete.")


@app.command("fetch-lyrics")
def fetch_lyrics(
    limit: int = typer.Option(
        100, min=1, max=500, help="Max number of tracks to process"
    ),
) -> None:
    """Fetch lyrics for tracks missing lyrics."""
    n = fetch_lyrics_for_missing(limit=limit)
    typer.echo(f"Fetched lyrics for {n} tracks.")


@app.command("summarize")
def summarize(
    limit: int = typer.Option(
        50, min=1, max=200, help="Max number of tracks to summarize"
    ),
) -> None:
    """Summarize tracks that have lyrics and no summary yet."""
    n = summarize_tracks_missing(limit=limit)
    typer.echo(f"Summarized {n} tracks.")


@app.command("pipeline-artist")
def pipeline_artist(
    artist_id: Optional[str] = typer.Argument(
        None, help="Spotify artist ID (positional)"
    ),
    name: Optional[str] = typer.Option(None, "--name", help="Artist name to search"),
) -> None:
    """Ingest artist then fetch lyrics and summarize in one go."""
    run_pipeline_for_artist(artist_id=artist_id, artist_name=name)
    typer.echo("Artist pipeline complete.")


@app.command("pipeline-album")
def pipeline_album(
    album_id: str = typer.Argument(..., help="Spotify album ID"),
) -> None:
    """Ingest album then fetch lyrics and summarize in one go."""
    run_pipeline_for_album(album_id)
    typer.echo("Album pipeline complete.")


if __name__ == "__main__":
    app()
