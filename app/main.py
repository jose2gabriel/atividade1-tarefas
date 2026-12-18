from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import criar_tabelas
from app.routers import tarefas


# ao iniciar o servidor, cria as tabelas que ainda não existem
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    criar_tabelas()
    yield


app = FastAPI(title='API de Lista de Tarefas (To-Do)', lifespan=lifespan)

app.include_router(tarefas.router)
