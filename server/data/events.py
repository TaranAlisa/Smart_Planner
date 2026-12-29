import sqlalchemy
from .db_session import SqlAlchemyBase


class Event(SqlAlchemyBase):
    __tablename__ = 'events'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    date_time = sqlalchemy.Column(sqlalchemy.DateTime, nullable=True)   # было date_str + time_str
    title = sqlalchemy.Column(sqlalchemy.String(100))
    user_name = sqlalchemy.Column(sqlalchemy.String(50))
    details = sqlalchemy.Column(sqlalchemy.String(500))
    repeat_days = sqlalchemy.Column(sqlalchemy.Integer, default=0)
    skipped_dates = sqlalchemy.Column(sqlalchemy.String(500), default="")
