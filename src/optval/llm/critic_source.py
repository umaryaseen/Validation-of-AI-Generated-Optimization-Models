"""Materialize the G2 candidate builders as standalone Pyomo modules for V6.

The G2 registry builds a base model and applies a closure. Exporting the
closure itself exposes the original rows next to their replacements. For the
registered edits, emit just the active formulation and its decision mapping.
"""

from __future__ import annotations

import ast
import inspect
import textwrap
from copy import deepcopy
from types import FunctionType
from typing import Protocol


class _CandidateBuilder(Protocol):
    build_model: FunctionType
    decision_expressions: FunctionType


def _function(func: FunctionType) -> ast.FunctionDef:
    node = ast.parse(textwrap.dedent(inspect.getsource(func))).body[0]
    if not isinstance(node, ast.FunctionDef):
        raise ValueError(f"Expected a G2 function: {func.__name__}")
    if ast.get_docstring(node) is not None:
        node.body.pop(0)
    return node


def _component(node: ast.AST) -> str | None:
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "m":
        return node.attr
    return None


def _component_declarations(body: list[ast.stmt]) -> dict[str, ast.Assign]:
    declarations = {}
    for stmt in body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            if (name := _component(stmt.targets[0])) is not None:
                declarations[name] = stmt
    return declarations


def _builder_body(builder: FunctionType, spec_id: str) -> list[ast.stmt]:
    node = _function(builder)
    body = []
    for stmt in node.body:
        value = stmt.value if isinstance(stmt, (ast.Assign, ast.Return)) else None
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id == "_base"):
            base = _function(builder.__globals__["_base"])
            body.extend(base.body[:-1])
            if isinstance(stmt, ast.Return):
                body.append(base.body[-1])
        elif (isinstance(stmt, ast.If) and isinstance(stmt.test, ast.Compare)
              and isinstance(stmt.test.left, ast.Name) and stmt.test.left.id == "variant"
              and len(stmt.test.ops) == 1 and isinstance(stmt.test.ops[0], ast.Eq)
              and isinstance(stmt.test.comparators[0], ast.Constant)):
            body.extend(stmt.body if spec_id == stmt.test.comparators[0].value else stmt.orelse)
        else:
            body.append(stmt)
    for stmt in body:
        if (isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call)
                and ast.unparse(stmt.value.func) == "pyo.ConcreteModel"):
            stmt.value.keywords = [kw for kw in stmt.value.keywords if kw.arg != "name"]
    if not body or ast.unparse(body[-1]) != "return m":
        raise ValueError("Unexpected G2 model builder return")
    return body


def _edit_body(operation: FunctionType) -> list[ast.stmt]:
    """Expand the two shared G2 edit helpers and bind their optional arguments."""
    body = []
    for stmt in _function(operation).body:
        call = stmt.value if isinstance(stmt, ast.Expr) else None
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in ("_obj", "_op_d2_tight"):
            helper = _function(operation.__globals__[call.func.id])
            optional = helper.args.args[len(call.args):]
            passed = {kw.arg: kw.value for kw in call.keywords}
            for arg, default in zip(optional, helper.args.defaults, strict=True):
                body.append(ast.Assign([ast.Name(arg.arg, ast.Store())], passed.get(arg.arg, default)))
            body.extend(helper.body)
        else:
            body.append(stmt)
    return body


class _ReplaceNames(ast.NodeTransformer):
    def __init__(self, names: dict[str, ast.expr]):
        self.names = names

    def visit_Name(self, node: ast.Name) -> ast.expr:
        return deepcopy(self.names[node.id]) if isinstance(node.ctx, ast.Load) and node.id in self.names else node

    def visit_Attribute(self, node: ast.Attribute) -> ast.expr:
        if isinstance(node.value, ast.Name) and node.value.id == "ref" and node.attr == "prev_inv":
            return ast.Name("prev_inv", node.ctx)
        return self.generic_visit(node)


def _replace_keyword(call: ast.expr, keyword: str, value: ast.expr) -> None:
    if not isinstance(call, ast.Call):
        raise ValueError("Expected a Pyomo component constructor")
    for item in call.keywords:
        if item.arg == keyword:
            item.value = value
            return
    raise ValueError(f"Missing component keyword {keyword}")


def _apply_edit(base: list[ast.stmt], edit: list[ast.stmt]) -> tuple[list[ast.stmt], list[ast.stmt]]:
    declarations = _component_declarations(base)
    removed: set[ast.stmt] = set()
    extra = []
    for stmt in edit:
        if isinstance(stmt, ast.For) and isinstance(stmt.target, ast.Name) and len(stmt.body) == 1:
            # The registered domain edits set the same domain on every element.
            inner = stmt.body[0]
            if isinstance(inner, ast.Assign) and len(inner.targets) == 1:
                target = inner.targets[0]
                if (isinstance(target, ast.Attribute) and target.attr == "domain"
                        and isinstance(target.value, ast.Subscript)
                        and ast.unparse(target.value.slice) == stmt.target.id):
                    name = _component(target.value.value)
                    if name in declarations:
                        _replace_keyword(declarations[name].value, "domain", inner.value)
                        continue
        value = stmt.value if isinstance(stmt, (ast.Expr, ast.Assign)) else None
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr == "deactivate":
            name = _component(value.func.value)
            if name in declarations:
                removed.add(declarations[name])
                continue
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target = stmt.targets[0]
            if isinstance(target, ast.Attribute) and target.attr == "sense" and _component(target.value) == "obj":
                _replace_keyword(declarations["obj"].value, "sense", stmt.value)
                continue
        extra.append(stmt)

    # The unit-scaled objective uses the prior expression, so substitute its
    # expression directly into the final constructor within the same scope.
    if (len(extra) == 2 and isinstance(extra[0], ast.Assign)
            and ast.unparse(extra[0]) == "expr = m.obj.expr" and isinstance(extra[1], ast.Assign)):
        objective = declarations["obj"]
        if not isinstance(objective.value, ast.Call) or objective not in removed:
            raise ValueError("Unexpected G2 objective unit conversion")
        expr = next(kw.value for kw in objective.value.keywords if kw.arg == "expr")
        deletion_index = base.index(objective)
        base[deletion_index] = _ReplaceNames({"expr": expr}).visit(extra[1])
        extra = []

    return [stmt for stmt in base if stmt not in removed], extra


class _NeutralRows(ast.NodeTransformer):
    """Keep useful variable names while removing edit descriptions from row names."""

    def __init__(self, aliases: dict[str, str]):
        self.aliases = aliases

    def visit_Attribute(self, node: ast.Attribute) -> ast.expr:
        if _component(node) in self.aliases:
            node.attr = self.aliases[node.attr]
        return self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        if isinstance(node.value, str) and node.value in self.aliases:
            node.value = self.aliases[node.value]
        return node


def controlled_source(candidate: _CandidateBuilder, spec_id: str) -> str:
    """Return one parameterized formulation for a trusted G2 candidate."""
    builder = candidate.build_model
    closure = inspect.getclosurevars(builder).nonlocals
    edit = closure.get("op")
    builder = closure.get("builder", builder)
    if builder.__name__ == "<lambda>":
        # N1 binders select one branch of the reformulation builder.
        if builder.__defaults__ != (spec_id,):
            raise ValueError("Unexpected G2 variant binding")
        builder = builder.__globals__["_build_n1"]

    base = _builder_body(builder, spec_id)
    base, extra = _apply_edit(base, _edit_body(edit)) if edit is not None else (base, [])
    namespaces = [builder.__globals__]
    if edit is not None:
        namespaces.append(edit.__globals__)
        if "ref" in edit.__globals__:
            namespaces.append(vars(edit.__globals__["ref"]))

    decision = _function(candidate.decision_expressions)
    decision.name = "decision_expressions"
    model = _function(builder)
    model.name = "build_model"
    model.args.args = model.args.args[:1]
    model.args.defaults = []
    model.body = base

    modules = [model, decision]
    if extra:
        function = ast.parse("def define_components(m, data):\n    pass").body[0]
        assert isinstance(function, ast.FunctionDef)
        function.body = extra
        model.body.insert(-1, ast.parse("define_components(m, data)").body[0])
        modules.append(function)
    sections = [ast.parse("from typing import Any\nimport pyomo.environ as pyo")]
    names = {node.id for module in modules for node in ast.walk(module) if isinstance(node, ast.Name)}
    if "fmean" in names:
        sections.append(ast.parse("from statistics import fmean"))
    helpers = []
    for name in ("_shift", "_remaining", "_pairs", "prev_inv"):
        if name in names or (name == "prev_inv" and any(
            isinstance(node, ast.Attribute) and node.attr == name for module in modules for node in ast.walk(module)
        )):
            helpers.append(_function(next(namespace[name] for namespace in namespaces if name in namespace)))

    tree = ast.Module(body=[stmt for section in sections for stmt in section.body] + helpers + modules, type_ignores=[])
    tree = _ReplaceNames({}).visit(tree)
    rows = {
        target.attr: f"row_{index}" for index, target in enumerate(
            node.targets[0] for node in ast.walk(tree) if isinstance(node, ast.Assign)
            and len(node.targets) == 1 and _component(node.targets[0]) is not None
            and isinstance(node.value, ast.Call) and ast.unparse(node.value.func)
            in ("pyo.Constraint", "pyo.ConstraintList", "pyo.Objective")
        )
    }
    return ast.unparse(ast.fix_missing_locations(_NeutralRows(rows).visit(tree))) + "\n"
