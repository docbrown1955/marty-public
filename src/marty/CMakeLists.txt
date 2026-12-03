add_subdirectory(core)
add_subdirectory(${CMAKE_SOURCE_DIR}/builtin_models/cpp/marty/models ${CMAKE_CURRENT_BINARY_DIR}/models)
add_subdirectory(sgl)
add_subdirectory(ufo)
add_subdirectory(lha)
add_subdirectory(api)

add_library(marty SHARED)
# Keep GSL's CBLAS as a direct dependency so that it is bundled and resolved from $ORIGIN
target_link_options(marty PRIVATE "LINKER:--no-as-needed")
target_link_libraries(marty PUBLIC 
    csl-core 
    grafed-core 
    jsonparser 
    marty-lha-obj 
    marty-core 
    marty-ufo 
    sgl 
    marty-models 
    marty-gamma-api
    marty-group-api
    marty-modeling-api
    marty-calculation-api
    marty-visualization-api
    marty-simulation-api
    GSL::gsl
    GSL::gslcblas
    ${PROJECT_BINARY_DIR}/libooptools.so
)

add_library(marty-static STATIC)
target_link_libraries(marty-static PUBLIC 
    csl-core 
    grafed-core 
    jsonparser 
    marty-lha-obj 
    marty-core 
    marty-ufo 
    sgl 
    marty-models 
    marty-gamma-api
    marty-group-api
    marty-modeling-api
    marty-calculation-api
    marty-visualization-api
    marty-simulation-api
    GSL::gsl
    GSL::gslcblas
    ${PROJECT_BINARY_DIR}/libooptools.so
)