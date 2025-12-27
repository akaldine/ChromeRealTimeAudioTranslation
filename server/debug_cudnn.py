import os
import sys
import ctypes

def find_dll(name, search_paths):
    for path in search_paths:
        full_path = os.path.join(path, name)
        if os.path.exists(full_path):
            return full_path
    return None

print("Python Executable:", sys.executable)
print("Platform:", sys.platform)

try:
    import nvidia.cudnn
    print(f"nvidia.cudnn imported. Dir: {dir(nvidia.cudnn)}")
    
    cudnn_path = None
    if hasattr(nvidia.cudnn, '__file__') and nvidia.cudnn.__file__:
        cudnn_path = os.path.dirname(nvidia.cudnn.__file__)
    elif hasattr(nvidia.cudnn, '__path__'):
        cudnn_path = list(nvidia.cudnn.__path__)[0]
    
    print(f"Resolved CuDNN Path: {cudnn_path}")
    
    if cudnn_path:
        cudnn_bin = os.path.join(cudnn_path, 'bin')
        print(f"CuDNN bin dir: {cudnn_bin}")
        if os.path.isdir(cudnn_bin):
            print("CuDNN bin dir exists.")
            # Try to add to DLL directory
            try:
                os.add_dll_directory(cudnn_bin)
                print("Successfully added CuDNN bin to DLL directory.")
            except Exception as e:
                print(f"Failed to add DLL directory: {e}")
                
            os.environ['PATH'] = cudnn_bin + os.pathsep + os.environ['PATH']
        else:
            print("CuDNN bin dir DOES NOT exist.")
    else:
        print("Could not resolve CuDNN path.")

except ImportError:
    print("Could not import nvidia.cudnn")

try:
    import nvidia.cublas
    print(f"nvidia.cublas imported from: {nvidia.cublas.__file__}")
    cublas_dir = os.path.dirname(nvidia.cublas.__file__)
    cublas_bin = os.path.join(cublas_dir, 'bin')
    print(f"CuBLAS bin dir: {cublas_bin}")
    if os.path.isdir(cublas_bin):
         os.add_dll_directory(cublas_bin)
         os.environ['PATH'] = cublas_bin + os.pathsep + os.environ['PATH']
    else:
         print("CuBLAS bin dir DOES NOT exist.")
except ImportError:
    print("Could not import nvidia.cublas")

print("\nAttempting to load ctranslate2...")
try:
    import ctranslate2
    print(f"ctranslate2 version: {ctranslate2.__version__}")
    print("ctranslate2 imported successfully.")
    
    # Try to initialize something
    print("Attempting to get CUDA device count via ctranslate2...")
    print(f"Device count: {ctranslate2.get_cuda_device_count()}")
except Exception as e:
    print(f"Error loading/using ctranslate2: {e}")

print("\nChecking for zlibwapi.dll (common missing dependency on Windows)...")
found_zlib = ctypes.util.find_library("zlibwapi")
print(f"zlibwapi found: {found_zlib}")
