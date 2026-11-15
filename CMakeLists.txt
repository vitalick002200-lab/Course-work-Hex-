cmake_minimum_required(VERSION 3.20)
project(HexGame LANGUAGES CXX)
 
set(CMAKE_CXX_STANDARD 17)
 
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()
 
if(EXISTS "${CMAKE_SOURCE_DIR}/.venv/Scripts/python.exe")
    set(Python_EXECUTABLE "${CMAKE_SOURCE_DIR}/.venv/Scripts/python.exe"
        CACHE FILEPATH "Python from .venv" FORCE)
endif()
 
find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
 
execute_process(
    COMMAND "${Python_EXECUTABLE}" -m pybind11 --cmakedir
    OUTPUT_VARIABLE pybind11_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
find_package(pybind11 CONFIG REQUIRED)
 

add_library(hexcore_lib STATIC
    cpp/src/board.cpp
    cpp/src/bfs_detector.cpp
    cpp/src/game.cpp
    cpp/src/game_state.cpp
    cpp/src/shortest_path_strategy.cpp
    cpp/src/mcts_strategy.cpp
)

target_include_directories(hexcore_lib PUBLIC cpp/include)
set_target_properties(hexcore_lib PROPERTIES POSITION_INDEPENDENT_CODE ON)
 
pybind11_add_module(hexcore cpp/bindings/module.cpp)
target_link_libraries(hexcore PRIVATE hexcore_lib)
set_target_properties(hexcore PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
)
 
if(MINGW)
    target_link_options(hexcore PRIVATE -static)
endif()
 
enable_testing()
add_executable(board_tests cpp/tests/board_tests.cpp)
target_link_libraries(board_tests PRIVATE hexcore_lib)
add_test(NAME board_tests COMMAND board_tests)
 
add_executable(bfs_tests cpp/tests/bfs_tests.cpp)
target_link_libraries(bfs_tests PRIVATE hexcore_lib)
add_test(NAME bfs_tests COMMAND bfs_tests) 

add_executable(game_tests cpp/tests/game_tests.cpp)
target_link_libraries(game_tests PRIVATE hexcore_lib)
add_test(NAME game_tests COMMAND game_tests)

add_executable(strategy_tests cpp/tests/strategy_tests.cpp)
target_link_libraries(strategy_tests PRIVATE hexcore_lib)
add_test(NAME strategy_tests COMMAND strategy_tests)

add_executable(mcts_tests cpp/tests/mcts_tests.cpp)
target_link_libraries(mcts_tests PRIVATE hexcore_lib)
add_test(NAME mcts_tests COMMAND mcts_tests)