# fix_users_table.py
"""Fix users table schema - handles foreign key constraints"""
import mysql.connector
from mysql.connector import Error

def fix_users_table():
    """Drop and recreate users table with FK handling"""
    try:
        # Connect to MySQL
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='ashi@20',
            database='gov_form_chatbot'
        )
        
        cursor = connection.cursor()
        
        # Disable foreign key checks
        print("Disabling foreign key checks...")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        
        # Drop dependent tables first
        print("Dropping dependent tables...")
        tables_to_drop = [
            'applications',
            'application_answers',
            'documents',
            'chat_sessions',
            'chat_messages',
            'password_reset_tokens',
            'audit_logs',
            'payment_transactions',
            'users'
        ]
        
        for table in tables_to_drop:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
                print(f"  ✅ Dropped {table}")
            except Error as e:
                print(f"  ⚠️ Could not drop {table}: {e}")
        
        # Re-enable foreign key checks
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        
        # Create new users table with correct schema
        print("\nCreating new users table...")
        cursor.execute("""
            CREATE TABLE users (
                id INT PRIMARY KEY AUTO_INCREMENT,
                username VARCHAR(80) NOT NULL,
                email VARCHAR(120) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100) DEFAULT '',
                phone_number VARCHAR(15) DEFAULT '',
                language VARCHAR(50) DEFAULT 'en',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
        """)
        
        connection.commit()
        print("✅ Users table recreated successfully!")
        
        # Show new table structure
        print("\nNew users table structure:")
        cursor.execute("DESCRIBE users")
        for column in cursor.fetchall():
            print(f"  - {column[0]}: {column[1]}")
        
    except Error as e:
        print(f"❌ Error: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("\nConnection closed.")

if __name__ == "__main__":
    fix_users_table()