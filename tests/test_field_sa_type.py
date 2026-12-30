from decimal import Decimal
from typing import Annotated

from pydantic import Strict
from sqlalchemy import Integer, String, inspect
from sqlmodel import Field, SQLModel


def test_sa_type_class() -> None:
    class Item(SQLModel, table=True):
        id: int = Field(primary_key=True, sa_type=Integer)

    columns = inspect(Item).columns
    assert isinstance(columns.id.type, Integer)


def test_sa_type_instance() -> None:
    class Item(SQLModel, table=True):
        id: int = Field(primary_key=True)
        name: str = Field(sa_type=String(50))

    columns = inspect(Item).columns
    assert isinstance(columns.name.type, String)
    assert columns.name.type.length == 50


def test_annotated_field_constraints() -> None:
    Money = Annotated[Decimal, Strict(), Field(max_digits=10, decimal_places=2)]

    class Item(SQLModel, table=True):
        id: int = Field(primary_key=True)
        name: Annotated[str, Strict(), Field(max_length=20)]
        price: Annotated[Money, Field(decimal_places=3)]

    columns = inspect(Item).columns
    assert columns.name.type.length == 20
    assert columns.price.type.precision == 10
    assert columns.price.type.scale == 3
