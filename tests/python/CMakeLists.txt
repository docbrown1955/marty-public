# Python tests (L2) and parity check (L3). Needs pytest in the interpreter
# found by src/pymarty/CMakeLists.txt; point Python_EXECUTABLE to a virtual
# environment to provide it.
execute_process(
    COMMAND "${Python_EXECUTABLE}" -c "import pytest"
    RESULT_VARIABLE PYMARTY_HAS_PYTEST
    OUTPUT_QUIET ERROR_QUIET)
if(NOT PYMARTY_HAS_PYTEST EQUAL 0)
    message(WARNING "pytest is not available in ${Python_EXECUTABLE}: the "
        "'python' tests will fail. Configure with -DPython_EXECUTABLE=<venv python>.")
endif()

# An installed pymarty takes precedence over PYTHONPATH (editable installs hook
# the import system), so the tests would run that copy rather than the build.
execute_process(
    COMMAND "${Python_EXECUTABLE}" -c "import importlib.util; spec = importlib.util.find_spec('pymarty'); print(spec.origin if spec else '')"
    OUTPUT_VARIABLE PYMARTY_INSTALLED_ORIGIN
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_QUIET)
if(PYMARTY_INSTALLED_ORIGIN)
    message(WARNING "pymarty is installed in ${Python_EXECUTABLE} "
        "(${PYMARTY_INSTALLED_ORIGIN}): the 'python' tests would import it instead of "
        "the build tree. Run '${Python_EXECUTABLE} -m pip uninstall -y pymarty'.")
endif()

# One CTest entry per pytest test file (pymarty.pytest.<dir>.<file>), so that
# failures are reported per file. Each file runs in its own process, which also
# keeps symbolic/test_parity.py out of the other files' process: it segfaults
# when it shares a process with them (see docs/architecture/pymarty/phase-4/
# 04-implementation-log.md, "Known issues"). It has its own entry below.
# Labels: python;system for tests/python/system and for the slow tests of other
# files (a second entry, -m slow); python;api for the rest. `ctest -LE system`
# runs the quick set, `ctest` without a filter runs everything.
file(GLOB_RECURSE PYMARTY_TEST_FILES CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/test_*.py")
list(FILTER PYMARTY_TEST_FILES EXCLUDE REGEX "/test_(parity|notebooks|usage_examples)\\.py$")
set(PYMARTY_PYTEST_NAMES)
# Adds a CTest entry running one pytest file (or a marker subset of it).
function(ADD_PYMARTY_PYTEST NAME TEST_FILE LABELS)
    add_test(NAME ${NAME}
        COMMAND "${Python_EXECUTABLE}" -m pytest -p no:cacheprovider
            -c "${PROJECT_SOURCE_DIR}/pyproject.toml"
            --rootdir "${PROJECT_SOURCE_DIR}"
            "${TEST_FILE}" ${ARGN}
        # The build directory holds the importable package; the source directory
        # holds a pymarty/ without the compiled module and must not be on sys.path.
        WORKING_DIRECTORY "${CMAKE_BINARY_DIR}/python")
    set_tests_properties(${NAME} PROPERTIES
        LABELS "${LABELS}"
        ENVIRONMENT "PYTHONPATH=${CMAKE_BINARY_DIR}/python;MARTY_INCLUDE_PATH=${PROJECT_SOURCE_DIR}/src;MARTY_LIBRARY_PATH=${CMAKE_BINARY_DIR}:${CMAKE_BINARY_DIR}/src/marty:${CMAKE_BINARY_DIR}/src/csl")
    set_property(GLOBAL APPEND PROPERTY PYMARTY_PYTEST_NAMES ${NAME})
endfunction()

foreach(test_file ${PYMARTY_TEST_FILES})
    file(RELATIVE_PATH relative_path "${CMAKE_CURRENT_SOURCE_DIR}" "${test_file}")
    string(REGEX REPLACE "\\.py$" "" test_id "${relative_path}")
    string(REPLACE "/" "." test_id "${test_id}")
    set(name pymarty.pytest.${test_id})
    file(READ "${test_file}" test_source)
    string(FIND "${test_source}" "mark.slow" has_slow)
    if(relative_path MATCHES "^system/")
        ADD_PYMARTY_PYTEST(${name} "${test_file}" "python;system")
    elseif(has_slow EQUAL -1)
        ADD_PYMARTY_PYTEST(${name} "${test_file}" "python;api")
    else()
        ADD_PYMARTY_PYTEST(${name} "${test_file}" "python;api" -m "not slow")
        ADD_PYMARTY_PYTEST(${name}.slow "${test_file}" "python;system" -m slow)
    endif()
endforeach()
# One CTest entry per notebook of usage_examples/python (test_usage_examples.py).
file(GLOB PYMARTY_NOTEBOOKS CONFIGURE_DEPENDS
    "${PROJECT_SOURCE_DIR}/usage_examples/python/*.ipynb")
foreach(notebook ${PYMARTY_NOTEBOOKS})
    get_filename_component(notebook_stem "${notebook}" NAME_WE)
    ADD_PYMARTY_PYTEST(pymarty.usage_examples.${notebook_stem}
        "${CMAKE_CURRENT_SOURCE_DIR}/test_usage_examples.py::test_notebook_executes[${notebook_stem}]"
        "python;api")
endforeach()

ADD_PYMARTY_PYTEST(pymarty.pytest.symbolic_parity
    "${CMAKE_CURRENT_SOURCE_DIR}/symbolic/test_parity.py" "python;api")
add_test(NAME pymarty.parity
    COMMAND "${Python_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/check_parity.py")
set_tests_properties(pymarty.parity PROPERTIES LABELS "python;api")
