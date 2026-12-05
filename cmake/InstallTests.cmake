# Writes share/marty/tests/CTestTestfile.cmake in the install prefix, so that the
# installed "install" tests run with `ctest --test-dir` without the build tree.
# Paths are rewritten at install time: the test binaries live in bin/tests and
# the working directory in share/marty/tests/<dir>.

function(marty_install_gtest_test)
    cmake_parse_arguments(MT "" "NAME;BINARY_DIR;TESTS_FILE;RELATIVE_DIR" "LABELS" ${ARGN})
    if(NOT EXISTS "${MT_TESTS_FILE}")
        message(FATAL_ERROR "MARTY install tests: ${MT_NAME} is not built (missing ${MT_TESTS_FILE})")
    endif()

    set(TEST_DEST "${CMAKE_INSTALL_PREFIX}/share/marty/tests")
    set(WORK_DEST "${TEST_DEST}/${MT_RELATIVE_DIR}")
    set(CTEST_FILE "${TEST_DEST}/CTestTestfile.cmake")
    set(ENV_VARS
        "MARTY_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}"
        "MARTY_LIBRARY_PATH=${CMAKE_INSTALL_PREFIX}/lib"
        "MARTY_INCLUDE_PATH=${CMAKE_INSTALL_PREFIX}/include")

    file(MAKE_DIRECTORY "${WORK_DEST}")
    file(READ "${MT_TESTS_FILE}" CONTENT)
    string(REPLACE "${MT_BINARY_DIR}/${MT_NAME}" "${CMAKE_INSTALL_PREFIX}/bin/tests/${MT_NAME}" CONTENT "${CONTENT}")
    string(REPLACE "${MT_BINARY_DIR}" "${WORK_DEST}" CONTENT "${CONTENT}")
    file(APPEND "${CTEST_FILE}" "${CONTENT}")

    file(STRINGS "${MT_TESTS_FILE}" ADD_TEST_LINES REGEX "^add_test\\(")
    foreach(LINE IN LISTS ADD_TEST_LINES)
        string(REGEX REPLACE "^add_test\\( *(\\[=*\\[)?([A-Za-z0-9_.]+).*" "\\2" TEST_NAME "${LINE}")
        file(APPEND "${CTEST_FILE}"
            "set_tests_properties(\"${TEST_NAME}\" PROPERTIES LABELS \"${MT_LABELS}\" ENVIRONMENT \"${ENV_VARS}\")\n")
    endforeach()
endfunction()

# Called at install time with the registry written by tests/cpp/CMakeLists.txt
function(marty_install_ctest_file REGISTRY)
    file(MAKE_DIRECTORY "${CMAKE_INSTALL_PREFIX}/share/marty/tests")
    file(WRITE "${CMAKE_INSTALL_PREFIX}/share/marty/tests/CTestTestfile.cmake" "")
    include("${REGISTRY}")
endfunction()
