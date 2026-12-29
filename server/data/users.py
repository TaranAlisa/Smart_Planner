import sqlalchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy_serializer import SerializerMixin
from sqlalchemy import orm
from .db_session import SqlAlchemyBase
import datetime
import uuid


class User(SqlAlchemyBase, SerializerMixin):
    __tablename__ = 'users'
    d = datetime.datetime.now()

    id = sqlalchemy.Column(sqlalchemy.UUID(as_uuid=True), primary_key=True, unique=True, nullable=False,
                           default=uuid.uuid4)
    login = sqlalchemy.Column(sqlalchemy.String, nullable=False)
    is_admin = sqlalchemy.Column(sqlalchemy.Boolean, nullable=False, default=False)
    hashed_password = sqlalchemy.Column(sqlalchemy.String, nullable=True)
    color = sqlalchemy.Column(sqlalchemy.String(10), default="#000000")
    date = sqlalchemy.Column(sqlalchemy.DateTime, default=d)
    updated = sqlalchemy.Column(sqlalchemy.DateTime, default=d)
    # transactions = orm.relationship("Transactions", back_populates='user')

    def set_password(self, password):
        self.hashed_password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.hashed_password, password)
