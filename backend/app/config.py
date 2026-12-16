import os

from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_ANON_KEY = os.environ["SUPABASE_ANON_KEY"]

IGDB_CLIENT_ID = os.environ["IGDB_CLIENT_ID"]
IGDB_CLIENT_SECRET = os.environ["IGDB_CLIENT_SECRET"]

# IA local (Ollama). Estas têm valor padrão, então o .env pode omiti-las.
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "60"))


def get_supabase_client(access_token: str | None = None) -> Client:
    """Cria um client do Supabase.

    Quando um access_token do usuário autenticado é informado, o PostgREST
    passa a enxergar as requisições como aquele usuário (auth.uid()), o que
    faz as políticas de RLS das tabelas 'biblioteca_jogo' e 'avaliacao'
    restringirem automaticamente os dados à própria pessoa.
    """
    client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    if access_token:
        client.postgrest.auth(access_token)
    return client
