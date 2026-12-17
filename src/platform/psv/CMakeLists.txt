cmake_minimum_required(VERSION 2.8)

if(NOT DEFINED CMAKE_TOOLCHAIN_FILE)
  if(DEFINED ENV{VITASDK})
    set(CMAKE_TOOLCHAIN_FILE "$ENV{VITASDK}/share/vita.toolchain.cmake" CACHE PATH "toolchain file")
  else()
    message(FATAL_ERROR "Please define VITASDK to point to your SDK path!")
  endif()
endif()


project(OpenLara)

include("${VITASDK}/share/vita.cmake" REQUIRED)

set(VITA_VERSION  "01.10")

set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -g -O3 -Wall")
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -g -O3 -std=c++11")
set(VITA_MKSFOEX_FLAGS "${VITA_MKSFOEX_FLAGS} -d PARENTAL_LEVEL=1")

include_directories(
  ../..
)

link_directories(
  ${CMAKE_CURRENT_BINARY_DIR}
)

add_executable(OpenLara
  main.cpp
  ../../libs/stb_vorbis/stb_vorbis.c
  ../../libs/tinf/tinflate.c
)

target_link_libraries(OpenLara
  SceLibKernel_stub
  ScePower_stub
  SceRtc_stub
  SceDisplay_stub
  SceGxm_stub
  SceCtrl_stub
  SceAudio_stub 
  SceTouch_stub
  SceAppUtil_stub
  SceAppMgr_stub
)


vita_create_self(OpenLara.self OpenLara)
# the same program twice, so that each game has its own bubble, data folder and saves
foreach(n 1 2)
  if(n EQUAL 1)
    set(VITA_APP_NAME "OpenLara")
    set(SYS sce_sys)
  else()
    set(VITA_APP_NAME "OpenLara 2")
    set(SYS sce_sys2)
  endif()
  set(VPK OpenLara${n}.vpk)
  set(SFO ${CMAKE_CURRENT_BINARY_DIR}/param${n}.sfo)
  add_custom_command(OUTPUT ${VPK}
    COMMAND vita-mksfoex -d PARENTAL_LEVEL=1 -s APP_VER=${VITA_VERSION} -s TITLE_ID=OPENLARA${n} ${VITA_APP_NAME} ${SFO}
    COMMAND vita-pack-vpk -s ${SFO} -b OpenLara.self
      -a ${CMAKE_CURRENT_SOURCE_DIR}/${SYS}/icon0.png=sce_sys/icon0.png
      -a ${CMAKE_CURRENT_SOURCE_DIR}/${SYS}/livearea/contents/bg.png=sce_sys/livearea/contents/bg.png
      -a ${CMAKE_CURRENT_SOURCE_DIR}/${SYS}/livearea/contents/startup.png=sce_sys/livearea/contents/startup.png
      -a ${CMAKE_CURRENT_SOURCE_DIR}/${SYS}/livearea/contents/template.xml=sce_sys/livearea/contents/template.xml
      ${VPK}
    DEPENDS OpenLara.self ${SYS}/icon0.png ${SYS}/livearea/contents/bg.png ${SYS}/livearea/contents/startup.png
    VERBATIM)
  add_custom_target(vpk${n} ALL DEPENDS ${VPK})
  add_dependencies(vpk${n} OpenLara.self-self)
endforeach()
