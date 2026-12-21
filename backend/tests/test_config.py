from app.config import Settings


def test_neon_asyncpg_url_normalization():
    raw = (
        "postgresql://user:pass@ep-demo-pooler.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    s = Settings(database_url=raw)
    out = s.normalized_database_url
    assert out.startswith("postgresql+asyncpg://")
    assert "ssl=require" in out
    assert "sslmode" not in out
    assert "channel_binding" not in out


def test_postgres_scheme_upgrade():
    s = Settings(database_url="postgres://u:p@host/db?sslmode=verify-full")
    assert s.normalized_database_url == "postgresql+asyncpg://u:p@host/db?ssl=require"
