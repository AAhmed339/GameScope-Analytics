CREATE VIEW v_game AS
SELECT g.*, d.year, d.quarter, d.month, dv.developer
FROM fact_game g
JOIN dim_date d       ON d.date_key = g.date_key
JOIN dim_developer dv ON dv.developer_key = g.developer_key;

-- Genre x year grain; a game with three genres counts once in each.
CREATE VIEW v_genre_year AS
SELECT
    ge.genre,
    v.year,
    COUNT(*)                         AS releases,
    SUM(v.successful)                AS hits,
    AVG(v.successful)                AS hit_rate,
    AVG(v.price)                     AS avg_price,
    AVG(v.positive_ratio)            AS avg_positive_ratio,
    SUM(v.reviews_total)             AS reviews
FROM v_game v
JOIN bridge_game_genre b ON b.app_id = v.app_id
JOIN dim_genre ge        ON ge.genre_key = b.genre_key
GROUP BY ge.genre, v.year;
