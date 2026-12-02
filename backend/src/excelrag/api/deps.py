from fastapi import Request

from excelrag.db.health import DatabaseCheck


def get_database_check(request: Request) -> DatabaseCheck:
    """The app owns its checks (set in `create_app`); tests override this with a fake."""
    check: DatabaseCheck = request.app.state.database_check
    return check
