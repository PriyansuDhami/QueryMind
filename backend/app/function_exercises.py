"""Seven fixed, contextual exercises for each supported function lesson.

These are deterministic authored tasks, not randomly generated daily questions.
Each family owns a fixed ID block; context identifiers must never be renumbered.
"""

FUNCTION_QUESTIONS = []


def add(identifier, title, task, topics, sql, hint, difficulty='Easy'):
    FUNCTION_QUESTIONS.append(dict(id=identifier, title=title, description=task,
        difficulty=difficulty, topics=topics, solution=sql, hint=hint,
        explanation=task + ' ' + hint, ordered=True))


TEXT_CONTEXTS = [
    (0, 'customer names', 'customers', 'name', 'Customer: ', ' ', '_'),
    (1, 'customer emails', 'customers', 'email', 'Email: ', '@', ' [at] '),
    (2, 'customer cities', 'customers', 'city', 'City: ', 'u', 'U'),
    (3, 'product names', 'products', 'name', 'Product: ', 'o', '0'),
    (4, 'product categories', 'products', 'category', 'Category: ', 'Office', 'Work'),
    (5, 'order statuses', 'orders', 'status', 'Status: ', 'completed', 'done'),
    (6, 'order date text', 'orders', 'order_date', 'Date: ', '-', '/'),
]

TEXT_LESSONS = [
    (20000, 'LOWER', 'Normalize case', 'LOWER({value})', 'normalized_text', 'convert the value to lowercase; retain NULL', 'LOWER changes letter case without replacing a missing value.'),
    (20100, 'UPPER', 'Uppercase labels', 'UPPER({value})', 'uppercase_text', 'convert the value to uppercase; retain NULL', 'UPPER changes letter case; it does not remove spaces.'),
    (20200, 'LENGTH', 'Byte counts', 'LENGTH({value})', 'byte_count', 'count the UTF-8 bytes in the value, including spaces; retain NULL', 'MySQL LENGTH counts bytes. It can differ from CHAR_LENGTH for non-ASCII text.'),
    (20300, 'CHAR_LENGTH', 'Character counts', 'CHAR_LENGTH({value})', 'character_count', 'count characters in the value, including spaces; retain NULL', 'CHAR_LENGTH counts characters rather than UTF-8 bytes.'),
    (20400, 'SUBSTRING', 'Three-character previews', 'SUBSTRING({value},1,3)', 'preview', 'take the first three characters, or the entire value if shorter; retain NULL', 'SUBSTRING positions start at 1.'),
    (20500, 'TRIM', 'Remove surrounding padding', "TRIM(CONCAT('  ',COALESCE({value},''),'  '))", 'cleaned_text', 'treat NULL as an empty string, add two spaces on both sides, then remove surrounding spaces', 'TRIM removes leading and trailing spaces; COALESCE handles missing source text.'),
    (20600, 'LTRIM', 'Remove leading padding', "LTRIM(CONCAT('  ',COALESCE({value},'')))", 'cleaned_text', 'treat NULL as an empty string, prepend two spaces, then remove leading spaces', 'LTRIM removes leading spaces while preserving spaces inside the text.'),
    (20700, 'RTRIM', 'Remove trailing padding', "RTRIM(CONCAT(COALESCE({value},''),'  '))", 'cleaned_text', 'treat NULL as an empty string, append two spaces, then remove trailing spaces', 'RTRIM removes trailing spaces without removing leading or internal spaces.'),
]

for start, function, prefix, template, column, operation, hint in TEXT_LESSONS:
    for offset, context, table, value, label, old, new in TEXT_CONTEXTS:
        expression = template.format(value=value)
        add(start + offset, f'{prefix}: {context}',
            f'From {table}, return id and {column} for every row: {operation} from {value}. Order by id.',
            ['String functions', function], f'SELECT id,{expression} AS {column} FROM {table} ORDER BY id', hint)

for offset, context, table, value, label, old, new in TEXT_CONTEXTS:
    add(20800 + offset, f'Replace display tokens: {context}',
        f"Return id and display_text from {table}, replacing every occurrence of {old!r} in {value} with {new!r}. Retain NULL. Order by id.",
        ['String functions', 'REPLACE'], f"SELECT id,REPLACE({value},'{old}','{new}') AS display_text FROM {table} ORDER BY id",
        'REPLACE substitutes every matching substring; it is not a pattern-matching filter.')
    add(20900 + offset, f'Build display labels: {context}',
        f"Return id and display_label from {table}. Prefix {value} with {label!r}; use Unknown for NULL source values. Order by id.",
        ['String functions', 'CONCAT'], f"SELECT id,CONCAT('{label}',COALESCE({value},'Unknown')) AS display_label FROM {table} ORDER BY id",
        'Use COALESCE before CONCAT so missing text does not turn the whole label into NULL.')


NUMERIC_CONTEXTS = [
    (0, 'catalog prices', 'products', 'price', 'price'),
    (1, 'basket totals', 'orders', 'total', 'total'),
    (2, 'line unit prices', 'order_items', 'unit_price', 'unit_price'),
    (3, 'line quantities', 'order_items', 'quantity', 'quantity'),
    (4, 'line extensions', 'order_items', 'quantity*unit_price', 'quantity multiplied by unit_price'),
    (5, 'catalog price differences', 'products', 'price-50', 'price minus 50'),
    (6, 'basket balance differences', 'orders', 'total-100', 'total minus 100'),
]

NUMERIC_LESSONS = [
    (22000, 'ABS', 'Absolute values', 'ABS({value})', 'absolute_value', 'the absolute value', 'ABS measures magnitude without a negative sign.'),
    (22100, 'ROUND', 'Round one-third values', 'ROUND(({value})/3.0,2)', 'rounded_third', 'one third of the value, rounded to two decimal places', 'Divide using 3.0 before rounding; do not round the source value first.'),
    (22200, 'CEIL', 'Round thirds upward', 'CEIL(({value})/3.0)', 'ceiling_third', 'one third of the value, rounded toward positive infinity', 'CEIL moves toward positive infinity, including for negative inputs.'),
    (22300, 'FLOOR', 'Round thirds downward', 'FLOOR(({value})/3.0)', 'floor_third', 'one third of the value, rounded toward negative infinity', 'FLOOR differs from truncating toward zero for negative inputs.'),
    (22400, 'MOD', 'Whole-number remainders', 'MOD(({value}),3)', 'remainder', 'the remainder after division by 3; the supplied practice values are whole numbers', 'MOD gives a remainder, not the quotient.'),
    (22500, 'POWER', 'Square numeric values', 'POWER(({value}),2)', 'squared_value', 'the square of the value', 'POWER(value, 2) squares positive, negative and zero values.'),
    (22600, 'SQRT', 'Square roots of magnitudes', 'ROUND(SQRT(ABS({value})),2)', 'root_magnitude', 'the square root of its absolute value, rounded to two decimal places', 'Take ABS before SQRT so negative source values still have a real root magnitude.'),
    (22700, 'GREATEST', 'Choose a lower display bound', 'GREATEST(({value}),50)', 'bounded_value', 'the larger of the value and 50', 'GREATEST selects a value; it does not aggregate different rows.'),
    (22800, 'LEAST', 'Choose an upper display bound', 'LEAST(({value}),50)', 'bounded_value', 'the smaller of the value and 50', 'LEAST compares arguments within the current row.'),
]

for start, function, prefix, template, column, operation, hint in NUMERIC_LESSONS:
    for offset, context, table, value, definition in NUMERIC_CONTEXTS:
        expression = template.format(value=value)
        add(start + offset, f'{prefix}: {context}',
            f'For every row of {table}, let the value be {definition}. Return id and {column}, calculated as {operation}. Order by id.',
            ['Numeric functions', function, 'Expressions'], f'SELECT id,{expression} AS {column} FROM {table} ORDER BY id', hint)


DATE_LESSONS = [
    (24000, 'YEAR', 'calendar year', 'YEAR({value})', 'year_part'),
    (24100, 'MONTH', 'month number from 1 through 12', 'MONTH({value})', 'month_part'),
    (24200, 'DAY', 'day-of-month number', 'DAY({value})', 'day_part'),
    (24300, 'DATE_FORMAT', 'YYYY-MM calendar label', "DATE_FORMAT({value},'%Y-%m')", 'month_label'),
]

for start, function, meaning, template, alias in DATE_LESSONS:
    field = template.format(value='order_date')
    earliest = template.format(value='MIN(order_date)')
    latest = template.format(value='MAX(order_date)')
    hint = f'Use {function} on the date value. Calendar parts must be calculated from each row, not hardcoded from the visible sample.'
    tasks = [
        ('every order', f'Return id and {alias}, the {meaning} of order_date, for every order, ordered by id.', f'SELECT id,{field} AS {alias} FROM orders ORDER BY id'),
        ('completed orders', f'Return id and {alias}, the {meaning} of order_date, for completed orders only, ordered by id.', f"SELECT id,{field} AS {alias} FROM orders WHERE status='completed' ORDER BY id"),
        ('unfinished orders', f'Return id and {alias}, the {meaning} of order_date, for pending or cancelled orders, ordered by id.', f"SELECT id,{field} AS {alias} FROM orders WHERE status IN ('pending','cancelled') ORDER BY id"),
        ('calendar activity counts', f'Return {alias} (the {meaning} of order_date) and n, the number of orders for each part or label. Sort by {alias}.', f'SELECT {field} AS {alias},COUNT(*) AS n FROM orders GROUP BY {field} ORDER BY {alias}'),
        ('first customer activity', f'For each customer_id with orders, return customer_id and {alias}, the {meaning} of their earliest order_date. Sort by customer_id.', f'SELECT customer_id,{earliest} AS {alias} FROM orders GROUP BY customer_id ORDER BY customer_id'),
        ('latest activity by status', f'For each status, return status and {alias}, the {meaning} of the latest order_date for that status. Sort by status.', f'SELECT status,{latest} AS {alias} FROM orders GROUP BY status ORDER BY status'),
        ('customer calendar groups', f'Return customer_id, {alias} (the {meaning} of order_date) and n for each customer/calendar group. Sort by customer_id then {alias}.', f'SELECT customer_id,{field} AS {alias},COUNT(*) AS n FROM orders GROUP BY customer_id,{field} ORDER BY customer_id,{alias}'),
    ]
    for offset, (context, task, sql) in enumerate(tasks):
        add(start + offset, f'{function} practice: {context}', task, ['Date functions', function], sql, hint, 'Medium')


WINDOW_CONTEXTS = [
    (0, 'catalog price ladder', 'products', 'price', '', 'price,id'),
    (1, 'category price ladders', 'products', 'price', 'category', 'price,id'),
    (2, 'all basket totals', 'orders', 'total', '', 'order_date,id'),
    (3, 'customer basket timelines', 'orders', 'total', 'customer_id', 'order_date,id'),
    (4, 'status basket timelines', 'orders', 'total', 'status', 'order_date,id'),
    (5, 'quantities within baskets', 'order_items', 'quantity', 'order_id', 'id'),
    (6, 'unit prices by product', 'order_items', 'unit_price', 'product_id', 'id'),
]

for offset, context, table, value, partition, chronological in WINDOW_CONTEXTS:
    scope = f'PARTITION BY {partition} ' if partition else ''
    scope_text = f'within each {partition}' if partition else 'across all rows'
    value_order = f'{scope}ORDER BY {value},id'
    tied_order = f'{scope}ORDER BY {value}'
    timeline_order = f'{scope}ORDER BY {chronological}'
    full = 'ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING'

    add(26000 + offset, f'Compare ranking methods: {context}',
        f'For every row in {table}, return id, row_position, value_rank and dense_position {scope_text}. ROW_NUMBER orders by {value} then id. RANK and DENSE_RANK order by {value} alone so equal values tie. Output by id.',
        ['Window functions', 'ROW_NUMBER', 'RANK', 'DENSE_RANK'],
        f'SELECT id,ROW_NUMBER() OVER({value_order}) AS row_position,RANK() OVER({tied_order}) AS value_rank,DENSE_RANK() OVER({tied_order}) AS dense_position FROM {table} ORDER BY id',
        'ROW_NUMBER breaks ties, RANK leaves gaps after ties, and DENSE_RANK does not leave gaps.', 'Hard')

    add(26100 + offset, f'Neighbor values: {context}',
        f'Return id, previous_value and next_value from {value} {scope_text}, with rows ordered by {chronological} inside each window. Use NULL for a missing neighbor. Output by id.',
        ['Window functions', 'LAG', 'LEAD'],
        f'SELECT id,LAG({value}) OVER({timeline_order}) AS previous_value,LEAD({value}) OVER({timeline_order}) AS next_value FROM {table} ORDER BY id',
        'LAG and LEAD read neighboring rows without collapsing the result into groups.', 'Hard')

    add(26200 + offset, f'First and last on every row: {context}',
        f'Return every row id, first_value and last_value from {value} {scope_text}, ordered by {chronological} inside the window. Both functions must see the full partition, and their values repeat on each row. Output by id.',
        ['Window functions', 'FIRST_VALUE', 'LAST_VALUE', 'ROWS'],
        f'SELECT id,FIRST_VALUE({value}) OVER({timeline_order} {full}) AS first_value,LAST_VALUE({value}) OVER({timeline_order} {full}) AS last_value FROM {table} ORDER BY id',
        'Specify the full ROWS frame; the default LAST_VALUE frame often stops at the current row.', 'Hard')

    add(26300 + offset, f'Distribution profiles: {context}',
        f'Return id, half_bucket, relative_rank, cumulative_fraction and second_value {scope_text}. NTILE(2) and NTH_VALUE({value},2) use ascending {value},id order; NTH_VALUE sees the full partition. PERCENT_RANK and CUME_DIST order by {value} alone. Output by id; a one-row partition has NULL second_value.',
        ['Window functions', 'NTILE', 'PERCENT_RANK', 'CUME_DIST', 'NTH_VALUE', 'ROWS'],
        f'SELECT id,NTILE(2) OVER({value_order}) AS half_bucket,PERCENT_RANK() OVER({tied_order}) AS relative_rank,CUME_DIST() OVER({tied_order}) AS cumulative_fraction,NTH_VALUE({value},2) OVER({value_order} {full}) AS second_value FROM {table} ORDER BY id',
        'Buckets split rows, percentile functions account for rank and ties, and NTH_VALUE needs a frame containing the requested row.', 'Hard')

    frame = f'{timeline_order} ROWS BETWEEN 1 PRECEDING AND CURRENT ROW'
    add(26400 + offset, f'Two-row rolling summaries: {context}',
        f'Return id, rolling_total and rolling_average of {value} {scope_text}. Use the current and immediately previous row in {chronological} order; the first row uses only itself. Round the average to two decimals. Output by id.',
        ['Window functions', 'ROWS', 'SUM', 'AVG', 'ROUND'],
        f'SELECT id,SUM({value}) OVER({frame}) AS rolling_total,ROUND(AVG({value}) OVER({frame}),2) AS rolling_average FROM {table} ORDER BY id',
        'ROWS counts physical row positions; an explicit one-preceding frame differs from an unbounded running total.', 'Hard')
