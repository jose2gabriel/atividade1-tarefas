"""Fixtures compartilhadas pelos testes da API de tarefas."""

from datetime import datetime, timedelta
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient

import main


class RelogioFalso:
    """Substitui o `datetime` usado em main.py, para o teste controlar a hora.

    Sem isso, duas tarefas criadas em sequência teriam datas quase iguais
    e os testes de ordenação e de data_atualizacao dependeriam da sorte
    (ou de sleep).
    """

    def __init__(self):
        self.agora = datetime(2026, 1, 1, 12, 0, 0)

    def now(self):
        return self.agora

    def definir_dia(self, dia):
        self.agora = datetime(2026, 1, dia, 12, 0, 0)

    def avancar(self, minutos=1):
        self.agora += timedelta(minutes=minutos)


@pytest.fixture(autouse=True)
def banco_limpo(monkeypatch):
    """Cada teste começa sem tarefas e com o contador de ids em 1."""
    monkeypatch.setattr(main, 'tarefas', [])
    monkeypatch.setattr(main, 'proximo_id', 1)


@pytest.fixture
def relogio(monkeypatch):
    relogio = RelogioFalso()
    monkeypatch.setattr(main, 'datetime', relogio)
    return relogio


@pytest.fixture
def client():
    with TestClient(main.app) as cliente:
        yield cliente


@pytest.fixture
def dados_tarefa():
    """Corpo válido para POST /tarefas."""
    return {
        'titulo': 'Estudar Pytest',
        'descricao': 'Ler a documentação de fixtures',
        'tags': ['python', 'estudo'],
    }


@pytest.fixture
def tarefa(client, relogio, dados_tarefa):
    """Uma tarefa já cadastrada."""
    resposta = client.post('/tarefas', json=dados_tarefa)
    assert resposta.status_code == HTTPStatus.CREATED
    return resposta.json()


@pytest.fixture
def varias_tarefas(client, relogio):
    """Quatro tarefas variadas, para testar listagem e filtros.

    id | titulo                | tags            | concluida
    1  | Estudar Python        | python, estudo  | False
    2  | Fazer compras         | casa            | False
    3  | Revisar código python | python          | True
    4  | Corrigir bug          | python, trabalho| False
    """
    modelos = [
        ('Estudar Python', ['python', 'estudo'], False),
        ('Fazer compras', ['casa'], False),
        ('Revisar código python', ['python'], True),
        ('Corrigir bug', ['python', 'trabalho'], False),
    ]
    criadas = []
    for titulo, tags, concluida in modelos:
        relogio.avancar()
        dados = {'titulo': titulo, 'descricao': '', 'tags': tags}
        criada = client.post('/tarefas', json=dados).json()
        if concluida:
            # a API sempre cria como pendente; para concluir é preciso um PUT
            criada = client.put(
                f'/tarefas/{criada["id"]}', json={**dados, 'concluida': True}
            ).json()
        criadas.append(criada)
    return criadas


@pytest.fixture
def tarefas_para_ordenar(client, relogio):
    """Três tarefas em que cada campo produz uma sequência de ids diferente.

    id | titulo  | criada em | atualizada em
    1  | Banana  | dia 3     | dia 4
    2  | abacaxi | dia 1     | dia 6
    3  | cereja  | dia 2     | dia 5

    Assim, se a API ordenar pelo campo errado, o teste falha.
    """
    modelos = [('Banana', 3, 4), ('abacaxi', 1, 6), ('cereja', 2, 5)]
    for titulo, dia_criacao, dia_atualizacao in modelos:
        relogio.definir_dia(dia_criacao)
        criada = client.post('/tarefas', json={'titulo': titulo}).json()
        relogio.definir_dia(dia_atualizacao)
        client.put(f'/tarefas/{criada["id"]}', json={'titulo': titulo})
