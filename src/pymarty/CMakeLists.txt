cmake_minimum_required(VERSION 3.22)

# Placeholder until MARTY has a release version.
set(PYMARTY_VERSION "0.1.0.dev0")

set(PYBIND11_FINDPYTHON ON)
find_package(Python 3.10 COMPONENTS Interpreter Development.Module REQUIRED)

include(FetchContent)
find_package(pybind11 2.11 CONFIG QUIET)
if(NOT pybind11_FOUND)
    FetchContent_Declare(
        pybind11
        GIT_REPOSITORY https://github.com/pybind/pybind11.git
        GIT_TAG v2.11.2
    )
    FetchContent_MakeAvailable(pybind11)
endif()

pybind11_add_module(_pymarty cpp_binding/module.cpp cpp_binding/symbolic.cpp cpp_binding/diracology.cpp cpp_binding/group_theory.cpp cpp_binding/modeling.cpp cpp_binding/calculation.cpp cpp_binding/simulation.cpp)
target_link_libraries(_pymarty PRIVATE marty-static)
target_compile_definitions(_pymarty PRIVATE PYMARTY_VERSION="${PYMARTY_VERSION}")
set_target_properties(_pymarty PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/pymarty"
    # Installed wheel: libooptools.so is shipped in pymarty/_data/lib (see
    # wheel.install-dir in pyproject.toml). The build tree keeps its own RPATH.
    INSTALL_RPATH "$ORIGIN/_data/lib"
)

# Copy the pure Python part next to the extension so that the build directory
# is importable (PYTHONPATH=<build>/python). The built-in models live in
# builtin_models/python and are copied into the package's modeling/models.
file(GLOB_RECURSE PYMARTY_PACKAGE_FILES CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/*.py"
    "${CMAKE_CURRENT_SOURCE_DIR}/*.pyi"
    "${CMAKE_CURRENT_SOURCE_DIR}/py.typed")
foreach(file ${PYMARTY_PACKAGE_FILES})
    file(RELATIVE_PATH relative_path "${CMAKE_CURRENT_SOURCE_DIR}" ${file})
    configure_file(${file} "${CMAKE_CURRENT_BINARY_DIR}/pymarty/${relative_path}" COPYONLY)
endforeach()

set(PYMARTY_BUILTIN_MODELS_DIR "${PROJECT_SOURCE_DIR}/builtin_models/python")
file(GLOB_RECURSE PYMARTY_BUILTIN_MODEL_FILES CONFIGURE_DEPENDS
    "${PYMARTY_BUILTIN_MODELS_DIR}/*.py")
foreach(file ${PYMARTY_BUILTIN_MODEL_FILES})
    file(RELATIVE_PATH relative_path "${PYMARTY_BUILTIN_MODELS_DIR}" ${file})
    configure_file(${file} "${CMAKE_CURRENT_BINARY_DIR}/pymarty/modeling/models/${relative_path}" COPYONLY)
endforeach()

# Python tests (L2) and parity check (L3). Needs pytest in the interpreter
# found above; point Python_EXECUTABLE to a virtual environment to provide it.
execute_process(
    COMMAND "${Python_EXECUTABLE}" -c "import pytest"
    RESULT_VARIABLE PYMARTY_HAS_PYTEST
    OUTPUT_QUIET ERROR_QUIET)
if(NOT PYMARTY_HAS_PYTEST EQUAL 0)
    message(WARNING "pytest is not available in ${Python_EXECUTABLE}: the "
        "'python' tests will fail. Configure with -DPython_EXECUTABLE=<venv python>.")
endif()

# One CTest entry per pytest test file (pymarty.pytest.<dir>.<file>), so that
# failures are reported per file. Each file runs in its own process, which also
# keeps symbolic/test_parity.py out of the other files' process: it segfaults
# when it shares a process with them (see docs/architecture/pymarty/phase-4/
# 04-implementation-log.md, "Known issues"). It has its own entry below.
file(GLOB_RECURSE PYMARTY_TEST_FILES CONFIGURE_DEPENDS
    "${PROJECT_SOURCE_DIR}/tests/python/test_*.py")
list(FILTER PYMARTY_TEST_FILES EXCLUDE REGEX "/test_parity\\.py$")
set(PYMARTY_PYTEST_NAMES)
foreach(test_file ${PYMARTY_TEST_FILES})
    file(RELATIVE_PATH relative_path "${PROJECT_SOURCE_DIR}/tests/python" "${test_file}")
    string(REGEX REPLACE "\\.py$" "" test_id "${relative_path}")
    string(REPLACE "/" "." test_id "${test_id}")
    add_test(NAME pymarty.pytest.${test_id}
        COMMAND "${Python_EXECUTABLE}" -m pytest -p no:cacheprovider
            -c "${PROJECT_SOURCE_DIR}/pyproject.toml"
            --rootdir "${PROJECT_SOURCE_DIR}"
            "${test_file}" -m "not slow"
        # The build directory holds the importable package; the source directory
        # holds a pymarty/ without the compiled module and must not be on sys.path.
        WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
    list(APPEND PYMARTY_PYTEST_NAMES pymarty.pytest.${test_id})
endforeach()
# pytest exits with 5 when no test is selected (a file with only slow tests).
set_tests_properties(${PYMARTY_PYTEST_NAMES} PROPERTIES SKIP_RETURN_CODE 5)
add_test(NAME pymarty.pytest.symbolic_parity
    COMMAND "${Python_EXECUTABLE}" -m pytest -p no:cacheprovider
        -c "${PROJECT_SOURCE_DIR}/pyproject.toml"
        --rootdir "${PROJECT_SOURCE_DIR}"
        "${PROJECT_SOURCE_DIR}/tests/python/symbolic/test_parity.py" -m "not slow"
    WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
add_test(NAME pymarty.parity
    COMMAND "${Python_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/tests/python/tools/check_parity.py")
set_tests_properties(${PYMARTY_PYTEST_NAMES} pymarty.pytest.symbolic_parity pymarty.parity PROPERTIES
    LABELS python
    ENVIRONMENT "PYTHONPATH=${CMAKE_CURRENT_BINARY_DIR}")

# Wheel layout (scikit-build-core sets SKBUILD): the extension and the pure
# Python files go to <site-packages>/pymarty, the C++ headers and libraries
# installed by the top-level CMakeLists.txt go to pymarty/_data
# (wheel.install-dir in pyproject.toml).
if(SKBUILD)
    install(TARGETS _pymarty DESTINATION "${SKBUILD_PLATLIB_DIR}/pymarty")
    install(DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/pymarty/"
        DESTINATION "${SKBUILD_PLATLIB_DIR}/pymarty"
        FILES_MATCHING PATTERN "*.py" PATTERN "*.pyi" PATTERN "py.typed")
endif()
