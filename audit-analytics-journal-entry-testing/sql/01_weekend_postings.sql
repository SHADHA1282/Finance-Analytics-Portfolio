-- Test 1: Weekend postings
-- Flags journal entries posted on a Saturday or Sunday.
SELECT j.entry_id, j.posting_date,
       CASE strftime('%w', j.posting_date) WHEN '0' THEN 'Sunday' ELSE 'Saturday' END AS day_name,
       a.account_name, j.description, j.amount, j.entered_by, j.approved_by
FROM journal_entries j
JOIN accounts a ON a.account_code = j.account_code
WHERE strftime('%w', j.posting_date) IN ('0', '6')
ORDER BY j.posting_date;
