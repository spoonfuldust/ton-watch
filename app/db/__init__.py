from db.session_manager import DatabaseSessionManager
from schemas.database import DBData


def init_db() -> DBData:
    return DatabaseSessionManager().get_db_data()