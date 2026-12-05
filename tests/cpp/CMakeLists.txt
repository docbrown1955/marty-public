if(ENABLE_COVERAGE)
    include(CodeCoverage.cmake)
endif()

function(SETUP_MARTY_TEST_TARGET TARGET)
    target_compile_definitions(${TARGET} PRIVATE
        MARTY_LIBRARY_PATH="${CMAKE_BINARY_DIR}/src"
        MARTY_INCLUDE_PATH="${CMAKE_SOURCE_DIR}/src"
    )
    target_link_libraries(${TARGET} marty)
endfunction()

include(FetchContent)

FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG v1.15.2
)

# GoogleTest is a test-only dependency: do not install it with MARTY
set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

# Install-time test list: one call per "install" target, read by cmake/InstallTests.cmake
set(MARTY_INSTALL_TESTS_REGISTRY "${CMAKE_BINARY_DIR}/tests/cpp/install_tests.cmake")
file(WRITE "${MARTY_INSTALL_TESTS_REGISTRY}" "")

# Every C++ test carries "cpp"; extra labels (e.g. "install") are given as
# trailing arguments and added to all tests of the target.
function (SETUP_GTEST_TARGET TARGET LABEL)
    target_link_libraries(${TARGET} GTest::gtest_main)
    set_target_properties(${TARGET} PROPERTIES INSTALL_RPATH "$ORIGIN/../../lib")
    install(TARGETS ${TARGET}
        RUNTIME DESTINATION bin/tests
        COMPONENT MARTY_TESTS
        EXCLUDE_FROM_ALL)
    include(GoogleTest)
    # googletest writes multi-valued LABELS unquoted, so the full label list is
    # set once the discovered test names are known (CTest include file).
    gtest_discover_tests(${TARGET} PROPERTIES LABELS "${LABEL}")
    set(ALL_LABELS ${LABEL} cpp ${ARGN})
    get_property(DISCOVERY_COUNTER TARGET ${TARGET} PROPERTY CTEST_DISCOVERED_TEST_COUNTER)
    set(TESTS_FILE "${CMAKE_CURRENT_BINARY_DIR}/${TARGET}[${DISCOVERY_COUNTER}]_tests.cmake")
    set(LABELS_FILE "${CMAKE_CURRENT_BINARY_DIR}/${TARGET}_labels.cmake")
    file(WRITE "${LABELS_FILE}"
"if(EXISTS \"${TESTS_FILE}\")
    file(STRINGS \"${TESTS_FILE}\" ADD_TEST_LINES REGEX \"^add_test\\\\(\")
    foreach(LINE IN LISTS ADD_TEST_LINES)
        string(REGEX REPLACE \"^add_test\\\\( *(\\\\[=*\\\\[)?([A-Za-z0-9_.]+).*\" \"\\\\2\" TEST_NAME \"\${LINE}\")
        set_tests_properties(\"\${TEST_NAME}\" PROPERTIES LABELS \"${ALL_LABELS}\")
    endforeach()
endif()
")
    # Included by CTest after the discovery include file, which is added first
    set_property(DIRECTORY APPEND PROPERTY TEST_INCLUDE_FILES "${LABELS_FILE}")
    if("install" IN_LIST ALL_LABELS)
        file(RELATIVE_PATH TEST_DIR_REL "${CMAKE_BINARY_DIR}/tests/cpp" "${CMAKE_CURRENT_BINARY_DIR}")
        file(APPEND "${MARTY_INSTALL_TESTS_REGISTRY}"
"marty_install_gtest_test(NAME ${TARGET} BINARY_DIR \"${CMAKE_CURRENT_BINARY_DIR}\" TESTS_FILE \"${TESTS_FILE}\" RELATIVE_DIR \"${TEST_DIR_REL}\" LABELS \"${ALL_LABELS}\")
")
    endif()
endfunction()

add_subdirectory(units)
add_subdirectory(integration)
add_subdirectory(api)
add_subdirectory(system)
add_subdirectory(install)

if(ENABLE_COVERAGE)
    set(UNIT_TEST_LABEL "units")
    set(INTEGRATION_TEST_LABEL "integration")
    set(API_TEST_LABEL "api")
    set(SYSTEM_TEST_LABEL "system")
    SETUP_TARGET_FOR_COVERAGE(${UNIT_TEST_LABEL})
    SETUP_TARGET_FOR_COVERAGE(${INTEGRATION_TEST_LABEL})
    SETUP_TARGET_FOR_COVERAGE(${API_TEST_LABEL})
    SETUP_TARGET_FOR_COVERAGE(${SYSTEM_TEST_LABEL})
    # Single run of all test labels, so the report combines all coverage
    SETUP_TARGET_FOR_COVERAGE(combined "")
endif()
