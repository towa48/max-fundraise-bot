from peewee import Model, SqliteDatabase

database = SqliteDatabase(None)


class BaseEntity(Model):
    class Meta:
        database = database

