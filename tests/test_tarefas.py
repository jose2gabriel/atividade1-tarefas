"""Testes automatizados da API de tarefas."""

from datetime import datetime
from http import HTTPStatus

import pytest

CAMPOS_TAREFA = {
    'id',
    'titulo',
    'descricao',
    'concluida',
    'tags',
    'data_criacao',
    'data_atualizacao',
}
ID_INEXISTENTE = 999


def listar(client, **parametros):
    """Faz GET /tarefas e devolve só a lista de tarefas da página."""
    resposta = client.get('/tarefas', params=parametros)
    assert resposta.status_code == HTTPStatus.OK
    return resposta.json()['tarefas']


def ids(tarefas):
    return [tarefa['id'] for tarefa in tarefas]


def campos_com_erro(resposta):
    """Nomes dos campos apontados em uma resposta 422 do FastAPI."""
    return [erro['loc'][-1] for erro in resposta.json()['detail']]


# --------------------------------------------------------------------------
# Criação: POST /tarefas
# --------------------------------------------------------------------------


def test_criar_tarefa_com_dados_validos(client, dados_tarefa):
    resposta = client.post('/tarefas', json=dados_tarefa)

    assert resposta.status_code == HTTPStatus.CREATED
    tarefa = resposta.json()
    assert tarefa['titulo'] == dados_tarefa['titulo']
    assert tarefa['descricao'] == dados_tarefa['descricao']
    assert tarefa['tags'] == dados_tarefa['tags']


def test_tarefa_criada_contem_campos_obrigatorios(client, dados_tarefa):
    tarefa = client.post('/tarefas', json=dados_tarefa).json()

    assert set(tarefa) == CAMPOS_TAREFA


def test_criar_tarefa_gera_id_automaticamente(client, dados_tarefa):
    primeira = client.post('/tarefas', json=dados_tarefa).json()
    segunda = client.post('/tarefas', json=dados_tarefa).json()

    assert isinstance(primeira['id'], int)
    assert primeira['id'] != segunda['id']


def test_criar_tarefa_ignora_id_enviado_pelo_cliente(client, dados_tarefa):
    tarefa = client.post('/tarefas', json={**dados_tarefa, 'id': 500}).json()

    assert tarefa['id'] == 1


def test_tarefa_criada_comeca_pendente(client, dados_tarefa):
    tarefa = client.post('/tarefas', json=dados_tarefa).json()

    assert tarefa['concluida'] is False


def test_criar_tarefa_preenche_datas_automaticamente(
    client, relogio, dados_tarefa
):
    tarefa = client.post('/tarefas', json=dados_tarefa).json()

    assert datetime.fromisoformat(tarefa['data_criacao']) == relogio.agora
    assert datetime.fromisoformat(tarefa['data_atualizacao']) == relogio.agora


def test_criar_tarefa_com_varias_tags(client):
    tags = ['python', 'estudo', 'faculdade']

    resposta = client.post('/tarefas', json={'titulo': 'Tarefa', 'tags': tags})

    assert resposta.status_code == HTTPStatus.CREATED
    assert resposta.json()['tags'] == tags


def test_criar_tarefa_apenas_com_titulo_usa_valores_padrao(client):
    resposta = client.post('/tarefas', json={'titulo': 'Só título'})

    assert resposta.status_code == HTTPStatus.CREATED
    assert not resposta.json()['descricao']
    assert resposta.json()['tags'] == []


def test_criar_tarefa_sem_titulo_retorna_422(client):
    resposta = client.post('/tarefas', json={'descricao': 'Sem título'})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['titulo']
    assert listar(client) == []


# --------------------------------------------------------------------------
# Consulta: GET /tarefas e GET /tarefas/{id}
# --------------------------------------------------------------------------


def test_listar_sem_tarefas_retorna_lista_vazia(client):
    resposta = client.get('/tarefas')

    assert resposta.status_code == HTTPStatus.OK
    assert resposta.json()['tarefas'] == []
    assert resposta.json()['total'] == 0


def test_listar_retorna_todas_as_tarefas(client, varias_tarefas):
    assert listar(client) == varias_tarefas


def test_tarefas_listadas_contem_campos_esperados(client, varias_tarefas):
    tarefas = listar(client)

    assert tarefas
    for tarefa in tarefas:
        assert set(tarefa) == CAMPOS_TAREFA


def test_quantidade_listada_corresponde_a_cadastrada(client, varias_tarefas):
    corpo = client.get('/tarefas').json()

    assert len(corpo['tarefas']) == len(varias_tarefas)
    assert corpo['total'] == len(varias_tarefas)


def test_listar_com_paginacao(client, varias_tarefas):
    corpo = client.get('/tarefas', params={'pagina': 2, 'limite': 3}).json()

    assert corpo == {
        'pagina': 2,
        'limite': 3,
        'total': len(varias_tarefas),
        'tarefas': varias_tarefas[3:],
    }


def test_consultar_tarefa_existente(client, varias_tarefas):
    esperada = varias_tarefas[1]

    resposta = client.get(f'/tarefas/{esperada["id"]}')

    assert resposta.status_code == HTTPStatus.OK
    assert resposta.json() == esperada


def test_consultar_tarefa_inexistente(client, tarefa):
    resposta = client.get(f'/tarefas/{ID_INEXISTENTE}')

    assert resposta.status_code == HTTPStatus.NOT_FOUND
    assert resposta.json()['detail'] == 'Tarefa não encontrada'


# --------------------------------------------------------------------------
# Atualização: PUT /tarefas/{id}
# --------------------------------------------------------------------------


def test_atualizar_titulo_e_descricao(client, tarefa):
    url = f'/tarefas/{tarefa["id"]}'

    resposta = client.put(
        url, json={'titulo': 'Novo título', 'descricao': 'Nova descrição'}
    )

    assert resposta.status_code == HTTPStatus.OK
    # consulta de novo para garantir que a mudança foi salva
    salva = client.get(url).json()
    assert salva == resposta.json()
    assert salva['id'] == tarefa['id']
    assert salva['titulo'] == 'Novo título'
    assert salva['descricao'] == 'Nova descrição'


def test_atualizar_tarefa_de_pendente_para_concluida(
    client, tarefa, dados_tarefa
):
    assert tarefa['concluida'] is False
    url = f'/tarefas/{tarefa["id"]}'

    resposta = client.put(url, json={**dados_tarefa, 'concluida': True})

    assert resposta.status_code == HTTPStatus.OK
    assert client.get(url).json()['concluida'] is True


def test_atualizar_tags(client, tarefa, dados_tarefa):
    url = f'/tarefas/{tarefa["id"]}'

    resposta = client.put(
        url, json={**dados_tarefa, 'tags': ['nova', 'urgente']}
    )

    assert resposta.status_code == HTTPStatus.OK
    assert client.get(url).json()['tags'] == ['nova', 'urgente']


def test_atualizar_data_atualizacao(client, relogio, tarefa, dados_tarefa):
    relogio.avancar(minutos=30)

    atualizada = client.put(
        f'/tarefas/{tarefa["id"]}', json=dados_tarefa
    ).json()

    assert atualizada['data_atualizacao'] != tarefa['data_atualizacao']
    assert (
        datetime.fromisoformat(atualizada['data_atualizacao']) == relogio.agora
    )


def test_atualizar_mantem_data_criacao(client, relogio, tarefa, dados_tarefa):
    relogio.avancar(minutos=30)

    atualizada = client.put(
        f'/tarefas/{tarefa["id"]}', json=dados_tarefa
    ).json()

    assert atualizada['data_criacao'] == tarefa['data_criacao']


def test_atualizar_tarefa_inexistente(client, tarefa, dados_tarefa):
    resposta = client.put(f'/tarefas/{ID_INEXISTENTE}', json=dados_tarefa)

    assert resposta.status_code == HTTPStatus.NOT_FOUND
    assert resposta.json()['detail'] == 'Tarefa não encontrada'


# --------------------------------------------------------------------------
# Exclusão: DELETE /tarefas/{id}
# --------------------------------------------------------------------------


def test_excluir_tarefa_existente(client, tarefa):
    resposta = client.delete(f'/tarefas/{tarefa["id"]}')

    assert resposta.status_code == HTTPStatus.NO_CONTENT
    assert resposta.content == b''


def test_tarefa_excluida_nao_aparece_na_listagem(client, varias_tarefas):
    client.delete('/tarefas/2')

    assert ids(listar(client)) == [1, 3, 4]


def test_consultar_tarefa_excluida_retorna_404(client, tarefa):
    url = f'/tarefas/{tarefa["id"]}'
    client.delete(url)

    assert client.get(url).status_code == HTTPStatus.NOT_FOUND


def test_excluir_tarefa_inexistente(client, tarefa):
    resposta = client.delete(f'/tarefas/{ID_INEXISTENTE}')

    assert resposta.status_code == HTTPStatus.NOT_FOUND
    assert resposta.json()['detail'] == 'Tarefa não encontrada'
    assert ids(listar(client)) == [tarefa['id']]


# --------------------------------------------------------------------------
# Filtros de GET /tarefas
# --------------------------------------------------------------------------


def test_filtrar_tarefas_concluidas(client, varias_tarefas):
    assert ids(listar(client, concluida='true')) == [3]


def test_filtrar_tarefas_pendentes(client, varias_tarefas):
    assert ids(listar(client, concluida='false')) == [1, 2, 4]


def test_filtrar_concluidas_sem_resultado(client, tarefa):
    assert listar(client, concluida='true') == []


def test_filtrar_pendentes_sem_resultado(client, tarefa, dados_tarefa):
    client.put(
        f'/tarefas/{tarefa["id"]}', json={**dados_tarefa, 'concluida': True}
    )

    assert listar(client, concluida='false') == []


def test_filtrar_tarefas_por_tag(client, varias_tarefas):
    assert ids(listar(client, tag='python')) == [1, 3, 4]


def test_filtrar_por_tag_sem_resultado(client, varias_tarefas):
    assert listar(client, tag='inexistente') == []


def test_filtrar_tarefas_por_titulo(client, varias_tarefas):
    # a busca é parcial e não diferencia maiúsculas de minúsculas
    assert ids(listar(client, titulo='python')) == [1, 3]


def test_filtrar_por_titulo_sem_resultado(client, varias_tarefas):
    assert listar(client, titulo='inexistente') == []


def test_combinar_filtros_concluida_e_tag(client, varias_tarefas):
    tarefas = listar(client, concluida='false', tag='python')

    assert ids(tarefas) == [1, 4]
    for tarefa in tarefas:
        assert tarefa['concluida'] is False
        assert 'python' in tarefa['tags']


def test_combinar_filtros_sem_resultado(client, varias_tarefas):
    # há tarefas concluídas e tarefas com a tag casa, mas nenhuma com ambas
    assert listar(client, concluida='true', tag='casa') == []


def test_combinar_filtros_com_ordenacao(client, varias_tarefas):
    tarefas = listar(
        client,
        concluida='false',
        tag='python',
        ordenar_por='data_criacao',
        ordem='desc',
    )

    assert ids(tarefas) == [4, 1]


# --------------------------------------------------------------------------
# Ordenação de GET /tarefas
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('ordem', 'ids_esperados'), [('asc', [2, 3, 1]), ('desc', [1, 3, 2])]
)
def test_ordenar_tarefas_por_data_criacao(
    client, tarefas_para_ordenar, ordem, ids_esperados
):
    tarefas = listar(client, ordenar_por='data_criacao', ordem=ordem)

    assert ids(tarefas) == ids_esperados


@pytest.mark.parametrize(
    ('ordem', 'ids_esperados'), [('asc', [1, 3, 2]), ('desc', [2, 3, 1])]
)
def test_ordenar_tarefas_por_data_atualizacao(
    client, tarefas_para_ordenar, ordem, ids_esperados
):
    tarefas = listar(client, ordenar_por='data_atualizacao', ordem=ordem)

    assert ids(tarefas) == ids_esperados


@pytest.mark.parametrize(
    ('ordem', 'titulos_esperados'),
    [
        ('asc', ['abacaxi', 'Banana', 'cereja']),
        ('desc', ['cereja', 'Banana', 'abacaxi']),
    ],
)
def test_ordenar_tarefas_por_titulo(
    client, tarefas_para_ordenar, ordem, titulos_esperados
):
    tarefas = listar(client, ordenar_por='titulo', ordem=ordem)

    assert [tarefa['titulo'] for tarefa in tarefas] == titulos_esperados


@pytest.mark.parametrize(
    ('ordem', 'ids_esperados'), [('asc', [1, 2, 3]), ('desc', [3, 2, 1])]
)
def test_ordenar_tarefas_por_id(
    client, tarefas_para_ordenar, ordem, ids_esperados
):
    assert ids(listar(client, ordenar_por='id', ordem=ordem)) == ids_esperados


# --------------------------------------------------------------------------
# Validação e tratamento de erros
# (criar sem título e os casos de 404 estão nas seções de cada endpoint)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('campo', 'valor'),
    [('titulo', 123), ('descricao', ['lista']), ('tags', 'python')],
)
def test_criar_tarefa_com_tipo_invalido_retorna_422(
    client, dados_tarefa, campo, valor
):
    resposta = client.post('/tarefas', json={**dados_tarefa, campo: valor})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == [campo]


def test_atualizar_com_texto_em_concluida_retorna_422(
    client, tarefa, dados_tarefa
):
    url = f'/tarefas/{tarefa["id"]}'

    resposta = client.put(url, json={**dados_tarefa, 'concluida': 'talvez'})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['concluida']
    # a tarefa não pode ter sido alterada
    assert client.get(url).json() == tarefa


def test_atualizar_tarefa_sem_titulo_retorna_422(client, tarefa):
    resposta = client.put(f'/tarefas/{tarefa["id"]}', json={'concluida': True})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['titulo']


def test_filtrar_com_texto_em_concluida_retorna_422(client):
    resposta = client.get('/tarefas', params={'concluida': 'talvez'})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['concluida']


def test_consultar_com_id_nao_numerico_retorna_422(client):
    resposta = client.get('/tarefas/abc')

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['tarefa_id']


# A API não valida os parâmetros de ordenação: valores desconhecidos caem no
# padrão (id, crescente). Os testes abaixo registram esse comportamento.


def test_ordenar_por_campo_invalido_usa_id(client, tarefas_para_ordenar):
    assert ids(listar(client, ordenar_por='campo_invalido')) == [1, 2, 3]


def test_ordem_invalida_usa_crescente(client, tarefas_para_ordenar):
    tarefas = listar(client, ordenar_por='data_criacao', ordem='invalida')

    assert ids(tarefas) == [2, 3, 1]


# --------------------------------------------------------------------------
# Filtros por data de criação (data_inicio e data_fim)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('parametros', 'ids_esperados'),
    [
        ({'data_inicio': '2026-01-02'}, [1, 3]),
        ({'data_fim': '2026-01-02'}, [2, 3]),
        ({'data_inicio': '2026-01-02', 'data_fim': '2026-01-02'}, [3]),
        ({'data_inicio': '2026-02-01'}, []),
    ],
)
def test_filtrar_tarefas_por_data_criacao(
    client, tarefas_para_ordenar, parametros, ids_esperados
):
    assert ids(listar(client, **parametros)) == ids_esperados


def test_filtrar_com_data_invalida_retorna_422(client):
    resposta = client.get('/tarefas', params={'data_inicio': 'ontem'})

    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert campos_com_erro(resposta) == ['data_inicio']
