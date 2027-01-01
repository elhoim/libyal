"""Tests for the source file generator for include source files."""

import os
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import output_writers
from yaldevtools.source_generators import include

from tests import test_lib


class IncludeSourceFileGeneratorTest(test_lib.BaseTestCase):
    """Include source file generator tests."""

    def _CreateProjectConfig(self, library_name="libsample"):
        """Creates a ProjectConfiguration for include generation."""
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
        project_config.library_public_types = ["file", "item"]
        return project_config

    def testGenerate(self):
        """Tests Generate for include headers, features.h.in, types.h.in,
        Makefile.am."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "include")

        with tempfile.TemporaryDirectory() as temp_dir:
            project_config = self._CreateProjectConfig("libolecf")
            proj_root = os.path.join(temp_dir, "libolecf")
            inc_sub = os.path.join(proj_root, "include", "libolecf")
            os.makedirs(inc_sub)

            # Missing libolecf.h.in logs warning and returns cleanly.
            generator = include.IncludeSourceFileGenerator(
                temp_dir, data_directory, template_directory
            )
            writer = output_writers.FileWriter(proj_root)
            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, writer)
            self.assertFalse(
                os.path.exists(os.path.join(proj_root, "include", "Makefile.am"))
            )

            # Populate libolecf.h.in, Makefile.am, and existing headers.
            with open(
                os.path.join(proj_root, "include", "libolecf.h.in"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(
                    "/* " + "-" * 73 + "\n"
                    " * Support functions\n"
                    " * " + "-" * 73 + " */\n"
                    "LIBOLECF_EXTERN \\\n"
                    "int libolecf_get_codepage(\n     int *codepage );\n"
                    "#if defined( LIBOLECF_HAVE_WIDE_CHARACTER_TYPE )\n"
                    "LIBOLECF_EXTERN \\\n"
                    "int libolecf_check_wide(\n     const wchar_t *name );\n"
                    "#endif\n"
                    "#if defined( LIBOLECF_HAVE_BFIO )\n"
                    "LIBOLECF_EXTERN \\\n"
                    "int libolecf_check_bfio(\n     libbfio_handle_t *h );\n"
                    "#endif\n"
                )
            with open(
                os.path.join(proj_root, "Makefile.am"), "w", encoding="utf8"
            ) as fh:
                fh.write("SUBDIRS = \\\n\tlibcthreads \\\n\tlibolecf\n")
            for existing in ("definitions.h.in", "extern.h", "codepage.h", "error.h"):
                with open(os.path.join(inc_sub, existing), "w", encoding="utf8") as fh:
                    fh.write("#define LIBOLECF_VERSION\t1\n")

            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, writer)

            with open(
                os.path.join(proj_root, "include", "Makefile.am"),
                "r",
                encoding="utf8",
            ) as fh:
                makefile_text = fh.read()
            self.assertIn("libolecf/codepage.h", makefile_text)
            self.assertIn("libolecf/ole.h", makefile_text)
            self.assertIn("libolecf/error.h", makefile_text)

            with open(
                os.path.join(inc_sub, "features.h.in"), "r", encoding="utf8"
            ) as fh:
                features_text = fh.read()
            self.assertIn("LIBOLECF_HAVE_WIDE_CHARACTER_TYPE", features_text)
            self.assertIn("LIBOLECF_HAVE_MULTI_THREAD_SUPPORT", features_text)
            self.assertIn("LIBOLECF_HAVE_BFIO", features_text)

            with open(os.path.join(inc_sub, "types.h.in"), "r", encoding="utf8") as fh:
                types_text = fh.read()
            self.assertIn("typedef intptr_t libolecf_file_t;", types_text)
            self.assertIn("typedef intptr_t libolecf_item_t;", types_text)

    def testGenerateMapiHeader(self):
        """Tests the include Makefile.am of a library with a MAPI header."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "include")

        for library_name, has_mapi in (("libpff", True), ("libsample", False)):
            project_config = self._CreateProjectConfig(library_name)

            with tempfile.TemporaryDirectory() as temp_dir:
                proj_root = os.path.join(temp_dir, library_name)
                os.makedirs(os.path.join(proj_root, "include", library_name))
                self._CreateFile(
                    proj_root,
                    f"include/{library_name:s}.h.in",
                    self._FormatSection("Support functions"),
                )
                for filename in ("definitions.h.in", "extern.h"):
                    self._CreateFile(
                        proj_root, f"include/{library_name:s}/{filename:s}"
                    )
                self._CreateFile(
                    proj_root,
                    "Makefile.am",
                    f"SUBDIRS = \\\n\t{library_name:s}\n",
                )

                generator = include.IncludeSourceFileGenerator(
                    temp_dir, data_directory, template_directory
                )
                with self._ChangeDirectory(proj_root):
                    generator.Generate(
                        project_config, output_writers.FileWriter(proj_root)
                    )

                content = self._ReadFile(
                    os.path.join(proj_root, "include", "Makefile.am")
                )
                mapi_exists = os.path.exists(
                    os.path.join(proj_root, "include", library_name, "mapi.h")
                )

            self.assertEqual(f"{library_name:s}/mapi.h" in content, has_mapi)
            # Headers that do not exist yet are not created.
            self.assertFalse(mapi_exists)


if __name__ == "__main__":
    unittest.main()
