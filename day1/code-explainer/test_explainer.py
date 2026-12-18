import unittest

from explainer import ExplanationError, explain_code


class ExplainCodeTests(unittest.TestCase):
    def test_explains_purpose_lines_functions_and_variables(self):
        result = explain_code(
            "def greet(name):\n"
            "    message = 'Hello, ' + name\n"
            "    print(message)\n"
            "\n"
            "greet('world')\n"
        )

        self.assertIn("displays information", result["purpose"])
        self.assertEqual(len(result["lines"]), 5)
        self.assertIn("Defines `greet`", result["lines"][0]["explanation"])
        self.assertEqual(result["functions"][0]["signature"], "greet(name)")
        self.assertEqual({item["name"] for item in result["variables"]}, {"name", "message"})
        self.assertIn("Displays information", result["lines"][2]["explanation"])

    def test_uses_module_docstring_as_program_purpose(self):
        result = explain_code('"""Counts the rows in a file."""\nprint("done")')

        self.assertEqual(result["purpose"], "Counts the rows in a file.")

    def test_rejects_empty_code(self):
        with self.assertRaisesRegex(ExplanationError, "Enter some Python code"):
            explain_code("  \n")

    def test_reports_syntax_error_line(self):
        with self.assertRaisesRegex(ExplanationError, "line 2"):
            explain_code("value = 1\nif True\n    print(value)")


if __name__ == "__main__":
    unittest.main()
