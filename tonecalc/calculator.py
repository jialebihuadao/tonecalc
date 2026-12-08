"""表达式白名单校验 + 自研递归下降求值。

刻意不使用 eval：白名单只是第一道闸，解析器本身只认识数字与四则运算符，
从根上避免任意代码执行。
"""

from __future__ import annotations

MAX_LEN = 40
ALLOWED_CHARS = frozenset("0123456789+-*/.")


class CalcError(Exception):
    """表达式非法 / 除零 / 结果溢出。"""


def validate(expr: str) -> bool:
    """白名单校验：只允许 0-9 . + - * /，且长度受限。"""
    if len(expr) > MAX_LEN:
        return False
    return all(ch in ALLOWED_CHARS for ch in expr)


def _tokenize(expr: str) -> list[float | str]:
    tokens: list[float | str] = []
    i, n = 0, len(expr)
    while i < n:
        ch = expr[i]
        if ch.isdigit() or ch == ".":
            j = i
            while j < n and (expr[j].isdigit() or expr[j] == "."):
                j += 1
            chunk = expr[i:j]
            if chunk.count(".") > 1:
                raise CalcError("数字格式错误")
            try:
                tokens.append(float(chunk))
            except ValueError as exc:  # 例如单独一个 "."
                raise CalcError("数字格式错误") from exc
            i = j
        elif ch in "+-*/":
            tokens.append(ch)
            i += 1
        else:
            raise CalcError(f"非法字符: {ch}")
    return tokens


class _Parser:
    def __init__(self, tokens: list[float | str]) -> None:
        self._tokens = tokens
        self._pos = 0

    def _peek(self) -> float | str | None:
        return self._tokens[self._pos] if self._pos < len(self._tokens) else None

    def parse(self) -> float:
        value = self._expression()
        if self._pos != len(self._tokens):
            raise CalcError("表达式不完整")
        return value

    def _expression(self) -> float:
        value = self._term()
        while self._peek() in ("+", "-"):
            op = self._tokens[self._pos]
            self._pos += 1
            rhs = self._term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def _term(self) -> float:
        value = self._factor()
        while self._peek() in ("*", "/"):
            op = self._tokens[self._pos]
            self._pos += 1
            rhs = self._factor()
            if op == "*":
                value *= rhs
            else:
                if rhs == 0:
                    raise CalcError("除数为 0")
                value /= rhs
        return value

    def _factor(self) -> float:
        token = self._peek()
        if token == "-":
            self._pos += 1
            return -self._factor()
        if token == "+":
            self._pos += 1
            return self._factor()
        if isinstance(token, float):
            self._pos += 1
            return token
        raise CalcError("表达式不完整")


def format_number(value: float) -> str:
    """把结果格式化成显示字符串。"""
    if value != value or value in (float("inf"), float("-inf")):
        raise CalcError("结果溢出")
    if abs(value) < 1e-12:
        value = 0.0
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    text = f"{value:.10g}"
    return text


def evaluate(expr: str) -> str:
    """校验并求值，返回显示用字符串；任何异常统一抛 CalcError。"""
    if not expr or not validate(expr):
        raise CalcError("表达式非法")
    tokens = _tokenize(expr)
    if not tokens:
        raise CalcError("空表达式")
    return format_number(_Parser(tokens).parse())