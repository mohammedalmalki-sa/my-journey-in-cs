"""Black-box transcripts with an independent total/reference policy."""
import os
import random
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from mips_model import SourceModel

ASM = Path(__file__).resolve().parents[1] / "campus_cafe.asm"
MODEL = SourceModel(ASM)
LIMIT = 2**31 - 1
PRICES = [8, 5, 15, 6]


def reference(lines):
    total = accepted = invalid_item = invalid_qty = overflow = 0
    it = iter(lines)
    def parse(s):
        if not re.fullmatch(r"[0-9]{1,126}", s):
            return None
        n = int(s)
        return n if n <= LIMIT else None
    for item in it:
        item = parse(item)
        if item == 0:
            break
        if item is None or not 1 <= item <= 4:
            invalid_item += 1
            continue
        qty = parse(next(it))
        if qty is None or qty == 0:
            invalid_qty += 1
            continue
        new_total = total + PRICES[item-1]*qty
        if new_total > LIMIT:
            overflow += 1
            continue
        total = new_total
        accepted += 1
    return (total, accepted, invalid_item, invalid_qty, overflow)


def observed(output):
    totals = re.findall(r"Total: (\d+) SAR", output)
    if len(totals) != 1:
        raise AssertionError(output)
    return (int(totals[0]), output.count("Order item added."),
            output.count("Invalid item."), output.count("Invalid quantity."),
            output.count("Order total would exceed"))


CASES = {
    "empty_order": ["0"],
    "coffee": ["1", "2", "0"],
    "tea": ["2", "3", "0"],
    "sandwich": ["3", "4", "0"],
    "cookie": ["4", "5", "0"],
    "all_products": ["1", "1", "2", "2", "3", "3", "4", "4", "0"],
    "repeat_product": ["1", "3", "1", "5", "0"],
    "out_of_range_item": ["5", "999", "2", "1", "0"],
    "negative_item": ["-1", "0"],
    "blank_item": ["", "0"],
    "text_item": ["coffee", "1a", "0"],
    "valid_leading_zeros": ["0001", "0002", "00"],
    "invalid_quantity": ["1", "0", "2", "-5", "3", "abc", "4", "", "2", "2", "0"],
    "whitespace_and_sign": [" 1", "1 ", "+1", "1", " 2", "0"],
    "integer_parse_overflow": ["2147483648", "4294967296", "1", "999999999999999", "0"],
    "int_max_item": ["2147483647", "0"],
    "multiplication_overflow": ["3", "143165577", "1", "1", "0"],
    "addition_overflow": ["1", "268435455", "1", "1", "2", "1", "0"],
    "exact_total_limit": ["2", "429496727", "4", "2", "1", "1", "0"],
    "overflow_preserves_total": ["2", "2", "1", "2147483647", "4", "1", "0"],
    "long_input_truncation": ["0"*126+"1", "1", "0"*126+"1", "1", "1", "0"],
    "max_non_truncated_line": ["0"*125+"1", "0"*125+"2", "0"],
    "unicode_invalid": ["١", "1", "٢", "0"],
}


class ModelTests(unittest.TestCase):
    def verify(self, lines):
        expected = reference(lines)
        for delayed in (False, True):
            with self.subTest(delayed=delayed, lines=lines):
                self.assertEqual(observed(MODEL.run(lines, delayed=delayed)), expected)

    def test_randomized_orders(self):
        rng = random.Random(217)
        for _ in range(200):
            lines = []
            for _ in range(rng.randrange(1, 25)):
                item = rng.choice(["1", "2", "3", "4", "5", "bad", "-2"])
                lines.append(item)
                if item in "1234" and len(item) == 1:
                    lines.append(rng.choice([str(rng.randint(1, 1000)), "0", "bad",
                                             "2147483647", "268435455", "2147483648"]))
            lines.append("0")
            self.verify(lines)


def make_test(lines):
    def test(self):
        self.verify(lines)
    return test


for name, lines in CASES.items():
    setattr(ModelTests, "test_" + name, make_test(lines))


# Optional genuine MARS integration; not marked as passed without a supplied JAR.
@unittest.skipUnless(os.environ.get("MARS_JAR") and shutil.which("java"),
                     "Set MARS_JAR to a locally installed MARS JAR")
class MarsIntegrationTests(unittest.TestCase):
    def test_transcripts_on_mars(self):
        jar = Path(os.environ["MARS_JAR"]).resolve(strict=True)
        for name, lines in CASES.items():
            # Non-ASCII console encoding depends on the host JVM; verify it manually.
            if name == "unicode_invalid":
                continue
            for delayed in (False, True):
                with self.subTest(name=name, delayed=delayed):
                    cmd = ["java", "-jar", str(jar), "nc", "sm", "ae1", "se2"]
                    if delayed:
                        cmd.append("db")
                    cmd.append(str(ASM))
                    proc = subprocess.run(cmd, input="\n".join(lines)+"\n", text=True,
                                          capture_output=True, timeout=20, check=True)
                    self.assertEqual(observed(proc.stdout), reference(lines))


if __name__ == "__main__":
    unittest.main()
