# Copies the shared runtime dependencies of the installed MARTY libraries
# (GSL, gfortran, quadmath, ...) next to them in ${CMAKE_INSTALL_PREFIX}/lib.
# Expects MARTY_BUNDLE_LIBRARIES to list the shared libraries to inspect.
# The C and C++ runtime is not bundled.

file(GET_RUNTIME_DEPENDENCIES
    LIBRARIES ${MARTY_BUNDLE_LIBRARIES}
    RESOLVED_DEPENDENCIES_VAR MARTY_RESOLVED_DEPENDENCIES
    UNRESOLVED_DEPENDENCIES_VAR MARTY_UNRESOLVED_DEPENDENCIES
    PRE_EXCLUDE_REGEXES
        "^ld-linux"
        "^libc\\.so"
        "^libm\\.so"
        "^libdl\\.so"
        "^libpthread\\.so"
        "^librt\\.so"
        "^libgcc_s\\.so"
        "^libstdc\\+\\+\\.so"
)

if(MARTY_UNRESOLVED_DEPENDENCIES)
    message(WARNING "MARTY: unresolved runtime dependencies: ${MARTY_UNRESOLVED_DEPENDENCIES}")
endif()

foreach(MARTY_DEPENDENCY IN LISTS MARTY_RESOLVED_DEPENDENCIES)
    message(STATUS "Bundling runtime dependency: ${MARTY_DEPENDENCY}")
    file(INSTALL DESTINATION "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib"
        TYPE SHARED_LIBRARY
        FOLLOW_SYMLINK_CHAIN
        FILES "${MARTY_DEPENDENCY}")
endforeach()
