from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from .config import get_settings


class SpotifyClient:
    """Thin wrapper around Spotipy focused on the data we need."""

    def __init__(self) -> None:
        s = get_settings()
        auth = SpotifyClientCredentials(
            client_id=s.SPOTIFY_CLIENT_ID, client_secret=s.SPOTIFY_CLIENT_SECRET
        )
        self.client = spotipy.Spotify(auth_manager=auth)

    # Artists
    def get_artist(self, artist_id: str) -> Dict[str, Any]:
        return self.client.artist(artist_id)

    def search_artist(self, name: str) -> Optional[Dict[str, Any]]:
        res = self.client.search(q=f"artist:{name}", type="artist", limit=1)
        artists = res.get("artists", {}).get("items", [])
        return artists[0] if artists else None

    # Albums
    def get_artist_albums(
        self, artist_id: str, include_groups: str = "album,single"
    ) -> List[Dict[str, Any]]:
        albums: List[Dict[str, Any]] = []
        results = self.client.artist_albums(
            artist_id, album_type=include_groups, limit=50
        )
        albums.extend(results.get("items", []))
        while results.get("next"):
            results = self.client.next(results)
            albums.extend(results.get("items", []))
        # Deduplicate by id
        seen = set()
        unique = []
        for a in albums:
            if a["id"] not in seen:
                unique.append(a)
                seen.add(a["id"])
        return unique

    def get_album_tracks(self, album_id: str) -> List[Dict[str, Any]]:
        tracks: List[Dict[str, Any]] = []
        results = self.client.album_tracks(album_id, limit=50)
        tracks.extend(results.get("items", []))
        while results.get("next"):
            results = self.client.next(results)
            tracks.extend(results.get("items", []))
        return tracks

    def get_album(self, album_id: str) -> Dict[str, Any]:
        return self.client.album(album_id)
