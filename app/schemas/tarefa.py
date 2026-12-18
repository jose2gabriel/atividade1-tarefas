from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# jeito que os dados chegam quando alguém cria uma tarefa
class TarefaCreate(BaseModel):
    titulo: str
    descricao: str = ''
    tags: list[str] = []


# jeito que os dados chegam quando alguém atualiza uma tarefa
class TarefaUpdate(TarefaCreate):
    concluida: bool = False


# jeito que a tarefa sai da API (com id e datas incluídos)
class TarefaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descricao: str
    concluida: bool
    tags: list[str]
    data_criacao: datetime
    data_atualizacao: datetime


# uma página da listagem
class ListaTarefasResponse(BaseModel):
    pagina: int
    limite: int
    total: int
    tarefas: list[TarefaResponse]


# parâmetros de busca de GET /tarefas
class FiltroTarefa(BaseModel):
    concluida: bool | None = None
    tag: str | None = None
    titulo: str | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    ordenar_por: str = 'id'
    ordem: str = 'asc'
    pagina: int = Field(1, ge=1, le=1_000_000)
    limite: int = Field(10, ge=1, le=100)
