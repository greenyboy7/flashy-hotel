from app import create_app
import threading
import time
import mysql.connector

app = create_app()

def cleanup_expired_bookings():
    while True:
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="",
                database="flashyhotel"
            )
            cursor = conn.cursor()

            # Delete pending conference bookings older than 5 minutes
            cursor.execute("""
                DELETE FROM conference_bookings
                WHERE status = 'Pending' AND created_at < NOW() - INTERVAL 5 MINUTE
            """)

            # Delete pending room bookings older than 5 minutes
            cursor.execute("""
                DELETE FROM bookings
                WHERE status = 'Pending' AND created_at < NOW() - INTERVAL 5 MINUTE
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








