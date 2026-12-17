"""Publication checks for the explorer page. Standard library only.

The hosted copy and the file opened from disk carry the same Content-Security-Policy, so no
view may write inline scripts or style attributes: computed sizes and colours go through
data-css and the CSSOM (src/app.ts). The page uses the korayoner.dev family layer.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "public/index.html").read_text(encoding="utf8")


class Site(unittest.TestCase):
    def test_content_security_policy(self):
        m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', PAGE)
        self.assertIsNotNone(m)
        csp = m.group(1)
        for part in ("default-src 'self'", "script-src 'self'", "style-src 'self'", "object-src 'none'"):
            self.assertIn(part, csp)
        self.assertNotRegex(csp, r"unsafe-|https?:")

    def test_no_inline_code(self):
        self.assertNotRegex(PAGE, r"<script>(?!</script>)|<style[\s>]|\sstyle=\"|\son[a-z]+=\"")
        for f in sorted((ROOT / "src").glob("*.ts")):
            self.assertNotRegex(f.read_text(encoding="utf8"), r"\sstyle=[\"']", f.name)

    def test_family_layer_and_credit(self):
        sheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', PAGE)
        self.assertEqual(sheets[-1], "assets/family.css")
        self.assertIn('Built by <a href="https://korayoner.dev/hakkimda/">Koray Öner</a>', PAGE)
        self.assertIn('<span class="author">by Koray Öner</span>', PAGE)
        for font in ("inter-latin-wght-normal", "jetbrains-mono-latin-wght-normal"):
            self.assertTrue((ROOT / f"public/assets/fonts/{font}.woff2").is_file())

    def test_sharing_metadata(self):
        for key in ("og:title", "og:description", "og:image", "og:url"):
            self.assertRegex(PAGE, rf'<meta property="{key}" content="[^"]+"')
        self.assertIn('<meta name="twitter:card" content="summary_large_image" />', PAGE)
        png = (ROOT / "public/social.png").read_bytes()
        self.assertEqual((int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")), (1200, 630))

    def test_hosted_address(self):
        self.assertEqual((ROOT / "public/CNAME").read_text().strip(), "stormledger.korayoner.dev")
        self.assertIn('<link rel="canonical" href="https://stormledger.korayoner.dev/" />', PAGE)


if __name__ == "__main__":
    unittest.main()
