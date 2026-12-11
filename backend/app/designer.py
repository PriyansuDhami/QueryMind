import re
from typing import Literal
from pydantic import BaseModel, Field, model_validator

IDENTIFIER = re.compile(r'^[a-z][a-z0-9_]{0,62}$')


def ident(value):
    if not IDENTIFIER.fullmatch(value):
        raise ValueError('Use lowercase SQL identifiers beginning with a letter, up to 63 characters.')
    return f'`{value}`'


class ColumnDesign(BaseModel):
    name: str
    type: Literal['INT', 'BIGINT', 'VARCHAR(100)', 'VARCHAR(255)', 'TEXT', 'DECIMAL(10,2)', 'DATE', 'DATETIME', 'BOOLEAN'] = 'VARCHAR(100)'
    primary_key: bool = False
    nullable: bool = True
    unique: bool = False
    references_table: str | None = None
    references_column: str | None = None


class TableDesign(BaseModel):
    database_id: str | None = None
    action: Literal['create', 'add_column', 'rename_table', 'rename_column'] = 'create'
    table_name: str
    new_name: str | None = None
    column_name: str | None = None
    columns: list[ColumnDesign] = Field(default_factory=list, max_length=50)


def preview(design: TableDesign, schema: dict, dialect='mysql'):
    table = ident(design.table_name)
    warnings = ['Draft only. Review backups, privileges, locking and application compatibility before applying externally.']
    if design.action == 'create':
        if design.table_name in schema:
            raise ValueError('That table already exists.')
        if not design.columns:
            raise ValueError('Add at least one column.')
    elif design.table_name not in schema:
        raise ValueError('Choose an existing authorized table.')
    if design.action in ('create', 'add_column'):
        if design.action == 'add_column' and len(design.columns) != 1:
            raise ValueError('Add exactly one column per draft.')
        names = [c.name for c in design.columns]
        if len(set(names)) != len(names):
            raise ValueError('Column names must be unique.')
        fragments, keys, foreign = [], [], []
        for c in design.columns:
            name = ident(c.name)
            if design.action == 'add_column' and c.name in schema[design.table_name]:
                raise ValueError('Column already exists.')
            if design.action == 'add_column' and c.primary_key:
                raise ValueError('Adding a primary key requires a dedicated reviewed migration.')
            fragments.append(f'{name} {c.type}' + (' NOT NULL' if c.primary_key or not c.nullable else ' NULL') + (' UNIQUE' if c.unique else ''))
            if c.primary_key:
                keys.append(name)
            if bool(c.references_table) != bool(c.references_column):
                raise ValueError('Foreign keys need both table and column.')
            if c.references_table:
                ref_table, ref_column = ident(c.references_table), ident(c.references_column)
                if c.references_table not in schema or c.references_column not in schema[c.references_table]:
                    raise ValueError('Foreign key must reference an existing authorized column.')
                foreign.append(f'FOREIGN KEY ({name}) REFERENCES {ref_table} ({ref_column})')
                warnings.append('Verify referenced key uniqueness, exact type compatibility and storage engine before applying this foreign key.')
            if design.action == 'add_column' and not c.nullable:
                warnings.append('Adding a required column can fail for existing rows without a backfill.')
        if keys:
            fragments.append(f'PRIMARY KEY ({", ".join(keys)})')
        if design.action == 'create':
            sql = f'CREATE TABLE {table} (\n  ' + ',\n  '.join(fragments + foreign) + '\n);'
        else:
            sql = f'ALTER TABLE {table} ADD COLUMN {fragments[0]}' + ''.join(', ADD ' + f for f in foreign) + ';'
    elif design.action == 'rename_table':
        new = ident(design.new_name or '')
        if design.new_name in schema:
            raise ValueError('Target table already exists.')
        sql = f'RENAME TABLE {table} TO {new};'
        warnings.append('Renaming can break queries, views, foreign-key integrations and saved examples.')
    else:
        old, new = ident(design.column_name or ''), ident(design.new_name or '')
        if design.column_name not in schema[design.table_name] or design.new_name in schema[design.table_name]:
            raise ValueError('Select an existing source column and an unused new name.')
        sql = f'ALTER TABLE {table} RENAME COLUMN {old} TO {new};'
        warnings.append('Column renames require MySQL 8+ and can break dependent queries.')
    if dialect != 'mysql':
        import sqlglot
        if design.action == 'rename_table':
            sql = f'ALTER TABLE {table} RENAME TO {ident(design.new_name or "")};'
        sql = sqlglot.transpile(sql, read='mysql', write=dialect)[0] + ';'
    return {'sql': sql, 'warnings': warnings, 'can_apply': False}
