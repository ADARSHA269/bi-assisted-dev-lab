import ast
from dataclasses import dataclass


class ExplanationError(ValueError):
    pass


@dataclass
class _Variable:
    name: str
    line: int
    explanation: str


def _call_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _expression(node):
    if isinstance(node, ast.Constant):
        value = repr(node.value)
        return value if len(value) <= 48 else value[:45] + "..."
    if isinstance(node, ast.Name):
        return f"`{node.id}`"
    if isinstance(node, ast.Call):
        return f"the result of `{_call_name(node.func) or 'a function'}`"
    if isinstance(node, ast.BinOp):
        operators = {
            ast.Add: "adding",
            ast.Sub: "subtracting",
            ast.Mult: "multiplying",
            ast.Div: "dividing",
            ast.FloorDiv: "dividing and rounding down",
            ast.Mod: "finding the remainder of",
            ast.Pow: "raising",
        }
        action = operators.get(type(node.op), "combining")
        return f"{action} {_expression(node.left)} and {_expression(node.right)}"
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return "a collection of values"
    if isinstance(node, ast.Dict):
        return "a dictionary of key-value pairs"
    if isinstance(node, ast.JoinedStr):
        return "a formatted text value"
    if isinstance(node, ast.Compare):
        return "the result of a comparison"
    if isinstance(node, ast.BoolOp):
        return "the result of a logical check"
    if isinstance(node, ast.Subscript):
        return f"a value looked up in {_expression(node.value)}"
    return "a value calculated by this expression"


def _target_names(target):
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [name for item in target.elts for name in _target_names(item)]
    return []


def _function_explanation(node):
    docstring = ast.get_docstring(node)
    if docstring:
        return docstring.splitlines()[0].strip()
    calls = {_call_name(item.func) for item in ast.walk(node) if isinstance(item, ast.Call)}
    if "input" in calls:
        return "Asks for input and carries out the steps in its body."
    if "print" in calls:
        return "Performs its steps and displays a result."
    if any(isinstance(item, ast.Return) for item in ast.walk(node)):
        return "Performs its steps and returns a value."
    return "Groups a set of steps under a reusable name."


def _statement_explanation(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = [arg.arg for arg in node.args.args]
        signature = f" with inputs {', '.join(args)}" if args else ""
        return f"Defines `{node.name}`{signature}. {_function_explanation(node)}"
    if isinstance(node, ast.ClassDef):
        return f"Defines the `{node.name}` class, a blueprint for related data and behavior."
    if isinstance(node, ast.Assign):
        names = [name for target in node.targets for name in _target_names(target)]
        if names:
            return f"Sets {', '.join(f'`{name}`' for name in names)} to {_expression(node.value)}."
        return "Stores a value in an object or collection."
    if isinstance(node, ast.AnnAssign):
        names = _target_names(node.target)
        if names:
            return f"Declares `{names[0]}` and gives it the type hint `{ast.unparse(node.annotation)}`."
    if isinstance(node, ast.AugAssign):
        names = _target_names(node.target)
        if names:
            return f"Updates `{names[0]}` using its current value and {_expression(node.value)}."
    if isinstance(node, ast.Return):
        return "Sends this value back to the code that called the function." if node.value else "Finishes the function and returns nothing."
    if isinstance(node, ast.If):
        return f"Checks whether `{ast.unparse(node.test)}` is true before running the indented block."
    if isinstance(node, (ast.For, ast.AsyncFor)):
        return f"Repeats the indented block for each item in `{ast.unparse(node.iter)}`."
    if isinstance(node, ast.While):
        return f"Repeats the indented block while `{ast.unparse(node.test)}` is true."
    if isinstance(node, (ast.With, ast.AsyncWith)):
        return "Opens a managed resource for the indented block and closes it afterward."
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        module = node.module if isinstance(node, ast.ImportFrom) else ", ".join(alias.name for alias in node.names)
        return f"Loads `{module}` so this program can use it."
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        name = _call_name(node.value.func)
        if name == "print":
            return "Displays information on the screen."
        if name == "input":
            return "Prompts the user to type a value."
        return f"Calls `{name or 'a function'}` to perform an action."
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        return "Provides a description for the module, class, or function."
    if isinstance(node, ast.Raise):
        return "Raises an error to signal that something went wrong."
    if isinstance(node, ast.Assert):
        return f"Checks that `{ast.unparse(node.test)}` is true; otherwise, it raises an error."
    if isinstance(node, ast.Try):
        return "Runs the indented code and provides branches for handling errors."
    if isinstance(node, ast.Pass):
        return "Leaves this block empty for now."
    if isinstance(node, ast.Break):
        return "Stops the nearest loop."
    if isinstance(node, ast.Continue):
        return "Skips to the next repetition of the loop."
    if isinstance(node, ast.Delete):
        return "Removes a value or name."
    return ""


def _purpose(tree):
    docstring = ast.get_docstring(tree)
    if docstring:
        return docstring.splitlines()[0].strip()

    calls = {_call_name(item.func) for item in ast.walk(tree) if isinstance(item, ast.Call)}
    functions = [item for item in tree.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))]
    main = next((item for item in functions if item.name == "main"), None)
    has_main_guard = any(
        isinstance(item, ast.If)
        and isinstance(item.test, ast.Compare)
        and isinstance(item.test.left, ast.Name)
        and item.test.left.id == "__name__"
        for item in ast.walk(tree)
    )
    if main and has_main_guard:
        return f"This program runs `main()` when started. {_function_explanation(main)}"
    if "input" in calls and "print" in calls:
        return "This program gets input, works with it, and displays information on the screen."
    if "open" in calls:
        return "This program works with a file and processes its contents."
    if "print" in calls:
        return "This program displays information on the screen."
    if functions:
        names = ", ".join(f"`{item.name}()`" for item in functions[:3])
        more = " and other functions" if len(functions) > 3 else ""
        return f"This code defines {names}{more} for reuse."
    if calls:
        return "This program runs code that calls " + ", ".join(f"`{name}()`" for name in sorted(calls) if name) + "."
    return "This Python code performs the steps shown below."


def explain_code(source):
    if not source.strip():
        raise ExplanationError("Enter some Python code to explain.")
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        location = f" on line {error.lineno}" if error.lineno else ""
        message = error.msg or "Invalid Python syntax"
        raise ExplanationError(f"Could not read the Python code{location}: {message}.") from error

    source_lines = source.splitlines()
    notes = {}
    functions = []
    variables = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            explanation = _statement_explanation(node)
            if explanation:
                notes.setdefault(node.lineno, explanation)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [arg.arg for arg in node.args.args]
            functions.append({
                "name": node.name,
                "signature": f"{node.name}({', '.join(args)})",
                "line": node.lineno,
                "explanation": _function_explanation(node),
            })
            for arg in node.args.args:
                variables.setdefault(arg.arg, _Variable(
                    arg.arg, node.lineno, f"Input passed to `{node.name}()`."
                ))
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for name in _target_names(target):
                    variables.setdefault(name, _Variable(
                        name, node.lineno, _statement_explanation(node) or "A value used by the program."
                    ))

    lines = []
    for number, code in enumerate(source_lines, start=1):
        text = code.strip()
        explanation = notes.get(number)
        if not text:
            explanation = "This line is blank, which helps separate sections of the code."
        elif text.startswith("#"):
            explanation = f"Comment for the reader: {text[1:].strip()}" if text[1:].strip() else "A comment for the reader."
        elif not explanation:
            if text.startswith("else:"):
                explanation = "Runs this indented block when the earlier condition was false."
            elif text.startswith(("except", "finally")):
                explanation = "Handles an error or performs cleanup after the try block."
            elif text.startswith("@"):
                explanation = "Applies a decorator that adds or changes behavior."
            elif text in (")", "]", "}", "):", "]:", "}:"):
                explanation = "Closes the expression or block started above."
            else:
                explanation = "Continues the Python statement started above."
        lines.append({"line": number, "code": code, "explanation": explanation})

    return {
        "purpose": _purpose(tree),
        "lines": lines,
        "functions": [
            {"name": item["name"], "signature": item["signature"], "line": item["line"],
             "explanation": item["explanation"]}
            for item in functions
        ],
        "variables": [
            {"name": variable.name, "line": variable.line, "explanation": variable.explanation}
            for variable in variables.values()
        ],
    }
