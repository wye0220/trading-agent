"""规则条件的受限表达式。

只允许：特征名、thr.<阈值名>、字符串／布尔／None 常量、数字 0、比较、and／or／not、in／not in、
常量元组或列表、加减乘除和取负。不用 eval，不允许函数调用、属性访问（thr. 除外）、下标和其他数字字面量。
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping


class ExprError(ValueError):
    pass


class MissingInput(LookupError):
    pass


@dataclass(frozen=True)
class Parsed:
    tree: ast.Expression
    features: frozenset[str]
    thresholds: frozenset[str]


_CMP = {ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b, ast.Lt: lambda a, b: a < b,
        ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b,
        ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b}


@lru_cache(maxsize=4096)
def parse(text: str) -> Parsed:
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as e:
        raise ExprError(f"语法错误：{text!r}（{e.msg}）") from None
    feats, thrs = set(), set()

    def walk(n: ast.AST):
        if isinstance(n, ast.Expression):
            walk(n.body)
        elif isinstance(n, ast.BoolOp) and isinstance(n.op, (ast.And, ast.Or)):
            for v in n.values:
                walk(v)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.Not, ast.USub)):
            walk(n.operand)
        elif isinstance(n, ast.Compare) and all(type(o) in _CMP for o in n.ops):
            walk(n.left)
            for c in n.comparators:
                walk(c)
        elif isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            walk(n.left)
            walk(n.right)
        elif isinstance(n, (ast.Tuple, ast.List)):
            for e in n.elts:
                if not (isinstance(e, ast.Constant) and isinstance(e.value, str)):
                    raise ExprError(f"元组／列表里只能放字符串常量：{text!r}")
        elif isinstance(n, ast.Constant):
            v = n.value
            if isinstance(v, bool) or v is None or isinstance(v, str):
                return
            if isinstance(v, (int, float)) and v == 0:
                return
            raise ExprError(f"不允许数字字面量 {v!r}，请用 thr.<阈值名>：{text!r}")
        elif isinstance(n, ast.Name):
            if n.id == "thr":
                raise ExprError(f"thr 后面必须跟阈值名：{text!r}")
            feats.add(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "thr":
            thrs.add(n.attr)
        else:
            raise ExprError(f"不允许的写法 {type(n).__name__}：{text!r}")

    walk(tree)
    return Parsed(tree, frozenset(feats), frozenset(thrs))


def evaluate(text: str, features: Mapping[str, Any], thresholds: Mapping[str, float]) -> Any:
    p = parse(text)

    def ev(n: ast.AST):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.BoolOp):
            if isinstance(n.op, ast.And):
                return all(ev(v) for v in n.values)
            return any(ev(v) for v in n.values)
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return (not v) if isinstance(n.op, ast.Not) else -v
        if isinstance(n, ast.Compare):
            left = ev(n.left)
            for op, c in zip(n.ops, n.comparators):
                right = ev(c)
                if left is None or right is None:
                    if type(op) not in (ast.Eq, ast.NotEq):
                        raise MissingInput("比较里有 null")
                if not _CMP[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(n, ast.BinOp):
            return _BIN[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, (ast.Tuple, ast.List)):
            return tuple(e.value for e in n.elts)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            if n.id not in features:
                raise MissingInput(n.id)
            return features[n.id]
        if isinstance(n, ast.Attribute):
            if n.attr not in thresholds:
                raise ExprError(f"未定义的阈值 thr.{n.attr}")
            return thresholds[n.attr]
        raise ExprError(f"不允许的写法：{type(n).__name__}")   # parse 已经挡住，这里只是兜底

    return ev(p.tree)
