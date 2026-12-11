from datetime import datetime
import sqlite3
from db import get_connection


def register_user(uzivatelske_jmeno: str, heslo: str, email: str) -> int | None:
    conn = get_connection()
    if conn is None:
        return None

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id_uzivatele FROM uzivatele WHERE uzivatelske_jmeno = ? OR email = ?",
            (uzivatelske_jmeno, email),
        )
        if cursor.fetchone():
            print("Uživatel s tímto jménem nebo e-mailem už existuje.")
            return None

        cursor.execute(
            """
            INSERT INTO uzivatele (uzivatelske_jmeno, heslo, email)
            VALUES (?, ?, ?)
            """,
            (uzivatelske_jmeno, heslo, email),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error as e:
        print(f"Chyba při registraci uživatele: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def login_user(uzivatelske_jmeno: str, heslo: str) -> dict | None:
    conn = get_connection()
    if conn is None:
        return None

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id_uzivatele, uzivatelske_jmeno, email
            FROM uzivatele
            WHERE uzivatelske_jmeno = ? AND heslo = ?
            """,
            (uzivatelske_jmeno, heslo),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as e:
        print(f"Chyba při přihlašování: {e}")
        return None
    finally:
        conn.close()


def get_difficulty_id(nazev: str) -> int | None:
    conn = get_connection()
    if conn is None:
        return None

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id_obtiznosti FROM obtiznost WHERE nazev = ?",
            (nazev,),
        )
        row = cursor.fetchone()
        return row["id_obtiznosti"] if row else None
    except sqlite3.Error as e:
        print(f"Chyba při načítání obtížnosti: {e}")
        return None
    finally:
        conn.close()


def save_score(id_uzivatele: int, id_obtiznosti: int, body: int) -> bool:
    conn = get_connection()
    if conn is None:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO skore (id_uzivatele, id_obtiznosti, body, datum)
            VALUES (?, ?, ?, ?)
            """,
            (id_uzivatele, id_obtiznosti, body, datetime.now().isoformat(sep=" ", timespec="seconds")),
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Chyba při ukládání skóre: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_leaderboard(limit: int = 10) -> list[dict]:
    conn = get_connection()
    if conn is None:
        return []

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                s.id_skore,
                u.uzivatelske_jmeno,
                o.nazev AS obtiznost,
                s.body,
                s.datum
            FROM skore s
            JOIN uzivatele u ON s.id_uzivatele = u.id_uzivatele
            JOIN obtiznost o ON s.id_obtiznosti = o.id_obtiznosti
            ORDER BY s.body DESC, s.datum DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as e:
        print(f"Chyba při načítání žebříčku: {e}")
        return []
    finally:
        conn.close()


def unlock_achievement(id_uzivatele: int, nazev_achievementu: str) -> bool:
    conn = get_connection()
    if conn is None:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id_achievementu FROM achivementy WHERE nazev = ?",
            (nazev_achievementu,),
        )
        ach = cursor.fetchone()
        if not ach:
            print(f"Achievement '{nazev_achievementu}' v tabulce achivementy neexistuje.")
            return False

        id_ach = ach["id_achievementu"]

        cursor.execute(
            """
            SELECT id_uzivatel_achievement
            FROM uzivatel_achievement
            WHERE id_uzivatele = ? AND id_achievementu = ?
            """,
            (id_uzivatele, id_ach),
        )
        if cursor.fetchone():
            return False

        cursor.execute(
            """
            INSERT INTO uzivatel_achievement (id_uzivatele, id_achievementu, datum_ziskani)
            VALUES (?, ?, ?)
            """,
            (id_uzivatele, id_ach, datetime.now().isoformat(sep=" ", timespec="seconds")),
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Chyba při odemykání achievementu: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()