"""Run with: python3 -m unittest discover plugin/guardrails/permissions"""
import unittest

from shell import split


class SplitTest(unittest.TestCase):
    def words(self, text):
        return [words for words, _ in split(text)[0]]

    def test_it_finds_every_command(self):
        self.assertEqual(self.words("a 1 && b | c; (d)\ne & f || g"), [["a", "1"], ["b"], ["c"], ["d"], ["e"], ["f"], ["g"]])

    def test_quotes_keep_words_together(self):
        self.assertEqual(self.words("""a 'b; c' "d && e" f\\ g x"y"z # done"""), [["a", "b; c", "d && e", "f g", "xyz"]])

    def test_it_finds_what_runs_inside_a_command(self):
        self.assertEqual(split('a "$(b "c)" d)" `e` <(f)')[1], ['b "c)" d', "e", "f"])
        self.assertEqual(split("a '$(b)' '`c`'")[1], [])

    def test_text_given_to_a_command_is_kept_apart(self):
        commands, inner, bodies = split("a <<'EOF' > out\nit's; b\nEOF\nc")
        self.assertEqual((commands, inner, bodies), ([(["a"], ["out"]), (["c"], [])], [], ["it's; b\n"]))
        self.assertEqual(split("a \"$(cat <<'X'\ndon't )\nX\n)\" b")[0], [(["a", "", "b"], [])])

    def test_files_written_to_are_kept_apart_and_files_read_are_words(self):
        self.assertEqual(split("a > x 2>> y < z 2>&1 &> w")[0][0], (["a", "z"], ["x", "y", "1", "w"]))

    def test_broken_text_still_ends(self):
        for text in ("'", '"', "`", "$(", "a <<E", "\\", "#", "<", "a >", "((", '"$('):
            split(text)


if __name__ == "__main__":
    unittest.main()
