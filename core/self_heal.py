import re

class SelfHealer:
    """
    Detects common errors, suggests or applies fixes.
    """
    COMMON_PATTERNS = [
        # NameError: name 'foo' is not defined
        {
            "pattern": re.compile(r"NameError: name '(\w+)' is not defined"),
            "type": "NameError-UndefinedVariable",
            "fixer": "define_variable"
        },
        # TypeError: unsupported operand type(s) for ...: 'int' and 'str'
        {
            "pattern": re.compile(r"TypeError: unsupported operand type\(s\)"),
            "type": "TypeError-OperandMismatch",
            "fixer": None
        },
        # AttributeError: 'X' object has no attribute 'Y'
        {
            "pattern": re.compile(r"AttributeError: '(\w+)' object has no attribute '(\w+)'"),
            "type": "AttributeError-MissingAttribute",
            "fixer": None
        },
        # ZeroDivisionError: division by zero
        {
            "pattern": re.compile(r"ZeroDivisionError: division by zero"),
            "type": "ZeroDivisionError",
            "fixer": "guard_division"
        },
        # ImportError: No module named 'X'
        {
            "pattern": re.compile(r"No module named '(\w+)'"),
            "type": "ImportError-MissingModule",
            "fixer": "add_missing_import"
        }
    ]

    def __init__(self, bug_logger):
        self.bug_logger = bug_logger

    def analyze_and_suggest(self, exc: Exception, tb: str, script_path: str):
        msg = str(exc)
        for entry in self.COMMON_PATTERNS:
            match = entry["pattern"].search(msg)
            if match:
                fixer = entry["fixer"]
                if fixer:
                    fix = getattr(self, f"suggest_{fixer}")(match, tb, script_path)
                    return entry["type"], fix
                else:
                    return entry["type"], None
        return "UnknownError", None

    def apply_fix(self, script_path: str, fix: dict) -> bool:
        try:
            lines = open(script_path).readlines()
            if fix["type"] == "define_variable":
                # Insert variable definition at line
                var_line = f"{fix['var_name']} = {fix['suggested_value']}\n"
                lines.insert(fix["line_no"], var_line)
            elif fix["type"] == "guard_division":
                index = fix["line_no"]
                lines[index] = f"if {fix['divisor']} != 0:\n    {lines[index].rstrip()}\nelse:\n    print('Division by zero avoided by PySelfHeal')\n"
            elif fix["type"] == "add_missing_import":
                lines.insert(0, f"import {fix['module']}\n")
            else:
                return False
            with open(script_path, "w") as f:
                f.writelines(lines)
            return True
        except Exception as e:
            print(f"Failed to apply fix: {e}")
            return False

    def suggest_define_variable(self, match, tb, script_path):
        # Find where the error happened
        var_name = match.group(1)
        # Find line number from traceback
        line_no = self._extract_line_no(tb, script_path)
        return {"type": "define_variable", "var_name": var_name, "suggested_value": "0", "line_no": line_no if line_no else 0}

    def suggest_guard_division(self, match, tb, script_path):
        # Find line number and divisor variable name
        line_no = self._extract_line_no(tb, script_path)
        # Try to get the divisor variable name
        lines = open(script_path).readlines()
        culprit_line = lines[line_no].strip() if line_no is not None and line_no < len(lines) else ""
        divisor_match = re.search(r"/\s*([a-zA-Z_]\w*)", culprit_line)
        divisor = divisor_match.group(1) if divisor_match else "denominator"
        return {"type": "guard_division", "line_no": line_no, "divisor": divisor}

    def suggest_add_missing_import(self, match, tb, script_path):
        module = match.group(1)
        return {"type": "add_missing_import", "module": module}

    def _extract_line_no(self, tb, script_path):
        # Find the script and line number
        for line in tb.splitlines():
            if script_path in line or line.strip().startswith("File") and script_path.split(os.sep)[-1] in line:
                parts = line.split(",")
                for p in parts:
                    if "line" in p:
                        try:
                            return int(p.split("line")[1].strip()) - 1
                        except:
                            continue
        return None