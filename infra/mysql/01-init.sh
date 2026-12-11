#!/bin/sh
set -eu
# Restrict generated passwords before using them in initialization SQL.
case "$APP_DB_PASSWORD:$QUERY_DB_PASSWORD" in *[!a-zA-Z0-9:]*|'':*) echo 'Use alphanumeric generated database passwords' >&2; exit 1;; esac
MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql --protocol=socket -uroot <<SQL
CREATE DATABASE querymind_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE commerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'qm_app'@'%' IDENTIFIED BY '$APP_DB_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES ON querymind_app.* TO 'qm_app'@'%';
CREATE USER 'qm_reader'@'%' IDENTIFIED BY '$QUERY_DB_PASSWORD';
GRANT SELECT ON commerce.* TO 'qm_reader'@'%';
USE commerce;
CREATE TABLE customers(id INT PRIMARY KEY, name VARCHAR(100) NOT NULL, email VARCHAR(150), city VARCHAR(100));
CREATE TABLE products(id INT PRIMARY KEY, name VARCHAR(100) NOT NULL, category VARCHAR(50), price DECIMAL(10,2) NOT NULL);
CREATE TABLE orders(id INT PRIMARY KEY, customer_id INT NOT NULL, order_date VARCHAR(10) NOT NULL, status VARCHAR(30) NOT NULL, total DECIMAL(10,2) NOT NULL, FOREIGN KEY(customer_id) REFERENCES customers(id));
CREATE TABLE order_items(id INT PRIMARY KEY, order_id INT NOT NULL, product_id INT NOT NULL, quantity INT NOT NULL, unit_price DECIMAL(10,2) NOT NULL, FOREIGN KEY(order_id) REFERENCES orders(id), FOREIGN KEY(product_id) REFERENCES products(id));
INSERT INTO customers VALUES (1,'Asha Rao','asha@example.test','Pune'),(2,'Leo Chen','leo@example.test','Delhi'),(3,'Mira Shah',NULL,'Pune'),(4,'Noah Kim','noah@example.test','Mumbai'),(5,'Isha Das','isha@example.test',NULL);
INSERT INTO products VALUES (1,'Notebook','Office',12),(2,'Keyboard','Tech',80),(3,'Lamp','Home',40),(4,'Pen','Office',4),(5,'Monitor','Tech',200);
INSERT INTO orders VALUES (1,1,'2025-01-02','completed',104),(2,2,'2025-01-05','completed',80),(3,1,'2025-02-01','pending',40),(4,3,'2025-02-10','completed',24),(5,2,'2025-03-03','cancelled',200),(6,4,'2025-03-04','completed',40);
INSERT INTO order_items VALUES (1,1,1,2,12),(2,1,2,1,80),(3,2,2,1,80),(4,3,3,1,40),(5,4,1,2,12),(6,5,5,1,200),(7,6,3,1,40);
SQL
