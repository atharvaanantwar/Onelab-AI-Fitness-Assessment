# Financial Reconciliation System - Deployment Guide

## Quick Start (5 minutes)

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Demo (No Database Required)
```bash
# Generates synthetic data and runs reconciliation
python reconciliation.py
```

Expected output:
- Generated transaction and settlement datasets
- Injected 4 gap scenarios
- Reconciliation report with discrepancies
- Results saved to `reconciliation_results.json`

### 3. Run Tests
```bash
# Run all test cases
pytest test_reconciliation.py -v

# Run with coverage report
pytest test_reconciliation.py -v --cov=reconciliation --cov-report=html
```

---

## Full Setup (Database Integration)

### Prerequisites
- Python 3.9+ (Windows/Mac/Linux)
- MySQL/MariaDB 5.7+ OR SQLite (for no-install demo)
- Git (optional)

### Step 1: Setup Database

#### Option A: Using MySQL (Production-like)
```bash
# On Windows with MySQL installed:
mysql -u root -p < improved_schema.sql
```

Enter your MySQL root password when prompted.

#### Option B: Using SQLite (Quick Demo - No Install)
SQLite is built into Python. The system will auto-create `reconciliation.db`.

### Step 2: Copy Project Files
Ensure you have these files in the same directory:
```
c:\Users\athar\Desktop\Onelab\
├── reconciliation.py              # Core engine
├── test_reconciliation.py          # Test suite
├── improved_schema.sql             # Database schema
├── reconciliation_export.sql       # Sample data with gaps
├── requirements.txt                # Python dependencies
├── config_sample.json              # Configuration template
└── README.md                       # This file
```

### Step 3: Configure Your Database Connection

Create `config.json` from the template:
```json
{
  "database": {
    "type": "mysql",
    "host": "localhost",
    "user": "root",
    "password": "your_password",
    "database": "reconciliation"
  },
  "reconciliation": {
    "settlement_lag_days": 2,
    "tolerance_cents": 0,
    "batch_size": 1000
  },
  "reporting": {
    "output_format": "json",
    "include_samples": true
  }
}
```

### Step 4: Test Database Connection
```bash
python test_db_connection.py
```

This validates your database setup before running reconciliation.

---

## Using Your Own Data

### Format: CSV Input

Create two CSV files with your actual transaction and settlement data:

**transactions.csv:**
```
transaction_id,customer_id,amount,currency,transaction_date,description,status
TX-001,CUST-123,10000,USD,2026-03-01 10:30:00,payment,completed
TX-002,CUST-456,25000,USD,2026-03-02 14:15:00,subscription,completed
...
```

**settlements.csv:**
```
settlement_id,transaction_id,amount,currency,settlement_date,batch_id,settlement_status
S-001,TX-001,10000,USD,2026-03-03 09:00:00,BATCH_20260303_1,completed
S-002,TX-002,25000,USD,2026-03-04 11:30:00,BATCH_20260304_2,completed
...
```

### Load Your Data

```python
import pandas as pd
from reconciliation import ReconciliationEngine, ReconciliationConfig

# Load your data
transactions = pd.read_csv('your_transactions.csv')
settlements = pd.read_csv('your_settlements.csv')

# Convert columns to correct types
transactions['transaction_date'] = pd.to_datetime(transactions['transaction_date'])
settlements['settlement_date'] = pd.to_datetime(settlements['settlement_date'])

# Run reconciliation
config = ReconciliationConfig(
    settlement_lag_days=2,
    tolerance_cents=0
)
engine = ReconciliationEngine(config)
results = engine.reconcile(transactions, settlements)

# Display results
from reconciliation import ReconciliationReporter
reporter = ReconciliationReporter()
print(reporter.generate_report(results))
```

---

## File Structure & Purpose

| File | Purpose |
|------|---------|
| `reconciliation.py` | Core reconciliation engine (15KB) |
| `test_reconciliation.py` | 15+ unit/integration tests |
| `improved_schema.sql` | Database schema with audit fields |
| `reconciliation_export.sql` | Sample data (25 tx, 28 settlements) with gaps |
| `requirements.txt` | Python package dependencies |
| `SCHEMA_EVALUATION_REPORT.txt` | Decision rationale for schema changes |
| `QUERY_EXECUTION_ANALYSIS.txt` | Gap detection query verification |

---

## Running on Windows

### Command Prompt (cmd.exe)
```cmd
cd c:\Users\athar\Desktop\Onelab

# Install dependencies
pip install -r requirements.txt

# Run reconciliation
python reconciliation.py

# Run tests
pytest test_reconciliation.py -v
```

### PowerShell
```powershell
cd c:\Users\athar\Desktop\Onelab
python -m pip install -r requirements.txt
python .\reconciliation.py
pytest .\test_reconciliation.py -v
```

### WSL (Windows Subsystem for Linux)
```bash
cd /mnt/c/Users/athar/Desktop/Onelab
pip install -r requirements.txt
python reconciliation.py
pytest test_reconciliation.py -v
```

---

## Testing Workflows

### Test 1: Verify Gap Detection
```bash
# Runs all 15+ tests including gap detection
pytest test_reconciliation.py::TestGapInjection -v
```

Expected: 4 gaps injected and detected ✓

### Test 2: Perfect Reconciliation Scenario
```bash
pytest test_reconciliation.py::TestReconciliationEngine::test_perfect_reconciliation -v
```

Expected: 100% match rate with zero discrepancies ✓

### Test 3: Generate Coverage Report
```bash
pytest test_reconciliation.py --cov=reconciliation --cov-report=term-missing
```

Expected: > 85% code coverage

### Test 4: Load Your Own Data
```python
# Custom test script
import pandas as pd
from reconciliation import ReconciliationEngine

# Load your data
df_tx = pd.read_csv('your_transactions.csv')
df_settlements = pd.read_csv('your_settlements.csv')

# Convert dates
df_tx['transaction_date'] = pd.to_datetime(df_tx['transaction_date'])
df_settlements['settlement_date'] = pd.to_datetime(df_settlements['settlement_date'])

# Reconcile
engine = ReconciliationEngine()
results = engine.reconcile(df_tx, df_settlements)

# Check results
print(f"Matched: {len(results['matched_pairs'])}")
print(f"Unmatched TX: {len(results['unmatched_transactions'])}")
print(f"Unmatched Settlements: {len(results['unmatched_settlements'])}")
print(f"Duplicates: {len(results['duplicates'])}")
print(f"Orphan Refunds: {len(results['orphan_refunds'])}")
```

---

## Deployment Scenarios

### Scenario 1: Standalone Python (No Database)
Best for: Testing, proof-of-concept, data analysis
```bash
python reconciliation.py
# Generates synthetic data and outputs JSON report
```

### Scenario 2: MySQL Integration
Best for: Production use, shared database, real data
```sql
-- 1. Create database
CREATE DATABASE reconciliation;

-- 2. Load schema
mysql -u root -p reconciliation < improved_schema.sql

-- 3. Load sample data
mysql -u root -p reconciliation < reconciliation_export.sql

-- 4. Run queries to verify
mysql -u root -p reconciliation < gap_detection_queries.sql
```

### Scenario 3: Docker Container (Advanced)
Best for: CI/CD pipelines, reproducible environments
```bash
# Build container
docker build -t reconciliation-system .

# Run container
docker run -e DB_HOST=localhost -e DB_USER=root reconciliation-system python reconciliation.py
```

See `Dockerfile` (optional) for container setup.

---

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'pandas'"
**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: "MySQL Connection Error"
**Solution:**
```bash
# Check MySQL is running
# Windows: Services app > look for MySQL80
# Then verify connection settings in config.json

# Or test with SQLite instead (no config needed)
```

### Issue: "No module named 'test_reconciliation'"
**Solution:**
Ensure you're running from the project directory:
```bash
cd c:\Users\athar\Desktop\Onelab
pytest test_reconciliation.py -v
```

### Issue: "amount must be integer, not float"
**Solution:**
Ensure all amounts are in **cents** (integers):
```python
# Correct
amount = 10000  # $100.00

# Wrong
amount = 100.00  # Should be 10000 cents
```

---

## Key Metrics & Outputs

After running reconciliation, you'll get:

```
RECONCILIATION REPORT
═════════════════════

EXECUTIVE SUMMARY
─────────────────
Reconciliation Rate:              98.5%
Matched Transactions:             421
Unmatched Transactions:           7
Unmatched Settlements:            2
Duplicate Records Found:          1
Rounding Discrepancies:           1
Orphan Refunds:                   1

FINANCIAL SUMMARY
─────────────────
Total Transaction Amount:         $39,650.31
Total Settlement Amount:          $39,666.73
Overall Difference:               $16.42
```

### Understanding Results:

| Metric | Meaning | Action If > 0 |
|--------|---------|---------------|
| Unmatched Transactions | Tx not settled | Investigate delays |
| Unmatched Settlements | Settlement has no tx | Check if orphan or data error |
| Duplicates | Same tx settled 2+ times | Refund/reversal or data issue |
| Rounding Discrepancies | Amount mismatch | Check for FX, fees, or precision errors |
| Orphan Refunds | Refund with no original | Check refund logic |

---

## Next Steps

### 1. **Customize for Your Use Case**
   - Modify `ReconciliationConfig` for your business rules
   - Adjust `settlement_lag_days`, `tolerance_cents`
   - Add custom gap detection queries

### 2. **Scale to Production**
   - Migrate to MySQL database (from demo mode)
   - Implement settlement_status state machine
   - Add alerting for failures (> 1% failure rate)
   - Set up daily automated runs

### 3. **Integrate with Your System**
   - Load data from your payment platform API
   - Push results to your settlement system
   - Create dashboards for finance team

### 4. **Operational Monitoring**
   - Track reconciliation metrics over time
   - Alert on reconciliation rate < 99.5%
   - Monitor pending settlements > 5 days
   - Archive completed settlements annually

---

## Support & Documentation

- **Schema Design**: See `SCHEMA_EVALUATION_REPORT.txt`
- **Gap Detection Logic**: See `QUERY_EXECUTION_ANALYSIS.txt`
- **Code Structure**: See docstrings in `reconciliation.py`
- **Test Coverage**: See `test_reconciliation.py`

---

## License & Notes

This system is designed for educational and production fintech use.

**Critical Assumptions:**
- All amounts in cents (integers) for precision
- All timestamps UTC ± business rule cutoffs
- settlement_status must be 'completed' for financial matching
- Orphan refunds always flagged (business investigation required)

**Production Checklist:**
- [ ] Database backup strategy
- [ ] Reconciliation alert thresholds
- [ ] Audit log retention (7 years)
- [ ] settlement_status state machine validation
- [ ] Data retention policy
- [ ] Regulatory compliance review

---

## Questions?

Refer to comments in code or review test cases for usage examples.

Happy reconciling! 🎯
