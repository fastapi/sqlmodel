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


def test_sqlmodel_update_ignores_unknown_fields_from_model():
    class Hero(SQLModel):
        name: str
        age: int = 10

    class HeroTable(SQLModel, table=True):
        id: int | None = Field(default=None, primary_key=True)
        name: str
        age: int = 10

    class HeroUpdate(SQLModel):
        name: str
        extra_flag: bool = True

    hero = Hero(name="A")
    hero.sqlmodel_update(HeroUpdate(name="B", extra_flag=True))
    assert hero.name == "B"
    assert hero.age == 10
    assert not hasattr(hero, "extra_flag")

    hero_row = HeroTable(name="A")
    hero_row.sqlmodel_update(HeroUpdate(name="B", extra_flag=True))
    assert hero_row.name == "B"
    assert hero_row.age == 10
    assert not hasattr(hero_row, "extra_flag")
