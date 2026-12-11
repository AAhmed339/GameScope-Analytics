-- name: market_kpis
SELECT
    COUNT(*)                                        AS games,
    SUM(successful)                                 AS hits,
    ROUND(AVG(successful), 4)                       AS hit_rate,
    ROUND(AVG(is_free), 4)                          AS free_share,
    ROUND(AVG(CASE WHEN is_free = 0 THEN price END), 2) AS avg_paid_price,
    ROUND(AVG(CASE WHEN reviews_total = 0 THEN 1.0 ELSE 0 END), 4) AS share_without_reviews,
    SUM(reviews_total)                              AS total_reviews
FROM fact_game;

-- name: releases_by_year
-- Year-over-year growth with LAG; partial current year excluded downstream.
WITH yearly AS (
    SELECT year, COUNT(*) AS releases, ROUND(AVG(CASE WHEN is_free = 0 THEN price END), 2) AS avg_paid_price,
           ROUND(AVG(is_free), 4) AS free_share, ROUND(AVG(successful), 4) AS hit_rate
    FROM v_game
    WHERE year BETWEEN 2010 AND 2025
    GROUP BY year
)
SELECT year, releases, avg_paid_price, free_share, hit_rate,
       ROUND(1.0 * releases / LAG(releases) OVER (ORDER BY year) - 1, 4) AS yoy_growth,
       SUM(releases) OVER (ORDER BY year ROWS UNBOUNDED PRECEDING)       AS cumulative_releases
FROM yearly
ORDER BY year;

-- name: concentration_of_attention
-- Share of all reviews captured by the top 1% / 10% of games.
WITH ranked AS (
    SELECT reviews_total,
           NTILE(100) OVER (ORDER BY reviews_total DESC) AS pct_bucket
    FROM fact_game
)
SELECT
    ROUND(1.0 * SUM(CASE WHEN pct_bucket = 1 THEN reviews_total END) / SUM(reviews_total), 4) AS top_1pct_share,
    ROUND(1.0 * SUM(CASE WHEN pct_bucket <= 10 THEN reviews_total END) / SUM(reviews_total), 4) AS top_10pct_share
FROM ranked;

-- name: genre_performance
SELECT
    ge.genre,
    COUNT(*)                                     AS games,
    ROUND(AVG(g.successful), 4)                  AS hit_rate,
    ROUND(AVG(g.positive_ratio), 4)              AS avg_positive_ratio,
    ROUND(AVG(CASE WHEN g.is_free = 0 THEN g.price END), 2) AS avg_paid_price,
    CAST(SUM(g.reviews_total) AS INTEGER)        AS reviews
FROM fact_game g
JOIN bridge_game_genre b ON b.app_id = g.app_id
JOIN dim_genre ge        ON ge.genre_key = b.genre_key
GROUP BY ge.genre
HAVING COUNT(*) >= 500
ORDER BY hit_rate DESC;

-- name: price_band_outcomes
SELECT
    CASE
        WHEN price = 0 THEN '0 Free'
        WHEN price < 5 THEN '1 <$5'
        WHEN price < 10 THEN '2 $5-10'
        WHEN price < 20 THEN '3 $10-20'
        WHEN price < 40 THEN '4 $20-40'
        ELSE '5 $40+'
    END                                   AS price_band,
    COUNT(*)                              AS games,
    ROUND(AVG(successful), 4)             AS hit_rate,
    ROUND(AVG(positive_ratio), 4)         AS avg_positive_ratio,
    ROUND(AVG(CASE WHEN reviews_total >= 10 THEN 1.0 ELSE 0 END), 4) AS share_with_10_reviews
FROM fact_game
GROUP BY price_band
ORDER BY price_band;

-- name: top_genres_per_year
-- Top 3 genres by release count in each recent year (window ranking).
SELECT year, genre, releases, rnk
FROM (
    SELECT year, genre, releases,
           DENSE_RANK() OVER (PARTITION BY year ORDER BY releases DESC) AS rnk
    FROM v_genre_year
    WHERE year BETWEEN 2018 AND 2025
)
WHERE rnk <= 3
ORDER BY year, rnk;

-- name: developer_experience
-- Hit rate by how many games the studio had shipped before.
WITH ordered AS (
    SELECT app_id, successful,
           RANK() OVER (PARTITION BY developer_key ORDER BY date_key) - 1 AS prior_releases
    FROM fact_game
    WHERE developer_key <> (SELECT developer_key FROM dim_developer WHERE developer = 'Unknown')
)
SELECT
    CASE WHEN prior_releases = 0 THEN '0 debut'
         WHEN prior_releases <= 2 THEN '1-2'
         WHEN prior_releases <= 5 THEN '3-5'
         ELSE '6+' END                    AS experience,
    COUNT(*)                              AS games,
    ROUND(AVG(successful), 4)             AS hit_rate
FROM ordered
GROUP BY experience
ORDER BY experience;

-- name: best_rated_by_genre
-- Highest Wilson lower bound per genre among games with >= 1,000 reviews.
SELECT genre, name, reviews_total, positive_ratio, rating_lower_bound
FROM (
    SELECT ge.genre, g.name, g.reviews_total, ROUND(g.positive_ratio, 4) AS positive_ratio,
           ROUND(g.rating_lower_bound, 4) AS rating_lower_bound,
           ROW_NUMBER() OVER (PARTITION BY ge.genre ORDER BY g.rating_lower_bound DESC) AS rn
    FROM fact_game g
    JOIN bridge_game_genre b ON b.app_id = g.app_id
    JOIN dim_genre ge        ON ge.genre_key = b.genre_key
    WHERE g.reviews_total >= 1000
)
WHERE rn = 1
ORDER BY rating_lower_bound DESC;

-- name: arabic_support
SELECT
    supports_arabic,
    COUNT(*)                         AS games,
    ROUND(AVG(successful), 4)        AS hit_rate,
    ROUND(AVG(n_languages), 1)       AS avg_languages
FROM fact_game
WHERE date_key BETWEEN 20180101 AND 20231231
GROUP BY supports_arabic;

-- name: integrity_checks
SELECT 'reviews_mismatch' AS check_name, COUNT(*) AS failures
FROM fact_game WHERE reviews_total <> positive + negative
UNION ALL
SELECT 'ratio_out_of_range', COUNT(*) FROM fact_game WHERE positive_ratio < 0 OR positive_ratio > 1
UNION ALL
SELECT 'orphan_bridge_rows', COUNT(*)
FROM bridge_game_genre b LEFT JOIN fact_game g ON g.app_id = b.app_id WHERE g.app_id IS NULL
UNION ALL
SELECT 'success_rule_violations', COUNT(*)
FROM fact_game WHERE successful = 1 AND (reviews_total < 500 OR positive_ratio < 0.75);
