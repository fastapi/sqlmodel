from typing import Annotated

from sqlalchemy import Engine
from sqlmodel import Field, Relationship, Session, SQLModel, select


def test_annotated_relationship(database_engine: Engine) -> None:
    class Team(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str
        heroes: Annotated[list["Hero"], "team-heroes"] = Relationship(
            back_populates="team"
        )

    class Hero(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str
        team_id: int | None = Field(default=None, foreign_key="team.id")
        team: Annotated[Team | None, "hero-team"] = Relationship(
            back_populates="heroes"
        )

    SQLModel.metadata.create_all(database_engine)

    with Session(database_engine) as session:
        team = Team(name="Preventers")
        hero = Hero(name="Deadpond", team=team)
        session.add(hero)
        session.commit()

    with Session(database_engine) as session:
        fetched_hero = session.exec(select(Hero).where(Hero.name == "Deadpond")).one()
        assert fetched_hero.team is not None
        assert fetched_hero.team.name == "Preventers"
        fetched_team = session.exec(select(Team).where(Team.name == "Preventers")).one()
        assert [h.name for h in fetched_team.heroes] == ["Deadpond"]
