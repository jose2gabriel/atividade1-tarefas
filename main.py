from datetime import date, datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="API de Lista de Tarefas (To-Do)")


# jeito que os dados chegam quando alguém cria uma tarefa
class TarefaCreate(BaseModel):
    titulo: str
    descricao: str = ""
    tags: List[str] = []


# jeito que os dados chegam quando alguém atualiza uma tarefa
class TarefaUpdate(BaseModel):
    titulo: str
    descricao: str = ""
    concluida: bool = False
    tags: List[str] = []


# jeito que a tarefa sai da API (com id e datas incluídos)
class Tarefa(BaseModel):
    id: int
    titulo: str
    descricao: str
    concluida: bool
    tags: List[str]
    data_criacao: datetime
    data_atualizacao: datetime


# "banco de dados" bem simples: só uma lista na memória.
# reiniciou o servidor, perdeu tudo (tá de boa pra atividade)
tarefas: List[Tarefa] = []
proximo_id = 1


# procura uma tarefa pelo id, devolve None se não achar
def encontrar_tarefa(tarefa_id: int) -> Optional[Tarefa]:
    for tarefa in tarefas:
        if tarefa.id == tarefa_id:
            return tarefa
    return None


@app.post("/tarefas", response_model=Tarefa, status_code=201)
def criar_tarefa(dados: TarefaCreate):
    global proximo_id
    agora = datetime.now()

    # monta a tarefa completa, já com id e datas preenchidos sozinha
    nova_tarefa = Tarefa(
        id=proximo_id,
        titulo=dados.titulo,
        descricao=dados.descricao,
        concluida=False,
        tags=dados.tags,
        data_criacao=agora,
        data_atualizacao=agora,
    )
    tarefas.append(nova_tarefa)
    proximo_id += 1
    return nova_tarefa


@app.get("/tarefas")
def listar_tarefas(
    concluida: Optional[bool] = None,
    tag: Optional[str] = None,
    titulo: Optional[str] = None,
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    ordenar_por: str = "id",
    ordem: str = "asc",
    pagina: int = 1,
    limite: int = 10,
):
    # passo 1: filtro. vai olhando tarefa por tarefa e pulando (continue)
    # quem não passa em algum filtro pedido
    resultado = []
    for tarefa in tarefas:
        if concluida is not None and tarefa.concluida != concluida:
            continue
        if tag is not None and tag not in tarefa.tags:
            continue
        if titulo is not None and titulo.lower() not in tarefa.titulo.lower():
            continue
        if data_inicio is not None and tarefa.data_criacao.date() < data_inicio:
            continue
        if data_fim is not None and tarefa.data_criacao.date() > data_fim:
            continue
        resultado.append(tarefa)

    # passo 2: ordenação. escolhe por qual campo ordenar
    decrescente = ordem == "desc"
    if ordenar_por == "titulo":
        resultado.sort(key=lambda t: t.titulo.lower(), reverse=decrescente)
    elif ordenar_por == "data_criacao":
        resultado.sort(key=lambda t: t.data_criacao, reverse=decrescente)
    elif ordenar_por == "data_atualizacao":
        resultado.sort(key=lambda t: t.data_atualizacao, reverse=decrescente)
    else:
        resultado.sort(key=lambda t: t.id, reverse=decrescente)

    # passo 3: paginação. corta só o pedaço da página pedida
    total = len(resultado)
    inicio = (pagina - 1) * limite
    fim = inicio + limite

    return {
        "pagina": pagina,
        "limite": limite,
        "total": total,
        "tarefas": resultado[inicio:fim],
    }


@app.get("/tarefas/{tarefa_id}", response_model=Tarefa)
def obter_tarefa(tarefa_id: int):
    tarefa = encontrar_tarefa(tarefa_id)
    if tarefa is None:
        # não achou -> devolve erro 404, avisando que não existe
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return tarefa


@app.put("/tarefas/{tarefa_id}", response_model=Tarefa)
def atualizar_tarefa(tarefa_id: int, dados: TarefaUpdate):
    tarefa = encontrar_tarefa(tarefa_id)
    if tarefa is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    # troca os campos e atualiza a data, o resto (id, data_criacao) fica igual
    tarefa.titulo = dados.titulo
    tarefa.descricao = dados.descricao
    tarefa.concluida = dados.concluida
    tarefa.tags = dados.tags
    tarefa.data_atualizacao = datetime.now()
    return tarefa


@app.delete("/tarefas/{tarefa_id}", status_code=204)
def excluir_tarefa(tarefa_id: int):
    tarefa = encontrar_tarefa(tarefa_id)
    if tarefa is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    tarefas.remove(tarefa)
