import unittest

from resilience.json_bounds import MAX_JSON_DEPTH, JsonBoundsError, check_depth, nesting_depth

class JsonBoundsTests(unittest.TestCase):
    def test_counts_object_and_array_nesting(self):
        self.assertEqual(nesting_depth("{}"), 1)
        self.assertEqual(nesting_depth('{"a":[{"b":[]}]}'), 4)

    def test_ignores_brackets_inside_strings(self):
        self.assertEqual(nesting_depth('{"text":"[[[{{\\"nested\\":[]}]"}'), 1)
        self.assertEqual(nesting_depth('{"text":"[{\\"}'), 1)

    def test_ignores_brackets_and_unmatched_closers_inside_strings(self):
        self.assertEqual(nesting_depth('{"text":"[{]}\\"[]{}"}'), 1)
        self.assertEqual(nesting_depth('{"text":"[}"}'), 1)
        self.assertEqual(nesting_depth('{"text":"a\\"}]"}'), 1)
        self.assertEqual(nesting_depth('{"text":"a\\\\"}'), 1)
        check_depth('{"text":"[{]}\\"[]{}"}')

    def test_rejects_unmatched_closing_brackets(self):
        for text in ("]", "}", "{}]", "[]}", '{"a":[]}}'):
            with self.subTest(text=text):
                with self.assertRaises(JsonBoundsError):
                    nesting_depth(text)
                with self.assertRaises(JsonBoundsError):
                    check_depth(text)

    def test_rejects_mismatched_bracket_pairs(self):
        for text in ("[}", "{]", '[{"a":1}]}', '{"a":[1}}'):
            with self.subTest(text=text):
                with self.assertRaises(JsonBoundsError):
                    nesting_depth(text)
                with self.assertRaises(JsonBoundsError):
                    check_depth(text)

    def test_accepts_valid_nested_arrays_and_objects(self):
        for text in ('{"a":[{"b":[1,2,{"c":{}}]}]}', "[[[]]]", "{}"):
            with self.subTest(text=text):
                self.assertGreaterEqual(nesting_depth(text), 1)
                check_depth(text)

    def test_enforces_exact_depth_boundary(self):
        allowed = "[" * MAX_JSON_DEPTH + "]" * MAX_JSON_DEPTH
        rejected = "[" * (MAX_JSON_DEPTH + 1) + "]" * (MAX_JSON_DEPTH + 1)
        check_depth(allowed)
        with self.assertRaises(JsonBoundsError):
            check_depth(rejected)

    def test_requires_decoded_text(self):
        with self.assertRaises(TypeError):
            nesting_depth(b"{}")

if __name__ == "__main__":
    unittest.main()
