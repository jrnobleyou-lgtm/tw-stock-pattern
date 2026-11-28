import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import nlp_small


class TestNlpSmall(unittest.TestCase):
    def test_load_without_dir(self):
        m, why = nlp_small.load("")
        self.assertIsNone(m)
        self.assertTrue(why)

    def test_load_missing_files(self):
        with tempfile.TemporaryDirectory() as d:
            m, why = nlp_small.load(d)
            self.assertIsNone(m)
            self.assertIn("缺", why)

    def test_record_and_threshold(self):
        st = nlp_small.new_stat()
        nlp_small.record(st, -1, -1, 0.9)
        nlp_small.record(st, 0, 1, 0.5)
        self.assertEqual((st["n"], st["agree"], st["hi_n"], st["hi_agree"]), (2, 1, 1, 1))
        self.assertEqual(st["tab"]["-1"]["-1"], 1)
        self.assertEqual(st["tab"]["0"]["1"], 1)

    def test_text_of_handles_missing_fields(self):
        self.assertEqual(nlp_small.text_of({"title": "標題"}), "標題。")
        self.assertEqual(nlp_small.text_of({"title": "A", "text": "x" * 1000}), "A。" + "x" * 600)

    def test_softmax_sums_to_one(self):
        self.assertAlmostEqual(sum(nlp_small.softmax([1.0, 2.0, 3.0])), 1.0)


if __name__ == "__main__":
    unittest.main()
