"""Checks for the `antiFeatures` package field. Run from the repository root:

    python3 -m unittest discover tests
"""
import copy
import json
import unittest
from pathlib import Path

from repogen import conf, pkg_info, validators
from repogen.lintpkg import PackageInfoLinter

FIXTURE = Path(__file__).parent / 'fixtures' / 'com.example.antifeatures.yml'


class AntiFeaturesTest(unittest.TestCase):

    def setUp(self):
        _, self.registry = pkg_info.parse_registry(FIXTURE)

    def schema_errors(self, registry) -> list[str]:
        try:
            pkg_info.validate_registry(registry)
        except validators.SchemaValidationError as e:
            return e.errors
        return []

    def lint_errors(self, flags) -> list[str]:
        errors = []
        PackageInfoLinter._check_anti_features({'antiFeatures': flags}, errors)
        return errors

    def test_conf_matches_schema(self):
        with validators.schemas_dir().joinpath('packages/AntiFeature.json').open() as f:
            schema_keys = json.load(f)['enum']
        self.assertEqual(sorted(a['key'] for a in conf.anti_features()), sorted(schema_keys))

    def test_fixture_is_valid(self):
        self.assertEqual(self.schema_errors(self.registry), [])
        self.assertEqual(self.lint_errors(self.registry['antiFeatures']), [])

    def test_unknown_key(self):
        registry = copy.deepcopy(self.registry)
        registry['antiFeatures']['DisabledAlgorithm'] = 'Signed with MD5.'
        self.assertTrue(any(e.startswith('antiFeatures') for e in self.schema_errors(registry)))
        errors = self.lint_errors(registry['antiFeatures'])
        self.assertEqual(len(errors), 1)
        self.assertIn('`DisabledAlgorithm` is not an anti-feature', errors[0])

    def test_empty_reason(self):
        for reason in ('', '   ', None):
            registry = copy.deepcopy(self.registry)
            registry['antiFeatures']['Ads'] = reason
            self.assertTrue(self.schema_errors(registry), reason)
            errors = self.lint_errors(registry['antiFeatures'])
            self.assertEqual(len(errors), 1, reason)
            self.assertIn('`Ads` needs a reason', errors[0])

    def test_long_reason(self):
        registry = copy.deepcopy(self.registry)
        registry['antiFeatures']['Ads'] = 'x' * 201
        self.assertTrue(self.schema_errors(registry))
        self.assertEqual(len(self.lint_errors(registry['antiFeatures'])), 1)

    def test_empty_mapping(self):
        registry = copy.deepcopy(self.registry)
        registry['antiFeatures'] = {}
        self.assertTrue(self.schema_errors(registry))
        self.assertEqual(len(self.lint_errors({})), 1)

    def test_not_a_mapping(self):
        self.assertEqual(len(self.lint_errors(['NonFreeNet'])), 1)


if __name__ == '__main__':
    unittest.main()
