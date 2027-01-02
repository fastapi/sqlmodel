from sqlmodel import Field, SQLModel


def test_sqlmodel_update():
    class Organization(SQLModel, table=True):
        id: int = Field(default=None, primary_key=True)
        name: str
        headquarters: str

    class OrganizationUpdate(SQLModel):
        name: str

    org = Organization(name="Example Org", city="New York", headquarters="NYC HQ")
    org_in = OrganizationUpdate(name="Updated org")
    org.sqlmodel_update(
        org_in,
        update={
            "headquarters": "-",  # This field is in Organization, but not in OrganizationUpdate
        },
    )


def test_sqlmodel_update_ignores_extra_fields_from_model():
    class Target(SQLModel):
        name: str

    class Patch(SQLModel):
        name: str
        extra_field: str

    target = Target(name="Alice")
    target.sqlmodel_update(Patch(name="Bob", extra_field="x"))
    assert target.name == "Bob"
    assert not hasattr(target, "extra_field")


def test_sqlmodel_update_ignores_extra_fields_from_model_with_update():
    class Target(SQLModel):
        name: str

    class Patch(SQLModel):
        name: str
        extra_field: str

    target = Target(name="Alice")
    target.sqlmodel_update(
        Patch(name="Bob", extra_field="x"),
        update={"name": "Carol", "extra_field": "y"},
    )
    assert target.name == "Carol"
    assert not hasattr(target, "extra_field")


def test_sqlmodel_update_ignores_extra_fields_from_model_table():
    class Hero(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str

    class HeroPatch(SQLModel):
        name: str
        extra_field: str

    hero = Hero(name="Deadpond")
    hero.sqlmodel_update(HeroPatch(name="Rusty", extra_field="x"))
    assert hero.name == "Rusty"
    assert not hasattr(hero, "extra_field")
