include("${CMAKE_CURRENT_LIST_DIR}/../src/build_files/cmake/config/blender_release.cmake")
# Keep release features, omit vendor-specific Cycles kernels requiring external SDKs.
foreach(option DEVICE_OPTIX CUDA_BINARIES DEVICE_HIPRT HIP_BINARIES DEVICE_ONEAPI ONEAPI_BINARIES)
  set(WITH_CYCLES_${option} OFF CACHE BOOL "" FORCE)
endforeach()
