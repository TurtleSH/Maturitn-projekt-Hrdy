PRAGMA foreign_keys = ON;

-- Uživatelé hry
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    email TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Obtížnosti (1:N ke scores)
CREATE TABLE IF NOT EXISTS difficulties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Odehraná skóre (1:N k users i difficulties)
CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    difficulty_id INTEGER NOT NULL,
    points INTEGER NOT NULL CHECK (points >= 0),
    max_floor INTEGER NOT NULL DEFAULT 0 CHECK (max_floor >= 0),
    played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (difficulty_id) REFERENCES difficulties(id) ON DELETE RESTRICT
);

-- Dostupné achievementy (M:N přes user_achievements)
CREATE TABLE IF NOT EXISTS achievements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL
);

-- Získané achievementy uživatelů
CREATE TABLE IF NOT EXISTS user_achievements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    achievement_id INTEGER NOT NULL,
    unlocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE
);

-- Výchozí obtížnosti
INSERT OR IGNORE INTO difficulties (name) VALUES ('Easy'), ('Normal'), ('Hard');

-- Výchozí achievementy
INSERT OR IGNORE INTO achievements (code, title, description) VALUES
    ('FIRST_100', 'První stovka', 'Dosáhni alespoň 100 bodů v jednom kole.'),
    ('FLOOR_20', 'Dvacet pater', 'Vyskákej alespoň do 20. patra věže.'),
    ('TOWER_MASTER', 'Mistr věže', 'Dosáhni alespoň 1000 bodů v jednom kole.');