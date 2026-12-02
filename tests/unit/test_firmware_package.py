import contextlib
import io
import struct
import tempfile
import unittest
from pathlib import Path

from tools.firmware_analyzer.make_firmware_pkg import (
    APP_BASE_ADDR,
    APP_FLASH_END_ADDR,
    MAX_FW_SIZE,
    RAM_BASE_ADDR,
    RAM_SIZE,
    build_package,
)
from desktop.at_d878_studio.comm.firmware_emulator import FLASH_APP_SIZE as EMULATOR_APP_SIZE
from desktop.at_d878_studio.comm.flasher import FLASH_APP_SIZE as FLASHER_APP_SIZE


class TestFirmwarePackageValidation(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.binary_path = self.root / "firmware.bin"
        self.output_dir = self.root / "package"

    def tearDown(self):
        self.temp_dir.cleanup()

    def build(self, data):
        self.binary_path.write_bytes(data)
        with contextlib.redirect_stdout(io.StringIO()):
            return build_package(str(self.binary_path), str(self.output_dir))

    def test_rejects_image_shorter_than_vector_table(self):
        with self.assertRaisesRegex(ValueError, "vektör tablosunu"):
            self.build(b"\x00" * 7)
        self.assertFalse(self.output_dir.exists())

    def test_rejects_unaligned_or_out_of_range_stack_pointer(self):
        for sp in (RAM_BASE_ADDR + 1, RAM_BASE_ADDR + RAM_SIZE + 8):
            with self.subTest(sp=sp):
                image = struct.pack("<II", sp, APP_BASE_ADDR + 9) + b"\x00" * 8
                with self.assertRaisesRegex(ValueError, "stack pointer"):
                    self.build(image)
                self.assertFalse(self.output_dir.exists())

    def test_rejects_reset_handler_without_thumb_bit_or_outside_image(self):
        valid_sp = RAM_BASE_ADDR + RAM_SIZE
        for reset in (APP_BASE_ADDR + 8, APP_BASE_ADDR + 17):
            with self.subTest(reset=reset):
                image = struct.pack("<II", valid_sp, reset) + b"\x00" * 8
                with self.assertRaisesRegex(ValueError, "Reset Handler"):
                    self.build(image)
                self.assertFalse(self.output_dir.exists())

    def test_reset_handler_must_not_point_into_reserved_flash(self):
        image = struct.pack(
            "<II",
            RAM_BASE_ADDR + RAM_SIZE,
            APP_FLASH_END_ADDR + 1,
        ) + b"\x00" * 8
        with self.assertRaisesRegex(ValueError, "Reset Handler"):
            self.build(image)
        self.assertFalse(self.output_dir.exists())

    def test_package_flasher_and_emulator_share_linker_application_limit(self):
        self.assertEqual(MAX_FW_SIZE, 944 * 1024)
        self.assertEqual(FLASHER_APP_SIZE, MAX_FW_SIZE)
        self.assertEqual(EMULATOR_APP_SIZE, MAX_FW_SIZE)

    def test_rejects_image_larger_than_package_limit(self):
        image = b"\x00" * (MAX_FW_SIZE + 1)
        with self.assertRaisesRegex(ValueError, "sınırını aşıyor"):
            self.build(image)
        self.assertFalse(self.output_dir.exists())

    def test_builds_experimental_artifacts_for_valid_application_image(self):
        image = (
            struct.pack("<II", RAM_BASE_ADDR + RAM_SIZE, APP_BASE_ADDR + 9)
            + b"\x00" * 8
        )
        self.build(image)
        cdd = self.output_dir / "D878UVII_V4.00_OPEN.CDD"
        cdi = self.output_dir / "D878UVII_V4.00_OPEN.CDI"
        spi = self.output_dir / "D878UVII_V4.00_OPEN.spi"
        self.assertEqual(cdd.read_bytes(), image)
        self.assertEqual(cdi.stat().st_size, 278)
        self.assertEqual(spi.stat().st_size, 51)


if __name__ == "__main__":
    unittest.main()
