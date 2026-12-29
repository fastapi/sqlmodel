import pytest
from sqlalchemy import Engine, func
from sqlalchemy.orm import aliased
from sqlmodel import Field, Session, SQLModel, select


def test_query(database_engine: Engine):
    class Hero(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str
        secret_name: str
        age: int | None = None

    hero_1 = Hero(name="Deadpond", secret_name="Dive Wilson")

    engine = database_engine

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(hero_1)
        session.commit()
        session.refresh(hero_1)

    with Session(engine) as session:
        with pytest.warns(DeprecationWarning):
            query_hero = session.query(Hero).first()
        assert query_hero
        assert query_hero.name == hero_1.name


def test_exec_added_columns(database_engine: Engine) -> None:
    class Hero(SQLModel, table=True):
        id: int = Field(primary_key=True)
        name: str

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        hero = Hero(id=1, name="Deadpond")
        session.add(hero)
        session.commit()

        for entity in (Hero, aliased(Hero)):
            statement = select(entity)
            assert session.exec(statement).one() is hero

            expanded = statement.add_columns(func.count().over())
            row = session.exec(expanded).one()  # ty: ignore[no-matching-overload]
            assert row == (hero, 1)
