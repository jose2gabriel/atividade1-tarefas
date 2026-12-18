"""Testes do que só existe por causa do banco de dados."""

from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import database
from app.main import app
from app.models.tarefa import TagTarefa


def contar_tags(engine):
    with Session(engine) as session:
        return session.scalar(select(func.count(TagTarefa.id)))


def test_tarefa_continua_salva_depois_de_reiniciar(monkeypatch, tmp_path):
    url = f'sqlite:///{tmp_path / "teste.db"}'
    dados = {'titulo': 'Sobreviver', 'tags': ['b', 'a']}

    # cada "with" liga e desliga a aplicação, com uma conexão nova
    monkeypatch.setattr(database, 'engine', database.criar_engine(url))
    with TestClient(app) as client:
        criada = client.post('/tarefas', json=dados).json()
    database.engine.dispose()

    monkeypatch.setattr(database, 'engine', database.criar_engine(url))
    with TestClient(app) as client:
        resposta = client.get(f'/tarefas/{criada["id"]}')
    database.engine.dispose()

    assert resposta.status_code == HTTPStatus.OK
    assert resposta.json() == criada


def test_excluir_tarefa_remove_as_tags_do_banco(client, engine, tarefa):
    assert contar_tags(engine) == len(tarefa['tags'])

    client.delete(f'/tarefas/{tarefa["id"]}')

    assert contar_tags(engine) == 0


def test_trocar_tags_nao_deixa_as_antigas_no_banco(client, engine, tarefa):
    client.put(
        f'/tarefas/{tarefa["id"]}', json={'titulo': 'x', 'tags': ['nova']}
    )

    assert contar_tags(engine) == 1


def test_id_de_tarefa_excluida_nao_e_reaproveitado(client, tarefa):
    client.delete(f'/tarefas/{tarefa["id"]}')

    nova = client.post('/tarefas', json={'titulo': 'Outra'}).json()

    assert nova['id'] == tarefa['id'] + 1


def test_filtrar_titulo_ignora_maiusculas_com_acento(client):
    client.post('/tarefas', json={'titulo': 'Estudar ÁLGEBRA'})

    resposta = client.get('/tarefas', params={'titulo': 'álgebra'})

    assert resposta.json()['total'] == 1


@pytest.mark.parametrize('titulo', ['%', '_'])
def test_filtrar_titulo_trata_curingas_do_sql_como_texto(client, titulo):
    client.post('/tarefas', json={'titulo': 'Sem curinga'})
    client.post('/tarefas', json={'titulo': f'Com {titulo} no meio'})

    resposta = client.get('/tarefas', params={'titulo': titulo})

    assert resposta.json()['total'] == 1


@pytest.mark.parametrize(
    ('campo', 'valor'), [('pagina', 0), ('limite', 0), ('limite', 101)]
)
def test_paginacao_invalida_retorna_422(client, campo, valor):
    resposta = client.get('/tarefas', params={campo: valor})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_id_maior_que_o_banco_aceita_retorna_422(client):
    resposta = client.get(f'/tarefas/{2**63}')

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_pagina_inicial_e_seus_arquivos_sao_servidos(client):
    pagina = client.get('/')

    assert pagina.status_code == HTTPStatus.OK
    assert 'Caderno de tarefas' in pagina.text
    for arquivo in ('style.css', 'app.js'):
        assert f'/static/{arquivo}' in pagina.text
        resposta = client.get(f'/static/{arquivo}')
        assert resposta.status_code == HTTPStatus.OK
