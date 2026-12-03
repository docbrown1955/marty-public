set(ALL_SOURCES
    lha.cpp
    lha.h
    lhaBlocks.h
    lhaData.h
    lhaData.cpp
)

add_library(marty-lha-obj OBJECT ${ALL_SOURCES})
set_property(TARGET marty-lha-obj PROPERTY POSITION_INDEPENDENT_CODE 1)

add_library(marty-lha SHARED)
target_link_libraries(marty-lha marty-lha-obj)
# Depends on no bundled library: no install-time RPATH to rewrite
set_target_properties(marty-lha PROPERTIES INSTALL_RPATH "")

add_library(marty-lha-static STATIC)
target_link_libraries(marty-lha-static marty-lha-obj)
