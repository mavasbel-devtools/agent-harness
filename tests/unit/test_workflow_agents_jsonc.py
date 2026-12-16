# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The JSONC tokenizer and parser keep exact source offsets."""

from tests.fakes.workflow_agents_fixtures import Case
from tools.workflow_agents.errors import ConfigError
from tools.workflow_agents.jsonc import JsoncParser, Token, Value


def tokens(text: str) -> list[tuple[str, int, int]]:
    """Return every token of text up to and including the end token."""
    lexer = JsoncParser(text)
    found = []
    while True:
        token = lexer.take()
        found.append((token.kind, token.start, token.end))
        if token.kind == "end":
            return found


class TokenizerTests(Case):
    """Blanks and comments are skipped; each token carries its offsets."""

    def test_punctuation_literals_and_strings(self) -> None:
        """Each token kind ends exactly after its last character."""
        self.assertEqual(
            tokens('{"a\\"b":[1,true]}'),
            [
                ("{", 0, 1),
                ("string", 1, 7),
                (":", 7, 8),
                ("[", 8, 9),
                ("literal", 9, 10),
                (",", 10, 11),
                ("literal", 11, 15),
                ("]", 15, 16),
                ("}", 16, 17),
                ("end", 17, 17),
            ],
        )

    def test_literal_stops_at_every_delimiter(self) -> None:
        """A literal ends before any structural, quote, slash or blank character."""
        for delimiter in '{}[],:/" \t\r\n':
            with self.subTest(delimiter=delimiter):
                self.assertEqual(
                    JsoncParser("12" + delimiter).take(), Token("literal", 0, 2)
                )

    def test_comments_and_blanks_are_skipped(self) -> None:
        """Line comments end after their newline; block comments after `*/`."""
        self.assertEqual(tokens("//\n1"), [("literal", 3, 4), ("end", 4, 4)])
        self.assertEqual(
            tokens("// x\n// y\n1"), [("literal", 10, 11), ("end", 11, 11)]
        )
        self.assertEqual(tokens("/**/1"), [("literal", 4, 5), ("end", 5, 5)])
        self.assertEqual(tokens("/*/ */1"), [("literal", 6, 7), ("end", 7, 7)])
        self.assertEqual(
            tokens(" \t\r\n1// tail"), [("literal", 4, 5), ("end", 12, 12)]
        )
        self.assertEqual(
            tokens("1/* a */ /* b */"), [("literal", 0, 1), ("end", 16, 16)]
        )

    def test_string_escapes(self) -> None:
        """An escaped quote or backslash does not end the string."""
        self.assertEqual(tokens('"\\\\"'), [("string", 0, 4), ("end", 4, 4)])
        self.assertEqual(
            tokens('"\\"" 1'), [("string", 0, 4), ("literal", 5, 6), ("end", 6, 6)]
        )
        self.assertEqual(
            tokens('"a" "b"'), [("string", 0, 3), ("string", 4, 7), ("end", 7, 7)]
        )

    def test_offsets_start_at_zero(self) -> None:
        """The first token and the end of an empty text start at offset 0."""
        self.assertEqual(tokens(""), [("end", 0, 0)])
        self.assertEqual(tokens(" "), [("end", 1, 1)])
        self.assertEqual(tokens("{"), [("{", 0, 1), ("end", 1, 1)])

    def test_lookahead_is_kept_until_taken(self) -> None:
        """token() peeks; take() consumes; take(kind) checks the kind."""
        lexer = JsoncParser("[1]")
        self.assertIs(lexer.token(), lexer.token())
        self.assertEqual(lexer.take("["), Token("[", 0, 1))
        with self.assertRaisesRegex(ConfigError, "^expected \\], found literal$"):
            lexer.take("]")
        self.assertEqual(lexer.take(), Token("literal", 1, 2))

    def test_tokenizer_errors(self) -> None:
        """Unterminated strings and comments and lone slashes are rejected."""
        cases = {
            '"unfinished': "^unterminated string$",
            '"\\"': "^unterminated string$",
            "/* unfinished": "^unterminated block comment$",
            "/* *": "^unterminated block comment$",
            "/": "^unexpected character '/'$",
            "1 /x": "^unexpected character '/'$",
        }
        for text, message in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(ConfigError, message):
                tokens(text)


class ParserTests(Case):
    """Values are parsed with their offsets; malformed documents are rejected."""

    def test_object_members_commas_and_offsets(self) -> None:
        """Members keep key, value, trailing comma and start offset."""
        root = JsoncParser(' { "a" : 1 , "b": {}, } ').parse()
        self.assertEqual((root.kind, root.start, root.end), ("object", 1, 23))
        obj = root.object_value
        if obj is None:
            message = "obj is None"
            raise AssertionError(message)
        self.assertEqual((obj.start, obj.close), (1, Token("}", 22, 23)))
        first, second = obj.members
        self.assertEqual(
            (first.key, first.start, first.comma), ("a", 3, Token(",", 11, 12))
        )
        self.assertEqual(first.value, Value("literal", 9, 10))
        self.assertEqual(
            (second.key, second.start, second.comma), ("b", 13, Token(",", 20, 21))
        )
        self.assertEqual(
            (second.value.kind, second.value.start, second.value.end),
            ("object", 18, 20),
        )
        self.assertEqual(
            second.value.object_value.members if second.value.object_value else None, []
        )

    def test_last_member_without_comma(self) -> None:
        """A member without a comma ends the object."""
        obj = JsoncParser('{"a":1}').parse().object_value
        if obj is None:
            message = "obj is None"
            raise AssertionError(message)
        self.assertEqual([(m.key, m.comma) for m in obj.members], [("a", None)])

    def test_arrays_and_scalars(self) -> None:
        """Arrays (also with a trailing comma) and scalars keep their extent."""
        for text, expected in (
            ("[]", Value("array", 0, 2)),
            ("[1,2]", Value("array", 0, 5)),
            ("[1,2,]", Value("array", 0, 6)),
            ("[[1],{}]", Value("array", 0, 8)),
            ('"x"', Value("string", 0, 3)),
            ("null", Value("literal", 0, 4)),
        ):
            with self.subTest(text=text):
                self.assertEqual(JsoncParser(text).parse(), expected)

    def test_parser_errors(self) -> None:
        """Every malformed document raises ConfigError with its reason."""
        cases = {
            "{} {}": "^unexpected content after the top-level value$",
            "{x:1}": "^expected string, found literal$",
            '{"a" 1}': "^expected :, found literal$",
            "invalid": "^invalid JSON value: Expecting value$",
            '"\\x"': "^invalid JSON value: Invalid \\\\escape$",
            "": "^expected JSON value, found end$",
            '{"x":}': "^expected JSON value, found }$",
            "[1 2]": "^expected \\], found literal$",
            '{"x":0,"x":1}': "^duplicate object key 'x'$",
            '{"a":1 "b":2}': "^expected }, found string$",
            "[,]": "^expected JSON value, found ,$",
        }
        for text, message in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(ConfigError, message):
                JsoncParser(text).parse()

    def test_invalid_value_keeps_its_cause(self) -> None:
        """The decoding error is chained as the cause."""
        with self.assertRaises(ConfigError) as caught:
            JsoncParser("nope").parse()
        self.assertEqual(type(caught.exception.__cause__).__name__, "JSONDecodeError")
