cmake_minimum_required(VERSION 3.12)
project(iogos_generator LANGUAGES CXX)

set(ETHOS_SOURCE_DIR "" CACHE PATH "Pinned Ethos source tree")
if(NOT EXISTS "${ETHOS_SOURCE_DIR}/cmake/EthosPlugin.cmake")
  message(FATAL_ERROR "Set ETHOS_SOURCE_DIR to the pinned Ethos source tree")
endif()
get_filename_component(IOGOS_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
list(APPEND CMAKE_MODULE_PATH "${ETHOS_SOURCE_DIR}/cmake")
find_package(GMP REQUIRED)
include(EthosPlugin)
ethos_set_default_build_type()
ethos_add_core_library(iogos-eoc-core)

set(plugins "${ETHOS_SOURCE_DIR}/plugins")
add_executable(iogos-eoc
  main.cpp
  "${IOGOS_SOURCE_DIR}/plugins/isabelle_meta/isabelle_meta_reduce.cpp"
  "${plugins}/std_plugin.cpp"
  "${plugins}/utils.cpp"
  "${plugins}/meta_reduce_plugin.cpp"
  "${plugins}/desugar/desugar.cpp"
  "${plugins}/desugar/desugar_checker.cpp"
  "${plugins}/trim_defs/trim_defs.cpp")
ethos_configure_target(iogos-eoc)
target_include_directories(iogos-eoc PRIVATE "${plugins}" "${IOGOS_SOURCE_DIR}/plugins")
target_link_libraries(iogos-eoc PRIVATE iogos-eoc-core)

# Assemble resources in the build tree; neither dependency sources nor this
# repository's templates are modified by a generation run.
file(COPY "${plugins}/desugar" DESTINATION "${PROJECT_BINARY_DIR}/resources/plugins"
     FILES_MATCHING PATTERN "*.eo")
file(COPY "${IOGOS_SOURCE_DIR}/plugins/isabelle_meta"
     DESTINATION "${PROJECT_BINARY_DIR}/resources/plugins"
     FILES_MATCHING PATTERN "*.thy" PATTERN "*.ML" PATTERN "*.json" PATTERN "*.py")
target_compile_definitions(iogos-eoc PRIVATE
  ETHOS_PLUGIN_SOURCE_DIR="${PROJECT_BINARY_DIR}/resources"
  ETHOS_PLUGIN_OUTPUT_DIR="${PROJECT_BINARY_DIR}/out")
