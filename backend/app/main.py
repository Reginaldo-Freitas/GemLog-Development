from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import auth, library, lists, recommendations

app = FastAPI(
    title="GemLog API",
    description="Backend do GemLog: cadastro/login, biblioteca pessoal de "
    "jogos e avaliações privadas, com catálogo via IGDB e dados no Supabase.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(library.router)
app.include_router(lists.router)
app.include_router(recommendations.router)


@app.get("/health", tags=["infra"])
async def health():
    return {"status": "ok"}
