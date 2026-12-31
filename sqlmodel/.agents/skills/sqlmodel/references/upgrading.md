# Upgrading SQLModel applications

## `datetime.utcnow()`, `datetime.now()`, and naive filters

For timestamps that represent instants, use `Field(default_factory=lambda: datetime.now(UTC))`. `UTCDateTime` requires aware values for writes and filters. If callers supplied naive cutoffs, interpret them in their original timezone. Keep intentional local wall times naive with Pydantic's `NaiveDatetime`.

Before converting old rows, establish each column's timezone from its writers and known records. Resolve ambiguous times first. On PostgreSQL, changing a naive timestamp column to a timezone-aware one requires a schema migration using the source timezone. SQLite, MySQL, and MariaDB keep the same `DATETIME` column. Convert existing local instants to UTC and leave UTC values alone. See the [database-specific migration guide](https://sqlmodel.tiangolo.com/advanced/datetime/#upgrade-existing-applications).

In a disposable database, reload representative rows and check their expected instants and wall times. Verify that equivalent naive and aware cutoffs select the same rows.

## PATCH with `.dict()` and `setattr()`

Keep any field-specific checks and update the loaded row with only the supplied fields.

```python
db_hero.sqlmodel_update(hero_update.model_dump(exclude_unset=True))
```

With a populated, nullable `age`, verify after reload that `{}` preserves it and `{"age": null}` clears it.

## `.from_orm()` and `.parse_obj()`

Replace `Hero.from_orm(data)` and `Hero.parse_obj(data)` with `Hero.model_validate(data)`. Preserve any extra values with `Hero.model_validate(data, update=extra_data)`, even if the old call passed them as a second positional argument.
