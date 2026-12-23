import random
import sqlite3
from pathlib import Path

PATH = Path(__file__).with_name("starkops.db")
CITIES = ["Greater Noida", "Bengaluru", "Pune", "Hyderabad", "Delhi NCR", "Mumbai"]
PAYMENTS = ["UPI", "Credit Card", "COD", "NetBanking"]
FIRST = "Aarav Ananya Rohan Priya Vikram Sneha Aditya Kavya Ishaan Meera Arjun Divya Karthik Nisha".split()
LAST = "Sharma Iyer Reddy Kulkarni Gupta Nair Banerjee Verma Deshmukh Rao Singh Menon".split()
ITEMS = [
    ("Smartphones", "OnePlus", "Nord CE", 13999, 32999), ("Smartphones", "Redmi", "Note 5G", 9999, 24999),
    ("Audio & Wearables", "boAt", "Airdopes", 899, 3999), ("Audio & Wearables", "Noise", "ColorFit Watch", 1299, 5999),
    ("Fashion", "Allen Solly", "Cotton Shirt", 799, 2499), ("Home & Kitchen", "Milton", "Thermosteel Flask", 499, 1599),
    ("Home & Kitchen", "Prestige", "Induction Cooktop", 1799, 4999),
]


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(PATH, check_same_thread=False, cached_statements=0)
    conn.row_factory = sqlite3.Row
    return conn


def seed() -> sqlite3.Connection:
    PATH.unlink(missing_ok=True)
    conn, rnd = connect(), random.Random(32)
    conn.executescript("""
        CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, brand TEXT, category TEXT, price INTEGER, rating REAL);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_name TEXT, customer_email TEXT, product_id INTEGER,
            city TEXT, payment_method TEXT, amount INTEGER);
    """)
    products = []
    for i in range(1, 10001):
        category, brand, item, low, high = rnd.choice(ITEMS)
        products.append((i, f"{brand} {item} {rnd.randint(2, 9)}{rnd.choice('ASXT')}", brand, category,
                         rnd.randrange(low, high, 100), round(rnd.uniform(3.2, 4.9), 1)))
    orders = []
    for i in range(1, 90001):
        first, last, p = rnd.choice(FIRST), rnd.choice(LAST), rnd.choice(products)
        orders.append((i, f"{first} {last}", f"{first}.{last}{rnd.randint(1, 9999)}@gmail.com".lower(), p[0],
                       rnd.choice(CITIES), rnd.choice(PAYMENTS), p[4]))
    conn.executemany("INSERT INTO products VALUES(?,?,?,?,?,?)", products)
    conn.executemany("INSERT INTO orders VALUES(?,?,?,?,?,?,?)", orders)
    conn.commit()
    return conn
