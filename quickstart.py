"""
Quick Start: Run Reconciliation in 3 Steps
===========================================

This script:
1. Checks if dependencies are installed
2. Generates synthetic data with gaps
3. Runs reconciliation and displays results
4. Saves results to JSON

Usage:
  python quickstart.py
"""

import sys
import subprocess
import json
from datetime import datetime


def check_dependencies():
    """Verify required packages are installed"""
    print("Checking dependencies...\n")

    required = ['pandas', 'numpy']
    missing = []

    for package in required:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} NOT INSTALLED")
            missing.append(package)

    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("\nInstall with:")
        print("  pip install -r requirements.txt")
        return False

    print("\n✓ All dependencies ready\n")
    return True


def run_reconciliation():
    """Execute the reconciliation system"""
    print("=" * 80)
    print("FINANCIAL RECONCILIATION SYSTEM - QUICK START")
    print("=" * 80)
    print()

    # Check dependencies
    if not check_dependencies():
        return False

    # Import and run
    try:
        from reconciliation import (
            TransactionDataGenerator,
            GapInjector,
            ReconciliationEngine,
            ReconciliationReporter,
            ReconciliationConfig
        )
        from datetime import datetime

        print("Generating synthetic data...")
        print("-" * 80)

        # Generate data
        generator = TransactionDataGenerator(seed=42)
        transactions = generator.generate_transactions(
            datetime(2026, 3, 1),
            num_transactions=500
        )
        settlements = generator.generate_settlements(transactions, settlement_lag_days=2)

        print(f"  Generated {len(transactions)} transactions")
        print(f"  Generated {len(settlements)} settlements\n")

        # Inject gaps
        print("Injecting gap scenarios...")
        print("-" * 80)

        injector = GapInjector()

        month_boundary = datetime(2026, 3, 31)
        transactions, settlements, msg1 = injector.inject_timing_mismatch(
            transactions, settlements, month_boundary
        )
        print(f"  Gap 1: {msg1}")

        settlements, msg2 = injector.inject_rounding_difference(settlements)
        print(f"  Gap 2: {msg2}")

        settlements, msg3 = injector.inject_duplicate_entry(settlements)
        print(f"  Gap 3: {msg3}")

        settlements, msg4 = injector.inject_orphan_refund(transactions, settlements)
        print(f"  Gap 4: {msg4}\n")

        # Run reconciliation
        print("Running reconciliation engine...")
        print("-" * 80)

        config = ReconciliationConfig(
            settlement_lag_days=2,
            tolerance_cents=0
        )
        engine = ReconciliationEngine(config)
        results = engine.reconcile(transactions, settlements)

        print(f"  Matched: {len(results['matched_pairs'])} transactions")
        print(f"  Unmatched TX: {len(results['unmatched_transactions'])}")
        print(f"  Unmatched Settlements: {len(results['unmatched_settlements'])}")
        print(f"  Duplicates: {len(results['duplicates'])}")
        print(f"  Orphan Refunds: {len(results['orphan_refunds'])}")
        print(f"  Rounding Issues: {len(results['rounding_discrepancies'])}\n")

        # Display report
        print("=" * 80)
        print("RECONCILIATION REPORT")
        print("=" * 80)
        print()

        reporter = ReconciliationReporter()
        report = reporter.generate_report(results)
        print(report)

        # Save results
        results_file = 'reconciliation_results.json'
        results_data = {
            'timestamp': datetime.now().isoformat(),
            'summary': results['summary'],
            'gaps_injected': {
                'timing_mismatch': msg1,
                'rounding_difference': msg2,
                'duplicate_entry': msg3,
                'orphan_refund': msg4
            },
            'detections': {
                'duplicates_found': len(results['duplicates']),
                'orphan_refunds_found': len(results['orphan_refunds']),
                'rounding_discrepancies_found': len(results['rounding_discrepancies']),
                'unmatched_transactions': len(results['unmatched_transactions']),
                'unmatched_settlements': len(results['unmatched_settlements'])
            }
        }

        with open(results_file, 'w') as f:
            json.dump(results_data, f, indent=2, default=str)

        print()
        print(f"✓ Results saved to: {results_file}")
        print()
        print("=" * 80)
        print("NEXT STEPS")
        print("=" * 80)
        print()
        print("1. Run tests to verify gap detection:")
        print("   pytest test_reconciliation.py -v")
        print()
        print("2. Load your own data:")
        print("   - See README.md for CSV format")
        print("   - Modify reconciliation.py to load your data")
        print()
        print("3. Setup production database:")
        print("   - Review improved_schema.sql")
        print("   - mysql -u root -p reconciliation < improved_schema.sql")
        print()

        return True

    except Exception as e:
        print(f"\n✗ Error during reconciliation: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = run_reconciliation()
    sys.exit(0 if success else 1)
