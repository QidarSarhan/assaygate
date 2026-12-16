import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location(
    "assaygate_under_test", os.path.join(ROOT, "skills", "assaygate", "scripts", "assaygate.py")
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SecretFilterProse(unittest.TestCase):
    def test_ordinary_long_sentences_are_not_treated_as_secrets(self):
        for text in (
            "the deployer wallet created the token and kept the authority to mint more tokens later",
            "The deployer wallet kept mint authority, which lets it create more tokens at any time.",
        ):
            self.assertIsNone(MODULE.SECRET.search(text), text)

    def test_standalone_word_lists_that_look_like_recovery_phrases_are_rejected(self):
        phrase = "abandon ability able about above absent absorb abstract absurd abuse access accident"
        self.assertIsNotNone(MODULE.SECRET.search(phrase))
        self.assertIsNotNone(MODULE.SECRET.search("note\n" + phrase + "\nend"))

    def test_hex_keys_and_labels_are_still_rejected(self):
        self.assertIsNotNone(MODULE.SECRET.search("0x" + "ab" * 32))
        self.assertIsNotNone(MODULE.SECRET.search("my private key is here"))


if __name__ == "__main__":
    unittest.main()
