"""Tests for the source file generator for library source files."""

import os
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import output_writers
from yaldevtools.source_generators import library

from tests import test_lib


class LibrarySourceFileGeneratorTest(test_lib.BaseTestCase):
    """Library source file generator tests."""

    def _CreateProjectConfig(self, library_name="libsample"):
        """Creates a ProjectConfiguration for library generation."""
        project_config = configuration.ProjectConfiguration()
        project_config.project_name = library_name
        project_config.project_year_of_creation = 2015
        project_config.project_authors = ["Author <a@example.com>"]
        project_config.python_module_authors = project_config.project_authors
        project_config.python_module_name = f"py{library_name[3:]:s}"
        project_config.python_module_year_of_creation = 2015
        project_config.tools_authors = project_config.project_authors
        project_config.tools_directory = f"{library_name[3:]:s}tools"
        project_config.tools_description = "Sample tools"
        project_config.tests_authors = project_config.project_authors
        project_config.library_name = library_name
        project_config.library_name_suffix = library_name[3:]
        project_config.library_description = "Sample library"
        return project_config

    def _GenerateLibrary(self, library_name, filenames):
        """Runs Generate on a library that has empty copies of the files.

        Args:
          library_name (str): name of the library.
          filenames (list[str]): names of the existing files of the library.

        Returns:
          dict[str, str]: content of the files of the library directory.
        """
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "libyal")
        project_config = self._CreateProjectConfig(library_name)

        with tempfile.TemporaryDirectory() as temp_dir:
            proj_root = os.path.join(temp_dir, library_name)
            lib_sub = os.path.join(proj_root, library_name)
            self._CreateFile(proj_root, f"include/{library_name:s}/types.h.in")
            os.makedirs(lib_sub)
            for filename in filenames:
                self._CreateFile(lib_sub, filename, "old")

            generator = library.LibrarySourceFileGenerator(
                temp_dir, data_directory, template_directory
            )
            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, output_writers.FileWriter(proj_root))

            return {
                filename: self._ReadFile(os.path.join(lib_sub, filename))
                for filename in os.listdir(lib_sub)
            }

    def testGenerate(self):
        """Tests Generate with missing types.h.in, existing types.h, and source
        files."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "libyal")

        with tempfile.TemporaryDirectory() as temp_dir:
            project_config = self._CreateProjectConfig("libsample")
            proj_root = os.path.join(temp_dir, "libsample")
            inc_sub = os.path.join(proj_root, "include", "libsample")
            lib_sub = os.path.join(proj_root, "libsample")
            os.makedirs(inc_sub)
            os.makedirs(lib_sub)

            generator = library.LibrarySourceFileGenerator(
                temp_dir, data_directory, template_directory
            )
            writer = output_writers.FileWriter(proj_root)

            # Missing types.h.in returns early.
            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, writer)
            self.assertFalse(os.path.exists(os.path.join(lib_sub, "libsample.c")))

            # Populate types.h.in and existing optional headers.
            with open(os.path.join(inc_sub, "types.h.in"), "w", encoding="utf8") as fh:
                fh.write("typedef intptr_t libsample_file_t;\n")

            types_h_path = os.path.join(lib_sub, "libsample_types.h")
            with open(types_h_path, "w", encoding="utf8") as fh:
                fh.write(
                    "#endif /* defined( HAVE_LOCAL_LIBSAMPLE ) */\n"
                    "typedef struct libsample_internal_x libsample_internal_x_t;\n"
                    "#endif /* !defined( _LIBSAMPLE_INTERNAL_TYPES_H ) */\n"
                )

            for fname in (
                "libsample_codepage.h",
                "libsample_error.h",
                "libsample_error.c",
                "libsample_notify.h",
                "libsample_notify.c",
            ):
                with open(os.path.join(lib_sub, fname), "w", encoding="utf8") as fh:
                    fh.write("")

            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, writer)

            libsample_c_path = os.path.join(lib_sub, "libsample.c")
            self.assertTrue(os.path.exists(libsample_c_path))
            with open(libsample_c_path, "r", encoding="utf8") as fh:
                libsample_c_text = fh.read()
            self.assertLess(
                libsample_c_text.index("/* LCOV_EXCL_START */"),
                libsample_c_text.index("int libsample_is_dll("),
            )
            self.assertLess(
                libsample_c_text.index("int libsample_is_dll("),
                libsample_c_text.index("/* LCOV_EXCL_STOP */"),
            )
            self.assertTrue(os.path.exists(os.path.join(lib_sub, "libsample.rc.in")))
            with open(types_h_path, "r", encoding="utf8") as fh:
                types_h_text = fh.read()
            self.assertIn("libsample_file_t", types_h_text)
            self.assertIn("libsample_internal_x_t", types_h_text)

    def testGenerateSkippedFiles(self):
        """Tests that a library does not get files that it provides itself."""
        # Each library provides the named files, so they are not overwritten.
        cases = [
            ("libclocale", ["codepage.h"]),
            ("libcerror", ["error.c", "error.h"]),
            ("libcnotify", ["notify.c", "notify.h"]),
            ("libcsplit", ["wide_string.c", "wide_string.h"]),
        ]
        for library_name, suffixes in cases:
            filenames = [
                f"{library_name:s}_{suffix:s}"
                for suffix in suffixes + ["codepage.h", "error.h", "notify.h"]
            ]
            contents = self._GenerateLibrary(library_name, filenames)

            for suffix in suffixes:
                self.assertEqual(
                    contents[f"{library_name:s}_{suffix:s}"], "old", suffix
                )

            self.assertIn(f"{library_name:s}.c", contents)

        # Without an error and notify header the related files are kept.
        contents = self._GenerateLibrary(
            "libsample",
            ["libsample_codepage.h", "libsample_error.c", "libsample_notify.c"],
        )
        self.assertEqual(contents["libsample_error.c"], "old")
        self.assertEqual(contents["libsample_notify.c"], "old")
        self.assertNotEqual(contents["libsample_codepage.h"], "old")

    def testGenerateTypesHeaderOfThreadsLibrary(self):
        """Tests that libcerror and libcthreads have no generated types header."""
        for library_name in ("libcerror", "libcthreads"):
            filename = f"{library_name:s}_types.h"
            contents = self._GenerateLibrary(library_name, [filename])

            self.assertEqual(contents[filename], "old")

    def testGenerateSkipsOtherTemplates(self):
        """Tests that templates without the libyal prefix are not used."""
        project_config = self._CreateProjectConfig("libsample")

        with tempfile.TemporaryDirectory() as temp_dir:
            templates_path = self._CopyTemplates("libyal", temp_dir)
            # Without the prefix check this would overwrite libsample.txt.
            self._CreateFile(templates_path, "ignore.txt", "new")
            proj_root = os.path.join(temp_dir, "libsample")
            self._CreateFile(proj_root, "include/libsample/types.h.in")
            lib_sub = os.path.join(proj_root, "libsample")
            self._CreateFile(lib_sub, "libsample.txt", "old")

            generator = library.LibrarySourceFileGenerator(
                temp_dir, self._GetDataDirectory(), templates_path
            )
            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, output_writers.FileWriter(proj_root))

            self.assertTrue(os.path.exists(os.path.join(lib_sub, "libsample.c")))
            self.assertEqual(
                self._ReadFile(os.path.join(lib_sub, "libsample.txt")), "old"
            )


if __name__ == "__main__":
    unittest.main()
