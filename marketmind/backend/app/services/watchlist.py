from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import WatchlistItem


class WatchlistService:
    def __init__(self, sessions: sessionmaker[Session]):
        self._sessions = sessions

    def ids(self) -> list[str]:
        """Asset ids in the order they were added."""
        with self._sessions() as session:
            return list(
                session.scalars(select(WatchlistItem.asset_id).order_by(WatchlistItem.added_at))
            )

    def add(self, asset_id: str) -> None:
        with self._sessions.begin() as session:
            if session.get(WatchlistItem, asset_id) is None:
                session.add(WatchlistItem(asset_id=asset_id))

    def remove(self, asset_id: str) -> None:
        with self._sessions.begin() as session:
            item = session.get(WatchlistItem, asset_id)
            if item:
                session.delete(item)
