"""Additional authored lessons. IDs are permanent; unused gaps allow later additions.

The original 1–60 and daily 61–90 identifiers are deliberately untouched.
Every lesson below contains seven different tasks with explicit output contracts.
"""

EXTRA_QUESTIONS = []


def lesson(start, difficulty, topics, hint, tasks):
    if len(tasks) != 7:
        raise ValueError('A practice lesson must contain seven authored tasks.')
    for offset, (title, description, sql) in enumerate(tasks):
        EXTRA_QUESTIONS.append(dict(id=start + offset, title=title, description=description,
            difficulty=difficulty, topics=topics.split(','), solution=sql, hint=hint,
            explanation=description + ' ' + hint, ordered=True))


lesson(10000, 'Easy', 'SELECT', 'Project only the requested columns; preserve their order and sort by the identifier.', [
    ('Customer contact directory', 'Return id, name and email for every customer, ordered by id.', 'SELECT id,name,email FROM customers ORDER BY id'),
    ('Customer location cards', 'Return id, name and city for every customer, including missing cities, ordered by id.', 'SELECT id,name,city FROM customers ORDER BY id'),
    ('Product shelf labels', 'Return id, name and category for every product, ordered by id.', 'SELECT id,name,category FROM products ORDER BY id'),
    ('Catalog price references', 'Return id, category and price for every product, ordered by id.', 'SELECT id,category,price FROM products ORDER BY id'),
    ('Order audit headers', 'Return id, customer_id, order_date and status for every order, ordered by id.', 'SELECT id,customer_id,order_date,status FROM orders ORDER BY id'),
    ('Order line identities', 'Return id, order_id and product_id for every order line, ordered by id.', 'SELECT id,order_id,product_id FROM order_items ORDER BY id'),
    ('Order line quantities and prices', 'Return id, quantity and unit_price for every order line, ordered by id.', 'SELECT id,quantity,unit_price FROM order_items ORDER BY id'),
])

lesson(10100, 'Easy', 'ORDER BY', 'Use every requested tie-breaker. Sorting one column alone may fail on tied hidden rows.', [
    ('Alphabetical customer list', 'Return id and name for all customers, ordered by name ascending then id.', 'SELECT id,name FROM customers ORDER BY name,id'),
    ('Cities before names', 'Return id, city and name for all customers, ordered by city with NULL first, then name, then id.', 'SELECT id,city,name FROM customers ORDER BY city,name,id'),
    ('Category price comparison', 'Return id, category and price for products, ordered by category then price descending then id.', 'SELECT id,category,price FROM products ORDER BY category,price DESC,id'),
    ('Order status review', 'Return id, status and total for orders, ordered by status then total descending then id.', 'SELECT id,status,total FROM orders ORDER BY status,total DESC,id'),
    ('Customer order timeline', 'Return id, customer_id and order_date for orders, ordered by customer_id then order_date then id.', 'SELECT id,customer_id,order_date FROM orders ORDER BY customer_id,order_date,id'),
    ('Quantity-first packing list', 'Return id, quantity and unit_price for order lines, ordered by quantity descending then unit_price descending then id.', 'SELECT id,quantity,unit_price FROM order_items ORDER BY quantity DESC,unit_price DESC,id'),
    ('Email delivery order', 'Return id and email for customers, ordered by email with NULL first then id.', 'SELECT id,email FROM customers ORDER BY email,id'),
])

lesson(10200, 'Easy', 'LIMIT,ORDER BY', 'Sort deterministically before applying LIMIT or OFFSET; return fewer rows when the dataset is smaller.', [
    ('Second page of customers', 'Return id and name for the third and fourth customers in ascending id order.', 'SELECT id,name FROM customers ORDER BY id LIMIT 2 OFFSET 2'),
    ('Two cheapest shelf prices', 'Return id, name and price for the two cheapest products, breaking price ties by id.', 'SELECT id,name,price FROM products ORDER BY price,id LIMIT 2'),
    ('Earliest three orders', 'Return id and order_date for the earliest three orders, breaking date ties by id.', 'SELECT id,order_date FROM orders ORDER BY order_date,id LIMIT 3'),
    ('Most expensive single line', 'Return id and unit_price for one order line with the greatest unit_price; choose the smallest id on ties.', 'SELECT id,unit_price FROM order_items ORDER BY unit_price DESC,id LIMIT 1'),
    ('Two largest quantities', 'Return id and quantity for the two order lines with greatest quantity, breaking ties by id.', 'SELECT id,quantity FROM order_items ORDER BY quantity DESC,id LIMIT 2'),
    ('Alphabetical customer page', 'Return id and name for the first three customers alphabetically by name, breaking ties by id.', 'SELECT id,name FROM customers ORDER BY name,id LIMIT 3'),
    ('Second-highest order row', 'Return id and total for the second order in descending total order, breaking ties by ascending id. This is a row position, not the second distinct total.', 'SELECT id,total FROM orders ORDER BY total DESC,id LIMIT 1 OFFSET 1'),
])

lesson(10300, 'Easy', 'DISTINCT', 'DISTINCT removes duplicate projected rows; apply the requested final sorting after deduplication.', [
    ('Order status vocabulary', 'Return distinct status values from orders, in ascending order.', 'SELECT DISTINCT status FROM orders ORDER BY status'),
    ('Customers appearing in orders', 'Return distinct customer_id values from orders, in ascending order.', 'SELECT DISTINCT customer_id FROM orders ORDER BY customer_id'),
    ('Referenced product identifiers', 'Return distinct product_id values from order_items, in ascending order.', 'SELECT DISTINCT product_id FROM order_items ORDER BY product_id'),
    ('Observed line prices', 'Return distinct unit_price values from order_items, in ascending order.', 'SELECT DISTINCT unit_price FROM order_items ORDER BY unit_price'),
    ('Observed purchase quantities', 'Return distinct quantity values from order_items, in ascending order.', 'SELECT DISTINCT quantity FROM order_items ORDER BY quantity'),
    ('Category and price combinations', 'Return distinct category and price pairs from products, ordered by category then price.', 'SELECT DISTINCT category,price FROM products ORDER BY category,price'),
    ('Days with order activity', 'Return distinct order_date values, in ascending order.', 'SELECT DISTINCT order_date FROM orders ORDER BY order_date'),
])

lesson(10400, 'Easy', 'BETWEEN,WHERE', 'BETWEEN includes both endpoints. ISO date strings can be compared in chronological order.', [
    ('Mid-value order range', 'Return id and total for orders with total between 80 and 200 inclusive, ordered by id.', 'SELECT id,total FROM orders WHERE total BETWEEN 80 AND 200 ORDER BY id'),
    ('Budget shelf range', 'Return id and name for products priced between 4 and 40 inclusive, ordered by id.', 'SELECT id,name FROM products WHERE price BETWEEN 4 AND 40 ORDER BY id'),
    ('First two calendar months', 'Return id and order_date for orders dated from 2025-01-01 through 2025-02-28 inclusive, ordered by id.', "SELECT id,order_date FROM orders WHERE order_date BETWEEN '2025-01-01' AND '2025-02-28' ORDER BY id"),
    ('One-or-two-item lines', 'Return id and quantity for lines with quantity between 1 and 2 inclusive, ordered by id.', 'SELECT id,quantity FROM order_items WHERE quantity BETWEEN 1 AND 2 ORDER BY id'),
    ('Line price interval', 'Return id, product_id and unit_price for lines priced between 10 and 80 inclusive, ordered by id.', 'SELECT id,product_id,unit_price FROM order_items WHERE unit_price BETWEEN 10 AND 80 ORDER BY id'),
    ('Customer identifier interval', 'Return id and email for customers with id between 2 and 4 inclusive, ordered by id.', 'SELECT id,email FROM customers WHERE id BETWEEN 2 AND 4 ORDER BY id'),
    ('Order audit interval', 'Return id and status for orders with id between 3 and 6 inclusive, ordered by id.', 'SELECT id,status FROM orders WHERE id BETWEEN 3 AND 6 ORDER BY id'),
])

lesson(10500, 'Easy', 'IN,WHERE', 'Use membership testing for the specified set; NULL does not match a normal IN list.', [
    ('Actionable order statuses', 'Return id and status for completed or pending orders, ordered by id.', "SELECT id,status FROM orders WHERE status IN ('completed','pending') ORDER BY id"),
    ('Pune and Mumbai contacts', 'Return id and email for customers in Pune or Mumbai, ordered by id.', "SELECT id,email FROM customers WHERE city IN ('Pune','Mumbai') ORDER BY id"),
    ('Selected product cards', 'Return id, name and price for products with id in 1, 3 or 5, ordered by id.', 'SELECT id,name,price FROM products WHERE id IN (1,3,5) ORDER BY id'),
    ('Selected product lines', 'Return id, product_id and quantity for lines whose product_id is 1 or 4, ordered by id.', 'SELECT id,product_id,quantity FROM order_items WHERE product_id IN (1,4) ORDER BY id'),
    ('Selected customer cities', 'Return id, name and city for customers with id 1 or 4, ordered by id.', 'SELECT id,name,city FROM customers WHERE id IN (1,4) ORDER BY id'),
    ('Orders from selected accounts', 'Return id, customer_id and total for orders placed by customer 1 or 3, ordered by id.', 'SELECT id,customer_id,total FROM orders WHERE customer_id IN (1,3) ORDER BY id'),
    ('Specific shelf price points', 'Return id, name and price for products priced at 4, 12 or 80, ordered by id.', 'SELECT id,name,price FROM products WHERE price IN (4,12,80) ORDER BY id'),
])

lesson(10600, 'Easy', 'LIKE,WHERE', 'Percent matches any number of characters; underscore matches one character. NULL never matches LIKE.', [
    ('Names containing a space', 'Return id and name for customers whose name contains a space, ordered by id.', "SELECT id,name FROM customers WHERE name LIKE '% %' ORDER BY id"),
    ('Example-domain contacts', 'Return id and email for emails ending in @example.test, ordered by id.', "SELECT id,email FROM customers WHERE email LIKE '%@example.test' ORDER BY id"),
    ('Product names containing o', 'Return id and name for product names containing the lowercase character o, ordered by id.', "SELECT id,name FROM products WHERE name LIKE '%o%' ORDER BY id"),
    ('Categories starting with T', 'Return id and category for products whose category begins with T, ordered by id.', "SELECT id,category FROM products WHERE category LIKE 'T%' ORDER BY id"),
    ('Order statuses ending in ed', 'Return id and status for statuses ending in ed, ordered by id.', "SELECT id,status FROM orders WHERE status LIKE '%ed' ORDER BY id"),
    ('Product second-letter pattern', 'Return id and name for product names whose second character is a, ordered by id.', "SELECT id,name FROM products WHERE name LIKE '_a%' ORDER BY id"),
    ('Customer names beginning with M', 'Return id, name and city for customers whose name begins with M, ordered by id.', "SELECT id,name,city FROM customers WHERE name LIKE 'M%' ORDER BY id"),
])

lesson(10700, 'Easy', 'AND,WHERE', 'Every AND condition must be true. Keep NULL checks explicit instead of comparing NULL with equals.', [
    ('Large completed baskets', 'Return id and total for completed orders with total at least 80, ordered by id.', "SELECT id,total FROM orders WHERE status='completed' AND total>=80 ORDER BY id"),
    ('Affordable technology', 'Return id and name for Tech products priced below 100, ordered by id.', "SELECT id,name FROM products WHERE category='Tech' AND price<100 ORDER BY id"),
    ('Email-ready Pune customers', 'Return id and email for Pune customers with a non-NULL email, ordered by id.', "SELECT id,email FROM customers WHERE city='Pune' AND email IS NOT NULL ORDER BY id"),
    ('Low-price positive-quantity lines', 'Return id, quantity and unit_price for lines with quantity at least 1 and unit_price below 20, ordered by id.', 'SELECT id,quantity,unit_price FROM order_items WHERE quantity>=1 AND unit_price<20 ORDER BY id'),
    ('Positive later orders', 'Return id, order_date and total for orders dated on or after 2025-02-01 with positive total, ordered by id.', "SELECT id,order_date,total FROM orders WHERE order_date>='2025-02-01' AND total>0 ORDER BY id"),
    ('Non-Tech products with a price', 'Return id, category and price for non-Tech products with price greater than zero, ordered by id.', "SELECT id,category,price FROM products WHERE category<>'Tech' AND price>0 ORDER BY id"),
    ('Known-city accounts after two', 'Return id, name and city for customers with id greater than 2 and a non-NULL city, ordered by id.', 'SELECT id,name,city FROM customers WHERE id>2 AND city IS NOT NULL ORDER BY id'),
])

lesson(10800, 'Medium', 'NULL,COALESCE,LEFT JOIN', 'Start from the entity that must be retained, use LEFT JOIN, and replace missing aggregate values only at the end.', [
    ('Order counts beside contact addresses', 'Return every customer id, email (use missing when NULL) and order_count including zero, ordered by customer id.', "SELECT c.id,COALESCE(c.email,'missing') AS email,COUNT(o.id) AS order_count FROM customers c LEFT JOIN orders o ON o.customer_id=c.id GROUP BY c.id,c.email ORDER BY c.id"),
    ('Completed spend for every city label', 'Return every customer id, city (use Unknown when NULL) and completed_total (use 0 when absent), ordered by id.', "SELECT c.id,COALESCE(c.city,'Unknown') AS city,COALESCE(SUM(o.total),0) AS completed_total FROM customers c LEFT JOIN orders o ON o.customer_id=c.id AND o.status='completed' GROUP BY c.id,c.city ORDER BY c.id"),
    ('Latest basket including inactive accounts', 'Return every customer id and largest_order, using 0 for customers without orders, ordered by id.', 'SELECT c.id,COALESCE(MAX(o.total),0) AS largest_order FROM customers c LEFT JOIN orders o ON o.customer_id=c.id GROUP BY c.id ORDER BY c.id'),
    ('Earliest order date or no order', 'Return every customer id and first_order, using No order when there is no order date, ordered by id.', "SELECT c.id,COALESCE(MIN(o.order_date),'No order') AS first_order FROM customers c LEFT JOIN orders o ON o.customer_id=c.id GROUP BY c.id ORDER BY c.id"),
    ('Every product with its ordered quantity', 'Return every product id, name and units ordered across all statuses, using 0 for no lines, ordered by product id.', 'SELECT p.id,p.name,COALESCE(SUM(i.quantity),0) AS units FROM products p LEFT JOIN order_items i ON i.product_id=p.id GROUP BY p.id,p.name ORDER BY p.id'),
    ('Every basket with its line quantity', 'Return every order id, status and total_units, using 0 when no lines exist, ordered by order id.', 'SELECT o.id,o.status,COALESCE(SUM(i.quantity),0) AS total_units FROM orders o LEFT JOIN order_items i ON i.order_id=o.id GROUP BY o.id,o.status ORDER BY o.id'),
    ('Average completed basket including non-buyers', 'Return every customer id and average_completed, rounded to two decimals and using 0 if no completed orders exist, ordered by id.', "SELECT c.id,COALESCE(ROUND(AVG(o.total),2),0) AS average_completed FROM customers c LEFT JOIN orders o ON o.customer_id=c.id AND o.status='completed' GROUP BY c.id ORDER BY c.id"),
])

lesson(10900, 'Medium', 'GROUP BY,COUNT,SUM,AVG,MIN,MAX,ROUND', 'Group by the requested key. COUNT counts rows; round only the average, and keep SUM/MIN/MAX unrounded.', [
    ('Basket summary by customer', 'For each customer_id with orders return customer_id, n, total_value, avg_value rounded to two decimals, min_value and max_value, ordered by customer_id.', 'SELECT customer_id,COUNT(*) AS n,SUM(total) AS total_value,ROUND(AVG(total),2) AS avg_value,MIN(total) AS min_value,MAX(total) AS max_value FROM orders GROUP BY customer_id ORDER BY customer_id'),
    ('Basket summary by status', 'For each status return status, n, total_value, avg_value rounded to two decimals, min_value and max_value, ordered by status.', 'SELECT status,COUNT(*) AS n,SUM(total) AS total_value,ROUND(AVG(total),2) AS avg_value,MIN(total) AS min_value,MAX(total) AS max_value FROM orders GROUP BY status ORDER BY status'),
    ('Basket summary by day', 'For each order_date return order_date, n, total_value, avg_value rounded to two decimals, min_value and max_value, ordered by order_date.', 'SELECT order_date,COUNT(*) AS n,SUM(total) AS total_value,ROUND(AVG(total),2) AS avg_value,MIN(total) AS min_value,MAX(total) AS max_value FROM orders GROUP BY order_date ORDER BY order_date'),
    ('Price summary by category', 'For each category return category, n, total_price, avg_price rounded to two decimals, min_price and max_price, ordered by category.', 'SELECT category,COUNT(*) AS n,SUM(price) AS total_price,ROUND(AVG(price),2) AS avg_price,MIN(price) AS min_price,MAX(price) AS max_price FROM products GROUP BY category ORDER BY category'),
    ('Quantity summary by basket', 'For each order_id represented by lines return order_id, n, total_units, avg_units rounded to two decimals, min_units and max_units, ordered by order_id.', 'SELECT order_id,COUNT(*) AS n,SUM(quantity) AS total_units,ROUND(AVG(quantity),2) AS avg_units,MIN(quantity) AS min_units,MAX(quantity) AS max_units FROM order_items GROUP BY order_id ORDER BY order_id'),
    ('Quantity summary by product', 'For each product_id represented by lines return product_id, n, total_units, avg_units rounded to two decimals, min_units and max_units, ordered by product_id.', 'SELECT product_id,COUNT(*) AS n,SUM(quantity) AS total_units,ROUND(AVG(quantity),2) AS avg_units,MIN(quantity) AS min_units,MAX(quantity) AS max_units FROM order_items GROUP BY product_id ORDER BY product_id'),
    ('Line-price summary by product', 'For each product_id represented by lines return product_id, n, total_prices, avg_price rounded to two decimals, min_price and max_price, ordered by product_id.', 'SELECT product_id,COUNT(*) AS n,SUM(unit_price) AS total_prices,ROUND(AVG(unit_price),2) AS avg_price,MIN(unit_price) AS min_price,MAX(unit_price) AS max_price FROM order_items GROUP BY product_id ORDER BY product_id'),
])

lesson(11000, 'Medium', 'HAVING,GROUP BY', 'WHERE filters rows before aggregation; HAVING filters the resulting groups.', [
    ('Customers with positive basket totals', 'Return customer_id and total_value for customers whose summed all-status total is greater than 100, ordered by customer_id.', 'SELECT customer_id,SUM(total) AS total_value FROM orders GROUP BY customer_id HAVING SUM(total)>100 ORDER BY customer_id'),
    ('Statuses with several orders', 'Return status and n for statuses appearing at least twice, ordered by status.', 'SELECT status,COUNT(*) AS n FROM orders GROUP BY status HAVING COUNT(*)>=2 ORDER BY status'),
    ('Categories with several price points', 'Return category and price_points for categories containing at least two distinct prices, ordered by category.', 'SELECT category,COUNT(DISTINCT price) AS price_points FROM products GROUP BY category HAVING COUNT(DISTINCT price)>=2 ORDER BY category'),
    ('Products ordered more than twice in quantity', 'Return product_id and units for products with summed quantity greater than 2, ordered by product_id.', 'SELECT product_id,SUM(quantity) AS units FROM order_items GROUP BY product_id HAVING SUM(quantity)>2 ORDER BY product_id'),
    ('Busy order dates', 'Return order_date and n for dates with at least two orders, ordered by order_date.', 'SELECT order_date,COUNT(*) AS n FROM orders GROUP BY order_date HAVING COUNT(*)>=2 ORDER BY order_date'),
    ('Low-average product categories', 'Return category and avg_price rounded to two decimals for categories whose unrounded average price is at most 40, ordered by category.', 'SELECT category,ROUND(AVG(price),2) AS avg_price FROM products GROUP BY category HAVING AVG(price)<=40 ORDER BY category'),
    ('Customer timelines spanning days', 'Return customer_id, first_date and last_date for customers whose earliest and latest order dates differ, ordered by customer_id.', 'SELECT customer_id,MIN(order_date) AS first_date,MAX(order_date) AS last_date FROM orders GROUP BY customer_id HAVING MIN(order_date)<>MAX(order_date) ORDER BY customer_id'),
])

lesson(11100, 'Medium', 'JOIN,Multiple joins', 'Follow the foreign-key path. Qualify identifiers to avoid confusing the different id columns.', [
    ('Customer names on every line', 'Return line id, customer name and quantity for every order line, ordered by line id.', 'SELECT i.id,c.name,i.quantity FROM order_items i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id ORDER BY i.id'),
    ('Product names beside basket status', 'Return line id, product name and order status for every line, ordered by line id.', 'SELECT i.id,p.name,o.status FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id ORDER BY i.id'),
    ('Full receipt descriptions', 'Return line id, customer name, product name and quantity for every line, ordered by line id.', 'SELECT i.id,c.name,p.name,i.quantity FROM order_items i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id JOIN products p ON p.id=i.product_id ORDER BY i.id'),
    ('Completed deliveries by city', 'Return line id, customer city and product name for completed orders, ordered by line id.', "SELECT i.id,c.city,p.name FROM order_items i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id JOIN products p ON p.id=i.product_id WHERE o.status='completed' ORDER BY i.id"),
    ('Technology line extensions', 'Return line id, customer name and line_total (quantity times unit_price) for Tech product lines across all statuses, ordered by line id.', "SELECT i.id,c.name,i.quantity*i.unit_price AS line_total FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id WHERE p.category='Tech' ORDER BY i.id"),
    ('Office purchases in Pune', 'Return line id, customer id and product name for Office product lines placed by Pune customers, ordered by line id.', "SELECT i.id,c.id AS customer_id,p.name FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id WHERE p.category='Office' AND c.city='Pune' ORDER BY i.id"),
    ('Customer category units', 'Return customer id, product category and summed units across all statuses, ordered by customer id then category.', 'SELECT c.id,p.category,SUM(i.quantity) AS units FROM customers c JOIN orders o ON o.customer_id=c.id JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id GROUP BY c.id,p.category ORDER BY c.id,p.category'),
])

lesson(11200, 'Medium', 'EXISTS,Correlated subqueries,Subqueries', 'EXISTS checks whether at least one related row satisfies the condition; it does not multiply the outer rows.', [
    ('Email-ready accounts with pending baskets', 'Return customer id and email for customers with a non-NULL email and at least one pending order, ordered by id.', "SELECT c.id,c.email FROM customers c WHERE c.email IS NOT NULL AND EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status='pending') ORDER BY c.id"),
    ('Accounts with a cancelled basket', 'Return customer id and name for customers having at least one cancelled order, ordered by id.', "SELECT c.id,c.name FROM customers c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status='cancelled') ORDER BY c.id"),
    ('Products with a multi-unit line', 'Return product id and name for products appearing on any line with quantity greater than 1, ordered by id.', 'SELECT p.id,p.name FROM products p WHERE EXISTS (SELECT 1 FROM order_items i WHERE i.product_id=p.id AND i.quantity>1) ORDER BY p.id'),
    ('Baskets containing technology', 'Return order id and total for orders containing at least one Tech product line, ordered by id.', "SELECT o.id,o.total FROM orders o WHERE EXISTS (SELECT 1 FROM order_items i JOIN products p ON p.id=i.product_id WHERE i.order_id=o.id AND p.category='Tech') ORDER BY o.id"),
    ('Products sold on a completed basket', 'Return product id and name for products appearing on a completed order, ordered by id.', "SELECT p.id,p.name FROM products p WHERE EXISTS (SELECT 1 FROM order_items i JOIN orders o ON o.id=i.order_id WHERE i.product_id=p.id AND o.status='completed') ORDER BY p.id"),
    ('Accounts ordering an Office product', 'Return customer id and name for customers whose orders contain at least one Office product, regardless of status, ordered by id.', "SELECT c.id,c.name FROM customers c WHERE EXISTS (SELECT 1 FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE o.customer_id=c.id AND p.category='Office') ORDER BY c.id"),
    ('Categories with a cheaper peer', 'Return product id and price when another product in the same category is strictly cheaper, ordered by product id.', 'SELECT p.id,p.price FROM products p WHERE EXISTS (SELECT 1 FROM products other WHERE other.category=p.category AND other.price<p.price) ORDER BY p.id'),
])

lesson(11300, 'Medium', 'NOT EXISTS,Correlated subqueries,Subqueries', 'NOT EXISTS is an anti-join: retain an outer row only when no related match exists.', [
    ('Email-ready accounts without completed baskets', 'Return customer id and email for customers with a non-NULL email and no completed orders, ordered by id.', "SELECT c.id,c.email FROM customers c WHERE c.email IS NOT NULL AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status='completed') ORDER BY c.id"),
    ('Accounts without pending baskets', 'Return customer id and name for customers having no pending orders, ordered by id.', "SELECT c.id,c.name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status='pending') ORDER BY c.id"),
    ('Products never ordered in quantity', 'Return product id and name for products with no line whose quantity exceeds 1, ordered by id.', 'SELECT p.id,p.name FROM products p WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.product_id=p.id AND i.quantity>1) ORDER BY p.id'),
    ('Baskets without technology', 'Return order id and total for orders containing no Tech product lines, including baskets without lines, ordered by id.', "SELECT o.id,o.total FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i JOIN products p ON p.id=i.product_id WHERE i.order_id=o.id AND p.category='Tech') ORDER BY o.id"),
    ('Products absent from completed baskets', 'Return product id and name for products having no line on a completed order, ordered by id.', "SELECT p.id,p.name FROM products p WHERE NOT EXISTS (SELECT 1 FROM order_items i JOIN orders o ON o.id=i.order_id WHERE i.product_id=p.id AND o.status='completed') ORDER BY p.id"),
    ('Accounts without Office purchases', 'Return customer id and name for customers who have never ordered an Office product across any status, ordered by id.', "SELECT c.id,c.name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.id=i.product_id WHERE o.customer_id=c.id AND p.category='Office') ORDER BY c.id"),
    ('Baskets without positive-quantity lines', 'Return order id and status for orders with no line of positive quantity, including orders without lines, ordered by id.', 'SELECT o.id,o.status FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id=o.id AND i.quantity>0) ORDER BY o.id'),
])

lesson(11400, 'Medium', 'NULLIF,Subqueries,Expressions,ROUND', 'Divide using a real-valued numerator. NULLIF converts a zero denominator to NULL; do not substitute an invented percentage.', [
    ('Each product share of shelf prices', 'Return product id and percentage of the sum of all product prices, rounded to two decimals. Return NULL if the denominator is zero. Order by id.', 'SELECT id,ROUND(100.0*price/NULLIF((SELECT SUM(price) FROM products),0),2) AS percentage FROM products ORDER BY id'),
    ('Each basket share of revenue', 'Return order id and percentage of all-status order totals, rounded to two decimals; use NULL for a zero denominator. Order by id.', 'SELECT id,ROUND(100.0*total/NULLIF((SELECT SUM(total) FROM orders),0),2) AS percentage FROM orders ORDER BY id'),
    ('Each line share of units', 'Return line id and percentage of summed quantity across all lines, rounded to two decimals; use NULL for a zero denominator. Order by id.', 'SELECT id,ROUND(100.0*quantity/NULLIF((SELECT SUM(quantity) FROM order_items),0),2) AS percentage FROM order_items ORDER BY id'),
    ('Each line share of extended value', 'Return line id and percentage of summed quantity times unit_price across all lines, rounded to two decimals; use NULL for a zero denominator. Order by id.', 'SELECT id,ROUND(100.0*quantity*unit_price/NULLIF((SELECT SUM(quantity*unit_price) FROM order_items),0),2) AS percentage FROM order_items ORDER BY id'),
    ('Price relative to the catalog average', 'Return product id and price_to_average (price divided by the average product price), rounded to two decimals. Use NULL for a zero average. Order by id.', 'SELECT id,ROUND(1.0*price/NULLIF((SELECT AVG(price) FROM products),0),2) AS price_to_average FROM products ORDER BY id'),
    ('Baskets compared with pending value', 'Return order id and total_to_pending, dividing each total by the summed total of pending orders and rounding to two decimals. Use NULL if pending value is zero or absent. Order by id.', "SELECT id,ROUND(1.0*total/NULLIF((SELECT SUM(total) FROM orders WHERE status='pending'),0),2) AS total_to_pending FROM orders ORDER BY id"),
    ('Share within each product category', 'Return product id and percentage of total shelf price within its category, rounded to two decimals. Use NULL for a zero category total. Order by product id.', 'SELECT p.id,ROUND(100.0*p.price/NULLIF((SELECT SUM(other.price) FROM products other WHERE other.category=p.category),0),2) AS percentage FROM products p ORDER BY p.id'),
])

lesson(11500, 'Easy', 'CASE,Expressions', 'CASE evaluates conditions in order. Name the output as requested and include an explicit ELSE branch.', [
    ('Catalog price bands', 'Return id and price_band: Budget for price below 25, Standard for price from 25 through 99, otherwise Premium. Order by id.', "SELECT id,CASE WHEN price<25 THEN 'Budget' WHEN price<100 THEN 'Standard' ELSE 'Premium' END AS price_band FROM products ORDER BY id"),
    ('Customer contact readiness', 'Return id and contact_state: Missing if email is NULL, otherwise Ready. Order by id.', "SELECT id,CASE WHEN email IS NULL THEN 'Missing' ELSE 'Ready' END AS contact_state FROM customers ORDER BY id"),
    ('Customer city availability', 'Return id and city_state: Unknown if city is NULL, otherwise Known. Order by id.', "SELECT id,CASE WHEN city IS NULL THEN 'Unknown' ELSE 'Known' END AS city_state FROM customers ORDER BY id"),
    ('Basket size labels', 'Return id and basket_size: Empty for total 0, Small for a positive total below 100, otherwise Large. Order by id.', "SELECT id,CASE WHEN total=0 THEN 'Empty' WHEN total<100 THEN 'Small' ELSE 'Large' END AS basket_size FROM orders ORDER BY id"),
    ('Line quantity labels', 'Return id and quantity_label: Zero for quantity 0, Single for quantity 1, otherwise Multiple. Order by id.', "SELECT id,CASE WHEN quantity=0 THEN 'Zero' WHEN quantity=1 THEN 'Single' ELSE 'Multiple' END AS quantity_label FROM order_items ORDER BY id"),
    ('Order completion flags', 'Return id and completed_flag equal to 1 for completed orders and 0 otherwise, ordered by id.', "SELECT id,CASE WHEN status='completed' THEN 1 ELSE 0 END AS completed_flag FROM orders ORDER BY id"),
    ('Product department flags', 'Return id and is_tech equal to 1 for category Tech and 0 otherwise, ordered by id.', "SELECT id,CASE WHEN category='Tech' THEN 1 ELSE 0 END AS is_tech FROM products ORDER BY id"),
])

lesson(11600, 'Medium', 'UNION', 'UNION removes duplicates across branches; UNION ALL preserves them. Apply the final ORDER BY to the combined result.', [
    ('Customers in Pune or on completed orders', 'Use UNION to return distinct customer id values for Pune customers or customers with completed orders, ordered by id.', "SELECT id FROM customers WHERE city='Pune' UNION SELECT customer_id AS id FROM orders WHERE status='completed' ORDER BY id"),
    ('Customers in Delhi or on pending orders', 'Use UNION to return distinct customer id values for Delhi customers or customers with pending orders, ordered by id.', "SELECT id FROM customers WHERE city='Delhi' UNION SELECT customer_id AS id FROM orders WHERE status='pending' ORDER BY id"),
    ('Products in Office or on expensive lines', 'Use UNION to return distinct product id values for Office products or products appearing on lines whose unit_price is at least 80, ordered by id.', "SELECT id FROM products WHERE category='Office' UNION SELECT product_id AS id FROM order_items WHERE unit_price>=80 ORDER BY id"),
    ('Completed and pending customer occurrences', 'Use UNION ALL to return customer_id as id for each completed order followed by customer_id as id for each pending order. Preserve repeated ids and sort the combined result by id.', "SELECT customer_id AS id FROM orders WHERE status='completed' UNION ALL SELECT customer_id AS id FROM orders WHERE status='pending' ORDER BY id"),
    ('Low-quantity and high-price product occurrences', 'Use UNION ALL to return product_id as id from lines with quantity at most 1 and from lines with unit_price at least 40. A line meeting both conditions contributes twice. Sort by id.', 'SELECT product_id AS id FROM order_items WHERE quantity<=1 UNION ALL SELECT product_id AS id FROM order_items WHERE unit_price>=40 ORDER BY id'),
    ('Pune and missing-email account occurrences', 'Use UNION ALL to return customer ids from Pune and customer ids with missing email. Keep duplicates and sort by id.', "SELECT id FROM customers WHERE city='Pune' UNION ALL SELECT id FROM customers WHERE email IS NULL ORDER BY id"),
    ('Cheap and Office shelf occurrences', 'Use UNION ALL to return product ids priced below 50 and product ids in Office. Keep ids that meet both rules twice and sort by id.', "SELECT id FROM products WHERE price<50 UNION ALL SELECT id FROM products WHERE category='Office' ORDER BY id"),
])
