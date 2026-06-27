from supabase import create_client, Client
from backend.config import settings

_client: Client | None = None


def get_db() -> Client:
    global _client
    if _client is None:
        _client = create_client(settings.supabase_url, settings.supabase_anon_key)
    return _client


def get_admin_db() -> Client:
    """Service-role client — bypasses RLS. Use only for server-side operations."""
    return create_client(settings.supabase_url, settings.supabase_service_key)
