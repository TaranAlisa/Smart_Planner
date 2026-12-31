import sqlalchemy
from sqlalchemy_serializer import SerializerMixin
from sqlalchemy import orm
from .db_session import SqlAlchemyBase
import datetime
import uuid


class GroupMember(SqlAlchemyBase, SerializerMixin):
    __tablename__ = 'group_members'

    id = sqlalchemy.Column(
        sqlalchemy.UUID(as_uuid=True),
        primary_key=True, default=uuid.uuid4,
    )
    group_id = sqlalchemy.Column(
        sqlalchemy.UUID(as_uuid=True),
        sqlalchemy.ForeignKey('groups.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    user_id = sqlalchemy.Column(
        sqlalchemy.UUID(as_uuid=True),
        sqlalchemy.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    local_id = sqlalchemy.Column(sqlalchemy.Integer, nullable=False, default=1000)
    joined_at = sqlalchemy.Column(sqlalchemy.DateTime, default=datetime.datetime.now)
    can_add_users = sqlalchemy.Column(sqlalchemy.Boolean, nullable=False, default=False)
    can_delete_users = sqlalchemy.Column(sqlalchemy.Boolean, nullable=False, default=False)
    can_add_events = sqlalchemy.Column(sqlalchemy.Boolean, nullable=False, default=True)
    group = orm.relationship('Group', back_populates='members')
    user = orm.relationship('User')

    __table_args__ = (
        sqlalchemy.UniqueConstraint('group_id', 'user_id', name='uq_group_user'),
    )