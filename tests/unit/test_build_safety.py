import hashlib
import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

from scripts.build import (
    SCT3258_BOOT_SHA256,
    build,
    read_embedded_sct3258_boot_block,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TestBuildSafety(unittest.TestCase):
    def test_embedded_sct3258_block_has_expected_size_and_fingerprint(self):
        header = (
            PROJECT_ROOT
            / "firmware"
            / "drivers"
            / "include"
            / "sct3258_boot_blob.h"
        )
        block = read_embedded_sct3258_boot_block(header)
        self.assertEqual(len(block), 2048)
        self.assertEqual(hashlib.sha256(block).hexdigest(), SCT3258_BOOT_SHA256)

    def test_rejects_missing_or_truncated_embedded_block(self):
        missing_header = self._write_temporary_file("// no boot blob")
        with self.assertRaisesRegex(ValueError, "bulunamadı"):
            read_embedded_sct3258_boot_block(missing_header)

        with self.assertRaisesRegex(ValueError, "boyutu geçersiz"):
            read_embedded_sct3258_boot_block(
                self._write_temporary_header("0x01, 0x02")
            )

    def test_build_stops_before_creating_outputs_if_boot_verification_fails(self):
        with (
            mock.patch("scripts.build.verify_sct3258_boot_block", return_value=False),
            mock.patch("scripts.build.os.makedirs") as make_directory,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertFalse(build())
        make_directory.assert_not_called()

    def _write_temporary_header(self, body):
        return self._write_temporary_file(
            f"static const uint8_t SCT3258_BOOT_BLOB[2048] = {{{body}}};"
        )

    def _write_temporary_file(self, contents):
        import tempfile

        temp_file = tempfile.NamedTemporaryFile(
            mode="w", encoding="ascii", suffix=".h", delete=False
        )
        self.addCleanup(Path(temp_file.name).unlink, missing_ok=True)
        with temp_file:
            temp_file.write(contents)
        return Path(temp_file.name)


if __name__ == "__main__":
    unittest.main()
