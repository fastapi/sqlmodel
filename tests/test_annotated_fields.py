from typing import Annotated

from pydantic import Strict
from sqlalchemy import Column, Engine, String, inspect
from sqlmodel import Field, Session, SQLModel, select


def test_annotated_field_merges_sqlmodel_metadata() -> None:
    PrimaryKey = Annotated[int | None, Field(primary_key=True)]
    IndexedStr = Annotated[str, Strict(), Field(index=True)]

    class Item(SQLModel, table=True):
        id: PrimaryKey = Field(default=None, description="Item ID")
        plain: str
        code: Annotated[IndexedStr, Field(unique=True)]
        slug: IndexedStr = Field(unique=True)
        label: Annotated[IndexedStr, Field(index=False)]
        tag: IndexedStr = Field(index=False)
        nested_override: Annotated[IndexedStr, Field(index=False)] = Field(unique=True)
        assignment_override: Annotated[IndexedStr, Field(index=False)] = Field(
            index=True
        )

    columns = inspect(Item).columns
    assert columns.id.primary_key is True
    assert columns.plain.index is False
    assert columns.plain.unique is False
    assert columns.code.index is True
    assert columns.code.unique is True
    assert columns.slug.index is True
    assert columns.slug.unique is True
    assert columns.label.index is False
    assert columns.tag.index is False
    assert columns.nested_override.index is False
    assert columns.nested_override.unique is True
    assert columns.assignment_override.index is True


def test_annotated_field_merges_column_options_and_roundtrips(
    database_engine: Engine,
) -> None:
    ForeignKeyId = Annotated[
        int | None, Field(foreign_key="team.id", ondelete="CASCADE")
    ]
    NonNullOptStr = Annotated[str | None, Field(nullable=False)]
    CustomColumn = Annotated[str, Field(sa_column=Column("custom_name", String(12)))]
    TypedStr = Annotated[str, Field(sa_type=String(16))]
    CommentedStr = Annotated[
        str, Field(sa_column_kwargs={"comment": "annotated comment"})
    ]

    class Team(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str

    class Hero(SQLModel, table=True):
        id: Annotated[int | None, Field(primary_key=True)] = Field(default=None)
        team_id: ForeignKeyId = Field(default=None, description="Team reference")
        required_note: NonNullOptStr = Field(default=None)
        optional_note: NonNullOptStr = Field(default=None, nullable=True)
        custom: CustomColumn = Field(description="Custom column")
        typed: TypedStr = Field(index=True)
        commented: CommentedStr = Field(unique=True)

    columns = inspect(Hero).columns
    fks = list(columns.team_id.foreign_keys)
    assert len(fks) == 1
    assert fks[0].target_fullname == "team.id"
    assert fks[0].ondelete == "CASCADE"
    assert columns.required_note.nullable is False
    assert columns.optional_note.nullable is True
    assert columns.custom.name == "custom_name"
    assert isinstance(columns.custom.type, String)
    assert columns.custom.type.length == 12
    assert isinstance(columns.typed.type, String)
    assert columns.typed.type.length == 16
    assert columns.typed.index is True
    assert columns.commented.comment == "annotated comment"
    assert columns.commented.unique is True

    SQLModel.metadata.create_all(database_engine)
    with Session(database_engine) as session:
        team = Team(name="Preventers")
        session.add(team)
        session.commit()
        session.refresh(team)

        hero = Hero(
            team_id=team.id,
            required_note="ready",
            optional_note=None,
            custom="abc",
            typed="xyz",
            commented="unique-val",
        )
        session.add(hero)
        session.commit()

        loaded = session.exec(select(Hero)).one()
        assert loaded.team_id == team.id
        assert loaded.required_note == "ready"
        assert loaded.optional_note is None
        assert loaded.custom == "abc"
        assert loaded.typed == "xyz"
        assert loaded.commented == "unique-val"


def test_annotated_field_metadata_inheritance() -> None:
    IndexedStr = Annotated[str, Field(index=True)]

    class ItemBase(SQLModel):
        code: IndexedStr = Field(unique=True)
        tag: IndexedStr = Field(index=False)

    class Item(ItemBase, table=True):
        id: int = Field(primary_key=True)

    columns = inspect(Item).columns
    assert columns.code.index is True
    assert columns.code.unique is True
    assert columns.tag.index is False
