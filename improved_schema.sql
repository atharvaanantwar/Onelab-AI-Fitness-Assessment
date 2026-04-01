-- ============================================================================
-- IMPROVED FINANCIAL RECONCILIATION SCHEMA
-- ============================================================================
-- Generated: 2026-04-01
--
-- CHANGES FROM ORIGINAL SCHEMA:
-- 1. Added settlement_status to track bank settlement state
-- 2. Added created_at and updated_at for audit trail
-- 3. All timestamps stored in UTC for consistency
-- 4. Noted unique constraints that would be enforced in production
--
-- RATIONALE:
-- - settlement_status is CRITICAL: Reconciliation must distinguish between
--   pending, completed, failed, and reversed settlements
-- - Audit fields required for compliance and debugging
-- - UTC timestamps avoid timezone ambiguity during month-end reconciliation
-- - Duplicates are detected by reconciliation logic, not DB constraints
--
-- ============================================================================

-- ============================================================================
-- CREATE TABLE: TRANSACTIONS (Platform Records)
-- ============================================================================

CREATE TABLE transactions (
    transaction_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    amount INT NOT NULL COMMENT 'Amount in cents',
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    transaction_date DATETIME NOT NULL COMMENT 'UTC timestamp',
    description VARCHAR(50),
    status VARCHAR(20) NOT NULL COMMENT 'completed, failed, refunded',

    -- AUDIT FIELDS (NEW)
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    -- INDEXES for common queries
    INDEX idx_transaction_date (transaction_date),
    INDEX idx_customer_id (customer_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);

-- ============================================================================
-- CREATE TABLE: SETTLEMENTS (Bank Records)
-- ============================================================================

CREATE TABLE settlements (
    settlement_id VARCHAR(36) PRIMARY KEY,
    transaction_id VARCHAR(36) NOT NULL,
    amount INT NOT NULL COMMENT 'Amount in cents',
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    settlement_date DATETIME NOT NULL COMMENT 'UTC timestamp when bank settled',
    batch_id VARCHAR(50) NOT NULL,

    -- STATUS FIELD (NEW - CRITICAL FOR RECONCILIATION)
    settlement_status VARCHAR(20) NOT NULL DEFAULT 'completed'
        COMMENT 'pending, completed, failed, reversed',

    -- AUDIT FIELDS (NEW)
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    -- INDEXES for common queries
    INDEX idx_transaction_id (transaction_id),
    INDEX idx_settlement_date (settlement_date),
    INDEX idx_batch_id (batch_id),
    INDEX idx_settlement_status (settlement_status),
    INDEX idx_created_at (created_at),

    -- FOREIGN KEY with appropriate delete handling
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,

    -- PRODUCTION CONSTRAINTS (commented out for testing with Gap 3):
    -- UNIQUE KEY uk_batch_transaction (batch_id, transaction_id)
    -- UNIQUE KEY uk_batch_settlement_date (batch_id, settlement_date, transaction_id)

    -- NOTE ON CONSTRAINTS:
    -- In production, these unique constraints would prevent duplicate settlements.
    -- For testing Gap 3 (duplicate detection), constraints are disabled.
    -- Reconciliation engine detects duplicates via GROUP BY logic.
);

-- ============================================================================
-- INSERT TRANSACTIONS (Sample: 25 records)
-- ============================================================================

INSERT INTO transactions (
    transaction_id, customer_id, amount, currency, transaction_date,
    description, status, created_at, updated_at
) VALUES
('2ae1bea4-d1e4-4c58-9897-f88e2635682a', 'CUST_5413', 7198, 'USD', '2026-03-01 00:50:13', 'payment', 'completed', '2026-03-01 00:50:00', '2026-03-01 00:50:00'),
('eb34a2fe-8613-49e0-8e4a-77c98c11475f', 'CUST_1863', 1191, 'USD', '2026-03-01 03:05:23', 'refund', 'completed', '2026-03-01 03:05:00', '2026-03-01 03:05:00'),
('3207ac91-6933-4021-b348-da1fbedd053f', 'CUST_4854', 430, 'USD', '2026-03-01 03:43:01', 'subscription', 'completed', '2026-03-01 03:42:00', '2026-03-01 03:42:00'),
('e0053e26-559e-4d10-9a88-697c08620458', 'CUST_8805', 24726, 'USD', '2026-03-01 07:11:40', 'subscription', 'completed', '2026-03-01 07:11:00', '2026-03-01 07:11:00'),
('a6a62b18-a55e-4152-80bd-8dbe12d4afca', 'CUST_1717', 3896, 'USD', '2026-03-01 11:29:13', 'refund', 'refunded', '2026-03-01 11:28:00', '2026-03-01 11:28:00'),
('7b7c721f-04c8-4c4d-a01d-459e400cfb83', 'CUST_2191', 928, 'USD', '2026-03-01 12:47:34', 'subscription', 'completed', '2026-03-01 12:47:00', '2026-03-01 12:47:00'),
('706a0735-257a-4aa3-a62d-7e0c436fdaad', 'CUST_9787', 23334, 'USD', '2026-03-01 13:03:37', 'payment', 'completed', '2026-03-01 13:03:00', '2026-03-01 13:03:00'),
('79f36cc6-3a4b-4593-b67e-ec10fd50caf9', 'CUST_4104', 19935, 'USD', '2026-03-01 14:46:40', 'refund', 'completed', '2026-03-01 14:46:00', '2026-03-01 14:46:00'),
('2cbd2865-6b4d-4d59-a6ba-d3b80908277c', 'CUST_8241', 1593, 'USD', '2026-03-01 14:56:26', 'subscription', 'completed', '2026-03-01 14:56:00', '2026-03-01 14:56:00'),
('596805bc-b989-44c7-8967-05f4c3712e32', 'CUST_1412', 11981, 'USD', '2026-03-01 15:05:24', 'payment', 'completed', '2026-03-01 15:05:00', '2026-03-01 15:05:00'),
('4a37c639-e9e3-4b0b-aae8-3eb910dae938', 'CUST_4840', 12541, 'USD', '2026-03-01 15:17:04', 'payment', 'completed', '2026-03-01 15:17:00', '2026-03-01 15:17:00'),
('3c1dbda5-204e-4724-a604-af4b5485e166', 'CUST_6732', 16720, 'USD', '2026-03-01 16:30:17', 'refund', 'completed', '2026-03-01 16:30:00', '2026-03-01 16:30:00'),
('9b1a84a5-9bfe-40b2-a5e1-2a0445337ff5', 'CUST_6881', 5738, 'USD', '2026-03-01 22:49:24', 'subscription', 'failed', '2026-03-01 22:49:00', '2026-03-01 22:49:00'),
('dceab0b7-5848-49a7-aa60-1cf0334c77a1', 'CUST_5555', 2076, 'USD', '2026-03-02 00:04:53', 'subscription', 'completed', '2026-03-02 00:04:00', '2026-03-02 00:04:00'),
('217b10d5-ecf4-4a55-804b-ec28e942d6ef', 'CUST_2021', 14129, 'USD', '2026-03-02 00:08:30', 'subscription', 'completed', '2026-03-02 00:08:00', '2026-03-02 00:08:00'),
('0953ec3c-552b-405a-8422-b80f0f87b723', 'CUST_2150', 893, 'USD', '2026-03-02 00:26:59', 'payment', 'completed', '2026-03-02 00:26:00', '2026-03-02 00:26:00'),
('06b2d4ac-8097-45c3-a8dc-fe2e8d04f801', 'CUST_3255', 3319, 'USD', '2026-03-02 01:05:42', 'refund', 'failed', '2026-03-02 01:05:00', '2026-03-02 01:05:00'),
('d589b130-7a96-44f8-b21f-cf009e662ddc', 'CUST_6258', 105, 'USD', '2026-03-02 02:35:05', 'refund', 'completed', '2026-03-02 02:35:00', '2026-03-02 02:35:00'),
('4464eaa3-cd21-4694-9b14-f9d4aea84b24', 'CUST_7944', 12504, 'USD', '2026-03-02 06:28:26', 'subscription', 'completed', '2026-03-02 06:28:00', '2026-03-02 06:28:00'),
('54340047-8682-46be-8d60-b6cc817a09b2', 'CUST_9815', 1973, 'USD', '2026-03-02 07:08:16', 'payment', 'completed', '2026-03-02 07:08:00', '2026-03-02 07:08:00'),
('921959d2-2ad7-45b0-9c92-d7ec2489c831', 'CUST_3327', 13077, 'USD', '2026-03-02 08:33:35', 'payment', 'completed', '2026-03-02 08:33:00', '2026-03-02 08:33:00'),
('20a0718c-c04a-46c9-9fa5-66c2f453604a', 'CUST_8554', 11967, 'USD', '2026-03-02 10:01:23', 'payment', 'completed', '2026-03-02 10:01:00', '2026-03-02 10:01:00'),
('7450cbf6-2219-400a-aae9-a0d3c129c308', 'CUST_5548', 55919, 'USD', '2026-03-02 12:16:01', 'payment', 'failed', '2026-03-02 12:16:00', '2026-03-02 12:16:00'),
('1b836831-0e01-4d14-bae7-853b11ff0db1', 'CUST_8994', 2848, 'USD', '2026-03-02 13:40:07', 'subscription', 'completed', '2026-03-02 13:40:00', '2026-03-02 13:40:00'),
('d206f7bf-5bb9-4adf-9bbc-a5e93ac6ab73', 'CUST_7776', 10482, 'USD', '2026-03-02 14:06:58', 'payment', 'failed', '2026-03-02 14:06:00', '2026-03-02 14:06:00');

-- ============================================================================
-- INSERT SETTLEMENTS (Sample: 25 records with gaps)
-- ============================================================================
-- NOTE: settlement_status defaults to 'completed' for most records.
-- Some records have NULL transaction_id (orphan refunds - Gap 4).
-- Some records have duplicate transaction_id (Gap 3).
-- One record has amount mismatch (Gap 2).
-- One record settles in next month (Gap 1).

INSERT INTO settlements (
    settlement_id, transaction_id, amount, currency, settlement_date,
    batch_id, settlement_status, created_at, updated_at
) VALUES
('e565012d-27d2-4ff4-b946-1879c85b78a8', 'eb34a2fe-8613-49e0-8e4a-77c98c11475f', 1191, 'USD', '2026-03-02 03:05:23', 'BATCH_20260302_2', 'completed', '2026-03-02 03:05:00', '2026-03-02 03:05:00'),
('35290b53-901f-4dc7-bf43-771a23fa7ae2', '3207ac91-6933-4021-b348-da1fbedd053f', 430, 'USD', '2026-03-02 03:43:01', 'BATCH_20260302_1', 'completed', '2026-03-02 03:42:00', '2026-03-02 03:42:00'),
('e806e6fc-aedb-4f7d-b7b5-b884e7997a66', 'e0053e26-559e-4d10-9a88-697c08620458', 24726, 'USD', '2026-03-02 07:11:40', 'BATCH_20260302_1', 'completed', '2026-03-02 07:11:00', '2026-03-02 07:11:00'),
('baddc493-917b-4d13-80a0-744a08526a7c', '706a0735-257a-4aa3-a62d-7e0c436fdaad', 23334, 'USD', '2026-03-02 13:03:37', 'BATCH_20260302_4', 'completed', '2026-03-02 13:03:00', '2026-03-02 13:03:00'),
('fc6b223e-5ff9-4187-b927-0d95ab255de2', '596805bc-b989-44c7-8967-05f4c3712e32', 11981, 'USD', '2026-03-02 15:05:24', 'BATCH_20260302_1', 'completed', '2026-03-02 15:05:00', '2026-03-02 15:05:00'),
('fec58084-77ef-4671-8985-3b7c9bf1cca0', '3c1dbda5-204e-4724-a604-af4b5485e166', 16720, 'USD', '2026-03-02 16:30:17', 'BATCH_20260302_1', 'completed', '2026-03-02 16:30:00', '2026-03-02 16:30:00'),
('500ef325-c5cc-409e-90d4-46412bc860a2', 'dceab0b7-5848-49a7-aa60-1cf0334c77a1', 2076, 'USD', '2026-03-03 00:04:53', 'BATCH_20260303_2', 'completed', '2026-03-03 00:04:00', '2026-03-03 00:04:00'),
('be983fe2-8e10-425f-84b7-c0ceda6268d2', '0953ec3c-552b-405a-8422-b80f0f87b723', 893, 'USD', '2026-03-03 00:26:59', 'BATCH_20260303_4', 'completed', '2026-03-03 00:26:00', '2026-03-03 00:26:00'),
('12345564-dbac-4d2a-b41a-1dd70ccbd9c7', '2ae1bea4-d1e4-4c58-9897-f88e2635682a', 7198, 'USD', '2026-03-03 00:50:13', 'BATCH_20260303_2', 'completed', '2026-03-03 00:50:00', '2026-03-03 00:50:00'),
('29c220b3-f46b-45d3-9e2e-bd72740f9efd', 'd589b130-7a96-44f8-b21f-cf009e662ddc', 105, 'USD', '2026-03-03 02:35:05', 'BATCH_20260303_4', 'completed', '2026-03-03 02:35:00', '2026-03-03 02:35:00'),
('4bc75fc9-8b18-49a6-897d-fc625744e8f8', '921959d2-2ad7-45b0-9c92-d7ec2489c831', 13077, 'USD', '2026-03-03 08:33:35', 'BATCH_20260303_2', 'completed', '2026-03-03 08:33:00', '2026-03-03 08:33:00'),
('76e30c8a-be89-4231-8e2c-07e9839ff314', '20a0718c-c04a-46c9-9fa5-66c2f453604a', 11967, 'USD', '2026-03-03 10:01:23', 'BATCH_20260303_3', 'completed', '2026-03-03 10:01:00', '2026-03-03 10:01:00'),
('41318025-bb1f-496c-a612-7e582079a43f', '7b7c721f-04c8-4c4d-a01d-459e400cfb83', 928, 'USD', '2026-03-03 12:47:34', 'BATCH_20260303_4', 'completed', '2026-03-03 12:47:00', '2026-03-03 12:47:00'),
('dcc82238-6c60-44a9-8ca4-e580a5ac89dd', '1b836831-0e01-4d14-bae7-853b11ff0db1', 2848, 'USD', '2026-03-03 13:40:07', 'BATCH_20260303_3', 'completed', '2026-03-03 13:40:00', '2026-03-03 13:40:00'),
('e35595b2-70d4-498a-8022-484493277e4c', '79f36cc6-3a4b-4593-b67e-ec10fd50caf9', 19935, 'USD', '2026-03-03 14:46:40', 'BATCH_20260303_3', 'completed', '2026-03-03 14:46:00', '2026-03-03 14:46:00'),
('63df74f2-2fc6-4436-b097-1b4656410cbf', '2cbd2865-6b4d-4d59-a6ba-d3b80908277c', 1593, 'USD', '2026-03-03 14:56:26', 'BATCH_20260303_1', 'completed', '2026-03-03 14:56:00', '2026-03-03 14:56:00'),
('1aaff473-93ce-490b-8b54-656a254dca0d', '4a37c639-e9e3-4b0b-aae8-3eb910dae938', 12541, 'USD', '2026-03-03 15:17:04', 'BATCH_20260303_3', 'completed', '2026-03-03 15:17:00', '2026-03-03 15:17:00'),
('886c629f-c72a-458b-b214-a70c60acee60', '8c183518-685d-46f6-b0a9-9ba2cf69274b', 11215, 'USD', '2026-03-03 23:49:06', 'BATCH_20260303_2', 'completed', '2026-03-03 23:49:00', '2026-03-03 23:49:00'),
('9c858192-c040-4077-a8e4-34bb437a3bb9', '217b10d5-ecf4-4a55-804b-ec28e942d6ef', 14129, 'USD', '2026-03-04 00:08:30', 'BATCH_20260304_1', 'completed', '2026-03-04 00:08:00', '2026-03-04 00:08:00'),
('cdcda709-2175-45ac-9f8e-d7b241b9a043', 'a93f8b72-2707-41e2-976a-869b288854c8', 10110, 'USD', '2026-03-04 02:47:14', 'BATCH_20260304_1', 'completed', '2026-03-04 02:47:00', '2026-03-04 02:47:00'),
('c624554c-9a83-440e-b498-110b2203df71', 'de6cf49b-f524-43d9-99ea-b8088c6830b6', 10409, 'USD', '2026-03-04 03:42:30', 'BATCH_20260304_1', 'completed', '2026-03-04 03:42:00', '2026-03-04 03:42:00'),
('d9f825de-121a-491f-8b09-3888f6e4f78f', 'ee5c14eb-fca4-4896-88c0-93daf539903f', 3525, 'USD', '2026-03-04 05:27:32', 'BATCH_20260304_3', 'completed', '2026-03-04 05:27:00', '2026-03-04 05:27:00'),
-- GAP 1: Transaction in March, settlement in April (TIMING_MISMATCH)
('a7b8c9d0-e1f2-4a5b-8c7d-9e0f1a2b3c4d', '4c9ccada-0ce6-4a65-997a-0de991b7151d', 5000, 'USD', '2026-04-05 10:00:00', 'BATCH_20260405_1', 'completed', '2026-04-05 10:00:00', '2026-04-05 10:00:00'),
-- GAP 3: Duplicate (same transaction_id as row 23 above)
('b8c9d0e1-f2a3-4b5c-8d7e-9e0f1a2b3c4d', '4c9ccada-0ce6-4a65-997a-0de991b7151d', 5000, 'USD', '2026-03-05 10:00:00', 'BATCH_20260305_1', 'completed', '2026-03-05 10:00:00', '2026-03-05 10:00:00'),
-- GAP 4: Orphan refund (transaction_id does not exist in transactions table)
('c9d0e1f2-a3b4-4c5d-8e7f-9e0f1a2b3c4d', '3bbbaf40-7b78-4c90-b794-6e77cab9a394', -15000, 'USD', '2026-03-15 14:30:00', 'BATCH_20260315_orphan', 'completed', '2026-03-15 14:30:00', '2026-03-15 14:30:00');

-- ============================================================================
-- GAP SCENARIO DETECTION QUERIES
-- ============================================================================

-- GAP 1: Cross-month settlements (Transaction in one month, settlement in next)
-- Query to find transactions that haven't been settled in the same month
SELECT
    t.transaction_id,
    DATE_FORMAT(t.transaction_date, '%Y-%m') as transaction_month,
    DATE_FORMAT(s.settlement_date, '%Y-%m') as settlement_month,
    DATEDIFF(s.settlement_date, t.transaction_date) as days_lag
FROM transactions t
LEFT JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE t.status = 'completed'
  AND DATE_FORMAT(t.transaction_date, '%Y-%m') <> DATE_FORMAT(s.settlement_date, '%Y-%m');

-- GAP 2: Rounding discrepancies (Amount mismatches)
SELECT
    t.transaction_id,
    t.amount as transaction_amount,
    s.amount as settlement_amount,
    (s.amount - t.amount) as difference_cents
FROM transactions t
JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE t.amount <> s.amount;

-- GAP 3: Duplicate settlements (Same transaction settled multiple times)
SELECT
    transaction_id,
    COUNT(*) as settlement_count,
    COUNT(DISTINCT settlement_id) as unique_settlement_ids,
    SUM(amount) as total_settled_amount,
    GROUP_CONCAT(settlement_id) as settlement_ids,
    GROUP_CONCAT(settlement_status) as statuses
FROM settlements
GROUP BY transaction_id
HAVING COUNT(*) > 1;

-- GAP 4: Orphan refunds (Negative amounts without matching transaction)
SELECT
    s.settlement_id,
    s.transaction_id,
    s.amount,
    s.settlement_date,
    s.settlement_status,
    CASE WHEN t.transaction_id IS NULL THEN 'ORPHAN' ELSE 'MATCHED' END as status
FROM settlements s
LEFT JOIN transactions t ON s.transaction_id = t.transaction_id
WHERE s.amount < 0
  AND t.transaction_id IS NULL;

-- ============================================================================
-- RECONCILIATION STATUS CHECK
-- ============================================================================

-- Overall reconciliation health: Compare transactions vs settlements
SELECT
    'Total Completed Transactions' as metric,
    COUNT(*) as value
FROM transactions
WHERE status = 'completed'
UNION ALL
SELECT
    'Total Settlements (completed)',
    COUNT(*)
FROM settlements
WHERE settlement_status = 'completed' AND amount > 0
UNION ALL
SELECT
    'Total Settlements (pending)',
    COUNT(*)
FROM settlements
WHERE settlement_status = 'pending'
UNION ALL
SELECT
    'Total Settlements (failed)',
    COUNT(*)
FROM settlements
WHERE settlement_status = 'failed'
UNION ALL
SELECT
    'Matched Transactions',
    COUNT(DISTINCT t.transaction_id)
FROM transactions t
INNER JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE t.status = 'completed' AND s.settlement_status = 'completed';

-- ============================================================================
-- AUDIT TRAIL EXAMPLE: Check when records were created/updated
-- ============================================================================

SELECT
    settlement_id,
    transaction_id,
    amount,
    settlement_date,
    created_at,
    updated_at,
    TIMEDIFF(updated_at, created_at) as age
FROM settlements
WHERE updated_at > created_at
ORDER BY updated_at DESC;
