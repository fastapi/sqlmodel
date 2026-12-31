from sqlalchemy.orm import registry as sa_registry

from sqlmodel import Field, SQLModel
from sqlmodel.main import SQLModelConfig, default_registry


def test_sqlmodel_registry_in_model_config() -> None:
    assert SQLModel.model_config.get("registry") is default_registry


def test_custom_registry_kwarg_in_model_config() -> None:
    reg = sa_registry()

    class Base(SQLModel, registry=reg):
        pass

    assert Base.model_config.get("registry") is reg


def test_custom_registry_config_in_model_config() -> None:
    reg = sa_registry()

    class Base(SQLModel):
        model_config = SQLModelConfig(registry=reg)

    class Hero(Base, table=True):
        id: int | None = Field(default=None, primary_key=True)

    assert Base.model_config.get("registry") is reg
    assert Hero.metadata is reg.metadata
