"""Liga as rotas aos services e transforma erros em respostas HTTP."""

from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.tarefa import Tarefa
from app.schemas.tarefa import (
    FiltroTarefa,
    ListaTarefasResponse,
    TarefaCreate,
    TarefaUpdate,
)
from app.services import tarefas as service


def _erro_404() -> HTTPException:
    return HTTPException(
        status_code=HTTPStatus.NOT_FOUND, detail='Tarefa não encontrada'
    )


def criar(session: Session, dados: TarefaCreate) -> Tarefa:
    return service.criar(session, dados)


def listar(session: Session, filtro: FiltroTarefa) -> ListaTarefasResponse:
    tarefas, total = service.listar(session, filtro)
    return ListaTarefasResponse(
        pagina=filtro.pagina,
        limite=filtro.limite,
        total=total,
        tarefas=tarefas,
    )


def obter(session: Session, tarefa_id: int) -> Tarefa:
    try:
        return service.buscar(session, tarefa_id)
    except service.TarefaNaoEncontradaError as erro:
        raise _erro_404() from erro


def atualizar(session: Session, tarefa_id: int, dados: TarefaUpdate) -> Tarefa:
    try:
        return service.atualizar(session, tarefa_id, dados)
    except service.TarefaNaoEncontradaError as erro:
        raise _erro_404() from erro


def excluir(session: Session, tarefa_id: int) -> None:
    try:
        service.excluir(session, tarefa_id)
    except service.TarefaNaoEncontradaError as erro:
        raise _erro_404() from erro
