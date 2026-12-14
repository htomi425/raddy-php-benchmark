CREATE DATABASE IF NOT EXISTS benchdb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE benchdb;

CREATE TABLE IF NOT EXISTS items (
    id INT UNSIGNED NOT NULL PRIMARY KEY,
    title VARCHAR(128) NOT NULL,
    payload TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO items (id, title, payload)
WITH RECURSIVE seq(n) AS (
    SELECT 1
    UNION ALL
    SELECT n + 1 FROM seq WHERE n < 1000
)
SELECT
    n,
    CONCAT('Benchmark Item #', n),
    REPEAT(CONCAT('payload-data-', n, '-'), 8)
FROM seq;
