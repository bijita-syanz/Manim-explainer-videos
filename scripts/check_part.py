import ast, sys

def const_num(node, default=None):
    if node is None:
        return default
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    raise ValueError(f"non-literal number at line {node.lineno}")

def kw(call, name):
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None

class Checker(ast.NodeVisitor):
    def __init__(self):
        self.mult = 1
        self.total = 0.0
        self.plays = 0
        self.err = []
        self.warn = []

    def visit_For(self, node):
        it = node.iter
        n = None
        if (isinstance(it, ast.Call) and getattr(it.func, "id", "") == "range"
                and len(it.args) == 1 and isinstance(it.args[0], ast.Constant)):
            n = it.args[0].value
        else:
            self.warn.append(f"line {node.lineno}: loop not countable, timing may be wrong")
        old = self.mult
        self.mult *= n if n else 1
        for stmt in node.body:
            self.visit(stmt)
        self.mult = old

    def visit_Call(self, c):
        f = c.func
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "self":
            try:
                if f.attr == "play":
                    self.total += self.mult * const_num(kw(c, "run_time"), 1.0)
                    self.plays += self.mult
                elif f.attr == "wait":
                    self.total += self.mult * const_num(c.args[0] if c.args else None, 1.0)
            except ValueError as e:
                self.err.append(str(e))
        name = getattr(f, "id", getattr(f, "attr", ""))
        if name in {"Text", "Tex", "MathTex", "MarkupText"}:
            col = kw(c, "color")
            if col is None or "WHITE" not in ast.dump(col).upper():
                self.err.append(f"line {c.lineno}: {name} without color=WHITE (use T/M/X helpers)")
        if name.startswith("FadeIn"):
            self.warn.append(f"line {c.lineno}: FadeIn used, make sure it is NOT on text")
        self.generic_visit(c)

def main(path, audio_seconds):
    tree = ast.parse(open(path).read())
    ck = Checker()
    for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        for fn in [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "construct"]:
            for stmt in fn.body:
                ck.visit(stmt)
    diff = ck.total - float(audio_seconds)
    print(f"scene={ck.total:.2f}s audio={float(audio_seconds):.2f}s diff={diff:+.2f}s plays={ck.plays}")
    for w in ck.warn:
        print("WARN", w)
    for e in ck.err:
        print("ERROR", e)
    ok = not ck.err and abs(diff) <= 0.5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
