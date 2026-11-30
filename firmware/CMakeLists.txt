cmake_minimum_required(VERSION 3.20)
project(open_secure_esc_firmware C)

# Host build: portable modules and their unit tests (plan U7 verification:
# "the unit tests pass on host"). The MCU target build is not set up yet.
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

add_compile_options(-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror)

add_library(esc_isense isense/esc_isense.c)
target_include_directories(esc_isense PUBLIC isense)

enable_testing()
add_executable(test_esc_isense isense/test_esc_isense.c)
target_link_libraries(test_esc_isense PRIVATE esc_isense m)
option(ESC_SANITIZE "Build tests with ASan and UBSan" ON)
if(ESC_SANITIZE)
  target_compile_options(esc_isense PRIVATE -fsanitize=address,undefined -fno-sanitize-recover=all)
  target_compile_options(test_esc_isense PRIVATE -fsanitize=address,undefined -fno-sanitize-recover=all)
  target_link_options(test_esc_isense PRIVATE -fsanitize=address,undefined)
endif()
add_test(NAME esc_isense COMMAND test_esc_isense)
