from supabase import Client

from app.services.supabase_client import get_supabase_client


class SupabaseService:
    @property
    def client(self) -> Client:
        return get_supabase_client()

    def table(self, name: str):
        return self.client.table(name)
