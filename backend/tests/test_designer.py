import pytest
from app.designer import TableDesign, preview
from app.fixtures import SCHEMA


def test_create_and_foreign_key():
    result = preview(TableDesign(table_name='notes', columns=[{'name': 'id', 'type': 'INT', 'primary_key': True}, {'name': 'customer_id', 'type': 'INT', 'references_table': 'customers', 'references_column': 'id'}]), SCHEMA)
    assert 'PRIMARY KEY (`id`)' in result['sql']
    assert 'REFERENCES `customers` (`id`)' in result['sql']
    assert result['can_apply'] is False


@pytest.mark.parametrize('design', [
    {'table_name': 'bad; DROP TABLE orders', 'columns': [{'name': 'id'}]},
    {'table_name': 'notes', 'columns': [{'name': 'a'}, {'name': 'a'}]},
    {'table_name': 'notes', 'columns': [{'name': 'id', 'references_table': 'users', 'references_column': 'id'}]},
    {'action': 'rename_table', 'table_name': 'users', 'new_name': 'notes'},
])
def test_invalid_designs(design):
    with pytest.raises(ValueError):
        preview(TableDesign(**design), SCHEMA)
