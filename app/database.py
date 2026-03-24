## connects python to mysql 

import mysql.connector
from mysql.connector import Error
from typing import List, Dict, Any, Optional
from app.config import (
    DB_HOST,
    DB_PORT,
    DB_USER,
    DB_PASSWORD,
    DB_NAME
)
class DatabaseConnection:

    def __init__(self):
        self.host = DB_HOST
        self.port = DB_PORT
        self.user = DB_USER
        self.password = DB_PASSWORD
        self.database = DB_NAME
        self.connection = None

    def connect(self):
        try:
            self.connection = mysql.connector.connect(
                host= self.host,
                port = self.port,
                user = self.user,
                password = self.password,
                database = self.database
            )
            if self.connection.is_connected():
                return self.connection
        except Error as e:
            print(f"Error connecting to MYSQL: {e}")
            raise e
    def disconnect(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

def execute_query(query: str) -> List[Dict[str, Any]]:
    with DatabaseConnection() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute(query)
        results = cursor.fetchall()
        cursor.close()
        return results

def execute_query_with_params(query: str, params: tuple) ->List[Dict[str, Any]]:

    with DatabaseConnection() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results

def get_all_tables() -> List[str]:
    query = "SHOW TABLES"
    with DatabaseConnection() as db:
        cursor = db.connection.cursor()
        cursor.execute(query)
        tables = [table[0] for table in cursor.fetchall()]
        cursor.close()
        return tables

def get_table_schema(table_name: str) -> List[Dict[str, Any]]:
    query = f"DESCRIBE {table_name}"
    with DatabaseConnection() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute(query)
        schema = cursor.fetchall()
        cursor.close()
        return schema

def get_table_sample(table_name: str, limit: int = 5) -> List[Dict[str, Any]]:
    query = f"SELECT * FROM {table_name} LIMIT {limit}"
    results =  execute_query(query)
    return results

def get_database_schema() -> Dict[str, List[Dict[str, Any]]]:
    tables = get_all_tables()
    schema = {}
    for table in tables:
        schema[table] = get_table_schema(table)
    return schema


def test_connection() -> bool:
    try:
        with DatabaseConnection() as db:
            if db.connection.is_connected():
                print(f"✅ Connected to MySQL database: {DB_NAME}")
                print(f"   Host: {DB_HOST}:{DB_PORT}")
                
                # Show tables
                tables = get_all_tables()
                print(f"   Tables found: {', '.join(tables)}")
                return True
    except Error as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    test_connection()