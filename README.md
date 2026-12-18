# API de Lista de Tarefas (To-Do)

API REST feita com **FastAPI** para gerenciar uma lista de tarefas: criar, listar, consultar, atualizar e excluir, com filtros, ordenação e paginação.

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

A API sobe em `http://127.0.0.1:8000`.

Documentação interativa automática (gerada pelo FastAPI):
- Swagger UI: http://127.0.0.1:8000/docs
- Redoc: http://127.0.0.1:8000/redoc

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
- `pagina` e `limite` (paginação)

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

## Observação

Os dados ficam guardados em memória (uma variável do programa). Isso significa que, ao reiniciar o servidor, a lista de tarefas volta a ficar vazia. Não usa banco de dados — é suficiente para o objetivo da atividade.
