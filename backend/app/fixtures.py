"""Synthetic commerce datasets, shared by local bootstrap and practice sandboxes."""
SCHEMA = {
    'customers': {'id': 'INT', 'name': 'VARCHAR', 'email': 'VARCHAR', 'city': 'VARCHAR'},
    'products': {'id': 'INT', 'name': 'VARCHAR', 'category': 'VARCHAR', 'price': 'DECIMAL'},
    'orders': {'id': 'INT', 'customer_id': 'INT', 'order_date': 'VARCHAR', 'status': 'VARCHAR', 'total': 'DECIMAL'},
    'order_items': {'id': 'INT', 'order_id': 'INT', 'product_id': 'INT', 'quantity': 'INT', 'unit_price': 'DECIMAL'},
}
DDL = '''
CREATE TABLE customers(id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL, email VARCHAR(150), city VARCHAR(100));
CREATE TABLE products(id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL, category VARCHAR(50), price DECIMAL(10,2) NOT NULL);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), order_date VARCHAR(10) NOT NULL, status VARCHAR(30) NOT NULL, total DECIMAL(10,2) NOT NULL);
CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL, unit_price DECIMAL(10,2) NOT NULL);
'''
SAMPLE = {
    'customers': [(1, 'Asha Rao', 'asha@example.test', 'Pune'), (2, 'Leo Chen', 'leo@example.test', 'Delhi'), (3, 'Mira Shah', None, 'Pune'), (4, 'Noah Kim', 'noah@example.test', 'Mumbai'), (5, 'Isha Das', 'isha@example.test', None)],
    'products': [(1, 'Notebook', 'Office', 12), (2, 'Keyboard', 'Tech', 80), (3, 'Lamp', 'Home', 40), (4, 'Pen', 'Office', 4), (5, 'Monitor', 'Tech', 200)],
    'orders': [(1, 1, '2025-01-02', 'completed', 104), (2, 2, '2025-01-05', 'completed', 80), (3, 1, '2025-02-01', 'pending', 40), (4, 3, '2025-02-10', 'completed', 24), (5, 2, '2025-03-03', 'cancelled', 200), (6, 4, '2025-03-04', 'completed', 40)],
    'order_items': [(1, 1, 1, 2, 12), (2, 1, 2, 1, 80), (3, 2, 2, 1, 80), (4, 3, 3, 1, 40), (5, 4, 1, 2, 12), (6, 5, 5, 1, 200), (7, 6, 3, 1, 40)],
}


def dataset(variant=0):
    data = {k: list(v) for k, v in SAMPLE.items()}
    if variant == 1:
        data['customers'] += [(6, 'Asha Rao', None, 'Delhi'), (7, 'Zara Ali', 'zara@example.test', 'Pune')]
        data['products'] += [(6, 'Mouse \U0001f5b1', 'Tech', 80), (7, 'Shelf', 'Free', 0)]
        data['orders'] += [(7, 6, '2024-12-31', 'completed', 80), (8, 7, '2026-04-01', 'completed', 0), (9, 1, '2026-04-01', 'completed', 80), (10, 4, '2026-01-01', 'pending', 0)]
        data['order_items'] += [(8, 7, 6, 1, 80), (9, 8, 7, 1, 0), (10, 9, 6, 1, 80)]
    elif variant == 2:
        data['orders'] = [(11, 3, '2025-01-01', 'pending', 0), (12, 3, '2025-01-01', 'completed', 12), (13, 4, '2025-02-01', 'completed', 12)]
        data['order_items'] = [(11, 11, 4, 0, 4), (12, 12, 1, 1, 12), (13, 13, 1, 1, 12)]
        data['customers'] += [(6, 'Twin', None, None), (7, 'Twin', None, None)]
    elif variant == 3:
        data['orders'] = []
        data['order_items'] = []
    return data


def populate(conn, variant=0):
    conn.executescript(DDL)
    for table, rows in dataset(variant).items():
        conn.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in SCHEMA[table])})', rows)
    conn.commit()
