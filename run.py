from app import create_app
import threading
import time

from app.db import get_db_connection
app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
def cleanup_expired_bookings():
    while True:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Delete pending conference bookings older than 1minute
            cursor.execute("""
             DELETE FROM pending_payments
            WHERE status = 'pending'
             AND created_at < NOW() - INTERVAL '1 minute'
            """)

            conn.commit()
            cursor.close()
            conn.close()

        except Exception as e:
            print("Error cleaning expired bookings:", e)

        time.sleep(60)  # Wait 1 minute before next cleanup

# Start the cleanup thread
threading.Thread(target=cleanup_expired_bookings, daemon=True).start()

if __name__ == '__main__':
    app.run(debug=True)








