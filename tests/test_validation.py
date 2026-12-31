from contextvars import Context

import pytest
from pydantic import ValidationError, model_validator
from sqlalchemy import Engine, inspect
from sqlalchemy.orm import validates
from sqlmodel import Field, Relationship, Session, SQLModel, insert
from sqlmodel.main import SQLModelConfig


def test_validation_pydantic_v2(clear_sqlmodel):
    """Test validation of implicit and explicit None values.

    # For consistency with pydantic, validators are not to be called on
    # arguments that are not explicitly provided.

    https://github.com/tiangolo/sqlmodel/issues/230
    https://github.com/samuelcolvin/pydantic/issues/1223

    """
    from pydantic import field_validator

    class Hero(SQLModel):
        name: str | None = None
        secret_name: str | None = None
        age: int | None = None

        @field_validator("name", "secret_name", "age")
        def reject_none(cls, v):
            assert v is not None
            return v

    Hero.model_validate({"age": 25})

    with pytest.raises(ValidationError):
        Hero.model_validate({"name": None, "age": 25})


def test_model_validate_drops_subclass_fields() -> None:
    class User(SQLModel):
        name: str

    class UserLogin(User):
        password: str

    user = User.model_validate(UserLogin(name="Alice", password="secret"))
    assert user.name == "Alice"
    assert not hasattr(user, "password")


def test_model_validate_preserves_foreign_key(database_engine: Engine) -> None:
    class Team(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)

    class Hero(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        team_id: int | None = Field(default=None, foreign_key="team.id")
        team: Team | None = Relationship()

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        team = Team()
        session.add(team)
        session.flush()
        team_id = team.id
        assert team_id is not None

        hero = Hero(team_id=team_id)
        validated = Hero.model_validate(hero)
        explicit_none = Hero.model_validate(Hero(team_id=team_id, team=None))
        cleared = Hero.model_validate(hero, update={"team": None})
        session.add_all([validated, explicit_none, cleared])
        session.commit()

        assert validated.team_id == team_id
        assert explicit_none.team_id is None
        assert cleared.team_id is None


def test_model_init_after_failed_table_init() -> None:
    class BrokenModel(SQLModel, table=True):
        id: int = Field(primary_key=True)

        def __init__(self, **data):
            raise RuntimeError("Initialization failed")

    class Hero(SQLModel):
        name: str

    def check_init() -> None:
        with pytest.raises(RuntimeError, match="Initialization failed"):
            BrokenModel.model_validate({"id": 1})

        assert Hero(name="Deadpond").model_dump() == {"name": "Deadpond"}

    # Keep a regression from affecting subsequent tests.
    Context().run(check_init)


@pytest.mark.parametrize("expired", [False, True])
def test_rejected_assignment_preserves_pending_changes(
    database_engine: Engine, expired: bool
) -> None:
    class Hero(SQLModel, table=True):
        model_config = SQLModelConfig(validate_assignment=True)

        id: int = Field(primary_key=True)
        name: str
        age: int = Field(ge=0)

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        session.add(Hero(id=1, name="Deadpond", age=30))
        session.commit()

        hero = session.get(Hero, 1)
        assert hero
        if expired:
            session.expire(hero, ["age"])
        hero.name = "Rusty-Man"
        with pytest.raises(ValidationError):
            hero.age = -1

        assert not inspect(hero).attrs.age.history.has_changes()
        assert hero.age == 30
        session.commit()
        session.refresh(hero)
        assert hero.age == 30
        assert hero.name == "Rusty-Man"


def test_assignment_preserves_pydantic_value_after_sqlalchemy_validator(
    database_engine: Engine,
) -> None:
    validated_names: list[str] = []

    class Hero(SQLModel, table=True):
        model_config = SQLModelConfig(validate_assignment=True)

        id: int = Field(primary_key=True)
        name: str = Field(min_length=3)

        @validates("name")
        def strip_name(self, key: str, value: str) -> str:
            validated_names.append(value)
            return value.strip()

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        session.exec(insert(Hero).values(id=1, name="Deadpond"))
        hero = session.get(Hero, 1)
        assert hero
        with pytest.raises(ValidationError):
            hero.name = "A"
        hero.name = " A "
        assert validated_names == [" A "]
        assert hero.name == " A "
        session.commit()
        session.refresh(hero)
        assert hero.name == " A "


@pytest.mark.parametrize("expire_on_commit", [False, True])
def test_sqlmodel_update_preserves_validated_assignment(
    database_engine: Engine, expire_on_commit: bool
) -> None:
    class Booking(SQLModel, table=True):
        model_config = SQLModelConfig(validate_assignment=True)

        id: int = Field(primary_key=True)
        start: int
        end: int

        @model_validator(mode="after")
        def check_dates(self):
            if self.start >= self.end:
                raise ValueError("Invalid dates")
            return self

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine, expire_on_commit=expire_on_commit) as session:
        session.exec(insert(Booking).values(id=1, start=1, end=5))
        booking = session.get(Booking, 1)
        assert booking
        session.commit()

        with pytest.raises(ValidationError, match="Invalid dates"):
            booking.sqlmodel_update({"start": 6})
        assert booking not in session.dirty
        assert "start" not in booking.model_fields_set
        assert booking.start == 1
        session.commit()

        # Loading end during validation must not overwrite the new start.
        booking.sqlmodel_update({"start": "2"})
        assert booking.start == 2
        # Reading the expired end date during validation can trigger autoflush.
        session.expire(booking, ["end"])
        with pytest.raises(ValidationError, match="Invalid dates"):
            booking.sqlmodel_update({"start": 7})
        assert booking.start == 2
        assert "start" in booking.model_fields_set
        session.commit()
        session.refresh(booking)
        assert booking.start == 2


@pytest.mark.parametrize("frozen_model", [False, True])
@pytest.mark.parametrize("use_model_validate", [False, True])
def test_frozen_table_initialization_and_assignment(
    database_engine: Engine, frozen_model: bool, use_model_validate: bool
) -> None:
    class Hero(SQLModel, table=True):
        model_config = SQLModelConfig(frozen=frozen_model)

        id: int = Field(primary_key=True)
        name: str = Field(frozen=not frozen_model)

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        if use_model_validate:
            session.add(Hero.model_validate({"id": 1, "name": "Deadpond"}))
        else:
            session.add(Hero(id=1, name="Deadpond"))
        session.commit()

        hero = session.get(Hero, 1)
        assert hero
        with pytest.raises(ValidationError, match="frozen"):
            hero.name = "Rusty-Man"
        assert hero.name == "Deadpond"
        assert hero not in session.dirty
