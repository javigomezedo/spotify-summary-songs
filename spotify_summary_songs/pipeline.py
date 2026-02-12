from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .clients import SpotifyClient
from .db import session_scope, Engine
from .logger import get_logger
from .models import Base, Artist, Album, Track, Lyrics, Summary
from .services.lyrics import LyricsClient
from .services.summarizer import Summarizer

log = get_logger(__name__)


def ensure_schema() -> None:
    Base.metadata.create_all(bind=Engine)
    log.info("Database schema ensured (create_all).")


def _parse_release_date(release_date: Optional[str]) -> Optional[datetime]:
    if not release_date:
        return None
    # Spotify may return YYYY, YYYY-MM, or YYYY-MM-DD
    fmts = ["%Y-%m-%d", "%Y-%m", "%Y"]
    for f in fmts:
        try:
            return datetime.strptime(release_date, f)
        except ValueError:
            continue
    return None


def upsert_artist(session: Session, sp_artist: dict) -> Artist:
    artist = session.scalar(select(Artist).where(Artist.spotify_id == sp_artist["id"]))
    genres = ", ".join(sp_artist.get("genres", []) or [])
    if artist is None:
        artist = Artist(
            spotify_id=sp_artist["id"],
            name=sp_artist["name"],
            popularity=sp_artist.get("popularity"),
            genres_text=genres or None,
        )
        session.add(artist)
    else:
        artist.name = sp_artist.get("name", artist.name)
        artist.popularity = sp_artist.get("popularity", artist.popularity)
        artist.genres_text = genres or artist.genres_text
    return artist


def upsert_album(session: Session, sp_album: dict, artist: Artist) -> Album:
    album = session.scalar(select(Album).where(Album.spotify_id == sp_album["id"]))
    if album is None:
        album = Album(
            spotify_id=sp_album["id"],
            name=sp_album["name"],
            album_type=sp_album.get("album_type"),
            release_date=_parse_release_date(sp_album.get("release_date")),
            artist=artist,
        )
        session.add(album)
    else:
        album.name = sp_album.get("name", album.name)
        album.album_type = sp_album.get("album_type", album.album_type)
        album.release_date = (
            _parse_release_date(sp_album.get("release_date")) or album.release_date
        )
        if album.artist_id != artist.id:
            album.artist = artist
    return album


def upsert_track(
    session: Session, sp_track: dict, artist: Artist, album: Album
) -> Track:
    track = session.scalar(select(Track).where(Track.spotify_id == sp_track["id"]))
    if track is None:
        track = Track(
            spotify_id=sp_track["id"],
            name=sp_track["name"],
            track_number=sp_track.get("track_number"),
            disc_number=sp_track.get("disc_number"),
            duration_ms=sp_track.get("duration_ms"),
            explicit=sp_track.get("explicit"),
            artist=artist,
            album=album,
        )
        session.add(track)
    else:
        track.name = sp_track.get("name", track.name)
        track.track_number = sp_track.get("track_number", track.track_number)
        track.disc_number = sp_track.get("disc_number", track.disc_number)
        track.duration_ms = sp_track.get("duration_ms", track.duration_ms)
        track.explicit = sp_track.get("explicit", track.explicit)
        if track.artist_id != artist.id:
            track.artist = artist
        if track.album_id != album.id:
            track.album = album
    return track


def ingest_artist_by_id(artist_id: str) -> None:
    sp = SpotifyClient()
    ensure_schema()
    with session_scope() as s:
        sp_artist = sp.get_artist(artist_id)
        artist = upsert_artist(s, sp_artist)
        s.flush()

        albums = sp.get_artist_albums(artist_id)
        for sp_album in albums:
            album = upsert_album(s, sp_album, artist)
            s.flush()
            tracks = sp.get_album_tracks(sp_album["id"]) or []
            for sp_track in tracks:
                upsert_track(s, sp_track, artist, album)
        log.info("Ingested artist %s with %d albums.", artist.name, len(albums))


def ingest_album_by_id(album_id: str) -> None:
    sp = SpotifyClient()
    ensure_schema()
    with session_scope() as s:
        # Fetch album details explicitly; album_tracks items do not include 'album' key
        sp_album = sp.get_album(album_id)
        tracks = sp.get_album_tracks(album_id)
        if not tracks:
            log.warning("No tracks found for album %s", album_id)
            return
        primary_artist = (sp_album.get("artists") or [{}])[0]
        sp_artist = (
            sp.get_artist(primary_artist["id"])
            if primary_artist.get("id")
            else primary_artist
        )

        artist = upsert_artist(s, sp_artist)
        s.flush()
        album = upsert_album(s, sp_album, artist)
        s.flush()
        for sp_track in tracks:
            upsert_track(s, sp_track, artist, album)
        log.info(
            "Ingested album %s with %d tracks.",
            sp_album.get("name", album_id),
            len(tracks),
        )


def fetch_lyrics_for_missing(limit: int = 100) -> int:
    ensure_schema()
    client = LyricsClient()
    count = 0
    with session_scope() as s:
        tracks = s.scalars(
            select(Track).where(Track.lyrics == None).limit(limit)  # noqa: E711
        ).all()
        for t in tracks:
            res = client.search(
                track_name=t.name,
                artist_name=t.artist.name if t.artist else "",
                album_name=t.album.name if t.album else None,
                duration_ms=t.duration_ms,
            )
            if res and res.text:
                lyr = Lyrics(
                    track=t, provider=res.provider, language=res.language, text=res.text
                )
                s.add(lyr)
                count += 1
    log.info("Fetched lyrics for %d tracks.", count)
    return count


def summarize_tracks_missing(limit: int = 50) -> int:
    ensure_schema()
    summarizer = Summarizer()
    count = 0
    with session_scope() as s:
        tracks = s.scalars(
            select(Track).join(Lyrics).where(Track.summary == None).limit(limit)  # noqa: E711
        ).all()
        for t in tracks:
            if not t.lyrics:
                continue
            res = summarizer.summarize(
                track_name=t.name,
                artist_name=t.artist.name if t.artist else "",
                lyrics_text=t.lyrics.text,
            )
            s.add(Summary(track=t, model=res.model, summary=res.summary))
            count += 1
    log.info("Summarized %d tracks.", count)
    return count


def run_pipeline_for_artist(
    artist_id: Optional[str] = None, artist_name: Optional[str] = None
) -> None:
    sp = SpotifyClient()
    if artist_name and not artist_id:
        found = sp.search_artist(artist_name)
        if not found:
            raise ValueError(f"Artist not found: {artist_name}")
        artist_id = found["id"]
    if not artist_id:
        raise ValueError("Must provide artist_id or artist_name")

    ingest_artist_by_id(artist_id)
    fetch_lyrics_for_missing()
    summarize_tracks_missing()


def run_pipeline_for_album(album_id: str) -> None:
    ingest_album_by_id(album_id)
    fetch_lyrics_for_missing()
    summarize_tracks_missing()
