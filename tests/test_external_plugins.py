import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ExternalPluginLoadingTest(unittest.TestCase):
    def test_loads_package_only_and_legacy_plugins_without_hiding_failures(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / 'yuiChyan'
            shutil.copytree(repo / 'yuiChyan', package, ignore=shutil.ignore_patterns(
                '__pycache__', '*.pyc', '*.json5', 'logs', 'plugins', 'res',
            ))
            settings = root / 'mounted config'
            settings.mkdir()
            (settings / 'extra_plugins.json5').write_text(json.dumps({
                'missing': 'Missing plugin',
                'broken_entry': 'Broken entry help',
                'broken_legacy': 'Broken legacy help',
                'entry_only': 'Entry only help',
                'legacy_namespace': 'Legacy namespace help',
                'legacy_mixed': 'Legacy mixed help',
            }), encoding='utf-8')

            def put_plugin_file(relative, content):
                path = package / 'plugins' / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding='utf-8')

            for relative in ('broken_entry/__init__.py', 'broken_legacy/feature.py', 'legacy_mixed/broken.py'):
                put_plugin_file(relative, 'import nonexistent_external_plugin_fixture\n')
            put_plugin_file('broken_legacy/__init__.py', '')
            put_plugin_file('entry_only/_helpers.py', 'NAME = "entry service"\n')
            put_plugin_file('entry_only/__init__.py',
                            'from ._helpers import NAME\nfrom yuiChyan.service import Service\nService(NAME)\n')
            for relative, name in {
                'legacy_namespace/feature.py': 'legacy module service',
                'legacy_namespace/subpackage/__init__.py': 'legacy subpackage service',
                'legacy_mixed/__init__.py': 'legacy initializer service',
                'legacy_mixed/working.py': 'legacy partial service',
            }.items():
                put_plugin_file(relative, f'from yuiChyan.service import Service\nService({name!r})\n')
            for plugin in ('broken_entry', 'broken_legacy', 'entry_only', 'legacy_namespace', 'legacy_mixed'):
                put_plugin_file(f'{plugin}/HELP.md', f'# {plugin}\n')

            probe = root / 'probe.py'
            probe.write_text('''\
from pathlib import Path
from yuiChyan import create_instance, help_list
from yuiChyan.resources import close_all_db
from yuiChyan.service import Service

try:
    create_instance()
    services = Service.get_loaded_services()
    for name in ('entry service', 'legacy module service', 'legacy subpackage service',
                 'legacy initializer service', 'legacy partial service'):
        assert name in services, services.keys()
    plugin_path = Path(__file__).parent / 'yuiChyan' / 'plugins'
    published = {entry['name'] for entry in help_list if Path(entry['path']).is_relative_to(plugin_path)}
    assert published == {'Entry only help', 'Legacy namespace help', 'Legacy mixed help'}, published
finally:
    close_all_db()
''', encoding='utf-8')
            outcome = subprocess.run([sys.executable, str(probe)], cwd=root, env={
                **os.environ, 'YUICHYAN_CONFIG_DIR': str(settings), 'PYTHONIOENCODING': 'utf-8',
                'PYTHONDONTWRITEBYTECODE': '1', 'MPLCONFIGDIR': str(root / 'matplotlib'),
            }, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', timeout=30)
            self.assertEqual(outcome.returncode, 0, outcome.stdout)
            self.assertIn('拓展插件 [missing] 无法读取目录', outcome.stdout)
            for plugin in ('broken_entry', 'broken_legacy'):
                self.assertIn(f'拓展插件 [{plugin}] 未加载任何模块', outcome.stdout)
                self.assertNotIn(f'拓展插件 [{plugin}] 已导入', outcome.stdout)
            self.assertIn('拓展插件 [legacy_mixed] 已导入 1 个模块', outcome.stdout)
