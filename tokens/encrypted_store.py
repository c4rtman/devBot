import json
import sqlite3

from cryptography.fernet import Fernet


class Database:
    def __init__(self, path: str, key: str):
        self.fernet = Fernet(key.encode())
        self.con = sqlite3.connect(path)
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript(
            "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, auth BLOB NOT NULL, auto INTEGER DEFAULT 0);"
            "CREATE TABLE IF NOT EXISTS channels(guild INTEGER PRIMARY KEY, channel INTEGER NOT NULL, owner INTEGER NOT NULL);"
            "CREATE TABLE IF NOT EXISTS whitelist(id INTEGER PRIMARY KEY, added_by INTEGER NOT NULL);"
            "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);"
        )
        columns = [c[1] for c in self.con.execute("PRAGMA table_info(users)")]
        for column in ("research", "llamas"):
            if column not in columns:
                self.con.execute(f"ALTER TABLE users ADD COLUMN {column} INTEGER DEFAULT 0")
        self.con.executescript(
            "CREATE TABLE IF NOT EXISTS accounts(id INTEGER, account TEXT, auth BLOB NOT NULL, PRIMARY KEY(id, account));"
            "CREATE TABLE IF NOT EXISTS prefs(id INTEGER, key TEXT, value TEXT, PRIMARY KEY(id, key));"
            "CREATE TABLE IF NOT EXISTS presets(id INTEGER, account TEXT, name TEXT, body TEXT, PRIMARY KEY(id, account, name));"
        )
        if "kind" not in [c[1] for c in self.con.execute("PRAGMA table_info(channels)")]:
            self.con.execute("ALTER TABLE channels ADD COLUMN kind TEXT DEFAULT 'vbucks'")
        self._cycle = self._run("SELECT value FROM settings WHERE key='cycle'") == [("1",)]
        self._allowed = {r[0] for r in self._run("SELECT id FROM whitelist")}

    def _run(self, sql, *args):
        with self.con:
            return self.con.execute(sql, args).fetchall()

    def save_auth(self, uid: int, auth: dict):
        blob = self.fernet.encrypt(json.dumps(auth).encode())
        self._run("INSERT INTO users(id,auth) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET auth=excluded.auth", uid, blob)
        self._run("INSERT OR REPLACE INTO accounts VALUES(?,?,?)", uid, auth["account_id"], blob)

    def accounts(self, uid: int):
        current = self.get_auth(uid)
        if current:
            self.save_auth(uid, current)
        rows = self._run("SELECT auth FROM accounts WHERE id=?", uid)
        return [json.loads(self.fernet.decrypt(r[0])) for r in rows]

    def forget(self, uid: int, account: str):
        self._run("DELETE FROM accounts WHERE id=? AND account=?", uid, account)
        current = self.get_auth(uid)
        if current and current["account_id"] == account:
            self._run("DELETE FROM users WHERE id=?", uid)

    def pref(self, uid: int, key: str, default=None):
        rows = self._run("SELECT value FROM prefs WHERE id=? AND key=?", uid, key)
        return json.loads(rows[0][0]) if rows else default

    def set_pref(self, uid: int, key: str, value):
        self._run("INSERT OR REPLACE INTO prefs VALUES(?,?,?)", uid, key, json.dumps(value))

    def presets(self, uid: int, account: str):
        rows = self._run("SELECT name, body FROM presets WHERE id=? AND account=?", uid, account)
        return {name: json.loads(body) for name, body in rows}

    def save_preset(self, uid: int, account: str, name: str, body: dict):
        self._run("INSERT OR REPLACE INTO presets VALUES(?,?,?,?)", uid, account, name, json.dumps(body))

    def delete_preset(self, uid: int, account: str, name: str):
        self._run("DELETE FROM presets WHERE id=? AND account=? AND name=?", uid, account, name)

    def get_auth(self, uid: int):
        rows = self._run("SELECT auth FROM users WHERE id=?", uid)
        return json.loads(self.fernet.decrypt(rows[0][0])) if rows else None

    def delete(self, uid: int):
        self._run("DELETE FROM users WHERE id=?", uid)
        self._run("DELETE FROM channels WHERE owner=?", uid)
        self._run("DELETE FROM accounts WHERE id=?", uid)
        self._run("DELETE FROM presets WHERE id=?", uid)

    JOBS = ("auto", "research", "llamas")

    def set_job(self, uid: int, job: str, on: bool):
        assert job in self.JOBS
        self._run(f"UPDATE users SET {job}=? WHERE id=?", int(on), uid)

    def job_users(self, job: str):
        assert job in self.JOBS
        return [r[0] for r in self._run(f"SELECT id FROM users WHERE {job}=1")]

    def jobs_for(self, uid: int):
        rows = self._run("SELECT auto, research, llamas FROM users WHERE id=?", uid)
        return dict(zip(self.JOBS, map(bool, rows[0]))) if rows else {}

    def set_channel(self, guild: int, channel: int, owner: int, kind: str = "vbucks"):
        self._run("INSERT OR REPLACE INTO channels(guild, channel, owner, kind) VALUES(?,?,?,?)",
                  guild, channel, owner, kind)

    def remove_channel(self, guild: int):
        self._run("DELETE FROM channels WHERE guild=?", guild)

    def channels(self):
        return self._run("SELECT channel, owner, kind FROM channels")

    def cycle_active(self) -> bool:
        return self._cycle

    def set_cycle(self, on: bool):
        self._run("INSERT OR REPLACE INTO settings VALUES('cycle',?)", "1" if on else "0")
        self._cycle = on

    def is_whitelisted(self, uid: int) -> bool:
        return uid in self._allowed

    def whitelist_add(self, uid: int, by: int):
        self._run("INSERT OR REPLACE INTO whitelist VALUES(?,?)", uid, by)
        self._allowed.add(uid)

    def whitelist_remove(self, uid: int) -> bool:
        found = uid in self._allowed
        self._run("DELETE FROM whitelist WHERE id=?", uid)
        self._allowed.discard(uid)
        return found

    def whitelisted(self):
        return sorted(self._allowed)
