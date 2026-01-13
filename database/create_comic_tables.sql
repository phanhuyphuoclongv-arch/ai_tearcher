-- 创建漫画生成功能相关表

-- 漫画生成记录表
CREATE TABLE IF NOT EXISTS `comic_generation` (
  `id` INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
  `user_id` INT NOT NULL COMMENT '用户ID',
  `knowledge_point` VARCHAR(500) NOT NULL COMMENT '知识点',

  -- 生成参数
  `style` VARCHAR(50) NOT NULL COMMENT '漫画风格',
  `panel_count` INT DEFAULT 4 COMMENT '漫画格数',
  `target_audience` VARCHAR(50) DEFAULT '小学生' COMMENT '目标受众',

  -- 生成结果
  `title` VARCHAR(500) COMMENT '漫画标题',
  `script_json` JSON COMMENT '分镜脚本JSON',
  `image_urls` JSON COMMENT '漫画图片URL���表',
  `final_image_url` VARCHAR(500) COMMENT '合成后的完整漫画URL',

  -- 状态
  `status` VARCHAR(20) DEFAULT 'pending' COMMENT '生成状态: pending/generating/completed/failed',
  `error_message` TEXT COMMENT '错误信息',

  -- 时间
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

  INDEX `idx_user_id` (`user_id`),
  INDEX `idx_status` (`status`),
  INDEX `idx_create_time` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='漫画生成记录表';

-- 漫画模板表（预定义风格配置）
CREATE TABLE IF NOT EXISTS `comic_template` (
  `id` INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
  `name` VARCHAR(100) NOT NULL COMMENT '模板名称',
  `style` VARCHAR(50) NOT NULL UNIQUE COMMENT '风格标识',
  `description` TEXT COMMENT '风格描述',

  -- Prompt模板
  `system_prompt` TEXT COMMENT '系统提示词',
  `style_prompt` TEXT COMMENT '风格描述Prompt',
  `negative_prompt` TEXT COMMENT '负面Prompt',

  -- 示例
  `example_image` VARCHAR(500) COMMENT '示例图片',

  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',

  INDEX `idx_style` (`style`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='漫画模板表';

-- 插入预定义风格模板
INSERT INTO `comic_template` (`name`, `style`, `description`, `system_prompt`, `style_prompt`, `negative_prompt`) VALUES
('哆啦A梦风格', 'doraemon', '简单圆润的线条，明亮可爱的色彩，充满未来感的道具',
'你是一位专业的漫画编剧，擅长用哆啦A梦风格创作教育漫画。风格特点：简单可爱、充满想象力、科学与趣味故事结合。',
'Doraemon manga style, simple round lines, bright cute colors, futuristic gadgets, children's educational manga, Japanese anime style',
'realistic, dark, scary, violent, complex details'),

('吉卜力风格', 'ghibli', '水彩美学，梦幻氛围，温馨治愈的画面',
'你是一位专业的漫画编剧，擅长用吉卜力风格创作教育漫画。风格特点：水彩画风、温馨治愈、自然与科学的美妙结合。',
'Studio Ghibli anime style, watercolor aesthetic, dreamy atmosphere, soft colors, beautiful nature scenes, healing manga',
'dark, scary, violent, sharp lines, industrial, urban'),

('海贼王风格', 'onepiece', '动态姿势，夸张表情，热血冒险氛围',
'你是一位专业的漫画编剧，擅长用海贼王风格创作教育漫画。风格特点：热血冒险、夸张表现、友情与努力的价值观。',
'One Piece manga style, dynamic poses, exaggerated expressions, adventure atmosphere, action-packed, Japanese shonen manga',
'static, boring, realistic, dark horror'),

('Q版可爱风格', 'cute', '大头小身体，超级Q萌，适合儿童',
'你是一位专业的漫画编剧，擅长用Q版可爱风格创作教育漫画。风格特点：超级Q萌、简单易懂、适合小朋友。',
'Chibi cute style, big head small body, super adorable, kawaii, children's book illustration, simple and cute',
'realistic, scary, complex, detailed'),

('美漫风格', 'american', '粗线条，戏剧性阴影，漫画书风格',
'你是一位专业的漫画编剧，擅长用美漫风格创作教育漫画。风格特点：戏剧性强、视觉冲击力、美式超级英雄漫画。',
'American comic book style, bold lines, dramatic shadows, Marvel/DC comics style, vibrant colors, graphic novel',
'anime, manga, realistic photo'),

('水彩教育风格', 'watercolor', '柔和色彩，儿童绘本风格，温暖亲切',
'你是一位专业的漫画编剧，擅长用水彩教育风格创作教育漫画。风格特点：温暖亲切、儿童绘本感、柔和的色彩。',
'Watercolor illustration style, children's picture book, soft colors, warm and friendly, educational illustration, hand-painted',
'dark, scary, digital, sharp lines'),

('像素风格', 'pixel', '16位复古游戏风格，怀旧有趣',
'你是一位专业的漫画编剧，擅长用像素风格创作教育漫画。风格特点：复古游戏风、像素艺术、怀旧有趣。',
'Pixel art style, 16-bit retro video game, pixelated illustration, nostalgic, cute pixel characters',
'realistic, high definition, 3D'),

('中国水墨风格', 'ink', '传统笔触，简约艺术，中国风',
'你是一位专业的漫画编剧，擅长用中国水墨风格创作教育漫画。风格特点：中国传统美学、水墨笔触、简约艺术。',
'Chinese ink wash painting style, traditional brush strokes, minimalist art, ink painting aesthetic, oriental style',
'colorful, western style, realistic photo, digital');
