cmake_minimum_required(VERSION 3.22)

# Placeholder until MARTY has a release version.
set(PYMARTY_VERSION "0.1.0.dev0")

set(PYBIND11_FINDPYTHON ON)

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
