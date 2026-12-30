import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal

import pytest
from pydantic import ValidationError
from sqlmodel import Discriminator, Field, SQLModel, Tag
from sqlmodel.exceptions import SQLModelDeprecationWarning, SQLModelError


def test_decimal():
    class Model(SQLModel):
        dec: Decimal = Field(max_digits=4, decimal_places=2)

    Model(dec=Decimal("3.14"))
    Model(dec=Decimal("69.42"))

    with pytest.raises(ValidationError):
        Model(dec=Decimal("3.142"))
    with pytest.raises(ValidationError):
        Model(dec=Decimal("0.069"))
    with pytest.raises(ValidationError):
        Model(dec=Decimal("420"))


def test_discriminator():
    # Example adapted from
    # [Pydantic docs](https://pydantic-docs.helpmanual.io/usage/types/#discriminated-unions-aka-tagged-unions):

    class Cat(SQLModel):
        pet_type: Literal["cat"]
        meows: int

    class Dog(SQLModel):
        pet_type: Literal["dog"]
        barks: float

    class Lizard(SQLModel):
        pet_type: Literal["reptile", "lizard"]
        scales: bool

    class Model(SQLModel):
        pet: Cat | Dog | Lizard = Field(..., discriminator="pet_type")
        n: int

    Model(pet={"pet_type": "dog", "barks": 3.14}, n=1)  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        Model(pet={"pet_type": "dog"}, n=1)  # type: ignore[arg-type]


def test_discriminator_callable():
    # Example adapted from
    # [Pydantic docs](https://docs.pydantic.dev/latest/concepts/unions/#discriminated-unions-with-callable-discriminator):

    class Pie(SQLModel):
        pass

    class ApplePie(Pie):
        fruit: Literal["apple"] = "apple"

    class PumpkinPie(Pie):
        filling: Literal["pumpkin"] = "pumpkin"

    def get_discriminator_value(v: Any) -> str:
        if isinstance(v, dict):
            return v.get("fruit", v.get("filling"))
        return getattr(v, "fruit", getattr(v, "filling", None))

    class ThanksgivingDinner(SQLModel):
        dessert: (
            Annotated[ApplePie, Tag("apple")] | Annotated[PumpkinPie, Tag("pumpkin")]
        ) = Field(
            discriminator=Discriminator(get_discriminator_value),
        )

    apple_pie = ThanksgivingDinner.model_validate({"dessert": {"fruit": "apple"}})
    assert isinstance(apple_pie.dessert, ApplePie)

    pumpkin_pie = ThanksgivingDinner.model_validate({"dessert": {"filling": "pumpkin"}})
    assert isinstance(pumpkin_pie.dessert, PumpkinPie)


def test_repr():
    class Model(SQLModel):
        id: int | None = Field(primary_key=True)
        foo: str = Field(repr=False)

    instance = Model(id=123, foo="bar")
    assert "foo=" not in repr(instance)


def test_strict() -> None:
    class Hero(SQLModel):
        age: int = Field(strict=True)
        born: date

    hero = Hero.model_validate({"age": 42, "born": "1984-05-01"})
    assert hero.born == date(1984, 5, 1)
    with pytest.raises(ValidationError, match="int_type"):
        Hero.model_validate({"age": "42", "born": "1984-05-01"})


def test_coerce_numbers_to_str() -> None:
    class Product(SQLModel):
        code: str = Field(coerce_numbers_to_str=True)

    assert Product.model_validate({"code": 123}).code == "123"


def test_validate_default() -> None:
    class Hero(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        age: int = Field(default="42", validate_default=True)

    assert Hero.model_validate({}).age == 42


def test_union_mode() -> None:
    class Model(SQLModel):
        value: int | str = Field(union_mode="left_to_right")

    assert Model(value="42").value == 42


@pytest.mark.parametrize(("fail_fast", "error_count"), [(True, 1), (False, 2)])
def test_fail_fast(fail_fast: bool, error_count: int) -> None:
    with pytest.warns(SQLModelDeprecationWarning):

        class Batch(SQLModel):
            ids: list[int] = Field(
                fail_fast=fail_fast, schema_extra={"fail_fast": not fail_fast}
            )

    with pytest.raises(ValidationError) as exc_info:
        Batch.model_validate({"ids": ["x", "y"]})
    assert exc_info.value.error_count() == error_count


def test_field_schema_metadata() -> None:
    class Hero(SQLModel):
        name: str = Field(
            field_title_generator=lambda name, _: name.upper(),
            examples=["Deadpond"],
            deprecated="Use hero_name instead",
        )

    schema = Hero.model_json_schema()["properties"]["name"]
    assert schema["title"] == "NAME"
    assert schema["examples"] == ["Deadpond"]
    assert schema["deprecated"] is True


def test_json_schema_extra() -> None:
    def add_example(schema: dict[str, Any]) -> None:
        schema["example"] = "Deadpond"

    class Hero(SQLModel):
        name: str = Field(json_schema_extra=add_example)
        color: str = Field(json_schema_extra={"enum": ["red", "blue"]})

    properties = Hero.model_json_schema()["properties"]
    assert properties["name"]["example"] == "Deadpond"
    assert properties["color"]["enum"] == ["red", "blue"]


def test_json_schema_extra_precedence() -> None:
    options = {"json_schema_extra": {"example": "Deadpond"}}

    with pytest.warns(
        SQLModelDeprecationWarning, match="`schema_extra`.*`json_schema_extra`"
    ) as recorded:
        assert Field(json_schema_extra={}, schema_extra=options).json_schema_extra == {}
        assert Field(schema_extra=options).json_schema_extra == {"example": "Deadpond"}
    assert len(recorded) == 2
    assert recorded[0].filename == __file__


def test_field_options_precedence() -> None:
    options = {"strict": True, "examples": [1]}

    with pytest.warns(SQLModelDeprecationWarning):

        class Model(SQLModel):
            current: int = Field(strict=False, examples=[], schema_extra=options)
            legacy: int = Field(schema_extra=options)

    assert Model.model_validate({"current": "1", "legacy": 2}).current == 1
    with pytest.raises(ValidationError, match="int_type"):
        Model.model_validate({"current": 1, "legacy": "2"})
    assert Model.model_fields["current"].examples == []
    assert Model.model_fields["legacy"].examples == [1]


@pytest.mark.parametrize("value", [True, False])
def test_removed_field_parameters(value: bool) -> None:
    with pytest.raises(SQLModelError, match="`const`.*`Literal`"):
        Field(const=value)
    with pytest.raises(SQLModelError, match="`unique_items`.*`set`"):
        Field(unique_items=value)


def test_exclude() -> None:
    class Hero(SQLModel):
        name: str
        secret_name: str = Field(exclude=True)

    hero = Hero(name="Deadpond", secret_name="Dive Wilson")
    assert hero.model_dump() == {"name": "Deadpond"}


def test_exclude_if() -> None:
    class Product(SQLModel):
        discount: int = Field(exclude_if=lambda value: value == 0)

    assert Product(discount=0).model_dump() == {}
    assert Product(discount=5).model_dump() == {"discount": 5}
    schema = Product.model_json_schema(mode="serialization")
    assert "discount" not in schema.get("required", [])


def test_include_is_deprecated() -> None:
    with pytest.warns(SQLModelDeprecationWarning, match="`include`.*`model_dump"):
        Field(include=True)


def test_min_items():
    with pytest.warns(
        SQLModelDeprecationWarning,
        match="`min_items` is deprecated and will be removed, use `min_length` instead",
    ):

        class Model(SQLModel):
            items: list[int] = Field(min_items=2)

    Model(items=[1, 2])

    with pytest.raises(ValidationError) as exc_info:
        Model(items=[1])
    assert len(exc_info.value.errors()) == 1
    assert exc_info.value.errors()[0]["type"] == "too_short"


def test_max_items():
    with pytest.warns(
        SQLModelDeprecationWarning,
        match="`max_items` is deprecated and will be removed, use `max_length` instead",
    ):

        class Model(SQLModel):
            items: list[int] = Field(max_items=2)

    Model(items=[1, 2])

    with pytest.raises(ValidationError) as exc_info:
        Model(items=[1, 2, 3])
    assert len(exc_info.value.errors()) == 1
    assert exc_info.value.errors()[0]["type"] == "too_long"


def test_allow_mutation() -> None:
    with pytest.warns(SQLModelDeprecationWarning, match="`allow_mutation`.*`frozen`"):

        class Hero(SQLModel):
            name: str = Field(allow_mutation=False)

    hero = Hero(name="Deadpond")
    with pytest.raises(ValidationError, match="frozen_field"):
        hero.name = "Rusty-Man"


def test_frozen_precedence() -> None:
    options = {"frozen": False}
    with pytest.warns(SQLModelDeprecationWarning):
        assert Field(frozen=False, allow_mutation=False).frozen is False
        assert Field(allow_mutation=False, schema_extra=options).frozen is False
        assert Field(frozen=True, schema_extra=options).frozen is True
    with pytest.warns(SQLModelDeprecationWarning):
        assert Field(frozen=True, allow_mutation=True).frozen is True


def test_pattern() -> None:
    pattern = r"^[0-9]{5}$"

    class Address(SQLModel):
        zip_code: str = Field(pattern=pattern)

    Address(zip_code="12345")
    with pytest.raises(ValidationError):
        Address(zip_code="abc")
    assert Address.model_json_schema()["properties"]["zip_code"]["pattern"] == pattern


def test_regex() -> None:
    with pytest.warns(
        SQLModelDeprecationWarning,
        match=r"`regex` is deprecated and will be removed\. Use `pattern` instead\.$",
    ):

        class Address(SQLModel):
            zip_code: str = Field(regex=r"^[0-9]{5}$")

    Address(zip_code="12345")
    with pytest.raises(ValidationError):
        Address(zip_code="abc")


def test_pattern_precedence() -> None:
    options = {"pattern": "^A"}
    override = re.compile("^C", re.IGNORECASE)
    with pytest.warns(SQLModelDeprecationWarning):

        class Model(SQLModel):
            shared: str = Field(schema_extra=options)
            legacy: str = Field(regex="^B", schema_extra=options)
            explicit: str = Field(pattern=override, schema_extra=options)

    Model(shared="A", legacy="A", explicit="c")
    with pytest.raises(ValidationError) as exc_info:
        Model(shared="B", legacy="B", explicit="A")
    assert exc_info.value.error_count() == 3
