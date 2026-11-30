from pydantic import ConfigDict
from sqlmodel import Field, SQLModel, SQLModelConfig


def test_model_config_export():
    assert SQLModelConfig is not None


def test_model_config_with_sqlmodel_config():
    class Item(SQLModel):
        id: int | None = Field(default=None, primary_key=True)
        name: str

        model_config = SQLModelConfig(from_attributes=True)

    item = Item(id=1, name="Gadget")
    assert item.id == 1
    assert item.name == "Gadget"


def test_model_config_with_pydantic_config_dict():
    class ItemPublic(SQLModel):
        id: int
        name: str

        model_config = ConfigDict(from_attributes=True)

    item = ItemPublic(id=2, name="Widget")
    assert item.id == 2
    assert item.name == "Widget"


def test_model_config_with_dict():
    class ItemDict(SQLModel):
        id: int
        name: str

        model_config = {"from_attributes": True}

    item = ItemDict(id=3, name="Gizmo")
    assert item.id == 3
    assert item.name == "Gizmo"
