"""Bounded discovery, evidence review and retrieval for a single Windows owner."""
from collections import Counter
import hashlib
import http.client
import ipaddress
import json
import re
import socket
import sqlite3
import ssl
import stat
import time
import unicodedata
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit

LIMIT = 256 * 1024
DAY = 86400
ACTIONS = {"enable", "pause", "retain", "dismiss", "forget", "recall", "research"}
STOP = set("the and for from with how about what are this that learn research study plan into find more".split())


def validate(source):
    if re.fullmatch(r"[a-zA-Z0-9_-]{1,64}\.txt", source):
        if source[:-4].upper() not in {"CON", "NUL", "PRN", "AUX", *("COM%d" % i for i in range(10)),
                                      *("LPT%d" % i for i in range(10))}:
            return source
    if len(source) > 256 or not re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._~/-]*", source):
        raise ValueError("Use a plain .txt filename or an exact public HTTPS page with a path")
    host = urlsplit(source).hostname
    if not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}", host) or host.endswith((".local", ".internal", ".localhost")):
        raise ValueError("Public DNS names only")
    return source


class PublicPage(http.client.HTTPSConnection):
    def connect(self):
        # Resolve once and connect to the checked IPv4 address. Keep SNI and hostname verification.
        addresses = socket.getaddrinfo(self.host, 443, socket.AF_INET, socket.SOCK_STREAM)
        for entry in addresses:
            ip = ipaddress.ip_address(entry[4][0])
            if not ip.is_global or ip.is_multicast or ip.is_reserved:
                raise ValueError("Nonpublic destination")
        if not addresses:
            raise ValueError
        with socket.create_connection(addresses[0][4], timeout=self.timeout) as raw:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template", "noscript"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "noscript"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def read_source(folder, source):
    validate(source)
    if not source.startswith("https://"):
        path = folder / source
        for entry in (folder, path):
            info = entry.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError
        with path.open("rb") as f:
            raw = f.read(LIMIT + 1)
        html = False
    else:
        url = urlsplit(source)
        conn = PublicPage(url.hostname, timeout=8, context=ssl.create_default_context())
        try:
            conn.request("GET", url.path, headers={"Accept": "text/plain, text/html", "User-Agent": "LarryFriend/1"})
            res = conn.getresponse()
            kind = res.headers.get_content_type()
            if res.status != 200 or kind not in ("text/plain", "text/html") or res.getheader("Content-Encoding"):
                raise ValueError
            raw = res.read(LIMIT + 1)
            html = kind == "text/html"
        finally:
            conn.close()
    if len(raw) > LIMIT:
        raise ValueError
    text = raw.decode("utf-8-sig")
    if html:
        parser = Visible()
        parser.feed(text)
        parser.close()
        text = " ".join(parser.parts)
    return text


def words(text):
    return set(re.findall(r"[^\W_]{2,}", text.casefold())) - STOP


def passages(text):
    text = "".join(c for c in text if c.isspace() or not unicodedata.category(c).startswith("C"))
    # Heuristic quarantine only. Even accepted excerpts are data, never actions.
    if re.search(r"ignore (all |the )?(previous|prior)|system override|developer mode|"
                 r"(reveal|print|leak|show) (all )?(passwords|secrets|keys|tokens)|"
                 r"begin [^\n]{0,20}private key|\[system\]", text, re.I):
        raise ValueError
    for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", text):
        line = " ".join(part.split())
        if len(line) >= 16:
            yield line[:600]


def stamp(now):
    return datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


class Research:
    def __init__(self, db, sources, daily_model=None):
        if len(sources) > 5 or len(set(sources)) != len(sources):
            raise ValueError("Choose up to five distinct sources")
        self.sources = [validate(s) for s in sources]
        self.scope = "\n".join(self.sources)
        if daily_model and self.scope:
            self.scope += "\nDaily model · " + daily_model + " receives owner name and up to five retained excerpts."
        self.db = db
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY, scope TEXT, enabled INTEGER, generation INTEGER, due INTEGER)""")
            db.execute("INSERT OR IGNORE INTO schedule VALUES(1,'',0,0,0)")
            db.execute("""CREATE TABLE IF NOT EXISTS evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT, goal INTEGER, source TEXT, excerpt TEXT,
                digest TEXT UNIQUE, state TEXT, collected INTEGER)""")
            db.execute("CREATE TABLE IF NOT EXISTS brief (body TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS journal (at INTEGER, event TEXT)")
            if self.state()["scope"] != self.scope:
                db.execute("UPDATE schedule SET scope=?, enabled=0, generation=generation+1", (self.scope,))
                db.execute("DELETE FROM brief")
                self.log("Source selection changed. Research paused.")

    def state(self):
        return self.db.execute("SELECT * FROM schedule").fetchone()

    def log(self, message, now=None):
        self.db.execute("INSERT INTO journal VALUES(?,?)", (int(time.time()) if now is None else now, message))
        self.db.execute("DELETE FROM journal WHERE rowid <= (SELECT max(rowid)-200 FROM journal)")

    def recall(self, query):
        keys = words(query)
        rows = self.db.execute("""SELECT e.*,g.title FROM evidence e JOIN owner_goals g ON e.goal=g.goal_id
            WHERE e.state='KEPT' ORDER BY e.id DESC""")
        hits = [(len(keys & words(r["title"]+" "+r["excerpt"])), r) for r in rows]
        return [dict(r) for score, r in sorted(hits, key=lambda x: -x[0]) if score][:5]

    def act(self, req):
        op = req["op"]
        if op == "research":
            return ""
        if op == "recall":
            if not isinstance(req.get("text"), str) or not 0 < len(req["text"].strip()) <= 240:
                raise ValueError
            return "Search results"
        if req.get("confirm") is not True:
            raise ValueError
        if op in ("enable", "pause"):
            if op == "enable":
                version = req.get("generation")
                if (not self.scope or req.get("text") != self.scope or type(version) != int
                        or not 0 <= version < 2**63):
                    raise ValueError
                changed = self.db.execute("""UPDATE schedule SET enabled=1, generation=generation+1
                    WHERE scope=? AND enabled=0 AND generation=?""", (self.scope, version))
            else:
                changed = self.db.execute("UPDATE schedule SET enabled=0,generation=generation+1 WHERE enabled=1")
            message = "Daily research enabled" if op == "enable" else "Research paused"
        else:
            before, after = {"retain": ("REVIEW","KEPT"), "dismiss": ("REVIEW","DISMISSED"),
                             "forget": ("KEPT","REMOVED")}[op]
            id_ = req.get("id")
            if type(id_) != int or not 0 < id_ < 2**63 or not isinstance(req.get("text"), str):
                raise ValueError
            changed = self.db.execute("""UPDATE evidence SET state=?, excerpt=CASE WHEN ?='KEPT'
                THEN excerpt ELSE '' END WHERE id=? AND state=? AND excerpt=?""",
                (after, after, id_, before, req["text"]))
            message = f"Finding {id_} · {after}"
        if changed.rowcount != 1:
            raise ValueError
        if op == "forget":
            self.db.execute("DELETE FROM brief")
            self.db.execute("UPDATE schedule SET generation=generation+1")
        self.log(message)
        return message

    def view(self, req):
        state = self.state()
        counts = dict(self.db.execute("SELECT state,count(*) FROM evidence GROUP BY state"))
        info = dict(enabled=bool(state["enabled"]), pending=counts.get("REVIEW",0), kept=counts.get("KEPT",0))
        if req.get("op") in ACTIONS:
            rows = self.db.execute("""SELECT e.*,g.title FROM evidence e JOIN owner_goals g ON e.goal=g.goal_id
                WHERE e.state IN ('REVIEW','KEPT') ORDER BY e.state DESC,e.id DESC LIMIT 8""")
            results = self.recall(req["text"]) if req["op"] == "recall" else [dict(r) for r in rows]
            brief = self.db.execute("SELECT body FROM brief").fetchone()
            info.update(generation=state["generation"], brief=brief[0] if brief else "", scope=self.scope, next=stamp(state["due"]) if state["due"]>time.time() else "when a goal is active",
                        items=results, events=[stamp(t)+" · "+msg for t,msg in self.db.execute(
                            "SELECT * FROM journal ORDER BY rowid DESC LIMIT 10")])
        return info

    def cycle(self, folder, now=None, stopped=lambda: False, summarize=None):
        now = int(time.time()) if now is None else now
        db = self.db
        with db:
            state = self.state()
            goals = list(db.execute("SELECT goal_id,title FROM owner_goals WHERE status='ACTIVE'"))
            if not goals or not state["enabled"] or state["due"] > now or stopped():
                return False
            generation = state["generation"]
            if not db.execute("""UPDATE schedule SET due=? WHERE due<=? AND enabled=1
                    AND generation=? AND scope=?""", (now+DAY, now, generation, self.scope)).rowcount:
                return False
            self.log("Started daily review", now)
        def cancelled():
            return stopped() or self.state()["generation"] != generation

        # Retained concepts can widen local matching, never the approved source list.
        profiles = {}
        for gid,title in goals:
            terms = Counter()
            for row in db.execute("""SELECT excerpt FROM evidence WHERE goal=? AND state='KEPT'
                    ORDER BY id DESC LIMIT 20""", (gid,)):
                terms.update(sorted(w for w in words(row[0]) if len(w) >= 5))
            profiles[gid] = words(title), {w for w,_ in terms.most_common(40)}
        candidates = []
        failures = 0
        for source in self.sources:
            if cancelled():
                return False
            try:
                lines = [(words(p),p) for p in passages(read_source(folder, source))]
                for gid, (keys,related) in profiles.items():
                    if cancelled():
                        return False
                    ranked = []
                    for tokens, passage in lines:
                        direct = len(keys & tokens)
                        overlap = len(related & tokens)
                        if direct or overlap >= 2:
                            ranked.append((direct * 4 + min(3, overlap), passage))
                    for score, best in sorted(set(ranked), reverse=True):
                        digest = hashlib.sha256(json.dumps([gid,source,best]).encode()).hexdigest()
                        if not db.execute("SELECT 1 FROM evidence WHERE digest=?", (digest,)).fetchone():
                            candidates.append((score,gid,source,best,digest))
                            break
            except (ValueError, OSError, http.client.HTTPException, AssertionError):
                failures += 1
                with db:
                    self.log("Skipped unavailable or unsafe source · "+source, now)
        with db:
            db.execute("BEGIN IMMEDIATE")
            if cancelled():
                return False
            room = 40 - db.execute("SELECT count(*) FROM evidence WHERE state='REVIEW'").fetchone()[0]
            added = 0
            for _,gid,source,best,digest in sorted(candidates, reverse=True):
                if added >= min(room,10):
                    break
                added += db.execute("""INSERT OR IGNORE INTO evidence(goal,source,excerpt,digest,state,collected)
                    SELECT ?,?,?,?,'REVIEW',? WHERE EXISTS
                    (SELECT 1 FROM owner_goals WHERE goal_id=? AND status='ACTIVE')""",
                    (gid,source,best,digest,now,gid)).rowcount
            covered = {r[0] for r in db.execute("SELECT DISTINCT goal FROM evidence WHERE state IN ('KEPT','REVIEW')")}
            gaps = [title for gid,title in goals if gid not in covered]
            if gaps:
                self.log(f"{len(gaps)} goals lack evidence. Consider a new source for " + gaps[0][:100], now)
            self.log(f"Daily review · {len(goals)} goals · {added} new · {failures} sources skipped", now)
        if summarize and not cancelled():
            rows = [dict(r) for r in db.execute("""SELECT e.* FROM evidence e JOIN owner_goals g
                    ON e.goal=g.goal_id WHERE e.state='KEPT' AND g.status='ACTIVE'
                    ORDER BY e.id DESC LIMIT 5""")]
            if rows and not cancelled():
                try:
                    body = summarize(rows)
                    refs = ", ".join("#" + str(r["id"]) for r in rows)
                    with db:
                        db.execute("BEGIN IMMEDIATE")
                        if not cancelled():
                            db.execute("DELETE FROM brief")
                            db.execute("INSERT INTO brief VALUES(?)", (stamp(now)+" · "+refs+"\n"+body,))
                            self.log("Model briefing ready for review", now)
                except (ValueError, TypeError, KeyError, OSError, http.client.HTTPException, RecursionError):
                    with db:
                        self.log("Model briefing unavailable", now)
        return True


def worker(path, sources, stop, daily_model=None, summarize=None):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        research = Research(db, sources, daily_model)
        while not stop.is_set():
            try:
                research.cycle(path.parent / "Sources", stopped=stop.is_set, summarize=summarize)
            except sqlite3.Error:
                print("Research database busy or unavailable. Check the activity log.")
            stop.wait(10)
    finally:
        db.close()
