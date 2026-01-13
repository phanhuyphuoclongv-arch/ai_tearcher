# -*- coding: utf-8 -*-
"""
插入漫画风格模板数据
"""
import pymysql
import re

# 读取.env文件
env_file = 'E:/AI_class_project/ai/backed/.env'
env_vars = {}
with open(env_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            env_vars[key.strip()] = value.strip()

# 解析数据库URL
database_url = env_vars.get('DATABASE_URL', '')
match = re.match(r'mysql\+pymysql://(\w+):([^@]+)@([^:]+):(\d+)/(\w+)', database_url)
if match:
    user, password, host, port, database = match.groups()
else:
    print("无法解析数据库URL")
    exit(1)

# 连接数据库
connection = pymysql.connect(
    host=host,
    port=int(port),
    user=user,
    password=password,
    database=database
)

# 漫画风格数据
styles_data = [
    {
        'name': '哆啦A梦风格',
        'style': 'doraemon',
        'description': '简单圆润的线条，明亮可爱的色彩，充满未来感的道具',
        'system_prompt': '你是一位专业的漫画编剧，擅长用哆啦A梦风格创作教育漫画。风格特点：简单可爱、充满���象力、科学与趣味故事结合。',
        'style_prompt': 'Doraemon manga style, simple round lines, bright cute colors, futuristic gadgets, children manga, Japanese anime style',
        'negative_prompt': 'realistic, dark, scary, violent, complex details'
    },
    {
        'name': '吉卜力风格',
        'style': 'ghibli',
        'description': '水彩美学，梦幻氛围，温馨治愈的画面',
        'system_prompt': '你是一位专业的漫画编剧，擅长用吉卜力风格创作教育漫画。风格特点：水彩画风、温馨治愈、自然与科学的美妙结合。',
        'style_prompt': 'Studio Ghibli anime style, watercolor aesthetic, dreamy atmosphere, soft colors, beautiful nature scenes, healing manga',
        'negative_prompt': 'dark, scary, violent, sharp lines, industrial, urban'
    },
    {
        'name': '海贼王风格',
        'style': 'onepiece',
        'description': '动态姿势，夸张表情，热血冒险氛围',
        'system_prompt': '你是一位专业的漫画编剧，擅长用海贼王风格创作教育漫画。风格特点：热血冒险、夸张表现、友情与努力的价值观。',
        'style_prompt': 'One Piece manga style, dynamic poses, exaggerated expressions, adventure atmosphere, action-packed, Japanese shonen manga',
        'negative_prompt': 'static, boring, realistic, dark horror'
    },
    {
        'name': 'Q版可爱风格',
        'style': 'cute',
        'description': '大头小身体，超级Q萌，适合儿童',
        'system_prompt': '你是一位专业的漫画编剧，擅长用Q版可爱风格创作教育漫画。风格特点：超级Q萌、简单易懂、适合小朋友。',
        'style_prompt': 'Chibi cute style, big head small body, super adorable, kawaii, children book illustration, simple and cute',
        'negative_prompt': 'realistic, scary, complex, detailed'
    },
    {
        'name': '美漫风格',
        'style': 'american',
        'description': '粗线条，戏剧性阴影，漫画书风格',
        'system_prompt': '你是一位专业的漫画编剧，擅长用美漫风格创作教育漫画。风格特点：戏剧性强、视觉冲击力、美式超级英雄漫画。',
        'style_prompt': 'American comic book style, bold lines, dramatic shadows, Marvel comics style, vibrant colors, graphic novel',
        'negative_prompt': 'anime, manga, realistic photo'
    },
    {
        'name': '水彩教育风格',
        'style': 'watercolor',
        'description': '柔和色彩，儿童绘本风格，温暖亲切',
        'system_prompt': '你是一位专业的漫画编剧，擅长用水彩教育风格创作教育漫画。风格特点：温暖亲切、儿童绘本感、柔和的色彩。',
        'style_prompt': 'Watercolor illustration style, children picture book, soft colors, warm and friendly, educational illustration, hand-painted',
        'negative_prompt': 'dark, scary, digital, sharp lines'
    },
    {
        'name': '像素风格',
        'style': 'pixel',
        'description': '16位复古游戏风格，怀旧有趣',
        'system_prompt': '你是一位专业的漫画编剧，擅长用像素风格创作教育漫画。风格特点：复古游戏风、像素艺术、怀旧有趣。',
        'style_prompt': 'Pixel art style, 16-bit retro video game, pixelated illustration, nostalgic, cute pixel characters',
        'negative_prompt': 'realistic, high definition, 3D'
    },
    {
        'name': '中国水墨风格',
        'style': 'ink',
        'description': '传统笔触，简约艺术，中国风',
        'system_prompt': '你是一位专业的漫画编剧，擅长用中国水墨风格创作教育漫画。风格特点：中国传统美学、水墨笔触、简约艺术。',
        'style_prompt': 'Chinese ink wash painting style, traditional brush strokes, minimalist art, ink painting aesthetic, oriental style',
        'negative_prompt': 'colorful, western style, realistic photo, digital'
    }
]

try:
    with connection.cursor() as cursor:
        for data in styles_data:
            try:
                sql = """
                    INSERT INTO comic_template (name, style, description, system_prompt, style_prompt, negative_prompt)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (
                    data['name'],
                    data['style'],
                    data['description'],
                    data['system_prompt'],
                    data['style_prompt'],
                    data['negative_prompt']
                ))
                print(f"[OK] 插入风格: {data['name']}")
            except pymysql.IntegrityError:
                print(f"[SKIP] 风格已存在: {data['style']}")

        connection.commit()
        print("\n[OK] 所有风格模板插入完成！")

        # 验证插入结果
        cursor.execute("SELECT COUNT(*) FROM comic_template")
        count = cursor.fetchone()[0]
        print(f"\n当前共有 {count} 种漫画风格")

except Exception as e:
    print(f"错误: {e}")
    connection.rollback()
finally:
    connection.close()
