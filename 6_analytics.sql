-- 1. Overall cloud spending
SELECT
    ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCloudCost,
    COUNT(*) AS TotalRecords
FROM focus_billing_day5;


-- 2. Provider-wise cost comparison
SELECT
    ProviderName,
    ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost,
    COUNT(*) AS TotalRecords
FROM focus_billing_day5
GROUP BY ProviderName
ORDER BY TotalCost DESC;


-- 3. Service-wise cost analysis
SELECT
    ProviderName,
    ServiceName,
    ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost,
    COUNT(*) AS TotalRecords
FROM focus_billing_day5
GROUP BY ProviderName, ServiceName
ORDER BY TotalCost DESC;


-- 4. Daily cloud cost trend
SELECT
    CAST(ChargePeriodStart AS DATE) AS UsageDate,
    ProviderName,
    ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS DailyCost
FROM focus_billing_day5
GROUP BY UsageDate, ProviderName
ORDER BY UsageDate, ProviderName;


-- 5. Top 5 expensive services
SELECT
    ServiceName,
    ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost
FROM focus_billing_day5
GROUP BY ServiceName
ORDER BY TotalCost DESC
LIMIT 5;