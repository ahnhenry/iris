DROP TABLE IF EXISTS pictures;
DROP TABLE IF EXISTS articles;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS subscribed;
DROP TABLE IF EXISTS review_comment;
DROP TABLE IF EXISTS magazines;


CREATE TABLE users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email        TEXT    NOT NULL UNIQUE,
    password     TEXT    NOT NULL,           
    display_name TEXT    NOT NULL,
    bio          TEXT,
    role         TEXT    NOT NULL DEFAULT 'editor'
);

CREATE TABLE categories (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT    NOT NULL UNIQUE
);

CREATE TABLE articles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL,
    subtitle      TEXT,
    body          TEXT    NOT NULL,
    cover   TEXT,                         
    author_id     INTEGER NOT NULL,
    category_id   INTEGER,
    status          TEXT NOT NULL,  
    published_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (author_id)   REFERENCES users(id)      ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

CREATE TABLE review_comment (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id      INTEGER     NOT NULL,
    comment         TEXT        NOT NULL,

    FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
);

CREATE TABLE pictures (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id  INTEGER NOT NULL,
    src        TEXT    NOT NULL,
    FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
);

CREATE TABLE subscribed (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email        TEXT    NOT NULL UNIQUE
);

CREATE TABLE magazines (
    issue           INTEGER PRIMARY KEY AUTOINCREMENT,
    cover           TEXT NOT NULL,
    name            TEXT NOT NULL,
    month           TEXT,
    year            INTEGER NOT NULL,
    link            TEXT

);


INSERT INTO categories (id, name) VALUES (1, 'Fashion');
INSERT INTO categories (id, name) VALUES (2, 'Culture');
INSERT INTO categories (id, name) VALUES (3, 'Music');
INSERT INTO categories (id ,name) VALUES (4, 'Cinema');
INSERT INTO categories (id, name) VALUES (5, 'Interviews');
INSERT INTO categories (id, name) VALUES (6, 'Beauty');
INSERT INTO categories (id, name) VALUES (7, 'Living');

INSERT INTO users (id, email, password, display_name, role) VALUES (1, 'admin@gmail.com', 'admin101', 'Admin', 'admin');
INSERT INTO users (id, email, password, display_name, role) VALUES (2, 'ahn@gmail.com', '123', 'ahn', 'editor');


INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('Top Travel Destination for Summer', 'Where should you go next?', 'test body', '/static/article-cover/test-cover2.png', 2, 2, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('Hailey Bieber Teases a New Bronzing Drops', 'Just in Time for the Summer', 'test body', '/static/article-cover/test-cover5.jpg', 2, 6, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('The King of Pop Returns to the Charts', 'subtitle', 'test body', '/static/article-cover/test-cover4.jpg', 2, 3, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('Summer 2026 Runway Recap', 'Summer outfit Inspo', 'test body', '/static/article-cover/test-cover3.jpg', 2, 1, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('The Youth Yearns for Single-Use Devices', 'MP3 Players Are so in Right Now', 'test body', '/static/article-cover/test-cover6.jpg', 2, 2, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('What We Know About the Manon Bannerman Situation', 'Manon, Katseye, Geffen, Hybe, everythin', 'test body', '/static/article-cover/test-cover7.jpg', 2, 2, 'published');
INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES ('Home Digest: A Look Inside the Home of Ahn', 'Business Owner, Tech Enthusiast, and Architect?', 'test body', '/static/article-cover/test-cover1.jpg', 2, 7, 'published');


