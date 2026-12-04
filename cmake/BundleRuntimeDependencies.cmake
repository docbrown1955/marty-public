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

# MARTY's own libraries and LoopTools are installed by their own rules. Copying
# the build-tree files here would overwrite the install-time RUNPATH ($ORIGIN).
set(MARTY_OWN_LIBRARY_NAMES "")
foreach(MARTY_LIBRARY IN LISTS MARTY_BUNDLE_LIBRARIES)
    get_filename_component(MARTY_LIBRARY_NAME "${MARTY_LIBRARY}" NAME)
    list(APPEND MARTY_OWN_LIBRARY_NAMES "${MARTY_LIBRARY_NAME}")
endforeach()

foreach(MARTY_DEPENDENCY IN LISTS MARTY_RESOLVED_DEPENDENCIES)
    get_filename_component(MARTY_DEPENDENCY_NAME "${MARTY_DEPENDENCY}" NAME)
    list(FIND MARTY_OWN_LIBRARY_NAMES "${MARTY_DEPENDENCY_NAME}" MARTY_OWN_INDEX)
    if(NOT MARTY_OWN_INDEX EQUAL -1)
        continue()
    endif()
    message(STATUS "Bundling runtime dependency: ${MARTY_DEPENDENCY}")
    file(INSTALL DESTINATION "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib"
        TYPE SHARED_LIBRARY
        FOLLOW_SYMLINK_CHAIN
        FILES "${MARTY_DEPENDENCY}")

    # Unversioned name (libgsl.so.27 -> libgsl.so) so that -lgsl links in the bundle.
    string(REGEX REPLACE "\\.so\\.[0-9.]+$" ".so" MARTY_UNVERSIONED_NAME "${MARTY_DEPENDENCY_NAME}")
    if(NOT MARTY_UNVERSIONED_NAME STREQUAL MARTY_DEPENDENCY_NAME)
        set(MARTY_UNVERSIONED_LINK "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/${MARTY_UNVERSIONED_NAME}")
        if(NOT EXISTS "${MARTY_UNVERSIONED_LINK}")
            file(CREATE_LINK "${MARTY_DEPENDENCY_NAME}" "${MARTY_UNVERSIONED_LINK}" SYMBOLIC)
        endif()
    endif()
endforeach()
