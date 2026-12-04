import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from dados.paths import data_root


class DataPathTests(unittest.TestCase):
    def test_source_mode_uses_repository_data_directory(self):
        with patch.object(sys, "frozen", False, create=True):
            self.assertEqual(data_root(), Path(__file__).resolve().parents[1] / "dados")

    def test_frozen_mode_uses_persistent_user_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"LOCALAPPDATA": temporary}):
                with patch.object(sys, "frozen", True, create=True):
                    self.assertEqual(
                        data_root(),
                        Path(temporary) / "Proj-Estoque" / "dados",
                    )

    def test_explicit_data_directory_overrides_execution_mode(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"PROJ_ESTOQUE_DATA_DIR": temporary}):
                with patch.object(sys, "frozen", True, create=True):
                    self.assertEqual(data_root(), Path(temporary))


if __name__ == "__main__":
    unittest.main()
