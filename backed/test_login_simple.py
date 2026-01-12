"""简单的登录测试"""
import requests

test_accounts = [
    ("admin@aiteacher.com", "123456"),
    ("admin@aiteacher.com", "admin123"),
    ("teacher@aiteacher.com", "123456"),
    ("student@aiteacher.com", "123456"),
]

print("Testing login...")
for email, password in test_accounts:
    try:
        response = requests.post(
            "http://localhost:8000/api/v1/auth/login",
            json={"email": email, "password": password},
            timeout=5
        )
        print(f"\nAccount: {email} / {password}")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text[:200]}")

        if response.status_code == 200:
            print("SUCCESS!")
            break
    except Exception as e:
        print(f"\nAccount: {email} / {password}")
        print(f"Error: {str(e)}")
