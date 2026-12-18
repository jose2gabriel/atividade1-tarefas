"""Regras de negócio das tarefas. Aqui não entra nada de HTTP."""

from datetime import datetime, time

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.tarefa import TagTarefa, Tarefa
from app.schemas.tarefa import FiltroTarefa, TarefaCreate, TarefaUpdate


class TarefaNaoEncontradaError(Exception):
    """Não existe tarefa com o id pedido."""


def agora() -> datetime:
    return datetime.now()


def criar(session: Session, dados: TarefaCreate) -> Tarefa:
    momento = agora()
    tarefa = Tarefa(
        titulo=dados.titulo,
        descricao=dados.descricao,
        concluida=False,
        tags=dados.tags,
        data_criacao=momento,
        data_atualizacao=momento,
    )
    session.add(tarefa)
    session.commit()
    return tarefa


def buscar(session: Session, tarefa_id: int) -> Tarefa:
    tarefa = session.get(Tarefa, tarefa_id)
    if tarefa is None:
        raise TarefaNaoEncontradaError
    return tarefa


def listar(session: Session, filtro: FiltroTarefa) -> tuple[list[Tarefa], int]:
    """Devolve as tarefas da página pedida e o total encontrado."""
    consulta = _filtrar(select(Tarefa), filtro)
    total = session.scalar(
        select(func.count()).select_from(consulta.subquery())
    )
    pagina = (
        _ordenar(consulta, filtro)
        .offset((filtro.pagina - 1) * filtro.limite)
        .limit(filtro.limite)
    )
    return list(session.scalars(pagina)), total or 0


def atualizar(session: Session, tarefa_id: int, dados: TarefaUpdate) -> Tarefa:
    tarefa = buscar(session, tarefa_id)
    # troca os campos e a data; id e data_criacao ficam iguais
    tarefa.titulo = dados.titulo
    tarefa.descricao = dados.descricao
    tarefa.concluida = dados.concluida
    tarefa.tags = dados.tags
    tarefa.data_atualizacao = agora()
    session.commit()
    return tarefa


def excluir(session: Session, tarefa_id: int) -> None:
    session.delete(buscar(session, tarefa_id))
    session.commit()


def _filtrar(consulta: Select, filtro: FiltroTarefa) -> Select:
    # cada where a mais vira um AND: os filtros se combinam
    if filtro.concluida is not None:
        consulta = consulta.where(Tarefa.concluida == filtro.concluida)
    if filtro.tag is not None:
        consulta = consulta.where(
            Tarefa.tags_salvas.any(TagTarefa.nome == filtro.tag)
        )
    if filtro.titulo is not None:
        consulta = consulta.where(
            Tarefa.titulo.icontains(filtro.titulo, autoescape=True)
        )
    if filtro.data_inicio is not None:
        inicio = datetime.combine(filtro.data_inicio, time.min)
        consulta = consulta.where(Tarefa.data_criacao >= inicio)
    if filtro.data_fim is not None:
        fim = datetime.combine(filtro.data_fim, time.max)
        consulta = consulta.where(Tarefa.data_criacao <= fim)
    return consulta


def _ordenar(consulta: Select, filtro: FiltroTarefa) -> Select:
    colunas = {
        'titulo': func.lower(Tarefa.titulo),
        'data_criacao': Tarefa.data_criacao,
        'data_atualizacao': Tarefa.data_atualizacao,
    }
    # campo desconhecido cai na ordenação por id
    coluna = colunas.get(filtro.ordenar_por, Tarefa.id)
    if filtro.ordem == 'desc':
        coluna = coluna.desc()
    # o id desempata, para a paginação não repetir nem pular tarefas
    return consulta.order_by(coluna, Tarefa.id)
