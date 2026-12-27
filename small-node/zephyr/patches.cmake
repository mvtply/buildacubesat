# SPDX-License-Identifier: Apache-2.0
# Stops the build when a patch of patches/<module path>/ is not in its module.

find_package(Git REQUIRED)

set(patches ${CMAKE_CURRENT_LIST_DIR}/patches)
file(GLOB_RECURSE files RELATIVE ${patches} ${patches}/*.patch)
foreach(file ${files})
  get_filename_component(module ${file} DIRECTORY)
  # GIT_DIR names no repository, or git would skip a module without a .git of its own and report success.
  execute_process(
    COMMAND ${CMAKE_COMMAND} -E env GIT_DIR=${patches}
            ${GIT_EXECUTABLE} apply --reverse --check ${patches}/${file}
    WORKING_DIRECTORY ${ZEPHYR_BASE}/../${module}
    RESULT_VARIABLE result
    ERROR_VARIABLE reason
  )
  if(NOT result EQUAL 0)
    message(FATAL_ERROR "small-node/zephyr/patches/${file} is not in ${ZEPHYR_BASE}/../${module}. "
      "Check that patches.yml lists it and run \"west patch apply\".\n${reason}")
  endif()
  # A later change to a patched file runs this check again.
  file(STRINGS ${patches}/${file} changed REGEX "^\\+\\+\\+ b/")
  list(TRANSFORM changed REPLACE "^\\+\\+\\+ b/" "${ZEPHYR_BASE}/../${module}/")
  set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${changed})
endforeach()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${CMAKE_CURRENT_LIST_DIR}/patches.yml)
