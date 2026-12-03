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

function (SETUP_GTEST_TARGET TARGET LABEL)
    target_link_libraries(${TARGET} GTest::gtest_main)
    set_target_properties(${TARGET} PROPERTIES INSTALL_RPATH "$ORIGIN/../../lib")
    install(TARGETS ${TARGET}
        RUNTIME DESTINATION bin/tests
        COMPONENT MARTY_TESTS
        EXCLUDE_FROM_ALL)
    include(GoogleTest)
    # CMake 3.22 writes multi-valued LABELS unquoted, so only the first label
    # would apply: keep a single scope label. Python tests carry "python".
    gtest_discover_tests(${TARGET} PROPERTIES LABELS "${LABEL}")
endfunction()

add_subdirectory(units)
add_subdirectory(integration)
add_subdirectory(api)
add_subdirectory(system)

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
