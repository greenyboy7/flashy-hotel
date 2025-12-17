from werkzeug.security import generate_password_hash

# Replace 'your_admin_password_here' with the password you want to use
password = 'greenyboy.7'
hashed_password = generate_password_hash(password)

print("Hashed Password:", hashed_password)
