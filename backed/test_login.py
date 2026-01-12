"""测试不同密码组合"""
import requests

test_accounts = [
    ("admin@aiteacher.com", "123456"),
    ("admin@aiteacher.com", "admin123"),
    ("admin@aiteacher.com", "password"),
    ("teacher@aiteacher.com", "123456"),
    ("student@aiteacher.com", "123456"),
]

print("测试登录...")
for email, password in test_accounts:
    try:
        response = requests.post(
            "http://localhost:8000/api/v1/auth/login",
            json={"email": email, "password": password}
        )
        if response.status_code == 200:
            print(f"✓ 成功! {email} / {password}")
            data = response.json()
            print(f"  Token: {data.get('access_token', '')[:50]}...")
            break
        else:
            print(f"✗ 失败: {email} / {password} - {response.json().get('detail', '')}")
    except Exception as e:
        print(f"✗ 错误: {email} / {password} - {str(e)}")
