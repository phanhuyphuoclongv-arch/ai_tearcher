"""
数据库迁移脚本：添加创意功能表 (角色扮演 + 概念图)
执行方式：python add_creative_features_tables.py
"""
import pymysql
from config import settings

def run_migration():
    """执行数据库迁移"""
    # 解析数据库连接字符串
    db_url = settings.DATABASE_URL
    # mysql+pymysql://root:123456@localhost:3306/ai_teacher
    parts = db_url.replace('mysql+pymysql://', '').split('@')
    user_pass = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')

    user = user_pass[0]
    password = user_pass[1]
    host = host_port[0]
    port = int(host_port[1]) if len(host_port) > 1 else 3306
    database = host_db[1]

    print(f"连接数据库: {host}:{port}/{database}")

    # 连接数据库
    conn = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset='utf8mb4'
    )

    try:
        cursor = conn.cursor()

        print("="*60)
        print("Creative Features - Database Migration")
        print("="*60)

        # 表定义
        tables = {
            'roleplay_session': """
            CREATE TABLE `roleplay_session` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `session_id` VARCHAR(100) NOT NULL UNIQUE COMMENT '会话ID',
                `user_id` INT NOT NULL COMMENT '用户ID',
                `mode` ENUM('teacher_followup', 'defense') NOT NULL COMMENT '模式',
                `topic` VARCHAR(500) COMMENT '主题',
                `course_id` INT COMMENT '课程ID',
                `chapter_id` INT COMMENT '章节ID',
                `state_json` JSON COMMENT '状态JSON',
                `round_index` INT DEFAULT 1 COMMENT '当前轮次',
                `max_rounds` INT DEFAULT 4 COMMENT '最大轮次',
                `is_done` SMALLINT DEFAULT 0 COMMENT '是否完成',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_session_id` (`session_id`),
                INDEX `idx_user_id` (`user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色扮演会话';
            """,

            'roleplay_turn': """
            CREATE TABLE `roleplay_turn` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `session_id` VARCHAR(100) NOT NULL COMMENT '会话ID',
                `role` ENUM('user', 'assistant') NOT NULL COMMENT '角色',
                `content` TEXT NOT NULL COMMENT '内容',
                `citations_json` JSON COMMENT '引用来源JSON',
                `rubric_json` JSON COMMENT '评分JSON',
                `trace_id` VARCHAR(100) COMMENT '追踪ID',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_session_id` (`session_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色扮演对话轮次';
            """,

            'concept_node': """
            CREATE TABLE `concept_node` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `name` VARCHAR(200) NOT NULL COMMENT '概念名称',
                `course_id` INT COMMENT '课程ID',
                `chapter_id` INT COMMENT '章节ID',
                `definition` TEXT COMMENT '定义',
                `misconceptions_json` JSON COMMENT '常见误区JSON',
                `example_questions_json` JSON COMMENT '典型例题JSON',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_name` (`name`),
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_chapter_id` (`chapter_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='概念节点';
            """,

            'concept_edge': """
            CREATE TABLE `concept_edge` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `source_id` INT NOT NULL COMMENT '源节点ID',
                `target_id` INT NOT NULL COMMENT '目标节点ID',
                `relation_type` ENUM('related_to', 'prerequisite', 'similar') NOT NULL COMMENT '关系类型',
                `weight` FLOAT DEFAULT 1.0 COMMENT '权重',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_source_id` (`source_id`),
                INDEX `idx_target_id` (`target_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='概念关系边';
            """
        }

        # 创建表
        for table_name, create_sql in tables.items():
            # 检查表是否已存在
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = %s AND table_name = %s
            """, (database, table_name))

            if cursor.fetchone()[0] > 0:
                print(f"[SKIP] {table_name} table already exists")
            else:
                print(f"[CREATE] Creating {table_name} table...")
                cursor.execute(create_sql)
                print(f"[OK] {table_name} table created successfully")

        conn.commit()

        # 验证表结构
        print("\n" + "="*60)
        print("Verifying table structures...")
        print("="*60)

        for table_name in tables.keys():
            cursor.execute(f"DESCRIBE {table_name}")
            columns = cursor.fetchall()
            print(f"\n[OK] {table_name}: {len(columns)} columns")
            for col in columns:
                print(f"  - {col[0]}: {col[1]}")

        print("\n" + "="*60)
        print("[DONE] Creative features migration complete!")
        print("="*60)
        print("\nTables created:")
        print("  - roleplay_session (角色扮演会话)")
        print("  - roleplay_turn (角色扮演对话轮次)")
        print("  - concept_node (概念节点)")
        print("  - concept_edge (概念关系边)")

    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Migration failed: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    run_migration()
