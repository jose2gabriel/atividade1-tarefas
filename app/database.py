import os
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

# por padrão, um arquivo SQLite na pasta de onde o servidor foi iniciado
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///tarefas.db')


class Base(DeclarativeBase):
    pass


def criar_engine(url: str, **opcoes) -> Engine:
    engine = create_engine(url, **opcoes)
    if engine.dialect.name == 'sqlite':
        event.listen(engine, 'connect', _configurar_sqlite)
    return engine


def _configurar_sqlite(conexao, _registro):
    # o SQLite só confere chave estrangeira se alguém pedir
    conexao.execute('PRAGMA foreign_keys=ON')
    # o lower() do SQLite ignora acentos: 'Á' não viraria 'á' na busca
    conexao.create_function(
        'lower',
        1,
        lambda texto: None if texto is None else str(texto).lower(),
        deterministic=True,
    )


engine = criar_engine(DATABASE_URL)


def criar_tabelas() -> None:
    Base.metadata.create_all(engine)


# cada requisição abre a própria sessão e fecha no final
def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
