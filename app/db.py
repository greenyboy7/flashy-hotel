import psycopg2
from psycopg2.extras import RealDictCursor
cursor_factory=RealDictCursor
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            user="postgres",
            password="Greenyboy.7!",
            database="coralcrest",
            cursor_factory=RealDictCursor
        )
        return conn

    except psycopg2.Error as err:
        print(f"Database connection error: {err}")
        return None

if __name__ == "__main__":
    connection = get_db_connection()

    if connection:
        print("✅ Successfully connected to Coral Crest PostgreSQL database!")
        connection.close()
    else:
        print("❌ Failed to connect to PostgreSQL.")