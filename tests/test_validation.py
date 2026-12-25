from contextvars import Context

import pytest
from pydantic import ValidationError
from pydantic.error_wrappers import ValidationError
from sqlmodel import Field, SQLModel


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
