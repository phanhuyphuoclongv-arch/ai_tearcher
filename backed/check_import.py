import sys
import traceback

print("Python version:", sys.version)
print("=" * 50)

# Test 1: Import service
print("\n[Test 1] Importing parallel_tutor_service...")
try:
    from services.parallel_tutor_service import ParallelTutorService, get_parallel_tutor_service
    print("SUCCESS: parallel_tutor_service imported OK")
except Exception as e:
    print(f"FAILED: {e}")
    traceback.print_exc()

# Test 2: Import router
print("\n[Test 2] Importing parallel_tutor router...")
try:
    from routers.parallel_tutor import router
    print("SUCCESS: parallel_tutor router imported OK")
    print(f"Router prefix: {router.prefix}")
    print(f"Router routes: {[r.path for r in router.routes]}")
except Exception as e:
    print(f"FAILED: {e}")
    traceback.print_exc()

# Test 3: Import main
print("\n[Test 3] Importing main module...")
try:
    import main
    print("SUCCESS: main module imported OK")
except Exception as e:
    print(f"FAILED: {e}")
    traceback.print_exc()

print("\n" + "=" * 50)
print("Import check completed")
