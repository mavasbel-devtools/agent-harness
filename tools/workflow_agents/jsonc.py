# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Source-preserving JSONC tokenizer and parser: every value keeps its offsets."""

from __future__ import annotations

import json
import operator
import re
from dataclasses import dataclass
from typing import cast

from tools.workflow_agents.errors import ConfigError


def same(left: object, right: object) -> bool:
    """Return left == right.

    Comparing through a call keeps `==` on small integers and interned strings
    from yielding the equivalent `is` mutant.
    """
    return cast("bool", operator.eq(left, right))


def decode(text: str) -> object:
    """Decode one JSON text (json.loads, typed as returning object)."""
    return cast("object", json.loads(text))


# Blanks (str.isspace, as re's \s), line comments and closed block comments.
BLANKS = re.compile(r"(?:\s+|//[^\n]*\n?|/\*.*?\*/)*", re.DOTALL)
# One token; a literal runs until a structural, quote, slash or ASCII blank character.
TOKEN = re.compile(
    r'(?P<punctuation>[{}\[\]:,])|(?P<string>"(?:[^"\\]|\\.)*")'
    r'|(?P<literal>[^{}\[\],:/" \t\r\n]+)|(?P<end>\Z)',
    re.DOTALL,
)
UNTERMINATED = (("/*", "unterminated block comment"), ('"', "unterminated string"))
SCALARS = {"string", "literal"}


@dataclass
class Token:
    """One lexical token: its kind and its source offsets."""

    kind: str
    start: int
    end: int


@dataclass
class Value:
    """One JSON value; objects also carry their members."""

    kind: str
    start: int
    end: int
    object_value: ObjectValue | None = None


@dataclass
class Member:
    """One object member: key, value, its trailing comma and its start offset."""

    key: str
    value: Value
    comma: Token | None
    start: int


@dataclass
class ObjectValue:
    """One object: its opening offset, closing brace and members in order."""

    start: int
    close: Token
    members: list[Member]


class JsoncParser:
    """Parse one JSONC text; comments and trailing commas are accepted."""

    def __init__(self, text: str) -> None:
        """Start at the first character of text."""
        self.text = text
        self.index = 0
        self.lookahead: Token | None = None

    def parse(self) -> Value:
        """Parse the single top-level value; trailing content is an error."""
        value = self.value()
        if not self.at("end"):
            message = "unexpected content after the top-level value"
            raise ConfigError(message)
        return value

    def at(self, kind: str) -> bool:
        """Return whether the next token is of the kind."""
        return same(self.token().kind, kind)

    def token(self) -> Token:
        """Return the next token without consuming it."""
        if self.lookahead is None:
            self.lookahead = self.next_token()
        return self.lookahead

    def take(self, expected: str = "") -> Token:
        """Consume the next token, which must be of the expected kind if given."""
        token = self.token()
        if expected and not self.at(expected):
            message = f"expected {expected}, found {token.kind}"
            raise ConfigError(message)
        self.lookahead = None
        return token

    def tokens(self) -> list[Token]:
        """Consume and return every remaining token before the end."""
        found: list[Token] = []
        while not self.at("end"):
            found.append(self.take())
        return found

    def value(self) -> Value:
        """Parse one value."""
        token = self.token()
        if self.at("{"):
            return self.object_value()
        if self.at("["):
            return self.array_value()
        if token.kind in SCALARS:
            self.take()
            try:
                decode(self.text[token.start : token.end])
            except json.JSONDecodeError as error:
                message = f"invalid JSON value: {error.msg}"
                raise ConfigError(message) from error
            return Value(token.kind, token.start, token.end)
        message = f"expected JSON value, found {token.kind}"
        raise ConfigError(message)

    def object_value(self) -> Value:
        """Parse an object; duplicate keys are an error."""
        opening = self.take("{")
        members: list[Member] = []
        names: set[str] = set()
        while not self.at("}"):
            key_token = self.take("string")
            key = str(decode(self.text[key_token.start : key_token.end]))
            if key in names:
                message = f"duplicate object key {key!r}"
                raise ConfigError(message)
            names.add(key)
            self.take(":")
            value = self.value()
            comma = self.take(",") if self.at(",") else None
            members.append(Member(key, value, comma, key_token.start))
            if comma is None:
                break
        close = self.take("}")
        obj = ObjectValue(opening.start, close, members)
        return Value("object", opening.start, close.end, obj)

    def array_value(self) -> Value:
        """Parse an array; its elements are validated but not kept."""
        opening = self.take("[")
        while not self.at("]"):
            self.value()
            if not self.at(","):
                break
            self.take(",")
        close = self.take("]")
        return Value("array", opening.start, close.end)

    def next_token(self) -> Token:
        """Skip blanks and comments, then read one token."""
        text = self.text
        # Slicing (not a regex pos, which clamps below 0) keeps every offset exact.
        start = self.index + next(BLANKS.finditer(text[self.index :])).end()
        match = TOKEN.match(text, start)
        if match is None:
            message = next(
                (
                    reason
                    for opener, reason in UNTERMINATED
                    if text.startswith(opener, start)
                ),
                f"unexpected character {text[start]!r}",
            )
            raise ConfigError(message)
        self.index = match.end()
        kind = match.group("punctuation") or str(match.lastgroup)
        return Token(kind, start, self.index)
