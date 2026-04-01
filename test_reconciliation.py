"""
Comprehensive Test Suite for Financial Reconciliation System
=============================================================

Tests validate:
1. Each gap type is correctly detected
2. Reconciliation accuracy
3. Edge cases and error handling
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import sys
from reconciliation import (
    TransactionDataGenerator,
    GapInjector,
    ReconciliationEngine,
    ReconciliationConfig,
)


class TestDataGeneration:
    """Tests for synthetic data generation"""

    def test_transactions_generated_correctly(self):
        """Verify transaction data has required fields"""
        generator = TransactionDataGenerator(seed=42)
        transactions = generator.generate_transactions(
            datetime(2026, 3, 1),
            num_transactions=100
        )

        # Check required columns
        required_cols = {
            'transaction_id', 'customer_id', 'amount', 'currency',
            'transaction_date', 'description', 'status'
        }
        assert required_cols.issubset(transactions.columns)

        # Check data types
        assert transactions['amount'].dtype in ['int64', 'int32']
        assert all(transactions['currency'] == 'USD')
        assert len(transactions) == 100
        assert transactions['amount'].min() > 0

    def test_settlements_generated_correctly(self):
        """Verify settlement data has required fields"""
        generator = TransactionDataGenerator(seed=42)
        transactions = generator.generate_transactions(
            datetime(2026, 3, 1),
            num_transactions=100
        )
        settlements = generator.generate_settlements(transactions)

        # Check required columns
        required_cols = {
            'settlement_id', 'transaction_id', 'amount', 'currency',
            'settlement_date', 'batch_id'
        }
        assert required_cols.issubset(settlements.columns)

        # Check that all settlements reference transactions
        assert all(settlements['transaction_id'].isin(transactions['transaction_id']))

        # Settlement date should be after transaction date
        for idx, settlement in settlements.iterrows():
            tx_date = transactions[transactions['transaction_id']
                                   == settlement['transaction_id']]['transaction_date'].values[0]
            assert settlement['settlement_date'] >= tx_date


class TestGapInjection:
    """Tests for gap scenario injection"""

    def test_timing_mismatch_detected(self):
        """Gap 1: Verify transaction/settlement in different months is detected"""
        generator = TransactionDataGenerator(seed=42)
        transactions = generator.generate_transactions(
            datetime(2026, 3, 1),
            num_transactions=100
        )
        settlements = generator.generate_settlements(transactions)

        month_boundary = datetime(2026, 3, 31)
        transactions, settlements, msg = GapInjector.inject_timing_mismatch(
            transactions, settlements, month_boundary
        )

        assert 'TIMING_MISMATCH' in msg
        assert len(settlements) > 0

        # Verify a settlement was added to next month
        txs_in_march = transactions[
            pd.to_datetime(transactions['transaction_date']).dt.month == 3
        ]
        settlements_in_april = settlements[
            pd.to_datetime(settlements['settlement_date']).dt.month == 4
        ]

        assert len(settlements_in_april) > 0

    def test_rounding_difference_detected(self):
        """Gap 2: Verify rounding differences are created"""
        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002'],
            'transaction_id': ['T001', 'T002'],
            'amount': [10000, 20000],
            'currency': ['USD', 'USD'],
            'settlement_date': [datetime(2026, 3, 1), datetime(2026, 3, 2)],
            'batch_id': ['B1', 'B2']
        })

        original_amount = settlements.iloc[0]['amount']
        settlements, msg = GapInjector.inject_rounding_difference(settlements)

        assert 'ROUNDING_DIFF' in msg
        # Amount should have changed by 1-2 cents
        difference = abs(settlements.iloc[0]['amount'] - original_amount)
        assert difference in [1, 2]

    def test_duplicate_detected(self):
        """Gap 3: Verify duplicate entries are created"""
        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002'],
            'transaction_id': ['T001', 'T002'],
            'amount': [10000, 20000],
            'currency': ['USD', 'USD'],
            'settlement_date': [datetime(2026, 3, 1), datetime(2026, 3, 2)],
            'batch_id': ['B1', 'B2']
        })

        original_len = len(settlements)
        settlements, msg = GapInjector.inject_duplicate_entry(settlements)

        assert 'DUPLICATE' in msg
        assert len(settlements) == original_len + 1

        # Check that a transaction_id appears twice
        duplicate_txs = settlements['transaction_id'].value_counts()
        assert any(duplicate_txs > 1)

    def test_orphan_refund_detected(self):
        """Gap 4: Verify orphan refunds are created"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001'],
            'customer_id': ['C001'],
            'amount': [10000]
        })
        settlements = pd.DataFrame({
            'settlement_id': ['S001'],
            'transaction_id': ['T001'],
            'amount': [10000],
            'currency': ['USD'],
            'settlement_date': [datetime(2026, 3, 1)],
            'batch_id': ['B1']
        })

        original_len = len(settlements)
        settlements, msg = GapInjector.inject_orphan_refund(transactions, settlements)

        assert 'ORPHAN_REFUND' in msg
        assert len(settlements) == original_len + 1

        # Check for negative amount (refund)
        assert any(settlements['amount'] < 0)


class TestReconciliationEngine:
    """Tests for reconciliation matching logic"""

    def test_perfect_reconciliation(self):
        """Test scenario where all transactions match"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001', 'T002', 'T003'],
            'customer_id': ['C001', 'C002', 'C003'],
            'amount': [10000, 20000, 30000],
            'currency': ['USD', 'USD', 'USD'],
            'transaction_date': [
                datetime(2026, 3, 1),
                datetime(2026, 3, 2),
                datetime(2026, 3, 3)
            ],
            'description': ['payment', 'payment', 'payment'],
            'status': ['completed', 'completed', 'completed']
        })

        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002', 'S003'],
            'transaction_id': ['T001', 'T002', 'T003'],
            'amount': [10000, 20000, 30000],
            'currency': ['USD', 'USD', 'USD'],
            'settlement_date': [
                datetime(2026, 3, 2),
                datetime(2026, 3, 3),
                datetime(2026, 3, 4)
            ],
            'batch_id': ['B1', 'B1', 'B2']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        assert len(results['matched_pairs']) == 3
        assert len(results['unmatched_transactions']) == 0
        assert len(results['unmatched_settlements']) == 0
        assert results['summary']['reconciliation_rate'] == 100.0

    def test_unmatched_transaction_detected(self):
        """Verify unmatched transactions are flagged"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001', 'T002'],
            'customer_id': ['C001', 'C002'],
            'amount': [10000, 20000],
            'currency': ['USD', 'USD'],
            'transaction_date': [datetime(2026, 3, 1), datetime(2026, 3, 2)],
            'description': ['payment', 'payment'],
            'status': ['completed', 'completed']
        })

        settlements = pd.DataFrame({
            'settlement_id': ['S001'],
            'transaction_id': ['T001'],
            'amount': [10000],
            'currency': ['USD'],
            'settlement_date': [datetime(2026, 3, 2)],
            'batch_id': ['B1']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        assert len(results['matched_pairs']) == 1
        assert len(results['unmatched_transactions']) == 1
        assert results['unmatched_transactions'][0]['transaction_id'] == 'T002'

    def test_amount_mismatch_flagged(self):
        """Verify amount mismatches are detected as rounding discrepancies"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001'],
            'customer_id': ['C001'],
            'amount': [10000],
            'currency': ['USD'],
            'transaction_date': [datetime(2026, 3, 1)],
            'description': ['payment'],
            'status': ['completed']
        })

        settlements = pd.DataFrame({
            'settlement_id': ['S001'],
            'transaction_id': ['T001'],
            'amount': [10003],  # 3 cents difference
            'currency': ['USD'],
            'settlement_date': [datetime(2026, 3, 2)],
            'batch_id': ['B1']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        assert len(results['rounding_discrepancies']) == 1
        assert results['rounding_discrepancies'][0]['difference_cents'] == 3

    def test_duplicate_settlement_detected(self):
        """Verify duplicate settlements are identified"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001'],
            'customer_id': ['C001'],
            'amount': [10000],
            'currency': ['USD'],
            'transaction_date': [datetime(2026, 3, 1)],
            'description': ['payment'],
            'status': ['completed']
        })

        # Same transaction settled twice
        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002'],
            'transaction_id': ['T001', 'T001'],
            'amount': [10000, 10000],
            'currency': ['USD', 'USD'],
            'settlement_date': [datetime(2026, 3, 2), datetime(2026, 3, 2)],
            'batch_id': ['B1', 'B1']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        assert len(results['duplicates']) == 1
        assert results['duplicates'][0]['count'] == 2

    def test_failed_transaction_not_reconciled(self):
        """Verify failed/refunded transactions don't need to be settled"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001', 'T002'],
            'customer_id': ['C001', 'C002'],
            'amount': [10000, 20000],
            'currency': ['USD', 'USD'],
            'transaction_date': [datetime(2026, 3, 1), datetime(2026, 3, 2)],
            'description': ['payment', 'payment'],
            'status': ['completed', 'failed']  # T002 failed
        })

        settlements = pd.DataFrame({
            'settlement_id': ['S001'],
            'transaction_id': ['T001'],
            'amount': [10000],
            'currency': ['USD'],
            'settlement_date': [datetime(2026, 3, 2)],
            'batch_id': ['B1']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        # Only 1 completed transaction, so should have 1 match
        assert len(results['matched_pairs']) == 1
        assert len(results['unmatched_transactions']) == 0

    def test_orphan_refund_detected(self):
        """Verify orphan refunds are flagged"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001'],
            'customer_id': ['C001'],
            'amount': [10000],
            'currency': ['USD'],
            'transaction_date': [datetime(2026, 3, 1)],
            'description': ['payment'],
            'status': ['completed']
        })

        # Refund for non-existent transaction
        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002'],
            'transaction_id': ['T001', 'T999'],  # T999 doesn't exist
            'amount': [10000, -5000],  # S002 is a refund
            'currency': ['USD', 'USD'],
            'settlement_date': [datetime(2026, 3, 2), datetime(2026, 3, 3)],
            'batch_id': ['B1', 'B2']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        # Orphan refunds detected
        assert len(results['orphan_refunds']) > 0

    def test_financial_summary_accuracy(self):
        """Verify financial summary calculations are correct"""
        transactions = pd.DataFrame({
            'transaction_id': ['T001', 'T002'],
            'customer_id': ['C001', 'C002'],
            'amount': [10000, 20000],  # Total: $300
            'currency': ['USD', 'USD'],
            'transaction_date': [datetime(2026, 3, 1), datetime(2026, 3, 2)],
            'description': ['payment', 'payment'],
            'status': ['completed', 'completed']
        })

        settlements = pd.DataFrame({
            'settlement_id': ['S001', 'S002'],
            'transaction_id': ['T001', 'T002'],
            'amount': [10000, 20000],  # Matches transactions
            'currency': ['USD', 'USD'],
            'settlement_date': [datetime(2026, 3, 2), datetime(2026, 3, 3)],
            'batch_id': ['B1', 'B1']
        })

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        summary = results['summary']
        assert summary['total_transaction_amount_cents'] == 30000
        assert summary['total_settlement_amount_cents'] == 30000
        assert summary['matched_count'] == 2
        assert summary['overall_difference_cents'] == 0


class TestIntegration:
    """Integration tests with full data generation pipeline"""

    def test_full_reconciliation_pipeline(self):
        """Test complete pipeline: generate -> inject gaps -> reconcile"""
        generator = TransactionDataGenerator(seed=42)
        transactions = generator.generate_transactions(
            datetime(2026, 3, 1),
            num_transactions=200
        )
        settlements = generator.generate_settlements(transactions)

        injector = GapInjector()
        transactions, settlements, _ = injector.inject_timing_mismatch(
            transactions, settlements, datetime(2026, 3, 31)
        )
        settlements, _ = injector.inject_rounding_difference(settlements)
        settlements, _ = injector.inject_duplicate_entry(settlements)
        settlements, _ = injector.inject_orphan_refund(transactions, settlements)

        engine = ReconciliationEngine()
        results = engine.reconcile(transactions, settlements)

        # Verify all gaps are detected
        assert len(results['duplicates']) > 0
        assert len(results['rounding_discrepancies']) > 0
        assert len(results['orphan_refunds']) > 0

        # Verify basic sanity
        assert results['summary']['matched_count'] > 0
        assert results['summary']['reconciliation_rate'] > 0


# ============================================================================
# PYTEST EXECUTION
# ============================================================================

if __name__ == '__main__':
    # Run tests with verbose output
    pytest.main([__file__, '-v', '--tb=short'])
