from sqlmodel import SQLModel


def test_polymorphic_serialization() -> None:
    class User(SQLModel):
        name: str

    class UserLogin(User):
        password: str

    class OuterModel(SQLModel):
        user: User

    outer_model = OuterModel(user=UserLogin(name="pydantic", password="password"))
    expected = {"user": {"name": "pydantic"}}

    assert outer_model.model_dump() == expected
    assert outer_model.model_dump(polymorphic_serialization=True) == {
        "user": {"name": "pydantic", "password": "password"}
    }
    assert outer_model.model_dump(polymorphic_serialization=False) == expected
