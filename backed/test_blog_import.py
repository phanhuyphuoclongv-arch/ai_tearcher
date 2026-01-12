"""
Quick test to verify blog module can be imported
"""
import sys
print("Testing blog module import...")

try:
    from routers import blog
    print("✓ Blog router imported successfully")
    print(f"✓ Blog router object: {blog.router}")
    print(f"✓ Blog router prefix: {blog.router.prefix}")

    from services import blog_service
    print("✓ Blog service imported successfully")

    from schemas import blog as blog_schemas
    print("✓ Blog schemas imported successfully")

    from models import BlogPost, BlogRevision
    print("✓ Blog models imported successfully")

    print("\n=== All blog modules imported successfully! ===")
    sys.exit(0)

except Exception as e:
    print(f"✗ Import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
