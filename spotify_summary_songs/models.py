from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Date, Integer, Boolean, Text, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    popularity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    genres_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    albums: Mapped[list[Album]] = relationship("Album", back_populates="artist", cascade="all, delete-orphan")  # type: ignore[name-defined]
    tracks: Mapped[list[Track]] = relationship("Track", back_populates="artist")  # type: ignore[name-defined]


class Album(Base):
    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    album_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    release_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)

    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), index=True)
    artist: Mapped[Artist] = relationship("Artist", back_populates="albums")  # type: ignore[name-defined]

    tracks: Mapped[list[Track]] = relationship("Track", back_populates="album", cascade="all, delete-orphan")  # type: ignore[name-defined]


class Track(Base):
    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    track_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    disc_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    explicit: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), index=True)
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id", ondelete="CASCADE"), index=True)

    artist: Mapped[Artist] = relationship("Artist", back_populates="tracks")  # type: ignore[name-defined]
    album: Mapped[Album] = relationship("Album", back_populates="tracks")  # type: ignore[name-defined]

    lyrics: Mapped[Optional[Lyrics]] = relationship("Lyrics", back_populates="track", uselist=False, cascade="all, delete-orphan")  # type: ignore[name-defined]
    summary: Mapped[Optional[Summary]] = relationship("Summary", back_populates="track", uselist=False, cascade="all, delete-orphan")  # type: ignore[name-defined]


class Lyrics(Base):
    __tablename__ = "lyrics"
    __table_args__ = (UniqueConstraint("track_id", name="uq_lyrics_track"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    track_id: Mapped[int] = mapped_column(ForeignKey("tracks.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(50))
    language: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(default=func.now())

    track: Mapped[Track] = relationship("Track", back_populates="lyrics")  # type: ignore[name-defined]


class Summary(Base):
    __tablename__ = "summaries"
    __table_args__ = (UniqueConstraint("track_id", name="uq_summaries_track"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    track_id: Mapped[int] = mapped_column(ForeignKey("tracks.id", ondelete="CASCADE"), index=True)
    model: Mapped[str] = mapped_column(String(100))
    summary: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=func.now())

    track: Mapped[Track] = relationship("Track", back_populates="summary")  # type: ignore[name-defined]
