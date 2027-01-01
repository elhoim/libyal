"""Tests for the source file generator for Python module source files."""

import logging
import os
import re
import tempfile
import unittest

from yaldevtools import configuration
from yaldevtools import definitions
from yaldevtools import output_writers
from yaldevtools import source_code
from yaldevtools import source_file
from yaldevtools.source_generators import python_module

from tests import test_lib

_SECTION_SEP = "/* " + "-" * 73
_SECTION_END = " * " + "-" * 73 + " */"

_INCLUDE_HEADER = f"""{_SECTION_SEP:s}
 * Support functions
{_SECTION_END:s}

LIBSAMPLE_EXTERN \\
const char *libsample_get_version(
     void );

LIBSAMPLE_EXTERN \\
int libsample_check_file_signature(
     const char *filename,
     libsample_error_t **error );

{_SECTION_SEP:s}
 * File functions
{_SECTION_END:s}

LIBSAMPLE_EXTERN \\
int libsample_file_initialize(
     libsample_file_t **file,
     libsample_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_free(
     libsample_file_t **file,
     libsample_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_open(
     libsample_file_t *file,
     const char *filename,
     int access_flags,
     libsample_error_t **error );

{_SECTION_SEP:s}
 * Item functions
{_SECTION_END:s}

LIBSAMPLE_EXTERN \\
int libsample_item_free(
     libsample_item_t **item,
     libsample_error_t **error );
"""

_FILE_HEADER = """LIBSAMPLE_EXTERN \\
int libsample_file_initialize(
     libsample_file_t **file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_free(
     libsample_file_t **file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_signal_abort(
     libsample_file_t *file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_open(
     libsample_file_t *file,
     const char *filename,
     int access_flags,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_open_file_io_handle(
     libsample_file_t *file,
     libbfio_handle_t *file_io_handle,
     int access_flags,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_close(
     libsample_file_t *file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_is_corrupted(
     libsample_file_t *file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_ascii_codepage(
     libsample_file_t *file,
     int *ascii_codepage,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_set_ascii_codepage(
     libsample_file_t *file,
     int ascii_codepage,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_set_parent_file(
     libsample_file_t *file,
     libsample_file_t *parent_file,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_set_utf8_password(
     libsample_file_t *file,
     const uint8_t *utf8_string,
     size_t utf8_string_length,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
ssize_t libsample_file_read_buffer(
     libsample_file_t *file,
     void *buffer,
     size_t buffer_size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
ssize_t libsample_file_read_buffer_at_offset(
     libsample_file_t *file,
     void *buffer,
     size_t buffer_size,
     off64_t offset,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
off64_t libsample_file_seek_offset(
     libsample_file_t *file,
     off64_t offset,
     int whence,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_size(
     libsample_file_t *file,
     size64_t *size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_creation_time(
     libsample_file_t *file,
     uint64_t *filetime,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_utf8_name(
     libsample_file_t *file,
     uint8_t *utf8_string,
     size_t utf8_string_size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_number_of_items(
     libsample_file_t *file,
     int *number_of_items,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_item_by_index(
     libsample_file_t *file,
     int item_index,
     libsample_item_t **item,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_item_by_utf8_name(
     libsample_file_t *file,
     const uint8_t *utf8_string,
     size_t utf8_string_length,
     libsample_item_t **item,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_guid(
     libsample_file_t *file,
     uint8_t *guid_data,
     size_t guid_data_size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_data(
     libsample_file_t *file,
     uint8_t *data,
     size_t data_size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_offset(
     libsample_file_t *file,
     off64_t *offset,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_file_get_count(
     libsample_file_t *file,
     uint32_t *count,
     libcerror_error_t **error );
"""

_ITEM_HEADER = """LIBSAMPLE_EXTERN \\
int libsample_item_free(
     libsample_item_t **item,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_data_as_boolean(
     libsample_item_t *item,
     uint8_t *value_boolean,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_data_as_32bit_integer(
     libsample_item_t *item,
     uint32_t *value_32bit,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_data_as_filetime(
     libsample_item_t *item,
     uint64_t *filetime,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_data_as_floating_point(
     libsample_item_t *item,
     double *value_floating_point,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_data_as_utf8_string(
     libsample_item_t *item,
     uint8_t *utf8_string,
     size_t utf8_string_size,
     libcerror_error_t **error );

LIBSAMPLE_EXTERN \\
int libsample_item_get_utf8_label(
     libsample_item_t *item,
     uint8_t *utf8_string,
     size_t utf8_string_size,
     libcerror_error_t **error );
"""


class PythonModuleSourceFileGeneratorTest(test_lib.BaseTestCase):
    """Python module source file generator tests."""

    # pylint: disable=protected-access

    def _CreateProjectConfig(self, has_python=True):
        """Creates a ProjectConfiguration for Python module generation."""
        project_config = configuration.ProjectConfiguration()
        project_config.project_name = "libsample"
        project_config.project_data_format = "Sample"
        project_config.project_year_of_creation = 2015
        project_config.project_authors = ["Author <a@example.com>"]
        project_config.project_features = ["python_bindings"] if has_python else []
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

    def testHelpers(self):
        """Tests _GetSequenceName, _GetSequenceType, and _CopyFunctionToOutputFile."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "pyyal")
        generator = python_module.PythonModuleSourceFileGenerator(
            os.path.dirname(data_directory), data_directory, template_directory
        )

        self.assertEqual(generator._GetSequenceName("key"), "keys")
        self.assertEqual(generator._GetSequenceName("entry"), "entries")
        self.assertEqual(generator._GetSequenceName("branch"), "branches")
        self.assertEqual(generator._GetSequenceName("item"), "items")

        proto = source_code.PythonTypeObjectFunctionPrototype(
            "pysample", "file", "get_item_by_index"
        )
        proto.function_type = definitions.FUNCTION_TYPE_GET_BY_INDEX
        proto.arguments = ["item_index"]
        proto.data_type = definitions.DATA_TYPE_OBJECT
        proto.object_type = "item"
        self.assertEqual(generator._GetSequenceType(proto), ("item", True))

        proto.data_type = definitions.DATA_TYPE_STRING
        self.assertEqual(generator._GetSequenceType(proto), ("item", False))

        proto.data_type = definitions.DATA_TYPE_UINT32
        self.assertEqual(generator._GetSequenceType(proto), (None, None))

        proto.function_type = definitions.FUNCTION_TYPE_CLOSE
        self.assertEqual(generator._GetSequenceType(proto), (None, None))

        proto.arguments = []
        self.assertEqual(generator._GetSequenceType(proto), (None, None))

        with tempfile.TemporaryDirectory() as temp_dir:
            out_path = os.path.join(temp_dir, "out.c")
            lines = [
                "/* Comment\n",
                " * line 2\n",
                " */\n",
                "int my_func( void )\n",
                "{\n",
                "\treturn( 1 );\n",
                "}\n",
                "\n",
            ]
            self.assertTrue(
                generator._CopyFunctionToOutputFile(lines, "int my_func", out_path)
            )
            self.assertFalse(
                generator._CopyFunctionToOutputFile(lines, "int missing", out_path)
            )

    def testGenerateDisabledAndFull(self):
        """Tests Generate when disabled and on a complete mock project."""
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "pyyal")

        with tempfile.TemporaryDirectory() as temp_dir:
            generator = python_module.PythonModuleSourceFileGenerator(
                temp_dir, data_directory, template_directory
            )
            writer = output_writers.FileWriter(temp_dir)
            generator.Generate(self._CreateProjectConfig(has_python=False), writer)

            proj_root = os.path.join(temp_dir, "libsample")
            inc_sub = os.path.join(proj_root, "include", "libsample")
            lib_sub = os.path.join(proj_root, "libsample")
            py_sub = os.path.join(proj_root, "pysample")
            os.makedirs(inc_sub)
            os.makedirs(lib_sub)
            os.makedirs(py_sub)

            with open(
                os.path.join(proj_root, "include", "libsample.h.in"),
                "w",
                encoding="utf8",
            ) as fh:
                fh.write(_INCLUDE_HEADER)
            with open(
                os.path.join(inc_sub, "definitions.h.in"), "w", encoding="utf8"
            ) as fh:
                fh.write(
                    "enum LIBSAMPLE_ITEM_TYPES\n{\n"
                    "\tLIBSAMPLE_ITEM_TYPE_UNDEFINED = 0,\n"
                    "\tLIBSAMPLE_ITEM_TYPE_RECORD = 1\n};\n"
                )
            with open(
                os.path.join(lib_sub, "libsample_file.h"), "w", encoding="utf8"
            ) as fh:
                fh.write(_FILE_HEADER)
            with open(
                os.path.join(lib_sub, "libsample_item.h"), "w", encoding="utf8"
            ) as fh:
                fh.write(_ITEM_HEADER)

            for pre_existing in (
                "pysample_libsample.h",
                "pysample_file_object_io_handle.c",
                "pysample_python.h",
            ):
                with open(
                    os.path.join(py_sub, pre_existing), "w", encoding="utf8"
                ) as fh:
                    fh.write("")

            with self._ChangeDirectory(proj_root):
                generator.Generate(self._CreateProjectConfig(has_python=True), writer)

            for expected in (
                "pysample.h",
                "pysample.c",
                "pysample_file.h",
                "pysample_file.c",
                "pysample_item.h",
                "pysample_item.c",
                "pysample_items.h",
                "pysample_items.c",
            ):
                self.assertTrue(
                    os.path.exists(os.path.join(py_sub, expected)),
                    f"Missing generated python module file: {expected:s}",
                )


class _RecordingPythonModuleSourceFileGenerator(
    python_module.PythonModuleSourceFileGenerator
):
    """Python module generator that records the constant names it generates."""

    def __init__(self, projects_directory, data_directory, templates_path):
        """Initializes a recording Python module generator.

        Args:
          projects_directory (str): path of the projects directory.
          data_directory (str): path of the data directory.
          templates_path (str): path of the directory containing the template files.
        """
        super().__init__(projects_directory, data_directory, templates_path)
        self.recorded_constant_names = []

    def _GenerateSectionsFromOperationsFile(
        self,
        operations_file_name,
        main_operation_name,
        project_configuration,
        template_configuration,
        output_file_path,
    ):
        """Records the constant names and generates the sections.

        Args:
          operations_file_name (str): name of the operations file.
          main_operation_name (str): name of the main operation.
          project_configuration (ProjectConfiguration): project configuration.
          template_configuration (dict[str, str]): template mappings, where the key
              maps to the name of a template variable.
          output_file_path (str): path of the output file.
        """
        if "constant_names" in template_configuration:
            self.recorded_constant_names.append(
                list(template_configuration["constant_names"])
            )

        super()._GenerateSectionsFromOperationsFile(
            operations_file_name,
            main_operation_name,
            project_configuration,
            template_configuration,
            output_file_path,
        )


class _DefinitionsPythonModuleSourceFileGenerator(
    python_module.PythonModuleSourceFileGenerator
):
    """Python module generator with given enumeration declarations.

    It records the definitions and module types, instead of generating the
    definitions and module files.
    """

    def __init__(self, projects_directory, data_directory, templates_path):
        """Initializes a Python module generator.

        Args:
          projects_directory (str): path of the projects directory.
          data_directory (str): path of the data directory.
          templates_path (str): path of the directory containing the template files.
        """
        super().__init__(projects_directory, data_directory, templates_path)
        self.enum_names = []
        self.header_definitions = []
        self.module_definition_types = None
        self.module_types = None
        self.source_definitions = []

    def _GetDefinitionsIncludeHeaderFile(self, project_configuration):
        """Retrieves a definitions include header file with the enum names.

        Args:
          project_configuration (ProjectConfiguration): project configuration.

        Returns:
          DefinitionsIncludeHeaderFile: definitions include header file.
        """
        definitions_include_header_file = source_file.DefinitionsIncludeHeaderFile(
            "definitions.h.in"
        )
        definitions_include_header_file.enum_declarations = [
            source_code.EnumDeclaration(name) for name in self.enum_names
        ]
        return definitions_include_header_file

    def _GenerateDefinitionsSourceFile(
        self,
        project_configuration,
        template_mappings,
        definitions_name,
        enum_declaration,
        output_writer,
    ):
        """Records the name of the definitions source file.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          template_mappings (dict[str, str]): template mappings, where the key
              maps to the name of a template variable.
          definitions_name (str): name of definitions.
          enum_declaration (EnumDeclaration): enumeration type declaration.
          output_writer (OutputWriter): output writer.
        """
        self.source_definitions.append(definitions_name)

    def _GenerateDefinitionsHeaderFile(
        self,
        project_configuration,
        template_mappings,
        definitions_name,
        enum_declaration,
        output_writer,
    ):
        """Records the name of the definitions header file.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          template_mappings (dict[str, str]): template mappings, where the key
              maps to the name of a template variable.
          definitions_name (str): name of definitions.
          enum_declaration (EnumDeclaration): enumeration type declaration.
          output_writer (OutputWriter): output writer.
        """
        self.header_definitions.append(definitions_name)

    def _GenerateModuleHeaderFile(
        self,
        project_configuration,
        template_mappings,
        include_header_file,
        output_writer,
    ):
        """Does not generate the module header file.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          template_mappings (dict[str, str]): template mappings, where the key
              maps to the name of a template variable.
          include_header_file (LibraryIncludeHeaderFile): library include header
              file.
          output_writer (OutputWriter): output writer.
        """

    def _GenerateModuleSourceFile(
        self,
        project_configuration,
        template_mappings,
        include_header_file,
        python_module_types,
        definition_types,
        output_writer,
    ):
        """Records the module types and definition types.

        Args:
          project_configuration (ProjectConfiguration): project configuration.
          template_mappings (dict[str, str]): template mappings, where the key
              maps to the name of a template variable.
          include_header_file (LibraryIncludeHeaderFile): library include header
              file.
          python_module_types (list[str]): names of the Python module types.
          definition_types (list[str]): names of the definition types.
          output_writer (OutputWriter): output writer.
        """
        self.module_types = list(python_module_types)
        self.module_definition_types = list(definition_types)


class PythonModuleTypeObjectTest(test_lib.BaseTestCase):
    """Tests for the Python type objects of the Python module generator."""

    # pylint: disable=protected-access

    def _CreateFunctionPrototype(self, type_function, arguments, self_argument=None):
        """Creates a C function prototype of the libsample item type.

        Args:
          type_function (str): type function.
          arguments (list[str]): arguments between self and error.
          self_argument (Optional[str]): first argument.

        Returns:
          FunctionPrototype: function prototype.
        """
        function_prototype = source_code.FunctionPrototype(
            f"libsample_item_{type_function:s}", "int"
        )
        for argument in (
            [self_argument or "libsample_item_t *item"]
            + arguments
            + ["libcerror_error_t **error"]
        ):
            function_prototype.AddArgumentString(argument)

        return function_prototype

    def _CreateGenerator(self, projects_directory, generator_class=None):
        """Creates a Python module source file generator.

        Args:
          projects_directory (str): path of the projects directory.
          generator_class (Optional[type]): class of the generator.

        Returns:
          PythonModuleSourceFileGenerator: generator.
        """
        data_directory = self._GetDataDirectory()
        template_directory = os.path.join(data_directory, "source", "pyyal")
        generator_class = (
            generator_class or python_module.PythonModuleSourceFileGenerator
        )
        return generator_class(projects_directory, data_directory, template_directory)

    def _CreateProjectConfig(self, library_name="libsample"):
        """Creates a project configuration with Python bindings.

        Args:
          library_name (Optional[str]): name of the library.

        Returns:
          ProjectConfiguration: project configuration.
        """
        project_config = configuration.ProjectConfiguration()
        project_config.project_name = library_name
        project_config.project_year_of_creation = 2015
        project_config.project_authors = ["Author <a@example.com>"]
        project_config.project_features = ["python_bindings"]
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

    def _GenerateTypeFiles(
        self,
        library_name,
        type_name,
        functions,
        existing_source=None,
        has_pseudo_sub_types=False,
        is_pseudo_type=False,
        sources=None,
    ):
        """Generates the Python type object source and header files.

        Args:
          library_name (str): name of the library.
          type_name (str): name of the type.
          functions (list[tuple[str, list[str]]]): type functions and their
              arguments between self and error.
          existing_source (Optional[str]): content of an existing source file.
          has_pseudo_sub_types (Optional[bool]): True if type has pseudo sub types.
          is_pseudo_type (Optional[bool]): True if type is a pseudo type.
          sources (Optional[str]): content of the library source file of the type.

        Returns:
          tuple: containing:

            str: content of the source file.
            str: content of the header file.
            str: logged messages.
        """
        project_config = self._CreateProjectConfig(library_name)
        python_module_name = project_config.python_module_name
        self_type_name = "item" if is_pseudo_type else type_name

        prototypes = []
        for type_function, arguments in functions:
            indirection = "**" if type_function in ("free", "initialize") else "*"
            prototypes.append(
                self._FormatPrototype(
                    f"{library_name:s}_{type_name:s}_{type_function:s}",
                    [
                        f"{library_name:s}_{self_type_name:s}_t {indirection:s}"
                        f"{type_name:s}"
                    ]
                    + arguments
                    + ["libcerror_error_t **error"],
                    export=f"{library_name.upper():s}_EXTERN",
                )
            )

        with tempfile.TemporaryDirectory() as temp_directory:
            project_directory = os.path.join(temp_directory, library_name)
            base_path = f"{library_name:s}/{library_name:s}_{type_name:s}"
            self._CreateFile(project_directory, f"{base_path:s}.h", "".join(prototypes))
            if sources:
                self._CreateFile(project_directory, f"{base_path:s}.c", sources)

            os.makedirs(os.path.join(project_directory, python_module_name))
            output_path = os.path.join(
                project_directory,
                python_module_name,
                f"{python_module_name:s}_{type_name:s}",
            )
            if existing_source:
                with open(f"{output_path:s}.c", "w", encoding="utf8") as file_object:
                    file_object.write(existing_source)

            generator = self._CreateGenerator(temp_directory)
            template_mappings = generator._GetTemplateMappings(project_config)
            template_mappings["guid_byte_order"] = "LITTLE"
            generator._SetTypeNameInTemplateMappings(template_mappings, type_name)

            with self.assertLogs(level="INFO") as log_context:
                logging.info("start")
                python_function_prototypes = (
                    generator._GetPythonTypeObjectFunctionPrototypes(
                        project_config, type_name, is_pseudo_type=is_pseudo_type
                    )
                )
                with self._ChangeDirectory(project_directory):
                    generator._GenerateTypeSourceFile(
                        project_config,
                        template_mappings,
                        type_name,
                        python_function_prototypes,
                        None,
                        has_pseudo_sub_types=has_pseudo_sub_types,
                        is_pseudo_type=is_pseudo_type,
                    )
                    generator._GenerateTypeHeaderFile(
                        project_config,
                        template_mappings,
                        type_name,
                        python_function_prototypes,
                        None,
                        has_pseudo_sub_types=has_pseudo_sub_types,
                        is_pseudo_type=is_pseudo_type,
                    )

            source = self._ReadFile(f"{output_path:s}.c")
            header = self._ReadFile(f"{output_path:s}.h")

        return source, header, "\n".join(log_context.output)

    def testGetPythonTypeObjectFunctionPrototype(self):
        """Tests the _GetPythonTypeObjectFunctionPrototype function."""
        size_cases = [
            ("data", "uint8_t *data", "size_t data_size", "binary_data"),
            ("guid", "uint8_t *guid_data", "size_t guid_data_size", "guid"),
            ("name", "uint8_t *utf8_string", "size_t utf8_string_size", "string"),
            ("uuid", "uint8_t *uuid_data", "size_t uuid_data_size", "uuid"),
            ("path", "char *string", "size_t string_size", "narrow_string"),
        ]
        value_cases = [
            ("uint64_t *filetime", "filetime"),
            ("uint64_t *floatingtime", "floatingtime"),
            ("uint32_t *fat_date_time", "fat_date_time"),
            ("uint32_t *hfs_time", "hfs_time"),
            ("uint32_t *posix_time", "posix_time"),
            ("double *value", "double"),
            ("float *value", "float"),
            ("int *value", "int"),
            ("int32_t *value", "int32"),
            ("off64_t *value", "off64"),
            ("size32_t *value", "size32"),
            ("size64_t *value", "size64"),
            ("uint8_t *value", "uint8"),
            ("uint16_t *value", "uint16"),
            ("uint32_t *value", "uint32"),
            ("uint64_t *value", "uint64"),
        ]
        project_config = self._CreateProjectConfig()
        generator = self._CreateGenerator("")

        def GetPrototype(type_function, arguments, self_argument=None):
            function_prototype = self._CreateFunctionPrototype(
                type_function, arguments, self_argument=self_argument
            )
            return generator._GetPythonTypeObjectFunctionPrototype(
                project_config, "item", type_function, function_prototype
            )

        for name, value_argument, size_argument, data_type in size_cases:
            prototype = GetPrototype(f"get_{name:s}", [value_argument, size_argument])
            self.assertEqual(prototype.function_type, "get", name)
            self.assertEqual(prototype.data_type, data_type, name)
            self.assertEqual(prototype.arguments, [], name)

        for value_argument, data_type in value_cases:
            prototype = GetPrototype("get_value", [value_argument])
            self.assertEqual(prototype.data_type, data_type, value_argument)

        # Functions of which the type follows from the function name.
        prototype = GetPrototype("copy_identifier", [])
        self.assertEqual(
            (prototype.function_type, prototype.data_type), ("copy", "binary_data")
        )

        cases = [
            ("close", [], "close", "close", "none", []),
            ("initialize", [], "initialize", "initialize", "none", []),
            ("free", [], "free", "free", "none", []),
            ("signal_abort", [], "signal_abort", "utility", "none", []),
            ("is_locked", [], "is_locked", "is", "boolean", []),
            ("open", ["int flags"], "open", "open", "none", ["filename", "mode='r'"]),
            (
                "open_file_io_handle",
                ["int flags"],
                "open_file_object",
                "open",
                "none",
                ["file_object", "mode='r'"],
            ),
            (
                "read_buffer",
                ["void *buffer"],
                "read_buffer",
                "read",
                "binary_data",
                ["size"],
            ),
            (
                "read_buffer_at_offset",
                ["void *buffer"],
                "read_buffer_at_offset",
                "read",
                "binary_data",
                ["size", "offset"],
            ),
            ("seek_offset", [], "seek_offset", "seek", "none", ["offset", "whence"]),
            (
                "set_ascii_codepage",
                [],
                "set_ascii_codepage",
                "set",
                "none",
                ["codepage"],
            ),
            ("set_parent_file", [], "set_parent", "set", "none", ["parent_file"]),
            ("set_key", [], "set_key", "set", "none", ["mode", "key"]),
            ("set_keys", [], "set_keys", "set", "none", ["mode", "key", "tweak_key"]),
            ("set_utf8_password", [], "set_password", "set", "none", ["password"]),
        ]
        for type_function, arguments, name, function_type, data_type, expected in cases:
            self_argument = None
            if type_function in ("free", "initialize"):
                self_argument = "libsample_item_t **item"

            prototype = GetPrototype(
                type_function, arguments, self_argument=self_argument
            )
            self.assertEqual(prototype.type_function, name, type_function)
            self.assertEqual(prototype.function_type, function_type, type_function)
            self.assertEqual(prototype.data_type, data_type, type_function)
            self.assertEqual(prototype.arguments, expected, type_function)

    def testGetPythonTypeObjectFunctionPrototypeWithArguments(self):
        """Tests _GetPythonTypeObjectFunctionPrototype on value arguments."""
        project_config = self._CreateProjectConfig()
        generator = self._CreateGenerator("")

        def GetPrototype(type_function, arguments):
            function_prototype = self._CreateFunctionPrototype(type_function, arguments)
            return generator._GetPythonTypeObjectFunctionPrototype(
                project_config, "item", type_function, function_prototype
            )

        cases = [
            (
                "copy_from_byte_stream",
                ["const uint8_t *byte_stream", "size_t byte_stream_size"],
                "copy_from",
                "binary_data",
                "byte_stream",
            ),
            (
                "copy_from_data",
                ["const uint8_t *data", "size_t data_size"],
                "copy_from",
                "binary_data",
                "data",
            ),
            (
                "set_data",
                ["uint8_t *data", "size_t data_size"],
                "set",
                "binary_data",
                "data",
            ),
            (
                "set_name",
                ["uint8_t *utf8_string", "size_t utf8_string_size"],
                "set",
                "string",
                "utf8_string",
            ),
            (
                "set_label",
                ["char *string", "size_t string_size"],
                "set",
                "narrow_string",
                "string",
            ),
        ]
        for type_function, arguments, function_type, data_type, argument in cases:
            prototype = GetPrototype(type_function, arguments)
            self.assertEqual(prototype.function_type, function_type, type_function)
            self.assertEqual(prototype.data_type, data_type, type_function)
            self.assertEqual(
                [name.lstrip("*") for name in prototype.arguments], [argument]
            )

        prototype = GetPrototype("set_owner", ["libsample_user_t *user", "int flags"])
        self.assertEqual(
            (prototype.data_type, prototype.object_type), ("object", "user")
        )

        prototype = GetPrototype("copy_to_utf8_string", ["uint8_t *utf8_string"])
        self.assertEqual(
            (
                prototype.type_function,
                prototype.function_type,
                prototype.data_type,
                prototype.value_description,
            ),
            ("get_string", "copy_to", "string", "string"),
        )

        prototype = GetPrototype("get_format_version", ["uint16_t *version"])
        self.assertEqual(
            (prototype.data_type, prototype.value_type), ("string", "uint16_t")
        )

        prototype = GetPrototype(
            "get_child_by_identifier",
            ["uint32_t identifier", "libsample_node_t **node"],
        )
        self.assertEqual(
            (
                prototype.function_type,
                prototype.data_type,
                prototype.object_type,
                prototype.arguments,
            ),
            ("get_by_identifier", "object", "node", ["identifier"]),
        )

        for suffix in ("name", "path"):
            prototype = GetPrototype(
                f"get_child_by_utf8_{suffix:s}",
                [
                    "const uint8_t *utf8_string",
                    "size_t utf8_string_length",
                    "libsample_node_t **node",
                ],
            )
            self.assertEqual(
                (prototype.function_type, prototype.object_type, prototype.arguments),
                (f"get_by_{suffix:s}", "node", [suffix]),
            )

        project_config_msiecf = self._CreateProjectConfig("libmsiecf")
        function_prototype = self._CreateFunctionPrototype(
            "get_cache_directory_name",
            ["int cache_directory_index"],
            self_argument="libmsiecf_item_t *item",
        )
        prototype = generator._GetPythonTypeObjectFunctionPrototype(
            project_config_msiecf,
            "item",
            "get_cache_directory_name",
            function_prototype,
        )
        self.assertEqual(
            (
                prototype.function_type,
                prototype.data_type,
                prototype.arguments,
            ),
            (
                "get_by_index",
                "narrow_string",
                ["cache_directory_index"],
            ),
        )

        function_prototype = self._CreateFunctionPrototype("get_size", ["int *value"])
        function_prototype.return_values = {"NULL", "1"}
        prototype = generator._GetPythonTypeObjectFunctionPrototype(
            project_config, "item", "get_size", function_prototype
        )
        self.assertEqual(prototype.return_values, {"None"})

    def testGetPythonTypeObjectFunctionPrototypeUnsupported(self):
        """Tests _GetPythonTypeObjectFunctionPrototype on unsupported functions."""
        project_config = self._CreateProjectConfig()
        generator = self._CreateGenerator("")

        single_argument = source_code.FunctionPrototype("libsample_item_x", "int")
        single_argument.AddArgumentString("libcerror_error_t **error")

        without_error = source_code.FunctionPrototype("libsample_item_x", "int")
        without_error.AddArgumentString("libsample_item_t *item")
        without_error.AddArgumentString("int value")

        cases = [
            single_argument,
            without_error,
            self._CreateFunctionPrototype("x", [], self_argument="int value"),
        ]
        for function_prototype in cases:
            with self.assertLogs(level="WARNING") as log_context:
                prototype = generator._GetPythonTypeObjectFunctionPrototype(
                    project_config, "item", "x", function_prototype
                )

            self.assertIsNone(prototype)
            self.assertIn("Unsupported function prototype", log_context.output[0])

        # Name and path arguments need to be an UTF-8 string and its length.
        for arguments in (
            ["const char *name", "size_t utf8_string_length"],
            ["const uint8_t *utf8_string", "int length"],
        ):
            function_prototype = self._CreateFunctionPrototype(
                "get_child_by_utf8_name", arguments
            )
            with self.assertLogs(level="WARNING"):
                prototype = generator._GetPythonTypeObjectFunctionPrototype(
                    project_config,
                    "item",
                    "get_child_by_utf8_name",
                    function_prototype,
                )

            self.assertIsNone(prototype)

        for type_function in (
            "copy_to_utf16_string",
            "copy_to_utf32_string",
            "get_string_size",
        ):
            prototype = generator._GetPythonTypeObjectFunctionPrototype(
                project_config,
                "item",
                type_function,
                self._CreateFunctionPrototype(type_function, ["int *value"]),
            )
            self.assertIsNone(prototype, type_function)

    def testGetPythonTypeObjectFunctionPrototypesFiltering(self):
        """Tests the functions that are skipped per library."""
        skipped = [
            "get_name_wide",
            "get_value_data_size",
            "get_utf8_name_size",
            "get_name_utf8_string_size",
            "get_utf16_name",
            "set_utf16_password",
            "get_child_by_utf16_name",
            "get_child_by_utf16_path",
            "get_name_utf16_string",
            "get_name_utf16_string_size",
            "get_offset_range",
            "get_number_of_unallocated_blocks",
            "get_unallocated_block",
            "write_buffer",
            "do_something",
            "copy_to_utf16_string",
        ]
        # Library name and the additional functions that are skipped and kept.
        cases = [
            ("libsample", ["get_flags"], ["get_type", "get_version", "get_value_x"]),
            ("libfwnt", [], ["get_flags"]),
            ("libpff", ["get_type", "get_flags"], []),
            ("libolecf", ["get_type", "get_value_x"], ["get_value_type"]),
            ("libevtx", ["get_version"], []),
            ("libewf", [], []),
        ]
        for library_name, library_skipped, library_kept in cases:
            # Writing is only supported for libewf, but has no Python equivalent yet.
            unsupported = ["copy_to_utf16_string", "do_something"]
            if library_name == "libewf":
                unsupported.append("write_buffer")

            header = "".join(
                [
                    self._FormatPrototype(
                        f"{library_name:s}_item_{type_function:s}",
                        [
                            f"{library_name:s}_item_t *item",
                            "uint32_t *value",
                            "libcerror_error_t **error",
                        ],
                        export=f"{library_name.upper():s}_EXTERN",
                    )
                    for type_function in skipped + library_skipped + library_kept
                ]
            )
            header += self._FormatPrototype(
                f"{library_name:s}_internal_function",
                ["int value", "libcerror_error_t **error"],
                export=f"{library_name.upper():s}_EXTERN",
            )
            header += self._FormatPrototype(
                f"{library_name:s}_item_not_exported", ["int value"]
            )

            with tempfile.TemporaryDirectory() as temp_directory:
                self._CreateFile(
                    temp_directory,
                    f"{library_name:s}/{library_name:s}/{library_name:s}_item.h",
                    header,
                )
                generator = self._CreateGenerator(temp_directory)
                with self.assertLogs(level="WARNING") as log_context:
                    prototypes = generator._GetPythonTypeObjectFunctionPrototypes(
                        self._CreateProjectConfig(library_name), "item"
                    )

            self.assertEqual(list(prototypes), library_kept, library_name)

            log_output = "\n".join(log_context.output)
            self.assertIn(
                "Skipping unsupported API function: "
                f"{library_name:s}_internal_function",
                log_output,
            )
            self.assertEqual(
                sorted(
                    re.findall(
                        r"Skipping unsupported type function: [a-z]+_item_(\w+)",
                        log_output,
                    )
                ),
                unsupported,
                library_name,
            )

        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(temp_directory)
            with self.assertLogs(level="WARNING"):
                prototypes = generator._GetPythonTypeObjectFunctionPrototypes(
                    self._CreateProjectConfig(), "item"
                )

            self.assertIsNone(prototypes)

    def testGenerateDefinitionsFiles(self):
        """Tests _GenerateDefinitionsSourceFile and _GenerateDefinitionsHeaderFile."""
        enum_declaration = source_code.EnumDeclaration("_ITEM_TYPES")
        for constant_name in (
            "LIBSAMPLE_ITEM_TYPE_UNDEFINED",
            "LIBSAMPLE_ITEM_TYPE_UNKNOWN",
            "LIBSAMPLE_ITEM_TYPE_RECORD",
            "LIBSAMPLE_OTHER_VALUE",
            "LIBSAMPLE_ITEM_TYPE_FOLDER",
        ):
            enum_declaration.constants[constant_name] = "0"

        project_config = self._CreateProjectConfig()

        with tempfile.TemporaryDirectory() as temp_directory:
            os.makedirs(os.path.join(temp_directory, "pysample"))
            generator = self._CreateGenerator(
                temp_directory,
                generator_class=_RecordingPythonModuleSourceFileGenerator,
            )
            template_mappings = generator._GetTemplateMappings(project_config)
            expected_mappings = dict(template_mappings)

            with self._ChangeDirectory(temp_directory):
                generator._GenerateDefinitionsSourceFile(
                    project_config,
                    template_mappings,
                    "item_types",
                    enum_declaration,
                    None,
                )
                generator._GenerateDefinitionsHeaderFile(
                    project_config,
                    template_mappings,
                    "item_types",
                    enum_declaration,
                    None,
                )

            names = sorted(os.listdir(os.path.join(temp_directory, "pysample")))
            header = self._ReadFile(
                os.path.join(temp_directory, "pysample", "pysample_item_types.h")
            )

        self.assertEqual(generator.recorded_constant_names, [["record", "folder"]])
        self.assertEqual(names, ["pysample_item_types.c", "pysample_item_types.h"])
        self.assertIn("pysample_item_types", header)
        self.assertEqual(template_mappings, expected_mappings)

    def testGenerateTypeFilesValueFunctions(self):
        """Tests the type object of a type with value and datetime getters."""
        functions = [
            ("initialize", []),
            ("free", []),
            (
                "copy_from_byte_stream",
                ["const uint8_t *byte_stream", "size_t byte_stream_size"],
            ),
            ("get_posix_time", ["uint32_t *posix_time"]),
            ("get_filetime", ["uint64_t *filetime"]),
            ("get_floating_time", ["uint64_t *floatingtime"]),
            ("get_fat_date_time", ["uint32_t *fat_date_time"]),
            ("get_identifier", ["uint8_t *uuid_data", "size_t uuid_data_size"]),
            ("get_number_of_recovered_records", ["int *number_of_records"]),
            (
                "get_recovered_record_by_index",
                ["int record_index", "libsample_record_t **record"],
            ),
            (
                "get_name_by_index",
                ["int name_index", "uint8_t *utf8_string", "size_t utf8_string_size"],
            ),
            ("get_format_version", ["uint16_t *version"]),
            ("get_root_node", ["libsample_node_t **node"]),
            ("set_key", ["const uint8_t *key"]),
            ("set_keys", ["const uint8_t *key"]),
            ("get_cache_directory", ["uint32_t *value"]),
            ("copy_link_identifier", ["uint8_t *data", "size_t data_size"]),
            ("copy_to_utf8_string", ["uint8_t *utf8_string", "size_t size"]),
            (
                "get_last_content_modification_and_access_time_of_the_record",
                ["uint64_t *filetime"],
            ),
        ]
        sources = (
            "/* Retrieves the version of the format (major and minor)\n"
            " * Returns 1 if successful or -1 on error\n"
            " */\n"
            "int libsample_file_get_format_version(\n"
        )

        source, header, _ = self._GenerateTypeFiles(
            "libsample", "file", functions, sources=sources
        )

        for expected in (
            "PyObject *pysample_file_get_link_identifier(",
            "PyObject *pysample_file_get_string(",
            '#include "pysample_datetime.h"',
            '#include "pysample_integer.h"',
            '#include "pysample_uuid.h"',
            '#include "pysample_node.h"',
            '#include "pysample_record.h"',
            '#include "pysample_records.h"',
            '#include "pysample_names.h"',
            "PyObject *pysample_file_get_number_of_recovered_records(",
            "PyObject *pysample_file_get_recovered_record_by_index(",
            "PyObject *pysample_file_get_format_version(",
            "PyObject *pysample_file_set_key(",
            "PyObject *pysample_file_set_keys(",
            '"copy_from_byte_stream(byte_stream)\\n"',
            '"get_posix_time() -> Datetime\\n"',
            '"get_posix_time_as_integer() -> Integer or None\\n"',
            "as a 32-bit integer containing a POSIX timestamp value.",
            "as a 32-bit integer containing a FAT date time value.",
            "as a 64-bit integer containing a FILETIME value.",
            "as a 64-bit integer containing a floatingtime value.",
            '{ "cache_directories",',
        ):
            self.assertIn(expected, source)

        # A type with initialize and without open uses the basic init and free.
        self.assertIn("int pysample_file_init(", source)
        self.assertIn("void pysample_file_free(", source)
        self.assertNotIn("_parent_object", source)
        self.assertIn("pysample_file_get_recovered_record_by_index(", header)

    def testGenerateTypeFilesWithParent(self):
        """Tests type objects that keep a reference to a parent object."""
        functions = [("initialize", []), ("free", [])]

        source, header, _ = self._GenerateTypeFiles(
            "libfwnt", "security_identifier", functions
        )

        self.assertIn("parent_object", source)
        self.assertIn("pyfwnt_security_identifier_new(", header)
        self.assertIn("parent_object", header)

        source, header, _ = self._GenerateTypeFiles(
            "libsample", "security_identifier", functions
        )

        self.assertNotIn("parent_object", source)
        self.assertNotIn("parent_object", header)

        source, header, _ = self._GenerateTypeFiles(
            "libsample", "item", functions, has_pseudo_sub_types=True
        )

        self.assertIn("PyTypeObject *type_object", header)
        self.assertIn("PyTypeObject *type_object", source)

    def testGenerateTypeFilesSubTypes(self):
        """Tests getters of sub types and the reuse of existing functions."""
        functions = [
            ("free", []),
            ("get_node_by_index", ["int node_index", "libsample_node_t **node"]),
            ("get_name", ["uint8_t *utf8_string", "size_t utf8_string_size"]),
            ("get_data_as_integer", ["uint64_t *value"]),
        ]
        existing_source = (
            "/* Retrieves the type object\n"
            " * custom\n"
            " */\n"
            "PyTypeObject *pysample_item_get_node_type_object(\n"
            "               void )\n"
            "{\n"
            "\treturn( &custom_type_object );\n"
            "}\n"
            "\n"
            "/* Retrieves the data as an integer\n"
            " * custom\n"
            " */\n"
            "PyObject *pysample_item_get_data_as_integer(\n"
            "           void )\n"
            "{\n"
            "\treturn( custom_integer );\n"
            "}\n"
            "\n"
        )

        source, _, _ = self._GenerateTypeFiles(
            "libsample",
            "item",
            functions,
            existing_source=existing_source,
            has_pseudo_sub_types=True,
        )

        self.assertIn("return( &custom_type_object );", source)
        self.assertIn("return( custom_integer );", source)
        self.assertEqual(
            source.count("PyTypeObject *pysample_item_get_node_type_object("), 1
        )

        source, _, _ = self._GenerateTypeFiles(
            "libsample", "item", functions, has_pseudo_sub_types=True
        )

        self.assertIn(
            "return( &pysample_node_type_object );",
            source,
        )

    def testGenerateTypeFilesReturningNone(self):
        """Tests getters of values that are not always available."""
        functions = [("get_size", ["uint32_t *size"])]
        sources = (
            "/* Retrieves the size\n"
            " * Returns 1 if successful, 0 if not available or -1 on error\n"
            " */\n"
            "int libsample_file_get_size(\n"
        )

        source, _, _ = self._GenerateTypeFiles(
            "libsample", "file", functions, sources=sources
        )

        self.assertIn('"get_size() -> Integer or None\\n"', source)
        self.assertIn("Retrieves the size.", source)

        source, _, _ = self._GenerateTypeFiles("libsample", "file", functions)

        self.assertNotIn('"get_size() -> Integer or None\\n"', source)

    def testGenerateTypeFilesPseudoType(self):
        """Tests the type object of a pseudo type."""
        functions = [("get_size", ["uint32_t *size"])]

        source, header, _ = self._GenerateTypeFiles(
            "libsample", "record", functions, is_pseudo_type=True
        )

        self.assertIn("pysample_record_get_size(", header)
        self.assertIn("pysample_item_type_object", source)
        self.assertNotIn("pysample_record_init(", source)

    def testGenerateTypeFilesMissingTemplates(self):
        """Tests that functions without a template are reported."""
        functions = [
            ("get_count_by_index", ["int count_index", "uint32_t *count"]),
            ("set_owner", ["libsample_user_t *user", "int flags"]),
        ]

        source, header, log_output = self._GenerateTypeFiles(
            "libsample", "file", functions
        )

        self.assertIn(
            "Unable to generate Python type object header for: "
            "file.get_count missing template",
            log_output,
        )
        self.assertNotIn("PyObject *pysample_file_get_count(", header)
        self.assertNotIn("PyObject *pysample_file_get_count(", source)
        self.assertIn(
            "Unable to generate Python type object source code for: file.set_owner "
            "missing template",
            log_output,
        )
        self.assertNotIn("PyObject *pysample_file_set_owner(", source)

    def testGenerateGUIDByteOrder(self):
        """Tests Generate with a big and a little-endian GUID."""
        for library_name, byte_order in (("libluksde", "BIG"), ("libbde", "LITTLE")):
            project_config = self._CreateProjectConfig(library_name)
            python_module_name = project_config.python_module_name

            with tempfile.TemporaryDirectory() as temp_directory:
                project_directory = os.path.join(temp_directory, library_name)
                guid_path = self._CreateFile(
                    project_directory,
                    f"{python_module_name:s}/{python_module_name:s}_guid.c",
                )
                self._CreateFile(
                    project_directory,
                    f"include/{library_name:s}.h.in",
                    self._FormatSection(
                        "Volume functions",
                        [
                            (
                                f"{library_name:s}_volume_free",
                                [f"{library_name:s}_volume_t **volume"],
                            )
                        ],
                    ),
                )
                generator = self._CreateGenerator(temp_directory)
                with self.assertLogs(level="WARNING") as log_context:
                    with self._ChangeDirectory(project_directory):
                        generator.Generate(project_config, None)

                content = self._ReadFile(guid_path)
                names = os.listdir(os.path.join(project_directory, python_module_name))

            self.assertIn(f"LIBFGUID_ENDIAN_{byte_order:s}", content)
            log_output = "\n".join(log_context.output)
            self.assertIn("Missing function prototypes for type: volume", log_output)
            self.assertIn("generation of Python definitions object", log_output)
            self.assertNotIn(f"{python_module_name:s}_volume.c", names)

    def testGenerateDefinitionTypes(self):
        """Tests which enumerations Generate creates definitions objects for."""
        with tempfile.TemporaryDirectory() as temp_directory:
            generator = self._CreateGenerator(
                temp_directory,
                generator_class=_DefinitionsPythonModuleSourceFileGenerator,
            )
            generator.enum_names = [
                "LIBSAMPLE_ACCESS_FLAGS",
                "LIBSAMPLE_ENDIAN",
                "LIBSAMPLE_ITEM_TYPES",
                "LIBOTHER_VALUE_TYPES",
                "LIBSAMPLE_FILE_TYPES",
            ]
            # Without include header only the definitions can be generated.
            with self.assertLogs(level="WARNING") as log_context:
                with self._ChangeDirectory(temp_directory):
                    generator.Generate(self._CreateProjectConfig(), None)

            self.assertEqual(os.listdir(temp_directory), [])

        self.assertEqual(len(log_context.output), 1)
        self.assertIn(
            "libsample.h.in skipping generation of Python type object",
            log_context.output[0],
        )
        expected_names = ["item_types", "file_types"]
        self.assertEqual(generator.source_definitions, expected_names)
        self.assertEqual(generator.header_definitions, expected_names)
        self.assertEqual(generator.module_definition_types, expected_names)
        self.assertEqual(generator.module_types, expected_names)

    def testGenerateSkipsOtherTemplates(self):
        """Tests that templates without the pyyal prefix are not used."""
        project_config = self._CreateProjectConfig()

        with tempfile.TemporaryDirectory() as temp_directory:
            templates_path = self._CopyTemplates("pyyal", temp_directory)
            # Without the prefix check this would overwrite pysample_name.c.
            self._CreateFile(templates_path, "other_name.c", "new")
            project_directory = os.path.join(temp_directory, "libsample")
            output_path = self._CreateFile(
                project_directory, "pysample/pysample_guid.c", "old"
            )
            other_path = self._CreateFile(
                project_directory, "pysample/pysample_name.c", "old"
            )
            self._CreateFile(
                project_directory,
                "include/libsample.h.in",
                self._FormatSection("Support functions"),
            )
            generator = python_module.PythonModuleSourceFileGenerator(
                temp_directory, self._GetDataDirectory(), templates_path
            )
            with self.assertLogs(level="WARNING"):
                with self._ChangeDirectory(project_directory):
                    generator.Generate(project_config, None)

            self.assertIn("libfguid", self._ReadFile(output_path))
            self.assertEqual(self._ReadFile(other_path), "old")


if __name__ == "__main__":
    unittest.main()
