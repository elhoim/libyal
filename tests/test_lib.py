"""Shared test case."""

import contextlib
import os
import shutil
import unittest


class BaseTestCase(unittest.TestCase):
    """The base test case."""

    _TEST_DATA_PATH = os.path.join(os.getcwd(), "test_data")

    # Show full diff results, part of TestCase so does not follow our naming
    # conventions.
    maxDiff = None

    @contextlib.contextmanager
    def _ChangeDirectory(self, path):
        """Temporarily changes the current working directory.

        Args:
          path (str): directory path to switch to.

        Yields:
          None: control returns to the caller while in path.
        """
        previous_directory = os.getcwd()
        os.chdir(path)
        try:
            yield
        finally:
            os.chdir(previous_directory)

    def _CopyTemplates(self, category, directory):
        """Copies the templates of a category, so that a test can change them.

        Args:
          category (str): name of the template category, such as "config".
          directory (str): path of the directory to copy the templates into.

        Returns:
          str: path of the copy of the templates directory.
        """
        path = os.path.join(directory, "templates")
        shutil.copytree(
            os.path.join(self._GetDataDirectory(), "source", category), path
        )
        return path

    def _CreateFile(self, directory, path, data=""):
        """Creates a file, including its parent directories.

        Args:
          directory (str): path of the directory to create the file in.
          path (str): path of the file relative to the directory, with "/" as
              path segment separator.
          data (Optional[str]): content of the file.

        Returns:
          str: path of the created file.
        """
        full_path = os.path.join(directory, *path.split("/"))
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf8") as file_object:
            file_object.write(data)

        return full_path

    def _FormatPrototype(self, name, arguments, export=None):
        """Formats a C function prototype as found in a libyal header file.

        Args:
          name (str): function name.
          arguments (list[str]): function arguments.
          export (Optional[str]): export macro, such as "LIBSAMPLE_EXTERN".

        Returns:
          str: function prototype.
        """
        export_line = f"{export:s} \\\n" if export else ""
        arguments_string = ",\n".join([f"     {argument:s}" for argument in arguments])
        return f"{export_line:s}int {name:s}(\n{arguments_string:s} );\n\n"

    def _FormatSection(self, name, prototypes=()):
        """Formats a section of a library include header file.

        Args:
          name (str): name of the section, such as "Support functions".
          prototypes (Optional[list[tuple[str, list[str]]]]): function names and
              arguments.

        Returns:
          str: section.
        """
        separator = "-" * 73
        lines = [f"/* {separator:s}\n * {name:s}\n * {separator:s} */\n\n"]
        for function_name, arguments in prototypes:
            library_name, _, _ = function_name.partition("_")
            lines.append(
                self._FormatPrototype(
                    function_name,
                    arguments,
                    export=f"{library_name.upper():s}_EXTERN",
                )
            )

        return "".join(lines)

    def _GetDataDirectory(self):
        """Retrieves the path of the repository data directory.

        Returns:
          str: path of the data directory.
        """
        repository_directory = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        return os.path.join(repository_directory, "data")

    def _GetTestFilePath(self, path_segments):
        """Retrieves the path of a test file in the test data directory.

        Args:
          path_segments (list[str]): path segments inside the test data directory.

        Returns:
          str: path of the test file.
        """
        # Note that we need to pass the individual path segments to os.path.join
        # and not a list.
        return os.path.join(self._TEST_DATA_PATH, *path_segments)

    def _ReadFile(self, path):
        """Reads a text file.

        Args:
          path (str): path of the file.

        Returns:
          str: content of the file.
        """
        with open(path, "r", encoding="utf8") as file_object:
            return file_object.read()

    def _SkipIfPathNotExists(self, path):
        """Skips the test if the path does not exist.

        Args:
          path (str): path of a test file.

        Raises:
          SkipTest: if the path does not exist and the test should be skipped.
        """
        if not os.path.exists(path):
            filename = os.path.basename(path)
            raise unittest.SkipTest(f"missing test file: {filename:s}")
