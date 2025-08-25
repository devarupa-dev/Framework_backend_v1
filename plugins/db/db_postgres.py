import psycopg2
import psycopg2.extras
from typing import Any, Dict, Optional, List, Tuple
from .db_base import Database

class PostgresDatabase(Database):

    def _connect(self) -> None:
        try:
            self.conn = psycopg2.connect(
                host=self.config["host"],
                port=self.config.get("port", 5432),
                user=self.config["user"],
                password=self.config["password"],
                dbname=self.config["dbname"]
            )
            self.conn.autocommit = False
            self.cursor = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        except Exception as e:
            raise ConnectionError(f"Failed to connect to PostgreSQL: {e}")
    
    def reconnect(self):
        try:
            self.close()
        except Exception:
            # Print the exceptions/do something 
            pass
        self._connect()

    def _safe_execute(self, func, *args, **kwargs):
        try:
            func(*args, **kwargs)
            self.conn.commit()
        except Exception as e:
            print("Exception error", e)
            self.conn.rollback()
            raise
        
    def execute(self, query, params=None):
        self._safe_execute(self.cursor.execute, query, params)

    def insert(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        self._safe_execute(self.cursor.execute, query, params)

    def update(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        self._safe_execute(self.cursor.execute, query, params)

    def delete(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        self._safe_execute(self.cursor.execute, query, params)

    def batch_insert(self, query: str, param_list: List[Tuple[Any, ...]]) -> None:
        psycopg2.extras.execute_batch(self.cursor, query, param_list)
        self.conn.commit()

    def query_all(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def query_one(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> Optional[Dict[str, Any]]:
        self.cursor.execute(query, params)
        return self.cursor.fetchone()

    def close(self) -> None:
        if hasattr(self, "cursor") and self.cursor:
            self.cursor.close()
        if hasattr(self, "conn") and self.conn:
            self.conn.close()




# # plugins/db/postgres_db.py
# import psycopg2
# from psycopg2.pool import SimpleConnectionPool
# from psycopg2 import OperationalError, InterfaceError, DatabaseError
# from plugins.db.db_base import Database


# class PostgresDB(Database):
#     def __init__(self, config: dict):
#         self.config = config
#         self._init_pool()

#     def _init_pool(self):
#         self.pool = SimpleConnectionPool(
#             minconn=1,
#             maxconn=self.config.get("maxconn", 10),
#             host=self.config["host"],
#             port=self.config.get("port", 5432),
#             user=self.config["user"],
#             password=self.config["password"],
#             dbname=self.config["dbname"]
#         )

#     def _execute(self, func, query, params=None):
#         """
#         Generic safe executor: retries once if connection is broken.
#         """
#         conn = None
#         try:
#             conn = self.pool.getconn()
#             with conn.cursor() as cur:
#                 func(cur, query, params)
#                 conn.commit()
#                 return getattr(cur, "fetchall", lambda: None)()
#         except (OperationalError, InterfaceError, DatabaseError) as e:
#             # Connection is broken -> reset and retry once
#             if conn:
#                 try:
#                     self.pool.putconn(conn, close=True)  # discard bad conn
#                 except Exception:
#                     pass
#             # re-init pool if pool itself is invalid
#             try:
#                 self._init_pool()
#             except Exception:
#                 raise e
#             # retry once
#             conn = self.pool.getconn()
#             with conn.cursor() as cur:
#                 func(cur, query, params)
#                 conn.commit()
#                 return getattr(cur, "fetchall", lambda: None)()
#         finally:
#             if conn:
#                 try:
#                     self.pool.putconn(conn)
#                 except Exception:
#                     pass

#     def insert(self, query: str, params=None):
#         return self._execute(lambda cur, q, p: cur.execute(q, p), query, params)

#     def query_all(self, query: str, params=None):
#         return self._execute(lambda cur, q, p: cur.execute(q, p), query, params)

#     def query_one(self, query: str, params=None):
#         rows = self._execute(lambda cur, q, p: cur.execute(q, p), query, params)
#         return rows[0] if rows else None

#     def close(self):
#         self.pool.closeall()
