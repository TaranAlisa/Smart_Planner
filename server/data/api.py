import flask
import os
import jwt
from datetime import datetime, timezone, timedelta
from flask import request, make_response, jsonify
from . import db_session
from .users import User
from .groups import Group
from .group_members import GroupMember
from .errors import api_error
import uuid
from dotenv import load_dotenv

load_dotenv()

blueprint = flask.Blueprint(
    'frod_api',
    __name__
)

config = os.getenv('RANDOM_SECRET')


def generate_token(id):
    now = datetime.now(timezone.utc)
    payload = {
        'sub': str(id),
        'exp': now + timedelta(hours=1),
        'iat': now
    }
    return jwt.encode(payload=payload, key=config, algorithm='HS256')


def users_delete(member, group, users, data, path, db_sess):
    if not member:
        return api_error("FORBIDDEN1", "Недостаточно прав для выполнения операции", data, path, 403)
    if not member.can_delete_users:
        return api_error("FORBIDDEN2", "Недостаточно прав для выполнения операции", data, path, 403)
    for x in users:
        if not isinstance(x, str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path,
                             422)
        m = None
        for y in db_sess.query(GroupMember).filter(GroupMember.group == group):
            if y.user.login == x:
                m = y
                break
        if not m:
            return api_error("NOT_FOUND", "Пользователь не найден", data, path, 404)
        if m.local_id <= member.local_id and m.user != member.user and group.owner != member.user:
            return api_error("FORBIDDEN3", "Недостаточно прав для выполнения операции", data, path, 403)
        if group.owner == member.user:
            usersingroup = group.members
            usersingroup.sort(key=lambda x: x.local_id)
            if len(usersingroup) == 1:
                db_sess.delete(group)
                db_sess.commit()
                db_sess.close()
                return make_response(jsonify({}), 209)
            else:
                newown = usersingroup[1]
                group.owner = newown.user
                newown.can_add_users = True
                newown.can_delete_users = True
                newown.can_add_events = True
                newown.local_id = 0
        db_sess.delete(m)
    db_sess.commit()
    db_sess.refresh(group)
    members = []
    for y in group.members:
        members.append(y.user.login)
    ans = {"name": group.name, "owner": group.owner.login, "members": members, "created": str(group.date),
           "updated": str(group.updated)}
    db_sess.close()
    return make_response(jsonify(ans), 201)


def create_user(json, data):
    j = json
    d = data
    path = "/api/v1/auth/register"
    try:
        r = 0
        if "login" not in j.keys():
            r = 1
        if "password" not in j.keys():
            r = 1
        if r:
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        user_password = j["password"]
        user_login = j["login"]
        if len(user_login) < 2 or len(user_login) > 200:
            r = 1
        if len(user_password) < 8 or len(user_password) > 72:
            r = 1
        r1 = 0
        r2 = 0
        for s in str(user_password):
            if r1 and r2:
                break
            if s.isalpha():
                r1 = 1
            if s in "0123456789":
                r2 = 1
        if r1 == 0 or r2 == 0:
            r = 1
        if r:
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        user = User()
        user.login = user_login
        user.set_password(user_password)
        db_sess = db_session.create_session()
        users = []
        for x in db_sess.query(User):
            if x.login == user_login:
                users.append(x)
                break
        if users:
            db_sess.close()
            return api_error("LOGIN_ALREADY_EXISTS", "Пользователь с таким логином уже существует", d, path, 409)
        db_sess.add(user)
        db_sess.commit()
        db_sess.close()
        return make_response(jsonify({
            "accessToken": generate_token(user.id),
            "user": {
                "id": f"{user.id}",
                "login": user.login,
                "createdAt": f"{d.date()}T{d.hour}:{d.minute}:{d.second}Z",
                "updatedAt": f"{d.date()}T{d.hour}:{d.minute}:{d.second}Z"
            }
        }), 201)

    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, path, 400)


def get_user_by_id(id, path, data):
    db_sess = db_session.create_session()
    users = []
    for x in list(db_sess.query(User)):
        if str(x.id) == id:
            users.append(x)
    if not users:
        return api_error("NOT_FOUND", "Пользователь не найден", data, path, 404)
    user = users[0]
    db_sess.close()
    return make_response(jsonify({"id": user.id, "login": user.login, "is_admin": user.is_admin}), 200)


def change_user(id, j, data, path):
    db_sess = db_session.create_session()
    users = []
    for x in list(db_sess.query(User)):
        if str(x.id) == id:
            users.append(x)
    user = users[0]
    if "login" in j.keys():
        user_login = j["login"]
        if not isinstance(user_login, str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        if len(user_login) < 2 or len(user_login) > 200:
            db_sess.close()
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        luser = db_sess.query(User).filter(User.login == user_login).first()
        if luser:
            db_sess.close()
            return api_error("LOGIN_ALREADY_EXISTS", "Пользователь с таким логином уже существует", data, path, 409)
        user.login = user_login
    if "password" in j.keys():
        user_password = j["password"]
        if not isinstance(user_password, str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        r = 0
        r1 = 0
        r2 = 0
        if len(user_password) < 8 or len(user_password) > 72:
            r = 1
        for s in str(user_password):
            if r1 and r2:
                break
            if s.isalpha():
                r1 = 1
            if s in "0123456789":
                r2 = 1
        if r1 == 0 or r2 == 0 or r:
            db_sess.close()
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        user.set_password(user_password)
    if "is_admin" in j.keys():
        user_is_admin = j["is_admin"]
        if not isinstance(user_is_admin, bool):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", data, path, 422)
        user.is_admin = user_is_admin
    db_sess.commit()
    ans = {"id": user.id, "login": user.login, "is_admin": user.is_admin}
    db_sess.close()
    return make_response(jsonify(ans), 201)


@blueprint.route('/api/v1/ping')
def ping():
    return make_response(jsonify({"status": "ok"}), 200)


@blueprint.route('/api/v1/auth/register', methods=['POST'])
def register():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/auth/register", 400)
    return create_user(j, d)


@blueprint.route('/api/v1/auth/login', methods=['POST'])
def login():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/auth/login", 400)
    try:
        r = 0
        if "login" not in j.keys():
            r = 1
        if "password" not in j.keys():
            r = 1
        if r:
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        if not list(db_sess.query(User).filter(User.login == j["login"])):
            db_sess.close()
            return api_error("UNAUTHORIZED", "Неверный login", d, "/api/v1/auth/login", 401)
        user = db_sess.query(User).filter(User.login == j["login"]).first()
        db_sess.close()
        if not user.check_password(j["password"]):
            return api_error("UNAUTHORIZED", "Неверный пароль", d, "/api/v1/auth/login", 401)
        if user.is_admin:
            role = "ADMIN"
        else:
            role = "USER"
        return make_response(jsonify({
            "accessToken": generate_token(user.id),
            "expiresIn": 3600,
            "user": {
                "id": user.id,
                "login": user.login,
                "role": role,
                "createdAt": user.date.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "updatedAt": user.updated.strftime("%Y-%m-%dT%H:%M:%SZ")
            }
        }
        ), 200)
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/auth/login", 400)


@blueprint.route('/api/v1/users/get')
def get_all_users():
    d = datetime.now()
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        db_sess = db_session.create_session()
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
        cusr = users[0]
        if cusr.is_admin:
            ans = {"users": []}
            for user in db_sess.query(User):
                ans["users"].append({"id": user.id, "login": user.login, "is_admin": user.is_admin})
            db_sess.close()
            return make_response(jsonify(ans), 200)
        else:
            db_sess.close()
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/get", 401)


@blueprint.route('/api/v1/users/get/<string:id>')
def get_user(id):
    d = datetime.now()
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        db_sess = db_session.create_session()
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
        cusr = users[0]
        if cusr.is_admin:
            db_sess.close()
            return get_user_by_id(id, "/api/v1/users/get", d)
        else:
            db_sess.close()
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/get", 401)


@blueprint.route('/api/v1/users/me', methods=["GET"])
def get_me():
    d = datetime.now()
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        return get_user_by_id(us_id, "api/v1/users/me", d)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/me", 401)


@blueprint.route('/api/v1/users/me', methods=["PUT"])
def update_me():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/me", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        t = {}
        if "login" in j.keys():
            t["login"] = j["login"]
        if "password" in j.keys():
            t["password"] = j["password"]
        return change_user(us_id, t, d, "/api/v1/users/me")
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/get", 401)


@blueprint.route('/api/v1/users/change/<string:id>', methods=["PUT"])
def change(id):
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        db_sess = db_session.create_session()
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
        cusr = users[0]
        if cusr.is_admin:
            cusr = db_sess.query(User).filter(User.id == id).first()
            db_sess.close()
            if not cusr:
                return api_error("NOT_FOUND", "Пользователь не найден", d, f"/api/v1/users/change", 404)
            return change_user(id, j, d, f"/api/v1/users/change")
        else:
            db_sess.close()
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/change", 403)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/create', methods=["POST"])
def create_group():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "name" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        if not isinstance(j["name"], str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        if not (3 < len(j["name"]) < 70):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = Group()
        group.name = j["name"]
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
        cusr = users[0]
        group.owner = cusr
        member = GroupMember()
        member.user = cusr
        member.local_id = 0
        member.can_add_users = True
        member.can_delete_users = True
        group.members.append(member)
        db_sess.add(group)
        db_sess.commit()
        db_sess.refresh(group)
        name = cusr.login
        db_sess.close()
        return make_response(jsonify({
            "group": {
                "id": f"{group.id}",
                "name": group.name,
                "owner": name,
                "createdAt": f"{d.date()}T{d.hour}:{d.minute}:{d.second}Z",
                "updatedAt": f"{d.date()}T{d.hour}:{d.minute}:{d.second}Z"
            }
        }), 201)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/get')
def get_groups():
    d = datetime.now()
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        db_sess = db_session.create_session()
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
        cusr = users[0]
        ans = []
        for x in cusr.memberships:
            g = x.group
            members = []
            for y in g.members:
                members.append(y.user.login)
            ans.append({"name": g.name, "owner": cusr.login, "members": members, "created": str(g.date), "updated": str(g.updated), "id": str(g.id)})
        db_sess.close()
        return make_response(jsonify({"ans": ans}), 200)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/get", 401)

@blueprint.route('/api/v1/groups/add_users', methods=["PUT"])
def add_users():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "users" not in j.keys() or "group" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = None
        for x in list(db_sess.query(Group)):
            if str(x.id) == j["group"]:
                group = x
                break
        if not group:
            return api_error("NOT_FOUND", "Группа не найдена", d, "/api/v1/groups/add_users", 404)
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
                break
        cusr = users[0]
        member = db_sess.query(GroupMember).filter(GroupMember.user == cusr, GroupMember.group == group).first()
        if not member:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        if not member.can_add_users:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        for x in j["users"]:
            if not isinstance(x, str):
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login",
                                 422)
            us = db_sess.query(User).filter(User.login == x).first()
            if not us:
                return api_error("NOT_FOUND", "Пользователь не найден", d, "/api/v1/groups/add_users", 404)
            t = db_sess.query(GroupMember).filter(GroupMember.group == group, GroupMember.user == us).first()
            if t:
                return api_error("CONFLICT", "Пользователь уже состоит в группе", d, "/api/v1/groups/add_users", 409)
            member = GroupMember()
            member.user = us
            group.members.append(member)
        db_sess.commit()
        db_sess.refresh(group)
        members = []
        for y in group.members:
            members.append(y.user.login)
        ans = {"name": group.name, "owner": group.owner.login, "members": members, "created": str(group.date),
                    "updated": str(group.updated)}
        db_sess.close()
        return make_response(jsonify(ans), 201)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/delete_users', methods=["PUT"])
def delete_users():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "users" not in j.keys() or "group" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = None
        for x in list(db_sess.query(Group)):
            if str(x.id) == j["group"]:
                group = x
                break
        if not group:
            return api_error("NOT_FOUND", "Группа не найдена", d, "/api/v1/groups/add_users", 404)
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
                break
        cusr = users[0]
        member = db_sess.query(GroupMember).filter(GroupMember.user == cusr, GroupMember.group == group).first()
        return users_delete(member, group, j["users"], d, "/api/v1/groups/delete_users", db_sess)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/delete_me', methods=["PUT"])
def delete_me():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "group" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = None
        for x in list(db_sess.query(Group)):
            if str(x.id) == j["group"]:
                group = x
                break
        if not group:
            return api_error("NOT_FOUND", "Группа не найдена", d, "/api/v1/groups/add_users", 404)
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
                break
        cusr = users[0]
        member = db_sess.query(GroupMember).filter(GroupMember.user == cusr, GroupMember.group == group).first()
        return users_delete(member, group, [cusr.login], d, "/api/v1/groups/delete_users", db_sess)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/change_user', methods=["PUT"])
def change_id():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "user" not in j.keys() or "group" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        if not isinstance(j["user"], str) or not isinstance(j["group"], str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = None
        for x in list(db_sess.query(Group)):
            if str(x.id) == j["group"]:
                group = x
                break
        if not group:
            return api_error("NOT_FOUND", "Группа не найдена", d, "/api/v1/groups/add_users", 404)
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
                break
        cusr = users[0]
        if group.owner != cusr:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        if cusr.login == j["user"]:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        us = db_sess.query(User).filter(User.login == j["user"]).first()
        if not us:
            return api_error("NOT_FOUND", "Пользователь не найден", d, "/api/v1/groups/add_users", 404)
        member = db_sess.query(GroupMember).filter(GroupMember.group == group, GroupMember.user == us)
        if not member:
            return api_error("NOT_FOUND", "Пользователь не найден", d, "/api/v1/groups/add_users", 404)
        if "id" in j.keys():
            if not isinstance(j["id"], int):
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login",
                                 422)
            if j["id"] <= 0:
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
            member.local_id = j["id"]
        if "can_add_users" in j.keys():
            if not isinstance(j["can_add_users"], bool):
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login",
                                 422)
            member.can_add_users = j["can_add_users"]
        if "can_delete_users" in j.keys():
            if not isinstance(j["can_delete_users"], bool):
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login",
                                 422)
            member.can_add_users = j["can_delete_users"]
        if "can_add_events" in j.keys():
            if not isinstance(j["can_add_events"], bool):
                return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login",
                                 422)
            member.can_add_users = j["can_add_events"]
        db_sess.commit()
        db_sess.refresh(group)
        members = []
        for y in group.members:
            members.append(y.user.login)
        ans = {"name": group.name, "owner": group.owner.login, "members": members, "created": str(group.date),
               "updated": str(group.updated)}
        db_sess.close()
        return make_response(jsonify(ans), 201)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)


@blueprint.route('/api/v1/groups/change_owner', methods=["PUT"])
def change_owner():
    d = datetime.now()
    try:
        j = request.json
    except Exception:
        return api_error("BAD_REQUEST", "Невалидный JSON", d, "/api/v1/users/change", 400)
    try:
        token = request.headers["Authorisation"]
        data = jwt.decode(jwt=str(token), key=str(config), algorithms=["HS256", "RS256"])
        us_id = str(data["sub"])
        if "user" not in j.keys() or "group" not in j.keys():
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        if not isinstance(j["user"], str) or not isinstance(j["group"], str):
            return api_error("VALIDATION_FAILED", "Некоторые поля не прошли валидацию", d, "/api/v1/auth/login", 422)
        db_sess = db_session.create_session()
        group = None
        for x in list(db_sess.query(Group)):
            if str(x.id) == j["group"]:
                group = x
                break
        if not group:
            return api_error("NOT_FOUND", "Группа не найдена", d, "/api/v1/groups/add_users", 404)
        users = []
        for x in list(db_sess.query(User)):
            if str(x.id) == us_id:
                users.append(x)
                break
        cusr = users[0]
        if group.owner != cusr:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        if cusr.login == j["user"]:
            return api_error("FORBIDDEN", "Недостаточно прав для выполнения операции", d, f"/api/v1/users/get", 403)
        us = db_sess.query(User).filter(User.login == j["user"]).first()
        if not us:
            return api_error("NOT_FOUND", "Пользователь не найден", d, "/api/v1/groups/add_users", 404)
        member = db_sess.query(GroupMember).filter(GroupMember.group == group, GroupMember.user == us)
        if not member:
            return api_error("NOT_FOUND", "Пользователь не найден", d, "/api/v1/groups/add_users", 404)
        curmem = db_sess.query(GroupMember).filter(GroupMember.user == cusr, GroupMember.group == group)
        group.owner = us
        member.can_add_users = True
        member.can_delete_users = True
        member.can_add_events = True
        member.local_id = 0
        curmem.can_add_users = False
        curmem.can_delete_users = False
        member.local_id = 1000
        db_sess.commit()
        db_sess.refresh(group)
        members = []
        for y in group.members:
            members.append(y.user.login)
        ans = {"name": group.name, "owner": group.owner.login, "members": members, "created": str(group.date),
               "updated": str(group.updated)}
        db_sess.close()
        return make_response(jsonify(ans), 201)
    except Exception:
        return api_error("UNAUTHORIZED", "Токен отсутствует или невалиден", d, "/api/v1/users/change", 401)

