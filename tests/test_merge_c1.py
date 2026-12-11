"""Guards the contacts-v2 merge: catalog files stay consistent and the 17 C1 rows keep main's values.

Why it exists: the merge of data/contacts-v2 into main had a conflict in the three catalog files.
The pinned rule is that the 17 C1 rows from main (commit 934a98e) win and nothing else changes.
Run from any directory: python3 tests/test_merge_c1.py (set FULL_HASH=1 to re-hash every PDF).
"""
import csv
import hashlib
import json
import os
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Pinned SHA, not origin/main, because origin/main moves when the merge PR lands.
MAIN_BEFORE_MERGE = "934a98e"
EXPECTED_ROW_COUNT = 5811

# sha256 -> (uin, how the row relates to the contacts-v2 branch)
C1_ROWS = {
    "15a88ff85ea6c90afa9fc83b4a74fba36b0c708e8165b1bbb3142c85cdad0d1a": ("SBIHLIP11003V011011", "main_only"),
    "219e61644796fbf165d94ff25030df320f487a9317bb28563b7c9ff4de56a64a": ("SBIHLIP11004V011011", "main_only"),
    "2ad1216c9c81bd7d6acddcc4cf95211035c2a93d69a81c6ee65f5e75c9b889df": ("CHIHLIP22223V012122", "main_only"),
    "2e27c2193486e94ae2b51302ac83c834e95141713124ac5335077c2c3d957858": ("TATHLIP21253V022021", "changed"),
    "3415bb4ea66948ba6d9ef7e3acc9c1a34b7187c6e4e3730cc293061c08bc056f": ("HDFHLIP21005V022122", "main_only"),
    "53eea98c6a556b54190783bf380a2730fbc6a9affc9a53456769a24091e79a09": ("RHIHLIP20154V011920", "main_only"),
    "5a71fc3f1568333e5f54c7791b250c12832c0faa545a2bfa5957cc66d1d42fe7": ("RSAHLIP21437V022021", "main_only"),
    "5b8f496626bee04361b6669ad5e5a5b51bffbc223126197457106e0dccdb2c63": ("SBIHLIP26038V012526", "main_only"),
    "69455a324a8c8694550929c5f4903f0237ac27a820c2db0f0503618d4427392e": ("HDFHLIP26057V062526", "changed"),
    "73d8023f465e54350a408f29a3cbde581131568f70a1a39ee68994f81cc795a3": ("NBHHLIP27059V022627", "main_only"),
    "943bece6a78b082e55acab8d21a73f7f48474f3e3741b8792766be97b7d0590c": ("RSAHLIP21431V022021", "main_only"),
    "b1f5386099d6a7e09116cdf0207caa8e6bacf9e033be1e08d52d29a11a75dca4": ("RSAHLIP21432V022021", "main_only"),
    "c05be18685fbd23e2325c7d0dd07a75b7ea0da23248ebfa639ffe4d7b2a1d71f": ("ADIHLIP24097V012324", "main_only"),
    "cac3d77cbd7fd3e518433844c14f905598f1b0e14d844875bf66fde406e0abab": ("CHIHLIP25036V012425", "main_only"),
    "e141d02673a86b10330cbdda2aa6287d57f8665360ed6bc5d08d19a10a995064": ("HDFHLIP23192V012223", "changed"),
    "e48b1ebffd04c63eb1c47468c3dd3909e41f9c207e3e33147c8bd88a68600f23": ("RSAHLIP20177V011920", "main_only"),
    "eb4984bd31cc9b855cbf6772cb8d0e2176f3dbec6604c5b5144df9367d419d6c": ("HDFHLIP22021V042122", "changed"),
}


def read_csv(path):
    with open(os.path.join(REPO, path), newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_main_catalog_before_merge():
    text = subprocess.run(
        ["git", "-C", REPO, "show", f"{MAIN_BEFORE_MERGE}:catalog.csv"],
        check=True, capture_output=True,
    ).stdout.decode("utf-8")
    return list(csv.DictReader(text.splitlines(keepends=True)))


class MergeC1Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = read_csv("catalog.csv")
        cls.by_sha = {row["sha256"]: row for row in cls.catalog}
        cls.main_rows = {row["sha256"]: row for row in read_main_catalog_before_merge()}

    def test_row_count_and_unique_sha256(self):
        self.assertEqual(len(self.catalog), EXPECTED_ROW_COUNT)
        self.assertEqual(len(self.by_sha), len(self.catalog))

    def test_c1_rows_equal_main(self):
        for sha, (uin, _relation) in C1_ROWS.items():
            with self.subTest(sha=sha[:8]):
                self.assertIn(sha, self.by_sha)
                self.assertIn(sha, self.main_rows)
                self.assertEqual(self.by_sha[sha]["uin"], uin)
                self.assertEqual(self.by_sha[sha], self.main_rows[sha])

    def test_pinned_changed_rows(self):
        row = self.by_sha["69455a324a8c8694550929c5f4903f0237ac27a820c2db0f0503618d4427392e"]
        self.assertEqual(row["uin"], "HDFHLIP26057V062526")
        self.assertEqual(row["category"], "health_individual")
        self.assertEqual(row["uin_source"], "pdf_text")
        self.assertEqual(row["tag_status"], "complete")
        self.assertEqual(self.by_sha["e141d02673a86b10330cbdda2aa6287d57f8665360ed6bc5d08d19a10a995064"]["doc_type"], "wording")
        self.assertEqual(self.by_sha["eb4984bd31cc9b855cbf6772cb8d0e2176f3dbec6604c5b5144df9367d419d6c"]["doc_type"], "wording")
        tata = self.by_sha["2e27c2193486e94ae2b51302ac83c834e95141713124ac5335077c2c3d957858"]
        self.assertEqual(tata["product_name"], "TATA AIG MediCare Plus")
        self.assertEqual(tata["doc_type"], "wording")
        self.assertEqual(tata["uin_source"], "pdf_text")

    def test_main_only_row_file_exists(self):
        row = self.by_sha["15a88ff85ea6c90afa9fc83b4a74fba36b0c708e8165b1bbb3142c85cdad0d1a"]
        self.assertTrue(os.path.isfile(os.path.join(REPO, row["pdf_path"])))

    def test_jsonl_matches_csv(self):
        with open(os.path.join(REPO, "catalog.jsonl"), encoding="utf-8") as handle:
            jsonl_rows = [json.loads(line) for line in handle if line.strip()]
        self.assertEqual(jsonl_rows, self.catalog)

    def test_untagged_is_non_complete_rows(self):
        expected = [row for row in self.catalog if row["tag_status"] != "complete"]
        self.assertEqual(read_csv("untagged.csv"), expected)

    def test_every_pdf_path_exists(self):
        missing = [row["pdf_path"] for row in self.catalog
                   if not os.path.isfile(os.path.join(REPO, row["pdf_path"]))]
        self.assertEqual(missing, [])

    @unittest.skipUnless(os.environ.get("FULL_HASH") == "1", "set FULL_HASH=1 to re-hash every PDF")
    def test_every_pdf_hashes_to_catalog_sha256(self):
        mismatched = []
        for row in self.catalog:
            with open(os.path.join(REPO, row["pdf_path"]), "rb") as handle:
                if hashlib.sha256(handle.read()).hexdigest() != row["sha256"]:
                    mismatched.append(row["pdf_path"])
        self.assertEqual(mismatched, [])


if __name__ == "__main__":
    unittest.main()
