"""Rotas de /tarefas: só endereço, método, entrada e saída."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.controllers import tarefas as controller
from app.database import SessionDep
from app.schemas.tarefa import (
    FiltroTarefa,
    ListaTarefasResponse,
    TarefaCreate,
    TarefaResponse,
    TarefaUpdate,
)

router = APIRouter(prefix='/tarefas', tags=['tarefas'])

# maior inteiro que o banco aceita; acima disso a busca daria erro 500
IdTarefa = Annotated[int, Path(le=2**63 - 1)]


@router.post('', response_model=TarefaResponse, status_code=HTTPStatus.CREATED)
def criar_tarefa(session: SessionDep, dados: TarefaCreate):
    return controller.criar(session, dados)


@router.get('', response_model=ListaTarefasResponse)
def listar_tarefas(
    session: SessionDep, filtro: Annotated[FiltroTarefa, Query()]
):
    return controller.listar(session, filtro)


@router.get('/{tarefa_id}', response_model=TarefaResponse)
def obter_tarefa(session: SessionDep, tarefa_id: IdTarefa):
    return controller.obter(session, tarefa_id)


@router.put('/{tarefa_id}', response_model=TarefaResponse)
def atualizar_tarefa(
    session: SessionDep, tarefa_id: IdTarefa, dados: TarefaUpdate
):
    return controller.atualizar(session, tarefa_id, dados)


@router.delete('/{tarefa_id}', status_code=HTTPStatus.NO_CONTENT)
def excluir_tarefa(session: SessionDep, tarefa_id: IdTarefa):
    controller.excluir(session, tarefa_id)
