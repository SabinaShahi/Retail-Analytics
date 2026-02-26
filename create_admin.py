import mysql.connector
from werkzeug.security import generate_password_hash

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="sabyna@8573",
    database="retail_db"
)
cursor = db.cursor()

hashed = generate_password_hash("admin123")

cursor.execute("""
    INSERT IGNORE INTO users (Username, Password, Role, FirstName, LastName)
    VALUES (%s, %s, %s, %s, %s)
""", ("admin", hashed, "Admin", "Admin", "User"))

db.commit()
cursor.close()
db.close()
print("Admin user created!")
print("Username: admin")
print("Password: admin123")
