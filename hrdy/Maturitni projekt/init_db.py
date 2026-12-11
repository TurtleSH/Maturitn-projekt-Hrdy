from db import get_connection


def init_database():
    conn = get_connection()
    if conn is None:
        print("Nepodařilo se vytvořit databázi.")
        return

    try:
        cursor = conn.cursor()
        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS uzivatele (
                id_uzivatele INTEGER PRIMARY KEY AUTOINCREMENT,
                uzivatelske_jmeno TEXT NOT NULL UNIQUE,
                heslo TEXT NOT NULL,
                email TEXT UNIQUE
            );

            CREATE TABLE IF NOT EXISTS obtiznost (
                id_obtiznosti INTEGER PRIMARY KEY AUTOINCREMENT,
                nazev TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS skore (
                id_skore INTEGER PRIMARY KEY AUTOINCREMENT,
                id_uzivatele INTEGER NOT NULL,
                id_obtiznosti INTEGER NOT NULL,
                body INTEGER NOT NULL,
                datum TEXT NOT NULL,
                FOREIGN KEY (id_uzivatele) REFERENCES uzivatele(id_uzivatele),
                FOREIGN KEY (id_obtiznosti) REFERENCES obtiznost(id_obtiznosti)
            );

            CREATE TABLE IF NOT EXISTS achivementy (
                id_achievementu INTEGER PRIMARY KEY AUTOINCREMENT,
                nazev TEXT NOT NULL UNIQUE,
                popis TEXT
            );

            CREATE TABLE IF NOT EXISTS uzivatel_achievement (
                id_uzivatel_achievement INTEGER PRIMARY KEY AUTOINCREMENT,
                id_uzivatele INTEGER NOT NULL,
                id_achievementu INTEGER NOT NULL,
                datum_ziskani TEXT NOT NULL,
                FOREIGN KEY (id_uzivatele) REFERENCES uzivatele(id_uzivatele),
                FOREIGN KEY (id_achievementu) REFERENCES achivementy(id_achievementu)
            );

            INSERT OR IGNORE INTO obtiznost (nazev) VALUES
                ('Lehká'),
                ('Střední'),
                ('Těžká');

            INSERT OR IGNORE INTO achivementy (nazev, popis) VALUES
                ('První stovka', 'Dosáhni alespoň 100 bodů v jedné hře.'),
                ('Mistr věže', 'Dosáhni alespoň 1000 bodů v jedné hře.');
            """
        )
        conn.commit()
        print("Databáze SQLite a tabulky byly úspěšně inicializovány.")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()