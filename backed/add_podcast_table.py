"""
数据库迁移脚本：添加 podcast_episode 表
执行方式：python add_podcast_table.py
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

        # 检查表是否已存在
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_schema = %s AND table_name = 'podcast_episode'
        """, (database,))

        if cursor.fetchone()[0] > 0:
            print("[OK] podcast_episode table already exists, skipping creation")
        else:
            # 创建 podcast_episode 表
            create_table_sql = """
            CREATE TABLE `podcast_episode` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `source_type` ENUM('chat', 'attempt', 'blog') NOT NULL COMMENT '来源类型',
                `source_ref_id` VARCHAR(100) COMMENT '来源记录ID',
                `title` VARCHAR(500) NOT NULL,
                `script_md` TEXT NOT NULL COMMENT '播客稿Markdown',
                `script_plain` TEXT NOT NULL COMMENT '播客稿纯文本用于朗读',
                `duration_est_sec` INT DEFAULT 0 COMMENT '估算时长秒',
                `voice` VARCHAR(50) COMMENT '语音选择',
                `status` ENUM('draft', 'ready') NOT NULL DEFAULT 'draft',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='播客节目';
            """

            cursor.execute(create_table_sql)
            print("[OK] podcast_episode table created successfully")

        # 验证表结构
        cursor.execute("DESCRIBE podcast_episode")
        columns = cursor.fetchall()
        print(f"\n[OK] Table structure verified, {len(columns)} columns:")
        for col in columns:
            print(f"  - {col[0]}: {col[1]}")

        conn.commit()
        print("\n[OK] Database migration completed")

    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Migration failed: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    run_migration()
