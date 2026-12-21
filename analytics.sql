-- Grain: one row per valid quote. Each sale has at most one cancellation event.
CREATE TABLE gold AS
SELECT q.id, q.day, q.channel, q.province, q.eur,
       p.policy, p.event, (p.policy IS NOT NULL) AS won,
       CASE WHEN p.event='exit' THEN 1 ELSE 0 END AS lost
FROM silver q LEFT JOIN policies p ON q.id=p.id;

CREATE VIEW monthly AS
WITH base AS (
 SELECT substr(day,1,7) AS month, channel, count(*) AS quotes,
        sum(won) AS sales, sum(lost) AS exits,
        sum(won*eur) AS written, avg(won) AS conversion
 FROM gold GROUP BY 1,2
)
SELECT *, conversion-lag(conversion) OVER
 (PARTITION BY channel ORDER BY month) AS change,
 dense_rank() OVER (PARTITION BY month ORDER BY conversion DESC) AS position
FROM base;
