import sqlalchemy
from sqlalchemy_serializer import SerializerMixin
from sqlalchemy import orm
from .db_session import SqlAlchemyBase
import datetime
import uuid


class Group(SqlAlchemyBase, SerializerMixin):
    __tablename__ = 'groups'

    id = sqlalchemy.Column(
        sqlalchemy.UUID(as_uuid=True),
        primary_key=True, unique=True, nullable=False,
        default=uuid.uuid4,
    )
    owner_id = sqlalchemy.Column(sqlalchemy.UUID(as_uuid=True),
                                 sqlalchemy.ForeignKey('users.id'),
                                 nullable=False)
    name = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    date = sqlalchemy.Column(sqlalchemy.DateTime, default=datetime.datetime.now)
    updated = sqlalchemy.Column(
        sqlalchemy.DateTime,
        default=datetime.datetime.now,
        onupdate=datetime.datetime.now,
    )

    members = orm.relationship(
        'GroupMember',
        back_populates='group',
        cascade='all, delete-orphan',
        lazy='selectin',
    )
    owner = orm.relationship('User', back_populates='owned_groups')