-- Calculate daily metrics with rolling windows
-- This query calculates metrics for each date in the date range

WITH date_range AS (
    SELECT date
    FROM dim_dates
    WHERE date >= '{start_date}' AND date <= '{end_date}'
),

-- Daily aggregations: communities created, activated, and messages
daily_stats AS (
    SELECT 
        dr.date,
        -- Communities created up to this date
        COUNT(CASE WHEN date(fct.community_created_at) <= date(dr.date) THEN 1 END) AS communities_created,
        
        -- Communities created on this specific date
        COUNT(CASE WHEN date(fct.community_created_at) = date(dr.date) THEN 1 END) AS communities_created_today,
        
        -- Communities that became active (first_active_at) on this date
        COUNT(CASE WHEN fct.first_active_at IS NOT NULL AND date(fct.first_active_at) = date(dr.date) THEN 1 END) AS communities_activated_today,
        
        -- Active communities (have first_active_at and last_active_at within last 7 days)
        COUNT(CASE 
            WHEN fct.first_active_at IS NOT NULL 
                AND date(fct.first_active_at) <= date(dr.date)
                AND (
                    fct.last_active_at IS NULL 
                    OR date(fct.last_active_at) >= date(dr.date, '-7 days')
                )
            THEN 1 
        END) AS active_communities,
        
        -- Total messages in last 7 days (sum for communities active in last 7 days)
        COALESCE(SUM(CASE 
            WHEN fct.last_active_at IS NOT NULL
                AND date(fct.last_active_at) >= date(dr.date, '-7 days')
                AND date(fct.last_active_at) <= date(dr.date)
            THEN fct.count_messages_last_7d 
        END), 0) AS total_messages_last_7d
        
    FROM date_range dr
    CROSS JOIN fct_accumulating_users fct
    GROUP BY dr.date
),

-- Calculate rolling averages using window functions
metrics_with_rolling AS (
    SELECT 
        date,
        communities_created,
        communities_created_today,
        communities_activated_today,
        active_communities,
        total_messages_last_7d,
        
        -- 7-day rolling average of daily new communities
        AVG(communities_created_today) OVER (
            ORDER BY date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS communities_created_7d_avg,
        
        -- 30-day rolling average of daily new communities
        AVG(communities_created_today) OVER (
            ORDER BY date 
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS communities_created_30d_avg,
        
        -- 7-day rolling average of daily activated communities
        AVG(communities_activated_today) OVER (
            ORDER BY date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS communities_activated_7d_avg,
        
        -- 7-day rolling average of messages
        AVG(total_messages_last_7d) OVER (
            ORDER BY date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS messages_7d_avg
        
    FROM daily_stats
)

SELECT 
    date,
    communities_created,
    communities_created_today,
    communities_activated_today,
    active_communities,
    total_messages_last_7d,
    communities_created_7d_avg,
    communities_created_30d_avg,
    communities_activated_7d_avg,
    messages_7d_avg,
    
    -- Activation rate: communities activated / communities created (as percentage)
    CASE 
        WHEN communities_created_today > 0 
        THEN (communities_activated_today * 100.0 / communities_created_today)
        ELSE 0 
    END AS activation_rate
    
FROM metrics_with_rolling
ORDER BY date DESC

