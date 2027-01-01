"""Tests for the source file generator for common source files."""

import os
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import output_writers
from yaldevtools.source_generators import common

from tests import test_lib


class CommonSourceFileGeneratorTest(test_lib.BaseTestCase):
    """Common source files generator tests."""

    def _CreateProjectConfig(self):
        """Creates a ProjectConfiguration for common source files generation.

        Returns:
          ProjectConfiguration: project configuration.
        """
        project_config = configuration.ProjectConfiguration()
        project_config.project_name = "libsample"
        project_config.project_year_of_creation = 2015
        project_config.project_authors = ["Author <a@example.com>"]
        project_config.python_module_authors = project_config.project_authors
        project_config.python_module_name = "pysample"
        project_config.python_module_year_of_creation = 2015
        project_config.tools_authors = project_config.project_authors
        project_config.tools_directory = "sampletools"
        project_config.tools_description = "Sample tools"
        project_config.tests_authors = project_config.project_authors
        project_config.library_name = "libsample"
        project_config.library_name_suffix = "sample"
        project_config.library_description = "Sample library"
        return project_config

    def testInitialize(self):
        """Tests the __init__ function."""
        data_directory = self._GetDataDirectory()
        projects_directory = os.path.dirname(os.path.dirname(data_directory))
        template_directory = os.path.join(data_directory, "source", "common")

        generator = common.CommonSourceFileGenerator(
            projects_directory, data_directory, template_directory
        )
        self.assertIsNotNone(generator)

    def testGenerate(self):
        """Tests the Generate function."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "common")

        project_config = self._CreateProjectConfig()

        with tempfile.TemporaryDirectory() as temp_dir:
            os.makedirs(os.path.join(temp_dir, "common"))
            generator = common.CommonSourceFileGenerator(
                temp_dir, data_directory, template_directory
            )
            writer = output_writers.FileWriter(temp_dir)

            with self._ChangeDirectory(temp_dir):
                generator.Generate(project_config, writer)

            generated = os.listdir(os.path.join(temp_dir, "common"))
            self.assertIn("common.h", generated)
            self.assertIn("memory.h", generated)

    def testGenerateSkipsDirectories(self):
        """Tests that Generate only uses the files of the templates directory."""
        project_config = self._CreateProjectConfig()

        with tempfile.TemporaryDirectory() as temp_dir:
            templates = os.path.join(temp_dir, "templates")
            os.makedirs(os.path.join(templates, "directory"))
            os.makedirs(os.path.join(temp_dir, "common"))
            self._CreateFile(templates, "sample.h", "${library_name}\n")

            generator = common.CommonSourceFileGenerator(
                temp_dir, self._GetDataDirectory(), templates
            )
            with self._ChangeDirectory(temp_dir):
                generator.Generate(project_config, None)

            common_directory = os.path.join(temp_dir, "common")
            self.assertEqual(os.listdir(common_directory), ["sample.h"])
            self.assertEqual(
                self._ReadFile(os.path.join(common_directory, "sample.h")),
                "libsample\n",
            )


if __name__ == "__main__":
    unittest.main()
