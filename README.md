# API de Lista de Tarefas (To-Do)

API REST feita com **FastAPI** para gerenciar uma lista de tarefas: criar, listar, consultar, atualizar e excluir, com filtros, ordenação e paginação. Os dados ficam em um banco **SQLite** (via SQLAlchemy), e uma página web usa a API.

## Como rodar

```bash
# 1. Criar e ativar um ambiente virtual (opcional, mas recomendado)
python3 -m venv venv
source venv/bin/activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Rodar o servidor
uvicorn app.main:app --reload
```

Abra `http://127.0.0.1:8000` para usar a página web. A API fica em `http://127.0.0.1:8000/tarefas`.

Documentação interativa automática (gerada pelo FastAPI):
- Swagger UI: http://127.0.0.1:8000/docs
- Redoc: http://127.0.0.1:8000/redoc

## Estrutura

```
app/
├── main.py          # cria a aplicação e inclui as rotas
├── database.py      # conexão com o banco e sessão de cada requisição
├── routers/         # rotas: endereço, método, entrada e saída
├── controllers/     # chama o service e transforma erros em respostas HTTP
├── services/        # regras de negócio: filtros, ordenação, datas
├── models/          # tabelas do banco: tarefas e tags_tarefa
├── schemas/         # formatos de entrada e saída (Pydantic)
└── static/          # página web (HTML, CSS e JavaScript)
tests/
├── conftest.py      # fixtures
├── test_banco.py    # testes do banco e da página
└── test_tarefas.py  # testes da API
```

Caminho de uma requisição: `router → controller → service → database`.

## Endpoints

| Método | Rota            | Descrição                     |
|--------|-----------------|--------------------------------|
| POST   | /tarefas        | Cria uma tarefa                |
| GET    | /tarefas        | Lista tarefas (filtros/ordenação/paginação) |
| GET    | /tarefas/{id}   | Consulta uma tarefa            |
| PUT    | /tarefas/{id}   | Atualiza uma tarefa            |
| DELETE | /tarefas/{id}   | Exclui uma tarefa              |

### Query parameters de GET /tarefas

- `concluida` (true/false)
- `tag` (texto)
- `titulo` (texto, busca parcial)
- `data_inicio` e `data_fim` (AAAA-MM-DD)
- `ordenar_por` (`id`, `titulo`, `data_criacao`, `data_atualizacao`)
- `ordem` (`asc` ou `desc`)
- `pagina` (a partir de 1) e `limite` (de 1 a 100)

Todos podem ser combinados na mesma requisição.

## Como rodar os testes

Com o [uv](https://docs.astral.sh/uv/):

```bash
uv run task test
```

O `task test` roda o Ruff (lint), depois o Pytest com cobertura, e gera o relatório em `htmlcov/index.html`. Outras tarefas: `task lint`, `task format` e `task run`; `uv run task --list` mostra todas.

Sem o uv, com o ambiente virtual ativado:

```bash
pip install -r requirements.txt pytest pytest-cov httpx2 ruff taskipy
task test
```

Os testes ficam em `tests/` e usam o `TestClient` do FastAPI, então não é preciso iniciar o servidor.

## Banco de dados

O arquivo `tarefas.db` é criado sozinho na primeira vez que o servidor inicia, na pasta de onde ele foi iniciado. Para começar do zero, pare o servidor e apague esse arquivo.

São duas tabelas, em relacionamento 1:N: `tarefas` e `tags_tarefa` (cada tag aponta para a sua tarefa; excluir a tarefa exclui as tags).

Para usar outro arquivo, defina a variável `DATABASE_URL`, por exemplo `sqlite:///outro.db`. Os testes usam um banco em memória e nunca tocam no `tarefas.db`.
