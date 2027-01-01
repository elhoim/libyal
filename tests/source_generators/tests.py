"""Tests for the source file generator for test source files."""

import logging
import os
import re
import shutil
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import output_writers
from yaldevtools import source_file
from yaldevtools.source_generators import tests as tests_generator

from tests import test_lib


class TestSourceFileGeneratorTest(test_lib.BaseTestCase):
    """Test source files generator tests."""

    def _CreateGenerator(self):
        """Creates a test source file generator."""
        source_directory = os.path.abspath(__file__)
        source_directory = os.path.dirname(source_directory)
        source_directory = os.path.dirname(source_directory)
        source_directory = os.path.dirname(source_directory)

        projects_directory = os.path.dirname(source_directory)
        data_directory = os.path.join(source_directory, "data")
        template_directory = os.path.join(data_directory, "source", "tests")

        return tests_generator.TestSourceFileGenerator(
            projects_directory, data_directory, template_directory
        )

    def _CreateProjectConfiguration(self):
        """Creates a project configuration with data files and tools."""
        project_configuration = configuration.ProjectConfiguration()
        project_configuration.project_name = "libnsfdb"
        project_configuration.project_year_of_creation = 2010
        project_configuration.project_authors = [
            "Joachim Metz <joachim.metz@gmail.com>"
        ]
        project_configuration.python_module_authors = (
            project_configuration.project_authors
        )
        project_configuration.python_module_name = "pynsfdb"
        project_configuration.python_module_year_of_creation = 2010
        project_configuration.python_module_tests = []
        project_configuration.python_module_tests_with_input = []
        project_configuration.tools_authors = project_configuration.project_authors
        project_configuration.tools_description = "Test tools"
        project_configuration.tools_directory = "nsfdbtools"
        project_configuration.tools_features = ["export_tool", "info_tool"]
        project_configuration.tools_names = ["nsfdbexport", "nsfdbinfo"]
        project_configuration.tools_tests = ["getopt", "output"]
        project_configuration.tools_tests_with_input = []
        project_configuration.tests_authors = project_configuration.project_authors
        project_configuration.library_name = "libnsfdb"
        project_configuration.library_name_suffix = "nsfdb"
        project_configuration.library_description = "Test library"
        project_configuration.library_tests = ["error", "notify"]
        project_configuration.library_tests_with_input = ["file", "support"]
        project_configuration.library_tests_with_data_input = [
            "file",
            "support",
            "corrupted_input",
        ]
        project_configuration.tests_data_files = ["file.1", "file.2"]
        project_configuration.tests_option_sets = []
        project_configuration.tests_export_tool_option_sets = []
        project_configuration.tests_export_tool_output = "files"
        project_configuration.tests_export_tool_profiles = ["nsfdbexport"]
        project_configuration.tests_info_tool_options = ""
        project_configuration.tests_info_tool_option_sets = []
        project_configuration.tests_info_tool_profiles = ["nsfdbinfo"]
        project_configuration.tests_verify_tool_option_sets = []
        project_configuration.tests_verify_tool_profiles = []
        return project_configuration

    def testGenerateAutotestFilesWithDataInput(self):
        """Tests generating test_library.at and test_tools.at with data files."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            test_library_path = os.path.join(temp_directory, "test_library.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_library.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_library_path,
            )
            with open(test_library_path, "r", encoding="utf8") as file_object:
                test_library_content = file_object.read()

            self.assertIn("RUN_TEST_BINARIES_WITH_DATA_INPUT(", test_library_content)
            self.assertIn("[file support corrupted_input]", test_library_content)
            self.assertIn("[file.1 file.2]", test_library_content)

            test_macros_path = os.path.join(temp_directory, "test_macros.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_macros.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_macros_path,
            )
            with open(test_macros_path, "r", encoding="utf8") as file_object:
                test_macros_content = file_object.read()

            self.assertIn("m4_define([RUN_TEST_BINARIES],", test_macros_content)
            self.assertIn(
                "m4_define([RUN_TEST_BINARIES_WITH_DATA_INPUT],", test_macros_content
            )

            test_tools_path = os.path.join(temp_directory, "test_tools.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_tools.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_tools_path,
            )
            with open(test_tools_path, "r", encoding="utf8") as file_object:
                test_tools_content = file_object.read()

            self.assertIn(
                "TEST_FILE=`ath_fn_resolve_test_file "
                '"$abs_srcdir/data/test_data_file"`',
                test_tools_content,
            )
            self.assertIn(
                "TEST_FILE=`ath_fn_resolve_test_file "
                '"$abs_srcdir/data/tool_name_missing_source"`',
                test_tools_content,
            )
            self.assertIn(
                'TEST_FILE=`ath_fn_resolve_test_file "$abs_srcdir/data/file.1"`',
                test_tools_content,
            )
            self.assertIn("nsfdbinfo nsfdbexport", test_tools_content)
            self.assertIn("nsfdbexport with log and target options", test_tools_content)

    def testGenerateAutotestFilesWithoutDataInput(self):
        """Tests generating test_library.at and test_tools.at without data files."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.library_tests_with_data_input = []
        project_configuration.tests_data_files = []
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            test_library_path = os.path.join(temp_directory, "test_library.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_library.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_library_path,
            )
            with open(test_library_path, "r", encoding="utf8") as file_object:
                test_library_content = file_object.read()

            self.assertNotIn("RUN_TEST_BINARIES_WITH_DATA_INPUT", test_library_content)

            test_macros_path = os.path.join(temp_directory, "test_macros.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_macros.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_macros_path,
            )
            with open(test_macros_path, "r", encoding="utf8") as file_object:
                test_macros_content = file_object.read()

            self.assertIn("m4_define([RUN_TEST_BINARIES],", test_macros_content)
            self.assertNotIn("RUN_TEST_BINARIES_WITH_DATA_INPUT", test_macros_content)

            test_tools_path = os.path.join(temp_directory, "test_tools.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_tools.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_tools_path,
            )
            with open(test_tools_path, "r", encoding="utf8") as file_object:
                test_tools_content = file_object.read()

            self.assertNotIn("with data input", test_tools_content)
            self.assertNotIn(
                "nsfdbexport with log and target options", test_tools_content
            )
            self.assertIn("tool_name with help option", test_tools_content)
            self.assertIn("RUN_TEST_NSFDBTOOL_ONLY_STATUS(", test_tools_content)
            self.assertIn("[-l tmp_nsfdb_test_tools.log]", test_tools_content)

    def testGenerateToolsOptionStatusTests(self):
        """Tests generating tool CLI option status tests in test_tools.at."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.project_name = "libevtx"
        project_configuration.library_name = "libevtx"
        project_configuration.library_name_suffix = "evtx"
        project_configuration.tools_directory = "evtxtools"
        project_configuration.tools_names = ["evtxexport", "evtxinfo"]
        project_configuration.export_tool_features = ["codepage"]
        project_configuration.info_tool_features = ["codepage"]
        project_configuration.tests_data_files = []
        project_configuration.tests_export_tool_output = "stdout"
        project_configuration.tests_export_tool_profiles = ["evtxexport"]
        project_configuration.tests_export_tool_option_tests = [
            ["-f xml", 0],
            ["-L invalid", 1],
        ]
        project_configuration.tests_info_tool_profiles = ["evtxinfo"]
        project_configuration.tests_info_tool_option_tests = [["-q", 0]]

        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            test_tools_path = os.path.join(temp_directory, "test_tools.at")
            # pylint: disable=protected-access
            generator._GenerateSectionsFromOperationsFile(
                "test_tools.at.yaml",
                "main",
                project_configuration,
                template_mappings,
                test_tools_path,
            )
            with open(test_tools_path, "r", encoding="utf8") as file_object:
                test_tools_content = file_object.read()

            self.assertIn(
                "m4_define([RUN_TEST_EVTXTOOL_ONLY_STATUS],", test_tools_content
            )
            self.assertIn("[-v]", test_tools_content)
            self.assertIn("[-c windows-1252]", test_tools_content)
            self.assertIn("[-c invalid-codepage]", test_tools_content)
            self.assertIn("[-l tmp_evtx_test_tools.log]", test_tools_content)
            self.assertIn("[-f xml]", test_tools_content)
            self.assertIn("[-L invalid]", test_tools_content)
            self.assertIn("[-q]", test_tools_content)
            self.assertIn("test_inputs_evtxinfo)", test_tools_content)
            self.assertIn("test_inputs_evtxexport)", test_tools_content)

    def testGenerateI18nTests(self):
        """Tests generating yal_test_i18n.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            output_path = os.path.join(temp_directory, "nsfdb_test_i18n.c")
            # pylint: disable=protected-access
            template_filename = os.path.join(
                generator._templates_path, "yal_test_i18n.c"
            )
            # pylint: disable=protected-access
            generator._GenerateSection(
                template_filename, template_mappings, output_path
            )
            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn('#include "../libnsfdb/libnsfdb_i18n.h"', content)
            self.assertIn("HAVE_NSFDB_TEST_FUNCTION_HOOK", content)
            self.assertIn("nsfdb_test_bindtextdomain_attempts_before_fail", content)
            self.assertIn("nsfdb_test_i18n_initialize(", content)
            self.assertIn('"libnsfdb_i18n_initialize"', content)

    def testGenerateNotifyTests(self):
        """Tests generating yal_test_notify.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            output_path = os.path.join(temp_directory, "nsfdb_test_notify.c")
            # pylint: disable=protected-access
            template_filename = os.path.join(
                generator._templates_path, "yal_test_notify.c"
            )
            # pylint: disable=protected-access
            generator._GenerateSection(
                template_filename, template_mappings, output_path
            )
            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn("HAVE_NSFDB_TEST_FUNCTION_HOOK", content)
            self.assertIn("nsfdb_test_fclose_attempts_before_fail", content)
            self.assertIn("nsfdb_test_notify_set_stream(", content)
            self.assertIn("nsfdb_test_notify_stream_close(", content)
            self.assertNotIn("TODO test libcnotify_stream_", content)

    def testGenerateToolsGetoptTests(self):
        """Tests generating yal_test_tools_getopt.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            output_path = os.path.join(temp_directory, "nsfdb_test_tools_getopt.c")
            # pylint: disable=protected-access
            template_filename = os.path.join(
                generator._templates_path, "yal_test_tools_getopt.c"
            )
            # pylint: disable=protected-access
            generator._GenerateSection(
                template_filename, template_mappings, output_path
            )
            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn('#include "../nsfdbtools/nsfdbtools_getopt.h"', content)
            self.assertIn("nsfdb_test_tools_getopt(", content)
            self.assertIn("nsfdb_test_tools_getopt_wrapped_fprint(", content)
            self.assertIn("nsfdb_test_tools_getopt_usage_fprint(", content)
            self.assertIn("nsfdb_test_tools_getopt_get_options_string(", content)
            self.assertIn("tmpfile()", content)
            self.assertIn('"nsfdbtools_getopt_wrapped_fprint"', content)
            self.assertIn('"nsfdbtools_getopt_usage_fprint"', content)
            self.assertIn('"nsfdbtools_getopt_get_options_string"', content)

    def testGenerateToolsOutputTests(self):
        """Tests generating yal_test_tools_output.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            output_path = os.path.join(temp_directory, "nsfdb_test_tools_output.c")
            # pylint: disable=protected-access
            template_filename = os.path.join(
                generator._templates_path, "yal_test_tools_output.c"
            )
            # pylint: disable=protected-access
            generator._GenerateSection(
                template_filename, template_mappings, output_path
            )
            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn("nsfdb_test_tools_output_copyright_fprint(", content)
            self.assertIn("nsfdb_test_tools_output_version_fprint(", content)
            self.assertIn("nsfdb_test_tools_output_version_detailed_fprint(", content)
            self.assertIn("nsfdb_test_function_hooks.h", content)
            self.assertIn("HAVE_NSFDB_TEST_FUNCTION_HOOKS", content)
            self.assertIn("tmpfile()", content)
            self.assertIn('"nsfdbtools_output_copyright_fprint"', content)
            self.assertNotIn("TODO add tests", content)

    def testGenerateToolsSignalTests(self):
        """Tests generating yal_test_tools_signal.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            output_path = os.path.join(temp_directory, "nsfdb_test_tools_signal.c")
            # pylint: disable=protected-access
            template_filename = os.path.join(
                generator._templates_path, "yal_test_tools_signal.c"
            )
            # pylint: disable=protected-access
            generator._GenerateSection(
                template_filename, template_mappings, output_path
            )
            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn("nsfdb_test_function_hooks.h", content)
            self.assertIn("HAVE_NSFDB_TEST_FUNCTION_HOOKS", content)
            self.assertIn("nsfdb_test_signal_attempts_before_fail", content)
            self.assertIn("nsfdb_test_tools_signal_attach(", content)
            self.assertIn("nsfdb_test_tools_signal_detach(", content)

    def testGenerateFunctionHooks(self):
        """Tests generating yal_test_function_hooks.h and .c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            for suffix in ("h", "c"):
                output_path = os.path.join(
                    temp_directory, f"nsfdb_test_function_hooks.{suffix:s}"
                )
                # pylint: disable=protected-access
                template_filename = os.path.join(
                    generator._templates_path, f"yal_test_function_hooks.{suffix:s}"
                )
                # pylint: disable=protected-access
                generator._GenerateSection(
                    template_filename, template_mappings, output_path
                )
                with open(output_path, "r", encoding="utf8") as file_object:
                    content = file_object.read()

                self.assertIn("HAVE_NSFDB_TEST_FUNCTION_HOOKS", content)
                self.assertIn("nsfdb_test_setvbuf_attempts_before_fail", content)
                self.assertIn("nsfdb_test_signal_attempts_before_fail", content)

    def testGenerateToolsInfoHandleTests(self):
        """Tests generating yal_test_tools_info_handle.c."""
        generator = self._CreateGenerator()
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.info_tool_features = ["codepage"]
        # pylint: disable=protected-access
        template_mappings = generator._GetTemplateMappings(project_configuration, None)

        with tempfile.TemporaryDirectory() as temp_directory:
            # Test default generation without an info_handle.h file.
            # pylint: disable=protected-access
            generator._projects_directory = temp_directory
            output_path = os.path.join(temp_directory, "nsfdb_test_tools_info_handle.c")
            # pylint: disable=protected-access
            result = generator._GenerateToolsInfoHandleTests(
                project_configuration,
                template_mappings,
                None,
                output_filename=output_path,
            )
            self.assertTrue(result)

            with open(output_path, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn("nsfdb_test_tools_info_handle_initialize(", content)
            self.assertIn("nsfdb_test_tools_info_handle_free(", content)
            self.assertIn("nsfdb_test_tools_info_handle_signal_abort(", content)
            self.assertIn("nsfdb_test_tools_info_handle_set_ascii_codepage(", content)
            self.assertIn("nsfdb_test_tools_info_handle_open(", content)
            self.assertIn("nsfdb_test_tools_info_handle_close(", content)

            # Test header-driven 3-arg initialize, 4-arg open_input, close_input.
            header_dir = os.path.join(temp_directory, "libnsfdb", "nsfdbtools")
            os.makedirs(header_dir)
            with open(
                os.path.join(header_dir, "info_handle.h"), "w", encoding="utf8"
            ) as file_object:
                file_object.write(
                    "int info_handle_initialize(\n"
                    "     info_handle_t **info_handle,\n"
                    "     int unattended_mode,\n"
                    "     libcerror_error_t **error );\n"
                    "int info_handle_free(\n"
                    "     info_handle_t **info_handle,\n"
                    "     libcerror_error_t **error );\n"
                    "int info_handle_signal_abort(\n"
                    "     info_handle_t *info_handle,\n"
                    "     libcerror_error_t **error );\n"
                    "int info_handle_open_input(\n"
                    "     info_handle_t *info_handle,\n"
                    "     system_character_t * const * filenames,\n"
                    "     int number_of_filenames,\n"
                    "     libcerror_error_t **error );\n"
                    "int info_handle_close_input(\n"
                    "     info_handle_t *info_handle,\n"
                    "     libcerror_error_t **error );\n"
                )

            output_path_custom_sig = os.path.join(
                temp_directory, "nsfdb_test_tools_info_handle_multi.c"
            )
            # pylint: disable=protected-access
            result = generator._GenerateToolsInfoHandleTests(
                project_configuration,
                template_mappings,
                None,
                output_filename=output_path_custom_sig,
            )
            self.assertTrue(result)

            with open(output_path_custom_sig, "r", encoding="utf8") as file_object:
                content = file_object.read()

            self.assertIn(
                "info_handle_initialize(\n\t          &info_handle,\n\t          0,",
                content,
            )
            self.assertIn("nsfdb_test_tools_info_handle_open_input(", content)
            self.assertIn(
                "info_handle_open_input(\n\t          NULL,\n\t          NULL,\n"
                "\t          0,",
                content,
            )
            self.assertIn("nsfdb_test_tools_info_handle_close_input(", content)
            self.assertNotIn("set_ascii_codepage", content)

            # Test preserving files with custom test functions.
            with open(output_path_custom_sig, "a", encoding="utf8") as file_object:
                file_object.write(
                    "\n/* Custom test\n */\n"
                    "int nsfdb_test_tools_info_handle_custom(\n     void )\n"
                    "{\n\treturn( 1 );\n}\n"
                )

            # pylint: disable=protected-access
            result = generator._GenerateToolsInfoHandleTests(
                project_configuration,
                template_mappings,
                None,
                output_filename=output_path_custom_sig,
            )
            self.assertFalse(result)

    def testHelperMethods(self):
        """Tests helper methods on TestSourceFileGenerator."""
        # pylint: disable=protected-access
        generator = self._CreateGenerator()
        project_config = self._CreateProjectConfiguration()

        self.assertEqual(
            generator._GetTestFunctionName(project_config, "file", "open"),
            "nsfdb_test_file_open",
        )
        self.assertEqual(
            generator._GetTestFunctionName(project_config, "file", "internal_read"),
            "nsfdb_test_internal_file_read",
        )

        for lib_name, type_name in (
            ("libbde", "volume"),
            ("libfvde", "volume"),
            ("libfsapfs", "container"),
            ("libfsext", "volume"),
            ("libfsfat", "volume"),
            ("libfshfs", "volume"),
            ("libfsntfs", "volume"),
            ("libfsrefs", "volume"),
            ("libluksde", "volume"),
            ("libqcow", "file"),
            ("libvshadow", "volume"),
        ):
            cfg = self._CreateProjectConfiguration()
            cfg.library_name = lib_name
            self.assertTrue(generator._GetTestOptions(cfg, type_name))

        cfg_qcow = self._CreateProjectConfiguration()
        cfg_qcow.library_name = "libqcow"
        self.assertEqual(generator._GetTypeSizeName(cfg_qcow, "file"), "media_size")
        cfg_ewf = self._CreateProjectConfiguration()
        cfg_ewf.library_name = "libewf"
        self.assertEqual(generator._GetTypeSizeName(cfg_ewf, "handle"), "media_size")
        self.assertEqual(generator._GetTypeSizeName(project_config, "file"), "size")

        with tempfile.TemporaryDirectory() as temp_dir:
            makefile_path = os.path.join(temp_dir, "Makefile.am")
            with open(makefile_path, "w", encoding="utf8") as fh:
                fh.write("sample_test_SOURCES = \\\n\tz.c \\\n\ta.c\n\nEXTRA = 1\n")
            generator._SortSources(makefile_path)
            with open(makefile_path, "r", encoding="utf8") as fh:
                sorted_text = fh.read()
            self.assertLess(sorted_text.index("a.c"), sorted_text.index("z.c"))

            data_dir = os.path.join(temp_dir, "tests", "data")
            os.makedirs(data_dir)
            with open(os.path.join(data_dir, "item.1"), "wb") as fh:
                fh.write(b"\x01\x02")
            with self._ChangeDirectory(temp_dir):
                self.assertEqual(generator._ReadTestDataFile("item"), b"\x01\x02")
                self.assertEqual(generator._ReadTestDataFile("missing"), b"")

    def testGenerateFullTestSuite(self):
        """Tests Generate on a complete mock project with library, python, and tools."""
        project_config = self._CreateProjectConfiguration()
        project_config.project_name = "libsample"
        project_config.project_features = ["python_bindings", "tools"]
        project_config.library_name = "libsample"
        project_config.library_name_suffix = "sample"
        project_config.python_module_name = "pysample"
        project_config.tools_directory = "sampletools"
        project_config.tools_names = ["sampleexport", "sampleinfo", "sampleverify"]
        project_config.tools_features = ["export_tool", "info_tool", "verify_tool"]
        project_config.tools_tests = ["getopt", "info_handle", "output"]
        project_config.tests_profiles = ["sampleinfo"]
        project_config.tests_verify_tool_profiles = ["sampleverify"]

        sep = "/* " + "-" * 73 + "\n"
        sep_end = " * " + "-" * 73 + " */\n"
        include_header = (
            sep + " * Support functions\n" + sep_end + "LIBSAMPLE_EXTERN \\\n"
            "const char *libsample_get_version(\n     void );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_check_file_signature(\n     const char *filename,\n"
            "     libsample_error_t **error );\n"
            + sep
            + " * Error functions\n"
            + sep_end
            + "LIBSAMPLE_EXTERN \\\n"
            "void libsample_error_free(\n     libsample_error_t **error );\n"
            + sep
            + " * Notify functions\n"
            + sep_end
            + "LIBSAMPLE_EXTERN \\\n"
            "void libsample_notify_set_verbose(\n     int verbose );\n"
            + sep
            + " * File functions\n"
            + sep_end
            + "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_initialize(\n     libsample_file_t **file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_free(\n     libsample_file_t **file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_open(\n     libsample_file_t *file,\n"
            "     const char *filename,\n     int access_flags,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_close(\n     libsample_file_t *file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_get_size(\n     libsample_file_t *file,\n"
            "     size64_t *size,\n     libsample_error_t **error );\n"
        )
        file_header = (
            "typedef struct libsample_internal_file libsample_internal_file_t;\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_initialize(\n     libsample_file_t **file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_free(\n     libsample_file_t **file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_open(\n     libsample_file_t *file,\n"
            "     const char *filename,\n     int access_flags,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_close(\n     libsample_file_t *file,\n"
            "     libsample_error_t **error );\n"
            "LIBSAMPLE_EXTERN \\\n"
            "int libsample_file_get_size(\n     libsample_file_t *file,\n"
            "     size64_t *size,\n     libsample_error_t **error );\n"
        )
        record_header = (
            "typedef struct libsample_record libsample_record_t;\n"
            "int libsample_record_initialize(\n     libsample_record_t **record,\n"
            "     libcerror_error_t **error );\n"
            "int libsample_record_free(\n     libsample_record_t **record,\n"
            "     libcerror_error_t **error );\n"
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            proj_root = os.path.join(temp_dir, "libsample")
            os.makedirs(os.path.join(proj_root, "include"))
            os.makedirs(os.path.join(proj_root, "libsample"))
            os.makedirs(os.path.join(proj_root, "tests"))

            with open(
                os.path.join(proj_root, "include", "libsample.h.in"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(include_header)
            with open(
                os.path.join(proj_root, "libsample", "Makefile.am"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(
                    "libsample_la_SOURCES = \\\n\tlibsample_file.h \\\n"
                    "\tlibsample_i18n.h \\\n"
                    "\tlibsample_record.h \\\n\tlibsample_io_handle.h\n\n"
                    "libsample_la_LIBADD = \\\n\t@LIBCERROR_LIBADD@\n"
                )
            with open(
                os.path.join(proj_root, "libsample", "libsample_i18n.h"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(
                    "int libsample_i18n_initialize(\n"
                    "     libcerror_error_t **error );\n"
                )
            with open(
                os.path.join(proj_root, "libsample", "libsample_file.h"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(file_header)
            with open(
                os.path.join(proj_root, "libsample", "libsample_record.h"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(record_header)
            with open(
                os.path.join(proj_root, "libsample", "libsample_io_handle.h"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("int libsample_io_handle_clear(\n     void );\n")

            data_directory = self._GetDataDirectory()
            template_directory = os.path.join(data_directory, "source", "tests")
            generator = tests_generator.TestSourceFileGenerator(
                temp_dir, data_directory, template_directory
            )

            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, None)

            for expected in (
                "Makefile.am",
                "atlocal.in",
                "runtests.py",
                "sample_test_error.c",
                "sample_test_file.c",
                "sample_test_i18n.c",
                "sample_test_notify.c",
                "sample_test_record.c",
                "sample_test_support.c",
                "sample_test_tools_getopt.c",
                "sample_test_tools_info_handle.c",
                "pysample_test_file.py",
                "pysample_test_support.py",
                "test_library.at",
                "test_macros.at",
                "test_manpages.at",
                "test_python_module.at",
                "test_tools.at",
            ):
                self.assertTrue(
                    os.path.exists(os.path.join(proj_root, "tests", expected)),
                    f"Missing generated test file: {expected:s}",
                )

            with open(
                os.path.join(proj_root, "tests", "Makefile.am"), "r", encoding="utf8"
            ) as fh:
                makefile_content = fh.read()

            self.assertIn("sample_test_i18n_SOURCES =", makefile_content)
            self.assertIn("sample_test_i18n_LDADD =", makefile_content)
            self.assertIn("sample_test_tools_getopt_SOURCES =", makefile_content)
            self.assertIn("sample_test_tools_getopt_LDADD =", makefile_content)


_ERROR = "libcerror_error_t **error"


class TestSourceFileGeneratorOutputTest(test_lib.BaseTestCase):
    """Tests for the output of the test source file generator."""

    # pylint: disable=protected-access

    _PYTHON_VOLUME_FUNCTIONS = [
        ("signal_abort", []),
        ("open", ["const char *filename", "int access_flags"]),
        ("set_ascii_codepage", ["int ascii_codepage"]),
        ("is_locked", []),
        ("read_buffer", ["void *buffer", "size_t buffer_size"]),
        ("seek_offset", ["off64_t offset", "int whence"]),
        ("get_offset", ["off64_t *offset"]),
        ("get_size", ["size64_t *size"]),
        ("get_name_size", ["size_t *name_size"]),
        ("get_name", ["uint8_t *name", "size_t name_size"]),
        ("get_label", ["uint8_t *label"]),
        ("get_label_size", ["size_t *label_size"]),
        ("get_utf16_label", ["uint16_t *label", "size_t label_size"]),
    ]

    _PYTHON_VOLUME_TEST_NAMES = [
        "test_signal_abort",
        "test_open",
        "test_open_file_object",
        "test_close",
        "test_open_close",
        "test_set_ascii_codepage",
        "test_is_locked",
        "test_read_buffer",
        "test_read_buffer_file_object",
        "test_read_buffer_at_offset",
        "test_seek_offset",
        "test_get_offset",
        "test_get_size",
        "test_get_name_size",
        "test_get_label",
    ]

    def _CheckPythonSyntax(self, content):
        """Checks the syntax of the test class of a generated Python script.

        The main block is not checked, since the indentation of its options differs
        from that of the template.

        Args:
          content (str): content of the script.

        Raises:
          SyntaxError: if the syntax of the script is not valid.
        """
        test_class, _, _ = content.partition('\nif __name__ == "__main__":')
        compile(test_class, "generated", "exec")

    def _CreateGenerator(self, projects_directory, templates_path=None):
        """Creates a test source file generator.

        Args:
          projects_directory (str): path of the projects directory.
          templates_path (Optional[str]): path of the templates directory, where
              None represents the templates of the project.

        Returns:
          TestSourceFileGenerator: test source file generator.
        """
        data_directory = self._GetDataDirectory()
        if not templates_path:
            templates_path = os.path.join(data_directory, "source", "tests")

        return tests_generator.TestSourceFileGenerator(
            projects_directory, data_directory, templates_path
        )

    def _CreateProjectConfiguration(self, library_name="libsample"):
        """Creates a project configuration.

        Args:
          library_name (Optional[str]): name of the library.

        Returns:
          ProjectConfiguration: project configuration.
        """
        project_configuration = configuration.ProjectConfiguration()
        project_configuration.library_name = library_name
        project_configuration.library_name_suffix = library_name[3:]
        project_configuration.library_description = "Sample library"
        project_configuration.project_name = library_name
        project_configuration.project_year_of_creation = 2015
        project_configuration.project_authors = ["Author <a@example.com>"]
        project_configuration.python_module_authors = ["Author <a@example.com>"]
        project_configuration.python_module_name = f"py{library_name[3:]:s}"
        project_configuration.python_module_year_of_creation = 2015
        project_configuration.tools_authors = ["Author <a@example.com>"]
        project_configuration.tools_description = "Sample tools"
        project_configuration.tools_directory = f"{library_name[3:]:s}tools"
        project_configuration.tests_authors = ["Author <a@example.com>"]
        for name in (
            "library_tests",
            "library_tests_with_input",
            "python_module_tests",
            "python_module_tests_with_input",
            "tests_export_tool_option_sets",
            "tests_export_tool_profiles",
            "tests_info_tool_option_sets",
            "tests_info_tool_profiles",
            "tests_option_sets",
            "tests_profiles",
            "tests_verify_tool_option_sets",
            "tests_verify_tool_profiles",
            "tools_features",
            "tools_names",
            "tools_tests",
            "tools_tests_with_input",
        ):
            setattr(project_configuration, name, [])

        return project_configuration

    def _FormatInitialize(self, arguments=None):
        """Formats the initialize function prototype of the libsample item type.

        Args:
          arguments (Optional[list[str]]): arguments between item and error.

        Returns:
          str: function prototype.
        """
        return self._FormatPrototype(
            "libsample_item_initialize",
            ["libsample_item_t **item"] + (arguments or []) + [_ERROR],
            export="LIBSAMPLE_EXTERN",
        )

    def _FormatTypeFunction(self, type_function, arguments=None, extern=True):
        """Formats a function prototype of the libsample item type.

        Args:
          type_function (str): type function.
          arguments (Optional[list[str]]): arguments between self and error.
          extern (Optional[bool]): True if the function is exported.

        Returns:
          str: function prototype.
        """
        name = f"libsample_item_{type_function:s}"
        if type_function.startswith("internal_"):
            name = f"libsample_internal_item_{type_function[9:]:s}"

        return self._FormatPrototype(
            name,
            ["libsample_item_t *item"] + (arguments or []) + [_ERROR],
            export="LIBSAMPLE_EXTERN" if extern else None,
        )

    def _GenerateMakefileAM(
        self, project_configuration, files=None, cppflags=None, **kwargs
    ):
        """Generates a tests Makefile.am in a temporary project.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          files (Optional[dict[str, str]]): files of the project, where the key is
              the path relative to the project directory.
          cppflags (Optional[list[str]]): names of the C preprocess flags of the
              library Makefile.am file.
          kwargs (dict[str, list[str]]): names of the functions and types to test.

        Returns:
          str: content of the Makefile.am file.
        """
        library_name = project_configuration.library_name
        groups = {
            name: kwargs.get(name, [])
            for name in (
                "api_functions",
                "api_functions_with_input",
                "api_types",
                "api_types_with_open",
                "api_pseudo_types",
                "internal_functions",
                "internal_types",
                "internal_types_with_bfio",
                "python_module_types",
            )
        }

        with tempfile.TemporaryDirectory() as temp_directory:
            project_directory = os.path.join(temp_directory, library_name)
            os.makedirs(os.path.join(project_directory, "tests"))
            for path, data in (files or {}).items():
                self._CreateFile(project_directory, path, data)

            makefile_am_file = None
            if cppflags is not None:
                lines = "".join(
                    [f"\t@{name.upper():s}_CPPFLAGS@ \\\n" for name in cppflags]
                )
                makefile_path = self._CreateFile(
                    temp_directory, "Makefile.am", f"AM_CPPFLAGS = \\\n{lines:s}\n"
                )
                makefile_am_file = source_file.LibraryMakefileAMFile(makefile_path)
                makefile_am_file.Read(project_configuration)

            generator = self._CreateGenerator(temp_directory)
            template_mappings = generator._GetTemplateMappings(
                project_configuration, makefile_am_file
            )
            with self._ChangeDirectory(project_directory):
                generator._GenerateMakefileAM(
                    project_configuration,
                    template_mappings,
                    None,
                    makefile_am_file,
                    output_writer=None,
                    **groups,
                )

            return self._ReadFile(
                os.path.join(project_directory, "tests", "Makefile.am")
            )

    def _GenerateProject(
        self, project_configuration, files, expected_files=(), has_tests=True
    ):
        """Runs Generate on a temporary project.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          files (dict[str, str]): files of the project, where the key is the path
              relative to the project directory.
          expected_files (Optional[list[str]]): names of files of the tests
              directory to read.
          has_tests (Optional[bool]): True if the project has a tests directory.

        Returns:
          tuple: containing:

            list[str]: sorted names of the files in the tests directory.
            dict[str, str]: content of the expected files.
            str: logged messages.
        """
        library_name = project_configuration.library_name

        with tempfile.TemporaryDirectory() as temp_directory:
            project_directory = os.path.join(temp_directory, library_name)
            tests_directory = os.path.join(project_directory, "tests")
            os.makedirs(tests_directory if has_tests else project_directory)
            for path, data in files.items():
                self._CreateFile(project_directory, path, data)

            generator = self._CreateGenerator(temp_directory)
            with self.assertLogs(level="INFO") as log_context:
                logging.info("start")
                with self._ChangeDirectory(project_directory):
                    generator.Generate(
                        project_configuration,
                        output_writers.FileWriter(project_directory),
                    )

            names = []
            contents = {}
            if os.path.isdir(tests_directory):
                names = sorted(os.listdir(tests_directory))
                for name in expected_files:
                    contents[name] = self._ReadFile(os.path.join(tests_directory, name))

        return names, contents, "\n".join(log_context.output)

    def _GeneratePythonModuleTypeTests(
        self, library_name, functions, with_input=False, with_offset=False
    ):
        """Generates the Python module tests of the volume type.

        Args:
          library_name (str): name of the library.
          functions (list[tuple[str, list[str]]]): type functions and their
              arguments between self and error.
          with_input (Optional[bool]): True if the type is tested with input data.
          with_offset (Optional[bool]): True if tests require offset support.

        Returns:
          str: content of the generated Python script or None.
        """
        project_configuration = self._CreateProjectConfiguration(library_name)
        python_module_name = project_configuration.python_module_name
        header = "".join(
            [
                self._FormatPrototype(
                    f"{library_name:s}_volume_{type_function:s}",
                    [f"{library_name:s}_volume_t *volume"] + arguments + [_ERROR],
                    export=f"{library_name.upper():s}_EXTERN",
                )
                for type_function, arguments in functions
            ]
        )

        with tempfile.TemporaryDirectory() as temp_directory:
            project_directory = os.path.join(temp_directory, library_name)
            os.makedirs(os.path.join(project_directory, "tests"))
            if functions:
                self._CreateFile(
                    project_directory,
                    f"{library_name:s}/{library_name:s}_volume.h",
                    header,
                )

            generator = self._CreateGenerator(temp_directory)
            template_mappings = generator._GetTemplateMappings(
                project_configuration, None
            )
            with self._ChangeDirectory(project_directory):
                generator._GeneratePythonModuleTypeTests(
                    project_configuration,
                    template_mappings,
                    "volume",
                    None,
                    with_input=with_input,
                    with_offset=with_offset,
                )

            path = os.path.join(
                project_directory,
                "tests",
                f"{python_module_name:s}_test_volume.py",
            )
            if not os.path.exists(path):
                return None

            return self._ReadFile(path)

    def _GenerateTypeTests(
        self,
        project_configuration,
        type_name,
        header,
        test_options=None,
        files=None,
        is_internal=False,
        with_input=False,
    ):
        """Generates the tests of a type in a temporary project.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          type_name (str): name of the type.
          header (str): content of the library header file of the type.
          test_options (Optional[list[tuple[str, str]]]): test options.
          files (Optional[dict[str, str]]): additional files of the project, where
              the key is the path relative to the project directory.
          is_internal (Optional[bool]): True if the type is an internal type.
          with_input (Optional[bool]): True if the type is tested with input data.

        Returns:
          tuple: containing:

            tuple[bool, bool]: return value of _GenerateTypeTests.
            str: content of the generated test source file or None.
            dict[str, str]: single template or list of templates that was logged
                per type function.
            str: logged messages.
        """
        library_name = project_configuration.library_name
        suffix = project_configuration.library_name_suffix

        with tempfile.TemporaryDirectory() as temp_directory:
            project_directory = os.path.join(temp_directory, library_name)
            self._CreateFile(
                project_directory,
                f"{library_name:s}/{library_name:s}_{type_name:s}.h",
                header,
            )
            self._CreateFile(
                project_directory,
                f"include/{library_name:s}.h.in",
                self._FormatSection(
                    "Support functions",
                    [
                        (
                            f"{library_name:s}_check_volume_signature",
                            [
                                "const char *filename",
                                f"{library_name:s}_error_t **error",
                            ],
                        )
                    ],
                ),
            )
            os.makedirs(os.path.join(project_directory, "tests"), exist_ok=True)
            for path, data in (files or {}).items():
                self._CreateFile(project_directory, path, data)

            generator = self._CreateGenerator(temp_directory)
            template_mappings = generator._GetTemplateMappings(
                project_configuration, None
            )
            output_path = os.path.join(
                project_directory, "tests", f"{suffix:s}_test_{type_name:s}.c"
            )
            with self.assertLogs(level="INFO") as log_context:
                logging.info("start")
                with self._ChangeDirectory(project_directory):
                    result = generator._GenerateTypeTests(
                        project_configuration,
                        template_mappings,
                        type_name,
                        test_options or [],
                        output_writers.FileWriter(project_directory),
                        is_internal=is_internal,
                        with_input=with_input,
                    )

            content = None
            if os.path.isfile(output_path):
                content = self._ReadFile(output_path)

        log_output = "\n".join(log_context.output)
        templates = {}
        for match in re.finditer(
            r'function: "(\w+)" with templates?: (.*)', log_output
        ):
            templates[match.group(1)] = match.group(2)

        return result, content, templates, log_output

    def testGenerateTypeTestsValueFunctions(self):
        """Tests the templates selected for the getter functions of a type."""
        functions = [
            ("get_size", ["size64_t *size"]),
            ("get_identifier", ["uint32_t *identifier"]),
            ("get_entry_by_index", ["int entry_index", "uint32_t *entry"]),
            (
                "get_record_by_index",
                ["int record_index", "libsample_record_t **record"],
            ),
            (
                "get_label_by_index",
                ["int label_index", "uint8_t *label", "size_t size"],
            ),
            ("get_parent", ["libsample_item_t **parent"]),
            ("get_guid", ["uint8_t *guid_data", "size_t guid_data_size"]),
            ("get_utf8_name_size", ["size_t *utf8_string_size"]),
            ("get_utf8_name", ["uint8_t *utf8_string", "size_t utf8_string_size"]),
            ("get_utf16_name_size", ["size_t *utf16_string_size"]),
            ("get_utf16_name", ["uint16_t *utf16_string", "size_t utf16_string_size"]),
            ("get_binary_data", ["uint8_t *data", "size_t data_size"]),
            ("has_name", []),
            ("is_deleted", []),
            ("data_refers_to_parent", []),
        ]
        header = self._FormatInitialize() + "".join(
            [self._FormatTypeFunction(*function) for function in functions]
        )
        project_configuration = self._CreateProjectConfiguration()

        result, content, templates, log_output = self._GenerateTypeTests(
            project_configuration, "item", header
        )

        self.assertEqual(result, (True, False))
        expected_templates = {
            "get_size": "function-body-get_value.c",
            "get_identifier": "function-body-get_value.c",
            "get_entry_by_index": "function-body-get_value-with_index.c",
            "get_record_by_index": "function-body-get_type_value-with_index.c",
            "get_parent": "function-body-get_type_value.c",
            "get_guid": "function-body-get_guid_value.c",
            "get_utf8_name_size": "function-body-get_utf8_string_size.c",
            "get_utf8_name": "function-body-get_utf8_string.c",
            "get_utf16_name_size": "function-body-get_utf16_string_size.c",
            "get_utf16_name": "function-body-get_utf16_string.c",
            "has_name": "function-body-has_value.c",
            "is_deleted": "function-body-is_value.c",
            "data_refers_to_parent": "function-body-refers_to_value.c",
        }
        for type_function, body_template in expected_templates.items():
            self.assertIn(
                body_template,
                templates[type_function].split(", "),
                type_function,
            )
            self.assertIn(f"sample_test_item_{type_function:s} );", content)

        # Three arguments after the type do not match a string template.
        self.assertNotIn("get_label_by_index", templates)
        self.assertIn(
            'function: "get_label_by_index" with error: missing template', log_output
        )
        self.assertIn(
            "/* TODO: add tests for libsample_item_get_label_by_index */", content
        )
        self.assertIn("libsample_record_t *record = NULL;", content)
        self.assertIn("libsample_item_t *parent = NULL;", content)
        self.assertIn("uint8_t guid_data[ 16 ];", content)
        self.assertRegex(content, r"size64_t size += 0;")
        self.assertIn("uint8_t utf8_string[ 512 ];", content)
        self.assertIn("uint16_t utf16_string[ 512 ];", content)
        self.assertRegex(content, r"size_t utf16_string_size += 0;")

    def testGenerateTypeTestsValueFunctionsWithIsSet(self):
        """Tests getter functions that return 1, 0 and -1."""
        functions = [
            ("get_size", ["size64_t *size"]),
            ("get_parent", ["libsample_item_t **parent"]),
        ]
        header = self._FormatInitialize() + "".join(
            [self._FormatTypeFunction(*function) for function in functions]
        )
        source = "int libsample_item_initialize(\n" + "".join(
            [
                "/* Retrieves the value\n"
                " * Returns 1 if successful, 0 if not set or -1 on error\n"
                " */\n"
                f"int libsample_item_{type_function:s}(\n"
                for type_function, _ in functions
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        result, content, templates, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"libsample/libsample_item.c": source},
        )

        self.assertEqual(result, (True, False))
        self.assertIn(
            "function-body-get_value-with_is_set.c", templates["get_size"].split(", ")
        )
        self.assertIn(
            "function-body-get_type_value-with_is_set.c",
            templates["get_parent"].split(", "),
        )
        self.assertRegex(content, r"int size_is_set += 0;")
        self.assertRegex(content, r"int parent_is_set += 0;")

    def testGenerateTypeTestsContainerFunctions(self):
        """Tests the free, clone and compare functions of a type."""
        free_function = (
            "int (*value_free_function)(\n"
            "            intptr_t **value,\n"
            "            libcerror_error_t **error ),"
        )
        clone_function = (
            "int (*value_clone_function)(\n"
            "            intptr_t **destination_value,\n"
            "            intptr_t *source_value,\n"
            "            libcerror_error_t **error ),"
        )
        compare_function = (
            "int (*value_compare_function)(\n"
            "            intptr_t *first_value,\n"
            "            intptr_t *second_value,\n"
            "            libcerror_error_t **error ),"
        )
        header = "".join(
            [
                self._FormatInitialize(),
                "LIBSAMPLE_EXTERN \\\n"
                "int libsample_item_free(\n"
                "     libsample_item_t **item,\n"
                f"     {free_function:s}\n"
                f"     {_ERROR:s} );\n"
                "LIBSAMPLE_EXTERN \\\n"
                "int libsample_item_empty(\n"
                "     libsample_item_t *item,\n"
                f"     {free_function:s}\n"
                f"     {_ERROR:s} );\n"
                "LIBSAMPLE_EXTERN \\\n"
                "int libsample_item_clone(\n"
                "     libsample_item_t **destination_item,\n"
                "     libsample_item_t *source_item,\n"
                f"     {free_function:s}\n"
                f"     {clone_function:s}\n"
                f"     {compare_function:s}\n"
                f"     {_ERROR:s} );\n",
                self._FormatTypeFunction("resize", ["int number_of_entries"]),
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        result, content, templates, _ = self._GenerateTypeTests(
            project_configuration, "item", header
        )

        self.assertEqual(result, (True, False))
        self.assertIn(
            "function-body-empty-with_free_function.c",
            templates["empty"].split(", "),
        )
        clone_templates = templates["clone"].split(", ")
        self.assertEqual(clone_templates[0], "function-start-clone.c")
        self.assertIn("function-body-clone-with_clone_function.c", clone_templates)
        self.assertIn("function-cleanup-clone.c", clone_templates)
        self.assertIn("function-end-on_error-clone.c", clone_templates)
        self.assertIn("function-body-resize.c", templates["resize"].split(", "))
        self.assertIn("sample_test_item_value_free_function(", content)
        self.assertIn("sample_test_item_value_clone_function(", content)
        self.assertIn("sample_test_item_value_compare_function(", content)
        self.assertIn("libsample_item_t *destination_item = NULL;", content)

    def testGenerateTypeTestsInitializeWithValue(self):
        """Tests a type of which the initialize function has a value argument."""
        header = self._FormatInitialize(["libsample_io_handle_t *io_handle"]) + "".join(
            [
                self._FormatTypeFunction("get_size", ["size64_t *size"]),
                self._FormatTypeFunction("clone", ["libsample_item_t *source_item"]),
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, templates, _ = self._GenerateTypeTests(
            project_configuration, "item", header
        )

        size_templates = templates["get_size"].split(", ")
        self.assertIn("function-initialize-with_value.c", size_templates)
        self.assertIn("function-cleanup-with_value.c", size_templates)
        self.assertIn("function-end-on_error-with_value.c", size_templates)
        clone_templates = templates["clone"].split(", ")
        self.assertIn("function-initialize-with_value-clone.c", clone_templates)
        self.assertIn("function-cleanup-with_value.c", clone_templates)
        self.assertIn("libsample_io_handle_t *io_handle = NULL;", content)

        # No variable is declared for a value that is not a library type.
        header = self._FormatInitialize(["int flags"]) + self._FormatTypeFunction(
            "get_size", ["size64_t *size"]
        )
        _, content, _, _ = self._GenerateTypeTests(
            project_configuration, "item", header
        )

        self.assertIn("int sample_test_item_get_size(", content)
        self.assertNotIn("int_t", content)

    def testGenerateTypeTestsUnsupportedInitialize(self):
        """Tests a type of which the initialize function is not supported."""
        header = self._FormatInitialize(
            ["int first_value", "int second_value"]
        ) + "".join(
            [
                self._FormatTypeFunction("get_size", ["size64_t *size"]),
                self._FormatTypeFunction("get_count", ["uint32_t *count"]),
            ]
        )
        existing_source = (
            "/* Tests the libsample_item_get_size function\n"
            " * Returns 1 if successful or 0 if not\n"
            " */\n"
            "int sample_test_item_get_size(\n"
            "     void )\n"
            "{\n"
            "\t/* existing size test */\n"
            "\treturn( 1 );\n"
            "}\n"
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, templates, log_output = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"tests/sample_test_item.c": existing_source},
        )

        self.assertEqual(templates, {})
        self.assertIn("/* existing size test */", content)
        self.assertIn("/* TODO: add tests for libsample_item_get_count */", content)
        self.assertIn(
            'function: "get_size" with error: unsupported number of arguments',
            log_output,
        )
        self.assertIn(
            'function: "get_count" with error: unsupported number of arguments',
            log_output,
        )

    def testGenerateTypeTestsDataFunctions(self):
        """Tests the templates selected for functions that read data."""
        byte_stream = ["const uint8_t *byte_stream", "size_t byte_stream_size"]
        data = ["const uint8_t *data", "size_t data_size"]
        bfio = "libbfio_handle_t *file_io_handle"
        io_handle = "libsample_io_handle_t *io_handle"
        cases = [
            (
                "copy_from_byte_stream",
                byte_stream + ["int ascii_codepage"],
                "function-body-copy_from_byte_stream-with_codepage.c",
            ),
            ("read_data", data, "function-body-read_data.c"),
            (
                "internal_read_data",
                [io_handle] + data,
                "function-body-internal_read_data-with_io_handle.c",
            ),
            (
                "read_file_io_handle",
                [bfio],
                "function-body-read_file_io_handle.c",
            ),
        ]
        project_configuration = self._CreateProjectConfiguration()

        for type_function, arguments, body_template in cases:
            header = self._FormatInitialize() + self._FormatTypeFunction(
                type_function, arguments
            )
            _, content, templates, _ = self._GenerateTypeTests(
                project_configuration,
                "item",
                header,
                files={"tests/data/item.1": "ABC"},
            )

            self.assertIn(body_template, templates[type_function].split(", "))
            self.assertIn("uint8_t sample_test_item_data1[ 3 ] = {", content)
            self.assertIn("\t0x41, 0x42, 0x43 };", content)

            # Without test data the function cannot be tested.
            _, content, templates, log_output = self._GenerateTypeTests(
                project_configuration, "item", header
            )

            self.assertNotIn(type_function, templates)
            self.assertIn("with error: missing test data", log_output)
            self.assertIn("/* TODO: add tests for libsample_", content)

        header = self._FormatInitialize() + self._FormatTypeFunction(
            "read_file_io_handle", [bfio, "off64_t file_offset"]
        )
        _, content, templates, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"tests/data/item.1": "ABC"},
        )
        self.assertIn("libbfio_handle_t *file_io_handle = NULL;", content)
        self.assertIn(
            "function-end-on_error-free_file_io_handle.c",
            templates["read_file_io_handle"].split(", "),
        )

    def testGenerateTypeTestsSingleTemplateAndExistingFunctions(self):
        """Tests functions with a single template, an existing test or neither."""
        header = self._FormatInitialize() + "".join(
            [
                self._FormatTypeFunction("signal_abort"),
                self._FormatTypeFunction("get_uuid", ["uint8_t *uuid_data"]),
                self._FormatTypeFunction(
                    "internal_read_buffer_from_file_io_handle", extern=False
                ),
                self._FormatTypeFunction("do_something", ["int value"], extern=False),
                self._FormatTypeFunction("do_nothing", ["int value"], extern=False),
                self._FormatPrototype(
                    "libsample_other_function",
                    ["int value", _ERROR],
                    export="LIBSAMPLE_EXTERN",
                ),
            ]
        )
        existing_source = (
            "/* Tests the libsample_item_do_something function\n"
            " * Returns 1 if successful or 0 if not\n"
            " */\n"
            "int sample_test_item_do_something(\n"
            "     void )\n"
            "{\n"
            "\t/* existing do something test */\n"
            "\treturn( 1 );\n"
            "}\n"
            "\n"
            "/* Tests the libsample_item_get_uuid function\n"
            " * Returns 1 if successful or 0 if not\n"
            " */\n"
            "int sample_test_item_get_uuid(\n"
            "     void )\n"
            "{\n"
            "\t/* existing uuid test */\n"
            "\treturn( 1 );\n"
            "}\n"
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, templates, log_output = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"tests/sample_test_item.c": existing_source},
        )

        self.assertEqual(templates["signal_abort"], "signal_abort")
        self.assertIn("/* existing do something test */", content)
        self.assertIn("/* existing uuid test */", content)
        self.assertIn(
            'Used existing tests source code for type: "item" function: '
            '"do_something"',
            log_output,
        )
        self.assertIn('function: "do_nothing" with error: missing template', log_output)
        self.assertIn("/* TODO: add tests for libsample_item_do_nothing */", content)
        self.assertNotIn("libsample_other_function", content)

        # Tests of internal functions are only compiled without DLL import.
        define = "#if defined( __GNUC__ ) && !defined( LIBSAMPLE_DLL_IMPORT )"
        self.assertEqual(
            templates["internal_read_buffer_from_file_io_handle"],
            "internal_read_buffer_from_file_io_handle",
        )
        self.assertLess(
            content.index(define),
            content.index("sample_test_internal_item_read_buffer_from_file_io_handle("),
        )

    def testGenerateTypeTestsWideCharacterAndInternal(self):
        """Tests the guards around wide character and internal tests."""
        header = "".join(
            [
                "typedef struct libsample_internal_item "
                "libsample_internal_item_t;\n",
                self._FormatInitialize(),
                "#if defined( HAVE_WIDE_CHARACTER_TYPE )\n",
                self._FormatTypeFunction("get_size", ["size64_t *size"]),
                "#endif\n",
                self._FormatTypeFunction("get_count", ["uint32_t *count"]),
                self._FormatTypeFunction(
                    "read_file_io_handle",
                    ["libsample_io_handle_t *io_handle", "void *file_io_handle"],
                    extern=False,
                ),
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        result, content, _, _ = self._GenerateTypeTests(
            project_configuration, "item", header, is_internal=True
        )

        self.assertEqual(result, (True, True))
        self.assertIn('#include "../libsample/libsample_io_handle.h"', content)
        start = content.index("int main(")
        main_function = content[start:]
        self.assertLess(
            main_function.index("#if defined( HAVE_WIDE_CHARACTER_TYPE )"),
            main_function.index("sample_test_item_get_size"),
        )
        self.assertLess(
            main_function.index("sample_test_item_get_size"),
            main_function.index("#endif /* defined( HAVE_WIDE_CHARACTER_TYPE )"),
        )
        self.assertLess(
            main_function.index("#endif /* defined( HAVE_WIDE_CHARACTER_TYPE )"),
            main_function.index("sample_test_item_get_count"),
        )

    def testGenerateTypeTestsUnreadableFiles(self):
        """Tests a missing header file and an unreadable test source file."""
        project_configuration = self._CreateProjectConfiguration()

        result, content, _, log_output = self._GenerateTypeTests(
            project_configuration,
            "item",
            "",
            files={"tests/sample_test_item.c/keep": ""},
        )
        self.assertEqual(result, (False, False))
        self.assertIsNone(content)
        self.assertIn("Unable to read test source file:", log_output)

        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(temp_directory)
            with self.assertLogs(level="WARNING"):
                result = generator._GenerateTypeTests(
                    project_configuration, {}, "item", [], None
                )
            self.assertEqual(result, (False, False))

    def testGenerateTypeTestsWithInput(self):
        """Tests a type that is tested with input data and test options."""
        functions = [
            ("open", ["const char *filename", "int access_flags"]),
            ("open_wide", ["const wchar_t *filename", "int access_flags"]),
            ("open_file_io_handle", ["libbfio_handle_t *file_io_handle"]),
            ("close", []),
            ("get_size", ["size64_t *size"]),
            ("read_buffer", ["void *buffer", "size_t buffer_size"]),
            ("set_password", ["const uint8_t *utf8_string", "size_t length"]),
        ]
        header = self._FormatInitialize() + "".join(
            [self._FormatTypeFunction(*function) for function in functions]
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, templates, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            test_options=[("o", "offset"), ("p", "password")],
            with_input=True,
        )

        self.assertIn("function-start-with_input.c", templates["get_size"].split(", "))
        self.assertNotIn("function-initialize.c", templates["get_size"].split(", "))
        self.assertRegex(content, r"off64_t item_offset += 0;")
        self.assertRegex(content, r"size_t string_length += 0;")
        self.assertRegex(content, r"system_character_t \*option_offset += NULL;")
        self.assertRegex(content, r"system_character_t \*option_password += NULL;")

        for expected in (
            "case (system_integer_t) 'o':",
            "case (system_integer_t) 'p':",
            "const system_character_t *password",
            "libbfio_handle_t *file_io_handle",
            "int sample_test_item_open_close(",
            "sample_test_item_open_wide(",
        ):
            self.assertIn(expected, content)

        self.assertNotIn("libbfio_pool_t *file_io_pool", content)
        main_function = content[content.index("int main(") :]
        self.assertIn(
            '"libsample_item_open",\n\t\t sample_test_item_open,\n\t\t source,\n'
            "\t\t option_password );",
            main_function,
        )
        self.assertIn(
            '"libsample_item_close",\n\t\t sample_test_item_close );', main_function
        )
        self.assertIn("sample_test_item_open_source(", main_function)

    def testGenerateTypeTestsWithGlob(self):
        """Tests a type that is opened with multiple files and a file IO pool."""
        project_configuration = self._CreateProjectConfiguration("libewf")
        header = "".join(
            [
                self._FormatPrototype(
                    f"libewf_handle_{type_function:s}",
                    ["libewf_handle_t *handle"] + arguments + [_ERROR],
                    export="LIBEWF_EXTERN",
                )
                for type_function, arguments in (
                    ("open", ["char * const filenames[]", "int number_of_filenames"]),
                    ("open_file_io_pool", ["libbfio_pool_t *file_io_pool"]),
                    ("open_extent_data_files", []),
                    ("close", []),
                )
            ]
        )

        _, content, _, _ = self._GenerateTypeTests(
            project_configuration, "handle", header, with_input=True
        )

        self.assertRegex(content, r"system_character_t \*\*filenames += NULL;")
        self.assertRegex(content, r"int number_of_filenames += 0;")

        for expected in (
            "libbfio_pool_t *file_io_pool",
            "libewf_handle_open_extent_data_files(",
            "ewf_test_handle_open_file_io_pool(",
        ):
            self.assertIn(expected, content)

        main_function = content[content.index("int main(") :]
        self.assertIn("ewf_test_handle_open_source(", main_function)
        self.assertIn("file_io_pool", main_function)
        self.assertIn("libewf_glob", main_function)

    def testGenerateTypeTestsWithTestDataAndSpecialTypes(self):
        """Tests test data files and includes of types that need extra code."""
        cases = [
            ("libcaes", "context", "AES_set_encrypt_key("),
            ("libcthreads", "lock", "pthread_mutex_init("),
        ]
        for library_name, type_name, hooked_function in cases:
            project_configuration = self._CreateProjectConfiguration(library_name)
            suffix = project_configuration.library_name_suffix
            header = self._FormatPrototype(
                f"{library_name:s}_{type_name:s}_initialize",
                [f"{library_name:s}_{type_name:s}_t **{type_name:s}", _ERROR],
                export=f"{library_name.upper():s}_EXTERN",
            )

            _, content, _, _ = self._GenerateTypeTests(
                project_configuration,
                type_name,
                header,
                files={
                    f"tests/data/{type_name:s}.1": "A" * 16,
                    f"tests/data/{type_name:s}.footer.2": "B" * 17,
                    "tests/data/other.1": "C",
                },
            )

            self.assertIn("#include <dlfcn.h>", content)
            self.assertIn(f"{suffix:s}_test_{type_name:s}_data1[ 16 ]", content)
            self.assertIn(f"{suffix:s}_test_{type_name:s}_footer_data2[ 17 ]", content)
            self.assertNotIn("0x43", content)
            # These types override system functions to test error cases.
            self.assertIn(f"int {hooked_function:s}", content)

    def testFormatTestData(self):
        """Tests the _FormatTestData function."""
        generator = self._CreateGenerator("")

        self.assertEqual(generator._FormatTestData(b""), "")

        self.assertEqual(generator._FormatTestData(b"\x00\x01"), "\t0x00, 0x01")

        first_line = "\t" + ", ".join(["0xff"] * 16)
        self.assertEqual(generator._FormatTestData(b"\xff" * 16), first_line)
        self.assertEqual(
            generator._FormatTestData(b"\xff" * 17), f"{first_line:s},\n\t0xff"
        )

    def testGenerateToolsInfoHandleTestsUnreadableSource(self):
        """Tests that an unreadable info_handle test source file is not changed."""
        project_configuration = self._CreateProjectConfiguration()

        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(temp_directory)
            output_path = os.path.join(temp_directory, "sample_test.c")
            os.makedirs(output_path)

            with self.assertLogs(level="WARNING") as log_context:
                result = generator._GenerateToolsInfoHandleTests(
                    project_configuration, {}, None, output_filename=output_path
                )

            self.assertFalse(result)
            self.assertIn("Unable to read test source file", log_context.output[0])
            self.assertEqual(os.listdir(output_path), [])

    def testGenerateToolsInfoHandleTestsExistingFunction(self):
        """Tests that an existing info_handle test function is preserved."""
        project_configuration = self._CreateProjectConfiguration()
        existing_source = (
            "/* Tests the info_handle_free function\n"
            " * Returns 1 if successful or 0 if not\n"
            " */\n"
            "int sample_test_tools_info_handle_free(\n"
            "     void )\n"
            "{\n"
            "\t/* existing free test */\n"
            "\treturn( 1 );\n"
            "}\n"
        )

        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(temp_directory)
            output_path = self._CreateFile(
                temp_directory, "sample_test.c", existing_source
            )
            template_mappings = generator._GetTemplateMappings(
                project_configuration, None
            )

            result = generator._GenerateToolsInfoHandleTests(
                project_configuration,
                template_mappings,
                output_writers.FileWriter(temp_directory),
                output_filename=output_path,
            )

            self.assertTrue(result)
            content = self._ReadFile(output_path)
            self.assertEqual(content.count("/* existing free test */"), 1)
            self.assertIn("int sample_test_tools_info_handle_initialize(", content)

    def testGenerateTestFunctions(self):
        """Tests the _GenerateTestFunctions function."""
        cases = [
            ("libsample", True, ["with_offset", "file_io_handle"]),
            ("libsample", False, ["file_io_handle"]),
            ("libcfile", False, ["get_temporary_filename"]),
        ]
        markers = {
            "file_io_handle": "_test_open_file_io_handle(",
            "get_temporary_filename": "_test_get_temporary_filename(",
            "with_offset": "_test_system_string_copy_from_64_bit_in_decimal(",
        }
        for library_name, with_offset, expected_parts in cases:
            project_configuration = self._CreateProjectConfiguration(library_name)
            suffix = project_configuration.library_name_suffix

            with tempfile.TemporaryDirectory() as temp_directory:
                os.makedirs(os.path.join(temp_directory, "tests"))
                generator = self._CreateGenerator(temp_directory)
                template_mappings = generator._GetTemplateMappings(
                    project_configuration, None
                )
                with self._ChangeDirectory(temp_directory):
                    generator._GenerateTestFunctions(
                        project_configuration,
                        template_mappings,
                        None,
                        None,
                        with_input=True,
                        with_offset=with_offset,
                    )

                for extension in ("c", "h"):
                    content = self._ReadFile(
                        os.path.join(
                            temp_directory,
                            "tests",
                            f"{suffix:s}_test_functions.{extension:s}",
                        )
                    )
                    for part, function_name in markers.items():
                        marker = f"{suffix:s}{function_name:s}"
                        if part in expected_parts:
                            self.assertIn(marker, content, extension)
                        else:
                            self.assertNotIn(marker, content, extension)

        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(temp_directory)
            with self._ChangeDirectory(temp_directory):
                generator._GenerateTestFunctions(
                    self._CreateProjectConfiguration(), {}, None, None
                )

            self.assertEqual(os.listdir(temp_directory), [])

    def testGenerateMakefileAM(self):
        """Tests the entries of the generated tests Makefile.am."""
        project_configuration = self._CreateProjectConfiguration("libcerror")
        project_configuration.project_features = ["python_bindings", "tools"]
        project_configuration.python_module_tests = ["support"]
        project_configuration.python_module_tests_with_input = ["file"]
        project_configuration.tools_names = ["cerrorinfo"]

        content = self._GenerateMakefileAM(
            project_configuration,
            api_functions=["system"],
            api_functions_with_input=["support", "other"],
            api_types=["error"],
            internal_types=["value"],
            internal_types_with_bfio=["record"],
        )

        # Each target is built from the template of its group.
        self.assertIn(
            "cerror_test_system_SOURCES = \\\n\tcerror_test_libcerror.h", content
        )
        self.assertIn("cerror_test_memory.c", content)
        self.assertIn("cerror_test_support_SOURCES = ", content)
        self.assertIn("cerror_test_getopt.c", content)
        self.assertIn("cerror_test_other_SOURCES = ", content)
        self.assertIn("cerror_test_record_SOURCES = ", content)
        self.assertIn("cerror_test_libbfio.h", content)
        self.assertIn("cerror_test_error_SOURCES = ", content)
        self.assertIn("cerror_test_value_SOURCES = ", content)
        self.assertIn("cerror_test_tools_info_handle_SOURCES = ", content)
        self.assertIn("\tpycerror_test_file.py", content)
        self.assertIn("\tpycerror_test_support.py", content)
        self.assertIn("\t$(check_SCRIPTS)", content)
        self.assertNotIn("cerror_test_tools_getopt", content)
        self.assertNotIn("TestFile", content)

    def testGenerateMakefileAMForTypes(self):
        """Tests the templates of types in the tests Makefile.am."""
        project_configuration = self._CreateProjectConfiguration("libcfile")
        project_configuration.tests_profiles = ["libcfile", "pycfile", "cfileinfo"]

        content = self._GenerateMakefileAM(
            project_configuration,
            api_types=["pool"],
            api_types_with_open=["file"],
            internal_types=["locked"],
            files={
                "libcfile/libcfile_locked.h": (
                    "libcthreads_read_write_lock_t *read_write_lock;\n"
                )
            },
            cppflags=["libcerror", "libcrypto"],
        )

        self.assertIn(
            "\t@LIBCERROR_CPPFLAGS@ \\\n\t@LIBCRYPTO_CPPFLAGS@ \\\n"
            "\t@LIBCFILE_DLL_IMPORT@",
            content,
        )
        self.assertIn("cfile_test_locked_SOURCES = ", content)
        self.assertIn("cfile_test_rwlock.c", content)
        self.assertIn("cfile_test_file_SOURCES = ", content)
        self.assertIn("cfile_test_functions.c", content)
        self.assertIn("TestFile", content)
        # Profiles without tests with input are skipped.
        self.assertIn("test_inputs_cfileinfo.at", content)
        self.assertNotIn("test_inputs_libcfile.at", content)
        self.assertNotIn("test_inputs_pycfile.at", content)

        project_configuration = self._CreateProjectConfiguration("libcdirectory")
        content = self._GenerateMakefileAM(
            project_configuration, api_types_with_open=["directory"]
        )

        self.assertIn("cdirectory_test_directory_SOURCES = ", content)
        self.assertNotIn("cdirectory_test_functions.c", content)

    def testGenerateTypeTestsNamedGetters(self):
        """Tests getter functions that have a function specific template."""
        header = self._FormatInitialize() + "".join(
            [
                self._FormatTypeFunction(
                    "get_binary_data_value", ["uint8_t *data", "size_t data_size"]
                ),
                self._FormatTypeFunction(
                    "get_string_value", ["uint8_t *data", "size_t data_size"]
                ),
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        source = (
            "int libsample_item_initialize(\n"
            "int libsample_item_get_binary_data_value(\n"
            "/* Retrieves the string value\n"
            " * Returns 1 if successful, 0 if not set or -1 on error\n"
            " */\n"
            "int libsample_item_get_string_value(\n"
        )

        _, content, templates, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"libsample/libsample_item.c": source},
        )

        self.assertRegex(content, r"int string_value_is_set += 0;")
        self.assertIn(
            "function-body-get_binary_data_value.c",
            templates["get_binary_data_value"].split(", "),
        )
        self.assertIn(
            "function-body-get_string_value-with_is_set.c",
            templates["get_string_value"].split(", "),
        )
        self.assertRegex(content, r"uint8_t binary_data_value\[ 4096 \];")
        self.assertRegex(content, r"uint8_t string_value\[ 512 \];")

    def testGenerateTypeTestsWithoutTemplateOrFunction(self):
        """Tests an initialize and a close function without a test template."""
        header = self._FormatInitialize(["int flags"])
        existing_source = (
            "/* Tests the libsample_item_initialize function\n"
            " * Returns 1 if successful or 0 if not\n"
            " */\n"
            "int sample_test_item_initialize(\n"
            "     void )\n"
            "{\n"
            "\t/* existing initialize test */\n"
            "\treturn( 1 );\n"
            "}\n"
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, _, log_output = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"tests/sample_test_item.c": existing_source},
            with_input=True,
        )

        self.assertIn("/* existing initialize test */", content)
        self.assertIn(
            'Used existing tests source code for type: "item" function: '
            '"initialize"',
            log_output,
        )
        self.assertNotIn("int sample_test_item_close(", content)

        _, content, _, log_output = self._GenerateTypeTests(
            project_configuration, "item", header
        )

        self.assertIn('function: "initialize" with error: missing template', log_output)
        self.assertIn("/* TODO: add tests for libsample_item_initialize */", content)

    def testGenerateTypeTestsWithTestData(self):
        """Tests that getter functions use the test data of the type."""
        header = self._FormatInitialize() + self._FormatTypeFunction(
            "get_size", ["size64_t *size"]
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, templates, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            files={"tests/data/item.1": "ABCD"},
        )

        self.assertIn("function-start-with_input.c", templates["get_size"].split(", "))
        main_function = content[content.index("int main(") :]
        self.assertIn("SAMPLE_TEST_RUN_WITH_ARGS(", main_function)
        self.assertIn("sample_test_item_data1", main_function)

    def testGenerateTypeTestsWithOffset(self):
        """Tests a type that is opened at an offset with input data."""
        header = self._FormatInitialize() + "".join(
            [
                self._FormatTypeFunction(
                    "open", ["const char *filename", "int access_flags"]
                ),
                self._FormatTypeFunction("close"),
            ]
        )
        project_configuration = self._CreateProjectConfiguration()

        _, content, _, _ = self._GenerateTypeTests(
            project_configuration,
            "item",
            header,
            test_options=[("o", "offset")],
            with_input=True,
        )

        main_function = content[content.index("int main(") :]
        self.assertRegex(main_function, r"off64_t item_offset += 0;")
        self.assertIn("sample_test_item_open_source(", main_function)
        self.assertIn("(uint64_t *) &item_offset,", main_function)

    def testGenerateWithoutTestsDirectory(self):
        """Tests Generate on a project without a tests directory."""
        names, _, log_output = self._GenerateProject(
            self._CreateProjectConfiguration(), {}, has_tests=False
        )

        self.assertEqual(names, [])
        self.assertEqual(log_output, "INFO:root:start")

    def testGenerateWithoutLibrarySources(self):
        """Tests Generate without an include header and Makefile.am file."""
        names, contents, _ = self._GenerateProject(
            self._CreateProjectConfiguration(), {}, ["Makefile.am"]
        )

        self.assertIn("sample_test_support.c", names)
        self.assertIn("test_library.at", names)
        self.assertNotIn("sample_test_functions.c", names)
        self.assertIn("check_PROGRAMS = \\\n\n", contents["Makefile.am"])

    def testGenerateWithTestOptions(self):
        """Tests Generate on a library with a volume type and test options."""
        project_configuration = self._CreateProjectConfiguration("libbde")
        project_configuration.project_features = ["python_bindings", "tools"]

        error = "libbde_error_t **error"
        signature_arguments = ["const char *filename", error]
        volume_functions = [
            ("initialize", ["libbde_volume_t **volume"]),
            ("free", ["libbde_volume_t **volume"]),
            ("open", ["libbde_volume_t *volume", "const char *filename"]),
            ("close", ["libbde_volume_t *volume"]),
        ]
        include_header = "".join(
            [
                self._FormatSection(
                    "Support functions",
                    [
                        ("libbde_get_version", ["void"]),
                        ("libbde_get_access_flags_read", ["void"]),
                        ("libbde_get_codepage", ["int *codepage", error]),
                        ("libbde_set_codepage", ["int codepage", error]),
                        ("libbde_check_volume_signature", signature_arguments),
                    ],
                ),
                self._FormatSection(
                    "Volume functions",
                    [
                        (f"libbde_volume_{name:s}", arguments + [error])
                        for name, arguments in volume_functions
                    ],
                ),
                # Types without a library header file.
                self._FormatSection(
                    "Ghost functions",
                    [("libbde_ghost_free", ["libbde_ghost_t **ghost", error])],
                ),
                self._FormatSection(
                    "Phantom functions",
                    [
                        ("libbde_phantom_free", [error]),
                        ("libbde_phantom_open", [error]),
                    ],
                ),
                self._FormatSection(
                    "Spectre item functions",
                    [("libbde_spectre_get_type", [error])],
                ),
            ]
        )
        volume_header = "".join(
            [
                self._FormatPrototype(
                    f"libbde_volume_{name:s}",
                    arguments + ["libcerror_error_t **error"],
                    export="LIBBDE_EXTERN",
                )
                for name, arguments in volume_functions
            ]
        )
        metadata_header = (
            "typedef struct libbde_metadata libbde_metadata_t;\n"
            "typedef struct libbde_internal_metadata "
            "libbde_internal_metadata_t;\n"
            "typedef struct libbde_missing libbde_missing_t;\n"
            "typedef struct libcdata_array libcdata_array_t;\n"
        )
        io_handle_header = (
            "typedef struct libbde_io_handle libbde_io_handle_t;\n"
            "int libbde_io_handle_read_file_io_handle(\n"
            "     libbde_io_handle_t *io_handle,\n"
            "     libbfio_handle_t *file_io_handle,\n"
            "     libcerror_error_t **error );\n"
        )
        makefile_am = (
            "libbde_la_SOURCES = \\\n"
            "\tlibbde.c \\\n"
            "\tlibbde_codepage.h \\\n"
            "\tlibbde_debug.h \\\n"
            "\tlibbde_extern.h \\\n"
            "\tlibbde_io_handle.h \\\n"
            "\tlibbde_libcerror.h \\\n"
            "\tlibbde_metadata.h \\\n"
            "\tlibbde_notify.h\n"
            "\n"
        )
        files = {
            "include/libbde.h.in": include_header,
            "libbde/Makefile.am": makefile_am,
            "libbde/libbde_volume.h": volume_header,
            "libbde/libbde_io_handle.h": io_handle_header,
            "libbde/libbde_metadata.h": metadata_header,
            "libbde/libbde_codepage.h": "",
            "libbde/libbde_extern.h": "",
            "libbde/libbde_notify.h": (
                "int libbde_notify_print(\n     libcerror_error_t **error );\n"
            ),
            "tests/pybde_test_support.py": "old",
            "tests/pybde_test_volume.py": "old",
            "tests/runtests.sh": "old",
            "tests/test_library.ps1": "old",
        }

        names, contents, log_output = self._GenerateProject(
            project_configuration,
            files,
            [
                "Makefile.am",
                "bde_test_support.c",
                "bde_test_functions.c",
                "pybde_test_support.py",
                "pybde_test_volume.py",
                "runtests.sh",
                "test_library.ps1",
            ],
        )

        for type_name in ("ghost", "phantom", "missing"):
            self.assertNotIn(f"bde_test_{type_name:s}.c", names)
            self.assertNotIn(f"bde_test_{type_name:s}_SOURCES", contents["Makefile.am"])

        for type_name in ("ghost", "phantom"):
            self.assertIn(
                f"Unable to generate tests for API type: {type_name:s}", log_output
            )

        self.assertIn(
            "Unable to generate tests for API pseudo type: spectre", log_output
        )
        self.assertIn("Unable to generate tests for internal type: missing", log_output)
        self.assertIn("Found additional Python module tests: {'support'}", log_output)
        self.assertIn("Found additional library tests: ", log_output)
        self.assertIn("Found additional library tests with input: ", log_output)
        self.assertIn("with input: {'volume'}", log_output)
        self.assertNotIn(
            "codepage", log_output.split("Found internal functions: ")[1].split("\n")[0]
        )

        # The io_handle type reads from a file IO handle.
        self.assertIn(
            "bde_test_io_handle_SOURCES = \\\n\tbde_test_functions",
            contents["Makefile.am"],
        )

        support = contents["bde_test_support.c"]
        for expected in (
            "bde_test_get_version(",
            "bde_test_get_access_flags_read(",
            "bde_test_get_codepage(",
            "bde_test_set_codepage(",
            "bde_test_check_volume_signature(",
            "case (system_integer_t) 'p':",
            "case (system_integer_t) 'r':",
            "option_offset = optarg;",
        ):
            self.assertIn(expected, support)

        self.assertRegex(support, r"off64_t volume_offset += 0;")

        self.assertIn(
            "bde_test_system_string_copy_from_64_bit_in_decimal(",
            contents["bde_test_functions.c"],
        )
        for name in ("pybde_test_support.py", "pybde_test_volume.py"):
            self.assertNotEqual(contents[name], "old")

        self.assertIn("def test_open(self):", contents["pybde_test_volume.py"])
        self.assertNotEqual(contents["runtests.sh"], "old")
        self.assertNotEqual(contents["test_library.ps1"], "old")

    def testGenerateForLibcerror(self):
        """Tests that libcerror has no generated tests for its error type."""
        project_configuration = self._CreateProjectConfiguration("libcerror")

        error = "libcerror_error_t **error"
        include_header = "".join(
            [
                self._FormatSection(
                    "Error functions",
                    [
                        ("libcerror_error_free", [error]),
                        ("libcerror_error_fprint", [error]),
                    ],
                ),
                self._FormatSection(
                    "Error item functions",
                    [("libcerror_error_free", [error])],
                ),
            ]
        )
        files = {
            "include/libcerror.h.in": include_header,
            "libcerror/libcerror_error.h": self._FormatPrototype(
                "libcerror_error_free", [error], export="LIBCERROR_EXTERN"
            ),
            "tests/cerror_test_error.c": "old",
        }

        names, contents, _ = self._GenerateProject(
            project_configuration, files, ["cerror_test_error.c"]
        )

        self.assertIn("cerror_test_support.c", names)
        self.assertEqual(contents["cerror_test_error.c"], "old")

    def testGeneratePythonModuleTypeTests(self):
        """Tests the _GeneratePythonModuleTypeTests function."""
        cases = [
            # libbde volumes can be unlocked with a (recovery) password.
            ("libbde", True, True, True),
            ("libfvde", True, False, False),
            ("libsample", False, False, False),
        ]
        for library_name, with_password, with_recovery_password, with_offset in cases:
            content = self._GeneratePythonModuleTypeTests(
                library_name,
                self._PYTHON_VOLUME_FUNCTIONS,
                with_input=with_offset,
                with_offset=with_offset,
            )

            self._CheckPythonSyntax(content)
            self.assertEqual(
                re.findall(r"    def (test_\w+)\(", content),
                self._PYTHON_VOLUME_TEST_NAMES,
                library_name,
            )
            self.assertEqual('"-p", "--password"' in content, with_password)
            self.assertEqual(
                ".set_recovery_password(test_recovery_password)" in content,
                with_recovery_password,
            )
            self.assertEqual(
                '"-r", "--recovery-password"' in content, with_recovery_password
            )
            self.assertEqual("class DataRangeFileObject" in content, with_offset)
            # Opening by path is not supported for a source at an offset.
            self.assertEqual("unsupported source with offset" in content, with_offset)
            self.assertEqual('"-o", "--offset"' in content, with_offset)
            self.assertIn('"source", nargs="?"', content)
            self.assertIn("import random", content)

        content = self._GeneratePythonModuleTypeTests(
            "libsample", [("get_size", ["size64_t *size"])]
        )
        self._CheckPythonSyntax(content)
        self.assertEqual(
            re.findall(r"    def (test_\w+)\(", content), ["test_get_size"]
        )
        self.assertNotIn("import random", content)
        self.assertNotIn('"source", nargs="?"', content)

        self.assertIsNone(self._GeneratePythonModuleTypeTests("libsample", []))

    def testGeneratePythonModuleSupportTests(self):
        """Tests the _GeneratePythonModuleSupportTests function."""
        project_configuration = self._CreateProjectConfiguration()
        include_header = self._FormatSection(
            "Support functions",
            [
                ("libsample_get_version", ["void"]),
                ("libsample_check_file_signature", ["const char *filename", _ERROR]),
            ],
        )

        for with_input, with_offset in ((False, False), (True, True)):
            with tempfile.TemporaryDirectory() as temp_directory:
                os.makedirs(os.path.join(temp_directory, "tests"))
                include_path = self._CreateFile(
                    temp_directory, "libsample.h.in", include_header
                )
                include_header_file = source_file.LibraryIncludeHeaderFile(include_path)
                include_header_file.Read(project_configuration)

                generator = self._CreateGenerator(temp_directory)
                template_mappings = generator._GetTemplateMappings(
                    project_configuration, None
                )
                with self._ChangeDirectory(temp_directory):
                    generator._GeneratePythonModuleSupportTests(
                        project_configuration,
                        template_mappings,
                        include_header_file,
                        None,
                        with_input=with_input,
                        with_offset=with_offset,
                    )

                content = self._ReadFile(
                    os.path.join(temp_directory, "tests", "pysample_test_support.py")
                )

            self._CheckPythonSyntax(content)
            self.assertIn("def test_get_version(self):", content)
            self.assertIn("def test_check_file_signature(self):", content)
            self.assertNotIn("def test_open", content)
            self.assertEqual('"-o", "--offset"' in content, with_offset)
            self.assertEqual('"source", nargs="?"' in content, with_input)

    def testGenerateTemplateMappings(self):
        """Tests the tools and library values of _GetTemplateMappings."""
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.tools_features = [
            "export_tool",
            "info_tool",
            "mount_tool",
            "verify_tool",
        ]
        project_configuration.tools_names = [
            "sampleexport",
            "sampleinfo",
            "samplemount",
            "sampleverify",
        ]
        project_configuration.tests_info_tool_profiles = ["info"]
        project_configuration.tests_export_tool_profiles = ["export"]
        project_configuration.tests_verify_tool_profiles = ["verify"]

        library_names = [
            "bzip2",
            "libcerror",
            "libcrypto",
            "libdl",
            "lzma",
            "pthread",
            "zlib",
        ]
        lines = "".join([f"\t@{name.upper():s}_LIBADD@ \\\n" for name in library_names])

        with tempfile.TemporaryDirectory() as temp_directory:
            makefile_path = self._CreateFile(
                temp_directory,
                "Makefile.am",
                f"libsample_la_LIBADD = \\\n{lines:s}\n",
            )
            makefile_am_file = source_file.LibraryMakefileAMFile(makefile_path)
            makefile_am_file.Read(project_configuration)

            generator = self._CreateGenerator(temp_directory)
            template_mappings = generator._GetTemplateMappings(
                project_configuration, makefile_am_file
            )

        self.assertEqual(template_mappings["shared_libs"], "libcerror")
        self.assertEqual(
            template_mappings["manpages_tests"],
            "libsample.3 sampleexport.1 sampleinfo.1 samplemount.1 sampleverify.1",
        )
        self.assertEqual(
            template_mappings["tools_cli_test_names"],
            "sampleinfo sampleexport sampleverify",
        )
        self.assertEqual(
            template_mappings["tools_test_profiles"], ["export", "info", "verify"]
        )

    def testGenerateWithOffsetTypes(self):
        """Tests Generate with types that are opened at an offset."""
        project_configuration = self._CreateProjectConfiguration("libfsext")
        arguments = ["libfsext_volume_t **volume", "libfsext_error_t **error"]
        prototypes = [
            ("libfsext_volume_initialize", arguments),
            ("libfsext_volume_free", arguments),
        ]
        type_header = (
            "typedef struct libfsext_volume libfsext_volume_t;\n"
            + self._FormatPrototype(
                "libfsext_volume_free",
                ["libfsext_volume_t **volume", _ERROR],
                export="LIBFSEXT_EXTERN",
            )
        )
        makefile_am = "libfsext_la_SOURCES = \\\n\tlibfsext_volume.h\n\n"

        # A public type, that also is declared in the library sources.
        names, _, log_output = self._GenerateProject(
            project_configuration,
            {
                "include/libfsext.h.in": self._FormatSection(
                    "Volume functions", prototypes
                ),
                "libfsext/Makefile.am": makefile_am,
                "libfsext/libfsext_volume.h": type_header,
            },
        )

        self.assertIn("fsext_test_volume.c", names)
        self.assertIn("test_library.ps1", names)
        self.assertIn("INFO:root:Found internal types: \n", log_output)

        # A pseudo type.
        names, _, log_output = self._GenerateProject(
            project_configuration,
            {
                "include/libfsext.h.in": self._FormatSection(
                    "Volume item functions", prototypes
                ),
                "libfsext/libfsext_volume.h": type_header,
            },
        )

        self.assertIn("fsext_test_volume.c", names)
        self.assertIn("INFO:root:Found public pseudo types: volume", log_output)

        # An internal type.
        names, _, log_output = self._GenerateProject(
            project_configuration,
            {
                "libfsext/Makefile.am": makefile_am,
                "libfsext/libfsext_volume.h": type_header,
            },
        )

        self.assertIn("fsext_test_volume.c", names)
        self.assertIn("INFO:root:Found internal types: volume", log_output)

    def testGenerateScriptTemplates(self):
        """Tests the names of the files generated from prefixed templates."""
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.project_features = ["python_bindings"]
        # Template name and the name of the generated file.
        cases = [
            ("pyyal_test_extra.py", "pysample_test_extra.py"),
            ("test_yal_extra.sh", "test_sample_extra.sh"),
            ("test_pyyal_extra.sh", "test_pysample_extra.sh"),
        ]

        with tempfile.TemporaryDirectory() as temp_directory:
            templates_path = self._CopyTemplates("tests", temp_directory)
            project_directory = os.path.join(temp_directory, "libsample")
            for template_name, output_name in cases:
                self._CreateFile(templates_path, template_name, "${library_name}\n")
                self._CreateFile(project_directory, f"tests/{output_name:s}", "old")

            self._CreateFile(project_directory, "include/libsample.h.in")

            generator = self._CreateGenerator(
                temp_directory, templates_path=templates_path
            )
            with self._ChangeDirectory(project_directory):
                generator.Generate(project_configuration, None)

            for template_name, output_name in cases:
                output_path = os.path.join(project_directory, "tests", output_name)
                self.assertEqual(
                    self._ReadFile(output_path), "libsample\n", template_name
                )

    def testGenerateLibraryTestScript(self):
        """Tests that test_library.ps1 is created for a library with types."""
        project_configuration = self._CreateProjectConfiguration()
        project_configuration.project_features = ["python_bindings"]
        volume_section = self._FormatSection(
            "Volume functions",
            [("libsample_volume_free", ["libsample_volume_t **volume"])],
        )

        for include_header, expected_result in ((volume_section, True), ("", False)):
            with tempfile.TemporaryDirectory() as temp_directory:
                templates_path = self._CopyTemplates("tests", temp_directory)
                # Provide test_library.ps1 as a single template file, and remove
                # the operations that would otherwise create the same file.
                shutil.rmtree(os.path.join(templates_path, "test_library.ps1"))
                self._CreateFile(templates_path, "test_library.ps1", "single\n")
                self._CreateFile(
                    templates_path,
                    "test_library.ps1.yaml",
                    (
                        "---\nidentifier: main\ntype: template\n"
                        "file: test_library.ps1\ncondition: 'False'\n"
                    ),
                )
                project_directory = os.path.join(temp_directory, "libsample")
                os.makedirs(os.path.join(project_directory, "tests"))
                self._CreateFile(
                    project_directory, "include/libsample.h.in", include_header
                )

                generator = self._CreateGenerator(
                    temp_directory, templates_path=templates_path
                )
                with self.assertLogs(level="INFO"):
                    with self._ChangeDirectory(project_directory):
                        generator.Generate(project_configuration, None)

                result = os.path.exists(
                    os.path.join(project_directory, "tests", "test_library.ps1")
                )

            self.assertEqual(result, expected_result)

    def testGenerateTypeTestsUUIDTemplate(self):
        """Tests the variables of a UUID getter with a body template."""
        project_configuration = self._CreateProjectConfiguration()
        header = self._FormatInitialize() + self._FormatTypeFunction(
            "get_uuid", ["uint8_t *uuid_data"]
        )

        with tempfile.TemporaryDirectory() as temp_directory:
            templates_path = self._CopyTemplates("tests", temp_directory)
            self._CreateFile(
                templates_path,
                "yal_test_type/function-body-get_uuid_value.c",
                "\t/* UUID body */\n",
            )
            project_directory = os.path.join(temp_directory, "libsample")
            self._CreateFile(project_directory, "libsample/libsample_item.h", header)
            os.makedirs(os.path.join(project_directory, "tests"))

            generator = self._CreateGenerator(
                temp_directory, templates_path=templates_path
            )
            template_mappings = generator._GetTemplateMappings(
                project_configuration, None
            )
            with self._ChangeDirectory(project_directory):
                result = generator._GenerateTypeTests(
                    project_configuration, template_mappings, "item", [], None
                )

            content = self._ReadFile(
                os.path.join(project_directory, "tests", "sample_test_item.c")
            )

        self.assertEqual(result, (True, False))
        self.assertIn("/* UUID body */", content)
        self.assertRegex(content, r"uint8_t uuid_data\[ 16 \];")
        self.assertIn("int sample_test_item_get_uuid(", content)


if __name__ == "__main__":
    unittest.main()
