import mysql.connector
import sys
import os
from pathlib import Path

def setup_database():
    """Setup database for GovForm Assistant."""
    
    print("=" * 50)
    print("GovForm Assistant Database Setup")
    print("=" * 50)
    
    # Database configuration
    DB_HOST = "localhost"
    DB_PORT = 3306
    DB_USER = "root"
    DB_PASSWORD = "ashi@20"  # Leave empty for XAMPP default
    DB_NAME = "gov_form_chatbot"
    
    # Get MySQL credentials
    print("\nDatabase Configuration:")
    host = input(f"Host (default: {DB_HOST}): ").strip() or DB_HOST
    port = input(f"Port (default: {DB_PORT}): ").strip() or DB_PORT
    user = input(f"User (default: {DB_USER}): ").strip() or DB_USER
    password = input(f"Password (default: empty): ").strip() or DB_PASSWORD
    database = input(f"Database name (default: {DB_NAME}): ").strip() or DB_NAME
    
    try:
        # Connect to MySQL
        print(f"\nConnecting to MySQL at {host}:{port}...")
        connection = mysql.connector.connect(
            host=host,
            port=int(port),
            user=user,
            password=password
        )
        
        cursor = connection.cursor()
        
        # Create database
        print(f"Creating database '{database}'...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE {database}")
        connection.commit()
        
        # Read and execute schema
        schema_path = Path("database/schema.sql")
        if schema_path.exists():
            print("Importing schema...")
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            # Remove comments
            lines = [line for line in schema_sql.split('\n') if not line.strip().startswith('--')]
            schema_sql = '\n'.join(lines)
            
            # Split by semicolons and execute each statement
            statements = [s.strip() for s in schema_sql.split(';') if s.strip()]
            for i, statement in enumerate(statements, 1):
                if statement:
                    try:
                        cursor.execute(statement)
                        print(f"  Executed statement {i}/{len(statements)}")
                    except mysql.connector.Error as e:
                        if e.errno == 1050:  # Table already exists
                            print(f"  Table already exists (skipping): {e}")
                        else:
                            print(f"  Warning: {e}")
        else:
            print("Schema file not found!")
            return False
        
        connection.commit()
        
        # Read and execute seed data
        seed_path = Path("database/seed_data.sql")
        if seed_path.exists():
            print("Importing seed data...")
            with open(seed_path, 'r', encoding='utf-8') as f:
                seed_sql = f.read()
            
            # Remove comments
            lines = [line for line in seed_sql.split('\n') if not line.strip().startswith('--')]
            seed_sql = '\n'.join(lines)
            
            # Split by semicolons and execute each statement
            statements = [s.strip() for s in seed_sql.split(';') if s.strip()]
            for i, statement in enumerate(statements, 1):
                if statement:
                    try:
                        cursor.execute(statement)
                        print(f"  Executed statement {i}/{len(statements)}")
                    except mysql.connector.Error as e:
                        if e.errno == 1062:  # Duplicate entry
                            print(f"  Duplicate entry (skipping): {e}")
                        else:
                            print(f"  Warning: {e}")
        else:
            print("Seed data file not found!")
            return False
        
        connection.commit()
        
        # Verify database
        print("\nVerifying database...")
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print(f"Created {len(tables)} tables:")
        for table in tables:
            print(f"  - {table[0]}")
        
        print("\n✅ Database setup completed successfully!")
        print(f"   Database: {database}")
        print(f"   Host: {host}:{port}")
        print(f"   User: {user}")
        
        return True
        
    except mysql.connector.Error as e:
        print(f"\n❌ MySQL Error: {e}")
        if e.errno == 2003:
            print("   Cannot connect to MySQL server.")
            print("   Please ensure MySQL is running.")
        elif e.errno == 1045:
            print("   Access denied. Check your username and password.")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    setup_database()