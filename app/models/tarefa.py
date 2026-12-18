from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Tarefa(Base):
    __tablename__ = 'tarefas'
    # não reaproveita o id de uma tarefa excluída
    __table_args__ = {'sqlite_autoincrement': True}

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    descricao: Mapped[str]
    concluida: Mapped[bool]
    data_criacao: Mapped[datetime]
    data_atualizacao: Mapped[datetime]

    # 1:N - uma tarefa tem várias tags; excluir a tarefa leva as tags junto
    tags_salvas: Mapped[list['TagTarefa']] = relationship(
        cascade='all, delete-orphan',
        lazy='selectin',
        order_by='TagTarefa.id',
    )

    # para o resto do código, as tags são só uma lista de textos
    @property
    def tags(self) -> list[str]:
        return [tag.nome for tag in self.tags_salvas]

    @tags.setter
    def tags(self, nomes: list[str]) -> None:
        self.tags_salvas = [TagTarefa(nome=nome) for nome in nomes]


class TagTarefa(Base):
    __tablename__ = 'tags_tarefa'

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(index=True)
    tarefa_id: Mapped[int] = mapped_column(
        ForeignKey('tarefas.id'), index=True
    )
