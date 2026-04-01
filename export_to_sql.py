"""
Export Reconciliation Data to SQL Format
=========================================

Generates synthetic reconciliation data and outputs SQL CREATE TABLE
and INSERT statements with all 4 gap scenarios.
"""

import pandas as pd
from datetime import datetime, timedelta
from reconciliation import (
    TransactionDataGenerator,
    GapInjector,
    ReconciliationConfig,
)


def escape_sql_string(value):
    """Escape string values for SQL"""
    if value is None:
        return 'NULL'
    return "'" + str(value).replace("'", "''") + "'"


def escape_sql_datetime(dt):
    """Format datetime for SQL"""
    if isinstance(dt, datetime):
        return "'" + dt.strftime('%Y-%m-%d %H:%M:%S') + "'"
    return 'NULL'


def generate_sql_export():
    """Generate complete SQL export with all gap scenarios"""

    # Generate synthetic data
    print("-- Generating synthetic data with gap scenarios...\n", file=open('reconciliation_export.sql', 'w'))

    generator = TransactionDataGenerator(seed=42)
    transactions = generator.generate_transactions(
        datetime(2026, 3, 1),
        num_transactions=100
    )
    settlements = generator.generate_settlements(transactions, settlement_lag_days=2)

    # Inject gap scenarios
    injector = GapInjector()
    transactions, settlements, msg1 = injector.inject_timing_mismatch(
        transactions, settlements, datetime(2026, 3, 31)
    )
    settlements, msg2 = injector.inject_rounding_difference(settlements)
    settlements, msg3 = injector.inject_duplicate_entry(settlements)
    settlements, msg4 = injector.inject_orphan_refund(transactions, settlements)

    # Start SQL file
    sql_lines = []
    sql_lines.append("-- Financial Reconciliation System - SQL Export")
    sql_lines.append("-- Generated: 2026-04-01")
    sql_lines.append("-- This SQL includes all 4 gap scenarios:")
    sql_lines.append(f"-- 1. {msg1}")
    sql_lines.append(f"-- 2. {msg2}")
    sql_lines.append(f"-- 3. {msg3}")
    sql_lines.append(f"-- 4. {msg4}")
    sql_lines.append("")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("-- CREATE TABLE: TRANSACTIONS (Platform Records)")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("")
    sql_lines.append("""CREATE TABLE transactions (
    transaction_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    amount INT NOT NULL COMMENT 'Amount in cents',
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    transaction_date DATETIME NOT NULL,
    description VARCHAR(50),
    status VARCHAR(20) NOT NULL,
    INDEX idx_transaction_date (transaction_date),
    INDEX idx_customer_id (customer_id),
    INDEX idx_status (status)
);
""")

    sql_lines.append("-- ============================================================================")
    sql_lines.append("-- CREATE TABLE: SETTLEMENTS (Bank Records)")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("")
    sql_lines.append("""CREATE TABLE settlements (
    settlement_id VARCHAR(36) PRIMARY KEY,
    transaction_id VARCHAR(36),
    amount INT NOT NULL COMMENT 'Amount in cents',
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    settlement_date DATETIME NOT NULL,
    batch_id VARCHAR(50) NOT NULL,
    INDEX idx_transaction_id (transaction_id),
    INDEX idx_settlement_date (settlement_date),
    INDEX idx_batch_id (batch_id),
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id) ON DELETE SET NULL
);
""")

    sql_lines.append("")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("-- INSERT TRANSACTIONS (Sample: 25 records)")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("")

    # Insert first 25 transactions
    sql_lines.append("INSERT INTO transactions (transaction_id, customer_id, amount, currency, transaction_date, description, status) VALUES")
    tx_inserts = []
    for idx, row in transactions.head(25).iterrows():
        tx_id = escape_sql_string(row['transaction_id'])
        cust_id = escape_sql_string(row['customer_id'])
        amount = int(row['amount'])
        currency = escape_sql_string(row['currency'])
        tx_date = escape_sql_datetime(row['transaction_date'])
        desc = escape_sql_string(row['description'])
        status = escape_sql_string(row['status'])

        values = f"({tx_id}, {cust_id}, {amount}, {currency}, {tx_date}, {desc}, {status})"
        tx_inserts.append(values)

    sql_lines.append(",\n".join(tx_inserts))
    sql_lines.append(";")
    sql_lines.append("")

    sql_lines.append("-- ============================================================================")
    sql_lines.append("-- INSERT SETTLEMENTS (Sample: 25+ records with gaps)")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("")

    sql_lines.append("INSERT INTO settlements (settlement_id, transaction_id, amount, currency, settlement_date, batch_id) VALUES")
    settlement_inserts = []
    for idx, row in settlements.head(25).iterrows():
        settlement_id = escape_sql_string(row['settlement_id'])
        tx_id = escape_sql_string(row['transaction_id'])
        amount = int(row['amount'])
        currency = escape_sql_string(row['currency'])
        settlement_date = escape_sql_datetime(row['settlement_date'])
        batch_id = escape_sql_string(row['batch_id'])

        values = f"({settlement_id}, {tx_id}, {amount}, {currency}, {settlement_date}, {batch_id})"
        settlement_inserts.append(values)

    sql_lines.append(",\n".join(settlement_inserts))
    sql_lines.append(";")
    sql_lines.append("")

    sql_lines.append("-- ============================================================================")
    sql_lines.append("-- VERIFICATION QUERIES")
    sql_lines.append("-- ============================================================================")
    sql_lines.append("")
    sql_lines.append("-- 1. Total transaction count")
    sql_lines.append("SELECT COUNT(*) as total_transactions FROM transactions;")
    sql_lines.append("")
    sql_lines.append("-- 2. Total settlement count")
    sql_lines.append("SELECT COUNT(*) as total_settlements FROM settlements;")
    sql_lines.append("")
    sql_lines.append("-- 3. Financial summary")
    sql_lines.append("""SELECT
    (SELECT SUM(amount) FROM transactions WHERE status = 'completed') as total_tx_cents,
    (SELECT SUM(amount) FROM settlements WHERE amount > 0) as total_settled_cents,
    ((SELECT SUM(amount) FROM transactions WHERE status = 'completed') -
     (SELECT SUM(amount) FROM settlements WHERE amount > 0)) as difference_cents;
""")
    sql_lines.append("")
    sql_lines.append("-- 4. Matched transactions")
    sql_lines.append("""SELECT
    t.transaction_id,
    t.amount as transaction_amount,
    s.amount as settlement_amount,
    s.settlement_date,
    DATEDIFF(s.settlement_date, t.transaction_date) as days_to_settle
FROM transactions t
LEFT JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE t.status = 'completed'
LIMIT 25;
""")
    sql_lines.append("")
    sql_lines.append("-- 5. Duplicate settlements (Gap 3)")
    sql_lines.append("""SELECT
    transaction_id,
    COUNT(*) as settlement_count,
    GROUP_CONCAT(settlement_id) as settlement_ids,
    SUM(amount) as total_amount
FROM settlements
GROUP BY transaction_id
HAVING COUNT(*) > 1;
""")
    sql_lines.append("")
    sql_lines.append("-- 6. Orphan refunds (Gap 4) - Negative amounts without matching transaction")
    sql_lines.append("""SELECT
    s.settlement_id,
    s.transaction_id,
    s.amount,
    s.settlement_date
FROM settlements s
LEFT JOIN transactions t ON s.transaction_id = t.transaction_id
WHERE s.amount < 0 AND t.transaction_id IS NULL;
""")
    sql_lines.append("")
    sql_lines.append("-- 7. Rounding discrepancies (Gap 2) - Amount mismatches")
    sql_lines.append("""SELECT
    t.transaction_id,
    t.amount as transaction_amount,
    s.amount as settlement_amount,
    (s.amount - t.amount) as difference_cents
FROM transactions t
JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE t.amount <> s.amount
LIMIT 25;
""")
    sql_lines.append("")
    sql_lines.append("-- 8. Cross-month settlements (Gap 1) - Transactions from one month, settlements from next")
    sql_lines.append("""SELECT
    t.transaction_id,
    DATE_FORMAT(t.transaction_date, '%Y-%m') as transaction_month,
    DATE_FORMAT(s.settlement_date, '%Y-%m') as settlement_month,
    DATEDIFF(s.settlement_date, t.transaction_date) as days_lag
FROM transactions t
JOIN settlements s ON t.transaction_id = s.transaction_id
WHERE DATE_FORMAT(t.transaction_date, '%Y-%m') <> DATE_FORMAT(s.settlement_date, '%Y-%m');
""")

    # Write to file
    with open('reconciliation_export.sql', 'w') as f:
        f.write('\n'.join(sql_lines))

    print("\nSQL export generated: reconciliation_export.sql")
    print(f"Transactions: {len(transactions)} total (25 inserted in SQL)")
    print(f"Settlements: {len(settlements)} total (25+ inserted in SQL)")
    print(f"\nGap scenarios included:")
    print(f"  1. {msg1}")
    print(f"  2. {msg2}")
    print(f"  3. {msg3}")
    print(f"  4. {msg4}")


if __name__ == '__main__':
    generate_sql_export()
