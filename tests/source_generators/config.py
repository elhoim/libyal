"""Tests for the source file generator for configuration files."""

import os
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import output_writers
from yaldevtools.source_generators import config

from tests import test_lib


class DependencyTest(test_lib.BaseTestCase):
    """Tests for Dependency."""

    def testInitialize(self):
        """Tests the __init__ function."""
        dependency = config.Dependency(is_local=True, name="libcerror")
        self.assertTrue(dependency.is_local)
        self.assertEqual(dependency.name, "libcerror")


class ConfigurationFileGeneratorTest(test_lib.BaseTestCase):
    """Configuration file generator tests."""

    # pylint: disable=protected-access

    def _CreateProjectConfig(self, library_name="libsample"):
        """Creates a full ProjectConfiguration."""
        project_config = configuration.ProjectConfiguration()
        project_config.project_name = library_name
        project_config.project_status = "experimental"
        project_config.project_year_of_creation = 2015
        project_config.project_authors = ["Author <a@example.com>"]
        project_config.project_description = f"{library_name:s} description"
        project_config.project_downloads_url = (
            f"https://github.com/libyal/{library_name:s}/releases"
        )
        project_config.project_git_url = (
            f"https://github.com/libyal/{library_name:s}.git"
        )
        project_config.project_features = [
            "debug_output",
            "ossfuzz",
            "python_bindings",
            "tools",
        ]
        project_config.supports_debug_output = True
        project_config.deploy_to_nuget = True
        project_config.library_name = library_name
        project_config.library_name_suffix = library_name[3:]
        project_config.library_description = "Library to access sample format"
        project_config.library_build_dependencies = [
            "bzip2",
            "crypto",
            "lex",
            "sgutils",
            "yacc",
            "zlib",
        ]
        project_config.library_tests = ["error"]
        project_config.library_tests_with_input = ["file"]
        project_config.python_module_name = f"py{library_name[3:]:s}"
        project_config.python_module_authors = project_config.project_authors
        project_config.python_module_year_of_creation = 2015
        project_config.python_module_tests = []
        project_config.python_module_tests_with_input = []
        project_config.tools_authors = project_config.project_authors
        project_config.tools_directory = f"{library_name[3:]:s}tools"
        project_config.tools_description = "Sample tools"
        project_config.tools_build_dependencies = ["crypto", "fuse", "uuid"]
        project_config.tools_features = ["info_tool"]
        project_config.tools_names = [f"{library_name[3:]:s}info"]
        project_config.tests_authors = project_config.project_authors
        project_config.appveyor_allow_failures = ["cygwin"]
        project_config.cygwin_build_dependencies = []
        project_config.dpkg_build_dependencies = ["extra-dev"]
        project_config.freebsd_build_dependencies = []
        project_config.rpm_build_dependencies = []
        return project_config

    def _GenerateProject(self, project_config, files):
        """Runs Generate on a temporary project.

        Args:
          project_config (ProjectConfiguration): project configuration.
          files (dict[str, str]): files of the project, where the key is the path
              relative to the project directory.

        Returns:
          dict[str, str]: content of the files of the project after generating,
              where the key is the relative path with "/" as separator.
        """
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "config")
        library_name = project_config.library_name

        with tempfile.TemporaryDirectory() as temp_dir:
            proj_root = os.path.join(temp_dir, library_name)
            for path in (".github/workflows", "dpkg/source", "tests"):
                os.makedirs(os.path.join(proj_root, *path.split("/")))
            for path, data in files.items():
                self._CreateFile(proj_root, path, data)

            generator = config.ConfigurationFileGenerator(
                temp_dir, data_directory, template_directory
            )
            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, None)

            contents = {}
            for root, _, filenames in os.walk(proj_root):
                for filename in filenames:
                    path = os.path.join(root, filename)
                    relative_path = os.path.relpath(path, proj_root)
                    contents[relative_path.replace(os.sep, "/")] = self._ReadFile(path)

        return contents

    def testDependencyAndStatusCallbacks(self):
        """Tests build/package dependency callbacks and development status."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "config")
        generator = config.ConfigurationFileGenerator(
            os.path.dirname(data_directory), data_directory, template_directory
        )

        namespace = {
            "library_build_dependencies": [
                "bzip2",
                "crypto",
                "lex",
                "sgutils",
                "uuid",
                "yacc",
                "zlib",
            ],
            "tools_build_dependencies": ["crypto", "fuse", "lex", "uuid", "yacc"],
            "project_features": ["python_bindings"],
            "cygwin_build_dependencies": [],
            "dpkg_build_dependencies": [],
            "freebsd_build_dependencies": [],
            "msys2_mingw_build_dependencies": [],
            "openbsd_build_dependencies": [],
        }
        self.assertIn("openssl", generator._GetBrewBuildDependencies(namespace))
        self.assertIn("macfuse", generator._GetBrewBuildDependencies(namespace))
        self.assertIn("cygfuse", generator._GetCygwinBuildDependencies(namespace))
        self.assertIn("python312", generator._GetCygwinBuildDependencies(namespace))
        self.assertIn("libsgutils2-dev", generator._GetDpkgBuildDependencies(namespace))
        self.assertIn("libfuse3-dev", generator._GetDpkgPackageDependencies(namespace))
        self.assertIn("fusefs-libs", generator._GetFreeBSDBuildDependencies(namespace))
        self.assertIn(
            "mingw-w64-x86_64-python",
            generator._GetMSYS2MinGWBuildDependencies(namespace),
        )
        self.assertIn("python%3.13", generator._GetOpenBSDBuildDependencies(namespace))
        self.assertIn("fuse3-devel", generator._GetRpmPackageDependencies(namespace))

        # Test Cygwin crypto without zlib branch.
        no_zlib_ns = {"library_build_dependencies": ["crypto"]}
        self.assertIn("zlib-devel", generator._GetCygwinBuildDependencies(no_zlib_ns))

        # Test development statuses.
        self.assertEqual(
            generator._GetPythonModuleDevelopmentStatus(
                {"project_status": "experimental"}
            ),
            "2 - Pre-Alpha",
        )
        self.assertEqual(
            generator._GetPythonModuleDevelopmentStatus({"project_status": "alpha"}),
            "3 - Alpha",
        )
        self.assertEqual(
            generator._GetPythonModuleDevelopmentStatus({"project_status": "beta"}),
            "4 - Beta",
        )
        self.assertEqual(
            generator._GetPythonModuleDevelopmentStatus({"project_status": "stable"}),
            "5 - Production/Stable",
        )

    def testGenerateFullProject(self):
        """Tests Generate on a full mock project."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "config")
        project_config = self._CreateProjectConfig("libsample")

        with tempfile.TemporaryDirectory() as temp_dir:
            proj_root = os.path.join(temp_dir, "libsample")
            os.makedirs(os.path.join(proj_root, "include"))
            os.makedirs(os.path.join(proj_root, "libsample"))
            os.makedirs(os.path.join(proj_root, "dpkg", "source"))
            os.makedirs(os.path.join(proj_root, ".github", "workflows"))
            os.makedirs(os.path.join(proj_root, "ossfuzz"))
            os.makedirs(os.path.join(proj_root, "tests"))

            with open(
                os.path.join(proj_root, "include", "libsample.h.in"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(
                    "/* " + "-" * 73 + "\n"
                    " * Support functions\n"
                    " * " + "-" * 73 + " */\n"
                    "#if defined( LIBSAMPLE_HAVE_WIDE_CHARACTER_TYPE )\n"
                    "LIBSAMPLE_EXTERN \\\n"
                    "int libsample_check_wide(\n     const wchar_t *name );\n"
                    "#endif\n"
                )
            with open(
                os.path.join(proj_root, "Makefile.am"), "w", encoding="utf8"
            ) as fh:
                fh.write(
                    "SUBDIRS = \\\n\tlibcerror \\\n\tlibcnotify \\\n\tlibcthreads \\\n"
                    "\tlibcaes \\\n\tlibhmac \\\n\tlibsample \\\n\tlibcsplit\n"
                )
            with open(
                os.path.join(proj_root, "libsample", "Makefile.am"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(
                    "libsample_la_LIBADD = \\\n\t@LIBCERROR_LIBADD@ \\\n"
                    "\t@LIBDL_LIBADD@\n"
                )
            with open(
                os.path.join(proj_root, "tests", "sample_test_file.c"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("")
            with open(
                os.path.join(proj_root, "tests", "sample_test_getopt.c"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("")
            with open(
                os.path.join(proj_root, "tests", "sample_test_i18n.c"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("")
            with open(
                os.path.join(proj_root, "tests", "sample_test_tools_getopt.c"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("")
            with open(
                os.path.join(proj_root, "tests", "sample_test_memory.c"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write("")
            with open(
                os.path.join(proj_root, "synctestdata.sh"), "w", encoding="utf8"
            ) as fh:
                fh.write("")

            generator = config.ConfigurationFileGenerator(
                temp_dir, data_directory, template_directory
            )
            writer = output_writers.FileWriter(proj_root)

            with self._ChangeDirectory(proj_root):
                generator.Generate(project_config, writer)

            for expected_file in (
                ".codecov.yml",
                ".gitignore",
                "acinclude.m4",
                "appveyor.yml",
                "configure.ac",
                "libsample.nuspec",
                "libsample.pc.in",
                "libsample.spec.in",
                "pyproject.toml.in",
                "tox.ini",
                os.path.join("dpkg", "control"),
                os.path.join("dpkg", "rules"),
                os.path.join(".github", "workflows", "build_linux.yml"),
                os.path.join(".github", "workflows", "build_ossfuzz.yml"),
                os.path.join(".github", "workflows", "build_wheel.yml"),
                os.path.join(".github", "workflows", "coverage.yml"),
            ):
                self.assertTrue(
                    os.path.exists(os.path.join(proj_root, expected_file)),
                    f"Missing generated file: {expected_file:s}",
                )

            with open(
                os.path.join(proj_root, ".gitignore"), "r", encoding="utf8"
            ) as fh:
                gitignore_content = fh.read()

            self.assertIn("/tests/sample_test_i18n", gitignore_content)
            self.assertIn("/tests/sample_test_tools_getopt", gitignore_content)
            self.assertNotIn("/tests/sample_test_getopt", gitignore_content)

    def testConfigureACAndACIncludeM4Variants(self):
        """Tests _GenerateConfigureAC and _GenerateACIncludeM4 library variants."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "config")

        for lib_name, deps in (
            ("libewf", ["libcaes", "libhmac"]),
            ("libluksde", ["libcaes", "libhmac", "libfcrypto"]),
            ("libcaes", ["libcerror"]),
            ("libhmac", ["libcerror"]),
            ("libbde", ["libcaes", "libhmac"]),
            ("libfsapfs", ["libcaes", "libhmac"]),
            ("libmodi", ["libcaes", "libhmac"]),
        ):
            with tempfile.TemporaryDirectory() as temp_dir:
                proj_root = os.path.join(temp_dir, lib_name)
                os.makedirs(proj_root)
                with open(
                    os.path.join(proj_root, "Makefile.am"), "w", encoding="utf8"
                ) as fh:
                    subdirs = " \\\n\t".join(deps + [lib_name])
                    fh.write(f"SUBDIRS = \\\n\t{subdirs:s}\n")

                project_config = self._CreateProjectConfig(lib_name)
                generator = config.ConfigurationFileGenerator(
                    temp_dir, data_directory, template_directory
                )
                mappings = generator._GetTemplateMappings(project_config)

                with self._ChangeDirectory(proj_root):
                    generator._GenerateConfigureAC(project_config, mappings)
                    generator._GenerateACIncludeM4(project_config, mappings)

                self.assertTrue(os.path.exists(os.path.join(proj_root, "configure.ac")))
                self.assertTrue(os.path.exists(os.path.join(proj_root, "acinclude.m4")))

    def testGenerateProjectVariants(self):
        """Tests Generate with and without Python bindings and tools."""
        wide_character_function = (
            "#if defined( LIBCDIRECTORY_HAVE_WIDE_CHARACTER_TYPE )\n"
            + self._FormatPrototype(
                "libcdirectory_open_wide", ["void"], export="LIBCDIRECTORY_EXTERN"
            )
            + "#endif\n"
        )
        cases = [
            ([], "", "dh $@ --buildsystem=autoconf --with=autoreconf\n"),
            (["python_bindings"], "", "--with=autoreconf,python3"),
            (["tools"], wide_character_function, "dh_strip -plibcdirectory-tools"),
        ]
        for features, functions, expected_rules in cases:
            project_config = self._CreateProjectConfig("libcdirectory")
            project_config.project_features = features
            project_config.deploy_to_nuget = False

            with self.assertLogs(level="WARNING") as log_context:
                contents = self._GenerateProject(
                    project_config,
                    {
                        "Makefile.am": "SUBDIRS = \\\n\tlibcdirectory\n",
                        "include/libcdirectory.h.in": (
                            self._FormatSection("Support functions") + functions
                        ),
                    },
                )

            self.assertIn(
                "WARNING:root:Skipping: libcdirectory.nuspec", log_context.output
            )
            self.assertNotIn("libcdirectory.nuspec", contents)
            self.assertIn(expected_rules, contents["dpkg/rules"])

            has_python = "python_bindings" in features
            has_tools = "tools" in features
            self.assertEqual("--enable-python" in contents["dpkg/rules"], has_python)
            self.assertEqual("-tools" in contents["dpkg/rules"], has_tools)
            self.assertEqual("_build.py" in contents, has_python)
            self.assertEqual(
                "dpkg/libcdirectory-python3.install" in contents, has_python
            )
            self.assertEqual("dpkg/libcdirectory-tools.install" in contents, has_tools)
            self.assertIn("dpkg/libcdirectory.install", contents)
            self.assertIn("/tests/TestFile", contents[".gitignore"])
            self.assertEqual(
                "--enable-wide-character-type"
                in contents[".github/workflows/build_windows.yml"],
                bool(functions),
            )

    def testGenerateWithoutIncludeHeader(self):
        """Tests Generate on a library without include header and Makefile.am."""
        project_config = self._CreateProjectConfig("libsample")

        contents = self._GenerateProject(
            project_config, {"Makefile.am": "SUBDIRS = \\\n\tlibsample\n"}
        )

        self.assertNotIn("dpkg/control", contents)
        self.assertNotIn("libsample.spec.in", contents)
        self.assertIn("configure.ac", contents)

    def testGetDpkgPackageDependenciesLexAndYacc(self):
        """Tests the dpkg packaging dependencies of the lex and yacc tools."""
        data_directory = self._GetDataDirectory()
        generator = config.ConfigurationFileGenerator(
            os.path.dirname(data_directory),
            data_directory,
            os.path.join(data_directory, "source", "config"),
        )

        dependencies = generator._GetDpkgPackageDependencies(
            {"tools_build_dependencies": ["lex", "yacc"]}
        )
        self.assertEqual(dependencies.split().count("flex"), 1)
        self.assertEqual(dependencies.split().count("byacc"), 1)

        dependencies = generator._GetDpkgPackageDependencies({})
        self.assertNotIn("flex", dependencies.split())
        self.assertNotIn("byacc", dependencies.split())

    def testGenerateDpkgSkipsDirectories(self):
        """Tests that a directory of the dpkg source templates is skipped."""
        project_config = self._CreateProjectConfig("libsample")

        with tempfile.TemporaryDirectory() as temp_dir:
            templates_path = self._CopyTemplates("config", temp_dir)
            os.makedirs(os.path.join(templates_path, "dpkg", "source", "directory"))
            proj_root = os.path.join(temp_dir, "libsample")
            os.makedirs(os.path.join(proj_root, "dpkg", "source"))

            generator = config.ConfigurationFileGenerator(
                temp_dir, self._GetDataDirectory(), templates_path
            )
            template_mappings = generator._GetTemplateMappings(project_config)
            with self._ChangeDirectory(proj_root):
                generator._GenerateDpkg(project_config, template_mappings, None, "dpkg")

            names = sorted(os.listdir(os.path.join(proj_root, "dpkg", "source")))

        self.assertEqual(names, ["format", "local-options"])
        self.assertNotIn("library_name", template_mappings)


if __name__ == "__main__":
    unittest.main()
