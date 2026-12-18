from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import criar_tabelas
from app.routers import tarefas

PASTA_STATIC = Path(__file__).parent / 'static'


# ao iniciar o servidor, cria as tabelas que ainda não existem
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    criar_tabelas()
    yield


app = FastAPI(title='API de Lista de Tarefas (To-Do)', lifespan=lifespan)

app.include_router(tarefas.router)
app.mount('/static', StaticFiles(directory=PASTA_STATIC), name='static')


@app.get('/', include_in_schema=False)
def pagina_inicial():
    return FileResponse(PASTA_STATIC / 'index.html')
