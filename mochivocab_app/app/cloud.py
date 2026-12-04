"""Hosted authentication and account-scoped PostgreSQL connections."""

import os
from contextvars import ContextVar
from dataclasses import dataclass
from urllib.parse import urlsplit
from uuid import UUID

import jwt
from fastapi import HTTPException
from psycopg import Cursor, OperationalError
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout


account_id: ContextVar[str | None] = ContextVar("account_id", default=None)


@dataclass(frozen=True)
class CloudConfig:
    database_url: str
    supabase_url: str
    publishable_key: str
    hostname: str

    @classmethod
    def from_environment(cls):
        if os.getenv("BANHGAU_MODE") != "cloud":
            return None
        names = ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY")
        values = {name: os.getenv(name, "") for name in names}
        missing = [name for name, value in values.items() if not value]
        hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME") or os.getenv("BANHGAU_HOSTNAME", "")
        if not hostname:
            missing.append("RENDER_EXTERNAL_HOSTNAME or BANHGAU_HOSTNAME")
        if missing:
            raise RuntimeError("Missing cloud configuration: " + ", ".join(missing))
        supabase_url = values["SUPABASE_URL"].rstrip("/")
        parsed = urlsplit(supabase_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.path or parsed.query or parsed.fragment:
            raise RuntimeError("SUPABASE_URL must be the HTTPS project origin")
        if not values["SUPABASE_PUBLISHABLE_KEY"].startswith("sb_publishable_"):
            raise RuntimeError("Configure the public Supabase publishable key")
        return cls(values["DATABASE_URL"], supabase_url, values["SUPABASE_PUBLISHABLE_KEY"], hostname)


class TokenVerifier:
    def __init__(self, project_url: str):
        self.issuer = project_url + "/auth/v1"
        self.keys = jwt.PyJWKClient(self.issuer + "/.well-known/jwks.json", timeout=5)

    def verify(self, authorization: str) -> str:
        scheme, _, token = authorization.partition(" ")
        if scheme.casefold() != "bearer" or not token or len(token) > 8192:
            raise HTTPException(401, "Hãy đăng nhập để tiếp tục.")
        try:
            if jwt.get_unverified_header(token).get("alg") not in {"ES256", "RS256"}:
                raise jwt.InvalidTokenError("Unsupported signing algorithm")
            key = self.keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(token, key, algorithms=["ES256", "RS256"], issuer=self.issuer,
                                audience="authenticated", options={"require": ["exp", "iss", "aud", "sub"]})
            provider = claims.get("app_metadata")
            if (claims.get("role") != "authenticated" or claims.get("is_anonymous") is True
                    or not isinstance(provider, dict) or provider.get("provider") != "google"):
                raise jwt.InvalidTokenError("A Google learner account is required")
            return str(UUID(claims["sub"]))
        except jwt.PyJWKClientConnectionError as exc:
            raise HTTPException(503, "Dịch vụ đăng nhập đang bận. Hãy thử lại.") from exc
        except (jwt.PyJWTError, ValueError, TypeError) as exc:
            raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.") from exc


class LearnerCursor(Cursor):
    """Use the existing parameterized learning queries on PostgreSQL."""

    def execute(self, query, params=None, **kwargs):
        if isinstance(query, str):
            query = query.replace("?", "%s")
        return super().execute(query, params, **kwargs)

    def executemany(self, query, params_seq, **kwargs):
        if isinstance(query, str):
            query = query.replace("?", "%s")
        return super().executemany(query, params_seq, **kwargs)


class CheckedOutConnection:
    def __init__(self, pool: ConnectionPool, owner: str):
        self.pool = pool
        self.connection = pool.getconn()
        try:
            self.connection.execute("SET LOCAL search_path TO banhgau, pg_catalog")
            self.connection.execute("SELECT set_config('banhgau.user_id', %s, true)", (owner,))
        except Exception:
            self.close()
            raise

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def __enter__(self):
        return self

    def __exit__(self, error_type, *_):
        if error_type is None:
            self.connection.commit()
        else:
            self.connection.rollback()

    def close(self):
        connection = self.connection
        if connection is not None:
            self.connection = None
            try:
                if connection.info.transaction_status in (TransactionStatus.INTRANS, TransactionStatus.INERROR):
                    connection.rollback()
            finally:
                self.pool.putconn(connection)


class LearnerDatabase:
    def __init__(self, url: str, *, sslmode: str = "verify-full"):
        from certifi import where
        root_certificate = os.getenv("BANHGAU_DATABASE_CA_FILE") or where()
        self.pool = ConnectionPool(url, min_size=1, max_size=4, timeout=5, open=False,
                                   kwargs={"row_factory": dict_row, "cursor_factory": LearnerCursor,
                                           "connect_timeout": 5, "sslmode": sslmode, "sslrootcert": root_certificate,
                                           "prepare_threshold": None})

    def open(self):
        self.pool.open()
        with self.pool.connection() as conn:
            role = conn.execute("SELECT current_user AS name, rolbypassrls, rolsuper FROM pg_roles WHERE rolname = current_user").fetchone()
            if not role or role["name"] != "banhgau_app" or role["rolbypassrls"] or role["rolsuper"]:
                raise RuntimeError("Cloud runtime must use the restricted banhgau_app PostgreSQL role")
            tables = conn.execute("""
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_catalog.pg_class WHERE relnamespace = 'banhgau'::regnamespace
                AND relname IN ('notebook', 'user_vocabulary', 'review_history', 'review_log', 'learner_settings')
            """).fetchall()
            if len(tables) != 5 or any(not row["relrowsecurity"] or not row["relforcerowsecurity"] for row in tables):
                raise RuntimeError("Apply the Bánh Gấu migration before starting cloud mode")
            conn.execute("SELECT preferences FROM banhgau.learner_settings LIMIT 1")

    def connect(self):
        owner = account_id.get()
        if owner is None:
            raise RuntimeError("Missing authenticated account for learning data")
        return CheckedOutConnection(self.pool, owner)

    def check(self) -> bool:
        try:
            with self.pool.connection(timeout=2) as conn:
                conn.execute("SELECT 1")
            return True
        except (OperationalError, PoolTimeout):
            return False
