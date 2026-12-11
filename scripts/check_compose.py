"""Static YAML/contract checks. Does not claim that Docker containers were run."""
from pathlib import Path
import yaml

class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node, deep=False):
    mapping = {}
    for key, value in node.value:
        name = loader.construct_object(key, deep=deep)
        if name in mapping:
            raise ValueError(f'Duplicate YAML key: {name}')
        mapping[name] = loader.construct_object(value, deep=deep)
    return mapping

UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
root = Path(__file__).resolve().parents[1]
config = yaml.load((root / 'docker-compose.yml').read_text(), Loader=UniqueLoader)
services = config['services']
assert {'mysql', 'redis', 'qdrant', 'ollama', 'backend', 'frontend', 'model-init'} <= services.keys()
for name in ('mysql', 'redis', 'qdrant', 'ollama', 'backend', 'frontend'):
    assert 'healthcheck' in services[name], name
for name in ('mysql', 'redis', 'qdrant', 'ollama'):
    assert 'ports' not in services[name], name
assert 'service_completed_successfully' == services['backend']['depends_on']['model-init']['condition']
assert '${QUERY_DB_PASSWORD}' in services['backend']['environment']['QUERY_DATABASE_URL']
assert '${APP_DB_PASSWORD}' in services['backend']['environment']['APP_DATABASE_URL']
print('PASS: unique YAML keys, required services/health checks, private service ports, model dependency, separate credentials.')
