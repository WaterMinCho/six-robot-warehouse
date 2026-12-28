cmake_minimum_required(VERSION 3.8)
project(warehouse)

find_package(ament_cmake REQUIRED)

# 이 세 폴더를 install로 복사함.
install(DIRECTORY launch models worlds DESTINATION share/${PROJECT_NAME})

ament_package()
