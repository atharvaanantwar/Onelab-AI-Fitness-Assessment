"""
Database Connection Tester
===========================

Validates database configuration before running reconciliation.

Usage:
  python test_db_connection.py
"""

import json
import sys


def test_sqlite():
    """Test SQLite connection (built-in, no external DB needed)"""
    try:
        import sqlite3
        conn = sqlite3.connect('reconciliation.db')
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        conn.close()
        print("✓ SQLite connection successful")
        return True
    except Exception as e:
        print(f"✗ SQLite connection failed: {e}")
        return False


def test_mysql(host, user, password, database):
    """Test MySQL connection"""
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database
        )
        cursor = conn.cursor()
        cursor.execute('SELECT VERSION()')
        version = cursor.fetchone()
        conn.close()
        print(f"✓ MySQL connection successful (Version: {version[0]})")
        return True
    except Exception as e:
        print(f"✗ MySQL connection failed: {e}")
        print("  Make sure MySQL is running and credentials are correct")
        return False


def main():
    """Test configured database connection"""
    print("Financial Reconciliation System - Database Connection Tester")
    print("=" * 70)
    print()

    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("config.json not found. Using default (SQLite)...\n")
        config = {'database': {'type': 'sqlite'}}

    db_config = config.get('database', {})
    db_type = db_config.get('type', 'sqlite')

    print(f"Database Type: {db_type.upper()}")
    print()

    if db_type == 'sqlite':
        success = test_sqlite()
    elif db_type == 'mysql':
        print(f"Host: {db_config.get('host', 'localhost')}")
        print(f"User: {db_config.get('user', 'root')}")
        print(f"Database: {db_config.get('database', 'reconciliation')}")
        print()
        success = test_mysql(
            host=db_config.get('host', 'localhost'),
            user=db_config.get('user', 'root'),
            password=db_config.get('password', ''),
            database=db_config.get('database', 'reconciliation')
        )
    else:
        print(f"✗ Unknown database type: {db_type}")
        success = False

    print()
    if success:
        print("Ready to run reconciliation!")
        print("Command: python reconciliation.py")
        return 0
    else:
        print("Please fix the database connection and try again.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
