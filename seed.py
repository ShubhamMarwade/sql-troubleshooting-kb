"""Creates a small, deterministic sample database (customers / orders / addresses)."""
import random, sqlite3

def seed(path):
    random.seed(7)
    con = sqlite3.connect(path)
    con.executescript("""
    CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE, city TEXT);
    CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                        amount REAL, status TEXT, created_at TEXT);
    CREATE TABLE addresses(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), kind TEXT);
    """)
    cities = ["Nagpur", "Pune", "Bengaluru", "Mumbai", "Hyderabad"]
    for i in range(1, 201):
        email = None if i % 25 == 0 else f"user{i}@example.com"   # 8 customers have no email
        con.execute("INSERT INTO customers VALUES(?,?,?,?)", (i, f"Customer {i}", email, random.choice(cities)))
        con.execute("INSERT INTO addresses(customer_id,kind) VALUES(?,?)", (i, "home"))
        con.execute("INSERT INTO addresses(customer_id,kind) VALUES(?,?)", (i, "office"))
    for i in range(1, 3001):
        cid = None if i in (10, 20, 30) else random.randint(1, 150)  # customers 151-200 never order
        con.execute("INSERT INTO orders VALUES(?,?,?,?,?)",
                    (i, cid, round(random.uniform(10, 500), 2),
                     random.choice(["new", "shipped", "cancelled"]),
                     f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}"))
    con.commit(); con.close()
