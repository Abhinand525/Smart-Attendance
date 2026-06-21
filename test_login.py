from database.session import get_db_manager
from database.auth import AuthenticationService

db = get_db_manager()

with db.session_scope() as s:
    auth = AuthenticationService(s)
    ok, user, msg = auth.login("admin", "admin123")
    print(ok, msg)
