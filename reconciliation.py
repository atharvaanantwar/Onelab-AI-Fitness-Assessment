"""
Financial Reconciliation System
================================

Matches payment platform transactions with bank settlements and identifies discrepancies.
Designed for production use with realistic data handling and comprehensive gap detection.

Author: Senior Data Engineer
Date: 2026-04-01
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Tuple, List
from dataclasses import dataclass
import uuid
import json


# ============================================================================
# DATA SCHEMAS & CONSTANTS
# ============================================================================

@dataclass
class ReconciliationConfig:
    """Configuration for reconciliation run"""
    settlement_lag_days: int = 2  # Expected lag from transaction to settlement
    tolerance_cents: int = 0      # Allowed difference per transaction
    batch_size: int = 1000       # Transactions per batch


# ============================================================================
# PHASE 1: SCHEMA DESIGN & DATA GENERATION
# ============================================================================

class TransactionDataGenerator:
    """Generates realistic synthetic transaction data"""

    def __init__(self, seed: int = 42):
        np.random.seed(seed)

    def generate_transactions(self,
                             start_date: datetime,
                             num_transactions: int = 500) -> pd.DataFrame:
        """
        Generate realistic transaction records.

        Args:
            start_date: First transaction date
            num_transactions: Number of transactions to generate

        Returns:
            DataFrame with columns: transaction_id, customer_id, amount,
                                   currency, transaction_date, description, status
        """
        transactions = []

        for i in range(num_transactions):
            # Spread transactions across ~30 days
            days_offset = np.random.exponential(scale=5, size=1)[0]
            transaction_date = start_date + timedelta(days=days_offset)

            # Generate realistic amounts (cents): $0.50 to $5000
            amount_cents = int(np.random.exponential(scale=10000, size=1)[0]) + 50
            amount_cents = min(int(amount_cents), 500000)  # Cap at $5000

            tx = {
                'transaction_id': str(uuid.uuid4()),
                'customer_id': f'CUST_{np.random.randint(1000, 9999)}',
                'amount': amount_cents,  # In cents
                'currency': 'USD',
                'transaction_date': transaction_date,
                'description': np.random.choice(['payment', 'subscription', 'refund']),
                'status': np.random.choice(['completed', 'failed', 'refunded'], p=[0.85, 0.10, 0.05])
            }
            transactions.append(tx)

        df = pd.DataFrame(transactions)
        df = df.sort_values('transaction_date').reset_index(drop=True)
        return df

    def generate_settlements(self,
                            transactions: pd.DataFrame,
                            settlement_lag_days: int = 2) -> pd.DataFrame:
        """
        Generate bank settlement records from transactions.
        Settlement date = transaction_date + lag (with some variance).

        Args:
            transactions: Transaction DataFrame
            settlement_lag_days: Expected settlement lag

        Returns:
            DataFrame with columns: settlement_id, transaction_id, amount,
                                   currency, settlement_date, batch_id
        """
        settlements = []

        for idx, row in transactions.iterrows():
            # Only settled transactions (platform status = 'completed')
            if row['status'] != 'completed':
                continue

            # Add variance to settlement lag (±1 day)
            lag_variance = np.random.normal(settlement_lag_days, scale=0.5)
            lag_variance = max(1, int(lag_variance))

            settlement_date = row['transaction_date'] + timedelta(days=lag_variance)

            settlement = {
                'settlement_id': str(uuid.uuid4()),
                'transaction_id': row['transaction_id'],
                'amount': row['amount'],  # Should match transaction
                'currency': row['currency'],
                'settlement_date': settlement_date,
                'batch_id': f"BATCH_{settlement_date.strftime('%Y%m%d')}_{np.random.randint(1, 5)}"
            }
            settlements.append(settlement)

        df = pd.DataFrame(settlements)
        df = df.sort_values('settlement_date').reset_index(drop=True)
        return df


class GapInjector:
    """Injects realistic gap scenarios into clean datasets"""

    @staticmethod
    def inject_timing_mismatch(transactions: pd.DataFrame,
                              settlements: pd.DataFrame,
                              month_boundary: datetime) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
        """
        Gap 1: Transaction in one month, settlement in next month.
        Creates a reconciliation gap at month-end.
        """
        # Find last transaction of the month
        month_txs = transactions[pd.to_datetime(transactions['transaction_date']).dt.month == month_boundary.month]
        if len(month_txs) == 0:
            return transactions, settlements, "NO_TIMING_MISMATCH_INJECTED"

        last_tx_idx = month_txs.index[-1]
        tx_id = transactions.loc[last_tx_idx, 'transaction_id']

        # Create settlement for this transaction in the next month
        next_month = month_boundary + timedelta(days=35)  # Ensure next month
        new_settlement = {
            'settlement_id': str(uuid.uuid4()),
            'transaction_id': tx_id,
            'amount': transactions.loc[last_tx_idx, 'amount'],
            'currency': 'USD',
            'settlement_date': next_month,
            'batch_id': f"BATCH_{next_month.strftime('%Y%m%d')}_cross_month"
        }

        settlements = pd.concat([settlements, pd.DataFrame([new_settlement])], ignore_index=True)

        return transactions, settlements, f"TIMING_MISMATCH: TX_ID={tx_id}, settled in next month"

    @staticmethod
    def inject_rounding_difference(settlements: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
        """
        Gap 2: Small rounding difference in aggregated totals.
        Modifies one settlement amount by 1-2 cents.
        """
        if len(settlements) == 0:
            return settlements, "NO_ROUNDING_INJECTED"

        idx = np.random.randint(0, len(settlements))
        original_amount = settlements.loc[idx, 'amount']
        rounding_diff = np.random.choice([1, 2, -1, -2])
        new_amount = original_amount + rounding_diff

        settlements.loc[idx, 'amount'] = new_amount

        return settlements, f"ROUNDING_DIFF: Settlement {settlements.loc[idx, 'settlement_id']}, diff={rounding_diff} cents"

    @staticmethod
    def inject_duplicate_entry(settlements: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
        """
        Gap 3: Duplicate entry in settlements.
        Copies a settlement record but gives it a new settlement_id.
        """
        if len(settlements) == 0:
            return settlements, "NO_DUPLICATE_INJECTED"

        idx = np.random.randint(0, len(settlements))
        duplicate_row = settlements.iloc[idx].copy()
        duplicate_row['settlement_id'] = str(uuid.uuid4())

        settlements = pd.concat([settlements, pd.DataFrame([duplicate_row])], ignore_index=True)

        return settlements, f"DUPLICATE: Transaction {duplicate_row['transaction_id']} settled twice"

    @staticmethod
    def inject_orphan_refund(transactions: pd.DataFrame,
                            settlements: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
        """
        Gap 4: Refund with no matching original transaction.
        Creates a settlement for a non-existent transaction_id.
        """
        # Create a fake transaction_id that doesn't exist
        fake_tx_id = str(uuid.uuid4())

        orphan_refund = {
            'settlement_id': str(uuid.uuid4()),
            'transaction_id': fake_tx_id,
            'amount': -15000,  # Negative for refund ($150)
            'currency': 'USD',
            'settlement_date': datetime(2026, 3, 15),
            'batch_id': 'BATCH_20260315_orphan'
        }

        settlements = pd.concat([settlements, pd.DataFrame([orphan_refund])], ignore_index=True)

        return settlements, f"ORPHAN_REFUND: Settlement {orphan_refund['settlement_id']}, tx_id={fake_tx_id}"


# ============================================================================
# PHASE 2: RECONCILIATION LOGIC
# ============================================================================

class ReconciliationEngine:
    """Core reconciliation matching and discrepancy detection"""

    def __init__(self, config: ReconciliationConfig = None):
        self.config = config or ReconciliationConfig()
        self.matched_pairs = []
        self.unmatched_transactions = []
        self.unmatched_settlements = []
        self.duplicates = []
        self.orphan_refunds = []
        self.rounding_discrepancies = []

    def reconcile(self,
                 transactions: pd.DataFrame,
                 settlements: pd.DataFrame) -> Dict:
        """
        Main reconciliation process.

        Returns:
            Dictionary with reconciliation results
        """
        # Step 1: Detect duplicates in settlements
        self._detect_duplicates(settlements)

        # Step 2: Match transactions with settlements
        self._match_records(transactions, settlements)

        # Step 3: Identify unmatched records
        self._identify_unmatched(transactions, settlements)

        # Step 4: Detect orphan refunds
        self._detect_orphan_refunds(settlements)

        # Step 5: Calculate financial summary
        summary = self._calculate_summary(transactions, settlements)

        return {
            'matched_pairs': self.matched_pairs,
            'unmatched_transactions': self.unmatched_transactions,
            'unmatched_settlements': self.unmatched_settlements,
            'duplicates': self.duplicates,
            'orphan_refunds': self.orphan_refunds,
            'rounding_discrepancies': self.rounding_discrepancies,
            'summary': summary
        }

    def _detect_duplicates(self, settlements: pd.DataFrame) -> None:
        """Identify duplicate settlement records"""
        # Group by transaction_id and find duplicates
        tx_groups = settlements.groupby('transaction_id').size()
        duplicate_txs = tx_groups[tx_groups > 1].index.tolist()

        for tx_id in duplicate_txs:
            dup_records = settlements[settlements['transaction_id'] == tx_id]
            self.duplicates.append({
                'transaction_id': tx_id,
                'settlement_ids': dup_records['settlement_id'].tolist(),
                'count': len(dup_records),
                'total_amount': dup_records['amount'].sum()
            })

    def _match_records(self,
                      transactions: pd.DataFrame,
                      settlements: pd.DataFrame) -> None:
        """
        Match transactions with settlements.
        A match requires:
        - Same transaction_id
        - Same amount (within tolerance)
        """
        # Convert to more efficient lookup
        tx_dict = transactions.set_index('transaction_id').to_dict('index')

        matched_settlement_ids = set()

        for settlement_idx, settlement in settlements.iterrows():
            tx_id = settlement['transaction_id']

            if tx_id not in tx_dict:
                # Unmatched: no corresponding transaction
                continue

            tx = tx_dict[tx_id]

            # Check amount match (within tolerance)
            amount_diff = abs(settlement['amount'] - tx['amount'])

            if amount_diff <= self.config.tolerance_cents:
                # Match found
                self.matched_pairs.append({
                    'transaction_id': tx_id,
                    'settlement_id': settlement['settlement_id'],
                    'transaction_amount': tx['amount'],
                    'settlement_amount': settlement['amount'],
                    'amount_diff': amount_diff,
                    'transaction_date': tx['transaction_date'],
                    'settlement_date': settlement['settlement_date'],
                    'days_to_settle': (settlement['settlement_date'] - tx['transaction_date']).days
                })
                matched_settlement_ids.add(settlement_idx)
            else:
                # Amount mismatch
                self.rounding_discrepancies.append({
                    'transaction_id': tx_id,
                    'settlement_id': settlement['settlement_id'],
                    'transaction_amount': tx['amount'],
                    'settlement_amount': settlement['amount'],
                    'difference_cents': settlement['amount'] - tx['amount']
                })

    def _identify_unmatched(self,
                           transactions: pd.DataFrame,
                           settlements: pd.DataFrame) -> None:
        """Find transactions/settlements without matches"""
        matched_tx_ids = set(p['transaction_id'] for p in self.matched_pairs)
        matched_settlement_ids = set(p['settlement_id'] for p in self.matched_pairs)

        # Unmatched transactions
        for idx, tx in transactions.iterrows():
            if tx['transaction_id'] not in matched_tx_ids and tx['status'] == 'completed':
                self.unmatched_transactions.append({
                    'transaction_id': tx['transaction_id'],
                    'amount': tx['amount'],
                    'transaction_date': tx['transaction_date'],
                    'customer_id': tx['customer_id'],
                    'reason': 'No matching settlement found'
                })

        # Unmatched settlements
        for idx, settlement in settlements.iterrows():
            if settlement['settlement_id'] not in matched_settlement_ids:
                self.unmatched_settlements.append({
                    'settlement_id': settlement['settlement_id'],
                    'transaction_id': settlement['transaction_id'],
                    'amount': settlement['amount'],
                    'settlement_date': settlement['settlement_date'],
                    'reason': 'No matching transaction'
                })

    def _detect_orphan_refunds(self, settlements: pd.DataFrame) -> None:
        """Identify refunds (negative amounts) without matching transactions"""
        for idx, settlement in settlements.iterrows():
            if settlement['amount'] < 0:  # Negative = refund
                if settlement['transaction_id'] not in set(settlements['transaction_id']):
                    if settlement not in self.orphan_refunds:
                        self.orphan_refunds.append({
                            'settlement_id': settlement['settlement_id'],
                            'transaction_id': settlement['transaction_id'],
                            'refund_amount': settlement['amount'],
                            'settlement_date': settlement['settlement_date'],
                            'reason': 'Original transaction not found'
                        })

    def _calculate_summary(self,
                          transactions: pd.DataFrame,
                          settlements: pd.DataFrame) -> Dict:
        """Calculate financial summary and metrics"""
        total_tx_amount = transactions[transactions['status'] == 'completed']['amount'].sum()
        total_settled_amount = settlements[settlements['amount'] > 0]['amount'].sum()

        matched_amount = sum(p['transaction_amount'] for p in self.matched_pairs)

        total_discrepancy = total_tx_amount - total_settled_amount
        unmatched_tx_value = sum(u['amount'] for u in self.unmatched_transactions)
        unmatched_settlement_value = sum(u['amount'] for u in self.unmatched_settlements)

        return {
            'total_transactions_completed': len(transactions[transactions['status'] == 'completed']),
            'total_settlements': len(settlements[settlements['amount'] > 0]),
            'total_transaction_amount_cents': int(total_tx_amount),
            'total_settlement_amount_cents': int(total_settled_amount),
            'matched_count': len(self.matched_pairs),
            'matched_amount_cents': int(matched_amount),
            'unmatched_transaction_count': len(self.unmatched_transactions),
            'unmatched_transaction_value_cents': int(unmatched_tx_value),
            'unmatched_settlement_count': len(self.unmatched_settlements),
            'unmatched_settlement_value_cents': int(unmatched_settlement_value),
            'duplicate_count': len(self.duplicates),
            'rounding_discrepancy_count': len(self.rounding_discrepancies),
            'orphan_refund_count': len(self.orphan_refunds),
            'overall_difference_cents': total_discrepancy,
            'reconciliation_rate': (len(self.matched_pairs) /
                                   max(len(transactions[transactions['status'] == 'completed']), 1) * 100)
        }


# ============================================================================
# PHASE 3: REPORTING
# ============================================================================

class ReconciliationReporter:
    """Generates human-readable reconciliation reports"""

    @staticmethod
    def format_cents_as_dollars(cents: int) -> str:
        """Convert cents to dollar format"""
        dollars = cents / 100
        return f"${dollars:,.2f}"

    @staticmethod
    def generate_report(results: Dict) -> str:
        """Generate comprehensive reconciliation report"""
        summary = results['summary']

        report = [
            "=" * 80,
            "FINANCIAL RECONCILIATION REPORT",
            "=" * 80,
            "",
            "EXECUTIVE SUMMARY",
            "-" * 80,
            f"Reconciliation Rate:              {summary['reconciliation_rate']:.2f}%",
            f"Matched Transactions:             {summary['matched_count']}",
            f"Unmatched Transactions:           {summary['unmatched_transaction_count']}",
            f"Unmatched Settlements:            {summary['unmatched_settlement_count']}",
            f"Duplicate Records Found:          {summary['duplicate_count']}",
            f"Rounding Discrepancies:           {summary['rounding_discrepancy_count']}",
            f"Orphan Refunds:                   {summary['orphan_refund_count']}",
            "",
            "FINANCIAL SUMMARY",
            "-" * 80,
            f"Total Transaction Amount:         {ReconciliationReporter.format_cents_as_dollars(summary['total_transaction_amount_cents'])}",
            f"Total Settlement Amount:          {ReconciliationReporter.format_cents_as_dollars(summary['total_settlement_amount_cents'])}",
            f"Matched Amount:                   {ReconciliationReporter.format_cents_as_dollars(summary['matched_amount_cents'])}",
            f"Unmatched Transaction Value:      {ReconciliationReporter.format_cents_as_dollars(summary['unmatched_transaction_value_cents'])}",
            f"Unmatched Settlement Value:       {ReconciliationReporter.format_cents_as_dollars(summary['unmatched_settlement_value_cents'])}",
            f"Overall Difference:               {ReconciliationReporter.format_cents_as_dollars(summary['overall_difference_cents'])}",
            "",
            "DISCREPANCIES BY TYPE",
            "-" * 80,
        ]

        if results['duplicates']:
            report.append(f"DUPLICATES ({len(results['duplicates'])} records):")
            for dup in results['duplicates']:
                report.append(f"  - TX_ID: {dup['transaction_id']}")
                report.append(f"    Settled {dup['count']} times (IDs: {', '.join(dup['settlement_ids'][:2])}...)")
                report.append(f"    Total Amount: {ReconciliationReporter.format_cents_as_dollars(dup['total_amount'])}")

        if results['rounding_discrepancies']:
            report.append(f"\nROUNDING DISCREPANCIES ({len(results['rounding_discrepancies'])} records):")
            for disc in results['rounding_discrepancies'][:5]:
                report.append(f"  - TX_ID: {disc['transaction_id']}")
                report.append(f"    Transaction: {ReconciliationReporter.format_cents_as_dollars(disc['transaction_amount'])}, "
                            f"Settlement: {ReconciliationReporter.format_cents_as_dollars(disc['settlement_amount'])}")
                report.append(f"    Difference: {disc['difference_cents']} cents")

        if results['orphan_refunds']:
            report.append(f"\nORPHAN REFUNDS ({len(results['orphan_refunds'])} records):")
            for refund in results['orphan_refunds']:
                report.append(f"  - Settlement_ID: {refund['settlement_id']}")
                report.append(f"    Refund Amount: {ReconciliationReporter.format_cents_as_dollars(refund['refund_amount'])}")
                report.append(f"    Original TX_ID (not found): {refund['transaction_id']}")

        if results['unmatched_transactions']:
            report.append(f"\nUNMATCHED TRANSACTIONS ({len(results['unmatched_transactions'])} records):")
            for tx in results['unmatched_transactions'][:5]:
                report.append(f"  - TX_ID: {tx['transaction_id']}")
                report.append(f"    Amount: {ReconciliationReporter.format_cents_as_dollars(tx['amount'])}")
                report.append(f"    Date: {tx['transaction_date'].strftime('%Y-%m-%d')}")

        if results['unmatched_settlements']:
            report.append(f"\nUNMATCHED SETTLEMENTS ({len(results['unmatched_settlements'])} records):")
            for settlement in results['unmatched_settlements'][:5]:
                report.append(f"  - Settlement_ID: {settlement['settlement_id']}")
                report.append(f"    Amount: {ReconciliationReporter.format_cents_as_dollars(settlement['amount'])}")
                report.append(f"    Date: {settlement['settlement_date'].strftime('%Y-%m-%d')}")

        report.append("")
        report.append("=" * 80)

        return "\n".join(report)


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Run the full reconciliation pipeline"""

    print("Starting Financial Reconciliation System...\n")

    # Configuration
    config = ReconciliationConfig(
        settlement_lag_days=2,
        tolerance_cents=0
    )

    # Phase 1: Generate synthetic data
    print("PHASE 1: Generating synthetic datasets...")
    generator = TransactionDataGenerator(seed=42)

    start_date = datetime(2026, 3, 1, tzinfo=None)
    transactions = generator.generate_transactions(start_date, num_transactions=500)
    settlements = generator.generate_settlements(transactions, settlement_lag_days=2)

    print(f"  - Generated {len(transactions)} transactions")
    print(f"  - Generated {len(settlements)} settlements\n")

    # Phase 2: Inject gap scenarios
    print("PHASE 2: Injecting gap scenarios...")
    injector = GapInjector()

    month_boundary = datetime(2026, 3, 31)
    transactions, settlements, msg1 = injector.inject_timing_mismatch(transactions, settlements, month_boundary)
    print(f"  - Gap 1: {msg1}")

    settlements, msg2 = injector.inject_rounding_difference(settlements)
    print(f"  - Gap 2: {msg2}")

    settlements, msg3 = injector.inject_duplicate_entry(settlements)
    print(f"  - Gap 3: {msg3}")

    settlements, msg4 = injector.inject_orphan_refund(transactions, settlements)
    print(f"  - Gap 4: {msg4}\n")

    # Phase 3: Run reconciliation
    print("PHASE 3: Running reconciliation engine...")
    engine = ReconciliationEngine(config)
    results = engine.reconcile(transactions, settlements)
    print(f"  - Reconciliation complete\n")

    # Phase 4: Generate report
    print("PHASE 4: Generating report...\n")
    reporter = ReconciliationReporter()
    report = reporter.generate_report(results)
    print(report)

    # Save results to file
    with open('reconciliation_results.json', 'w') as f:
        # Convert datetime objects for JSON serialization
        results_serializable = {
            'summary': results['summary'],
            'gaps_injected': {
                'timing_mismatch': msg1,
                'rounding_difference': msg2,
                'duplicate_entry': msg3,
                'orphan_refund': msg4
            }
        }
        json.dump(results_serializable, f, indent=2, default=str)

    print("\nResults saved to reconciliation_results.json")
    return results


if __name__ == '__main__':
    results = main()
