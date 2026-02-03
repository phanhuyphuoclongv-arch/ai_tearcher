-- ========================================
-- AI智能助教系统 - 测试数据插入脚本
-- AI Teacher System - Test Data Insert Script
-- ========================================

USE ai_teacher;

-- ========================================
-- 0. 添加测试用户（确保外键引用有效）
-- ========================================

-- 添加第二个测试学生（密码: 123456，bcrypt加密）
INSERT IGNORE INTO `user` (`id`, `username`, `password`, `email`, `role`, `status`) VALUES
(4, '李同学', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.G5FhN5z5z5z5z5', 'li@test.com', 'student', 1);

-- ========================================
-- 1. 课程数据 (course)
-- ========================================

INSERT INTO `course` (`title`, `description`, `cover_image`, `teacher_id`, `category`, `level`, `status`, `student_count`, `view_count`) VALUES
('Python编程基础', 'Python是一门简单易学、功能强大的编程语言。本课程将带你从零开始学习Python，掌握基础语法、数据结构和面向对象编程。', 'https://picsum.photos/400/300?random=1', 2, '编程语言', 'beginner', 1, 156, 2340),
('数据结构与算法', '深入学习常用数据结构（数组、链表、树、图等）和经典算法（排序、搜索、动态规划等），提升编程能力和算法思维。', 'https://picsum.photos/400/300?random=2', 2, '计算机基础', 'intermediate', 1, 89, 1523),
('Web前端开发', '全面学习HTML、CSS、JavaScript以及Vue.js框架，掌握现代前端开发技术，能够独立开发响应式网页应用。', 'https://picsum.photos/400/300?random=3', 2, 'Web开发', 'intermediate', 1, 234, 3421),
('机器学习入门', '了解机器学习的基本概念、常用算法（线性回归、决策树、神经网络等），使用Python和scikit-learn进行实战项目。', 'https://picsum.photos/400/300?random=4', 2, '人工智能', 'advanced', 1, 67, 987),
('数据库原理与应用', '系统学习关系型数据库的设计原理、SQL语言、事务处理、索引优化等核心知识，掌握MySQL数据库的使用。', 'https://picsum.photos/400/300?random=5', 2, '数据库', 'intermediate', 1, 143, 2156),
('Linux系统管理', '学习Linux操作系统的基本命令、文件系统、用户权限、进程管理、Shell脚本编程等，成为Linux系统管理高手。', 'https://picsum.photos/400/300?random=6', 2, '操作系统', 'intermediate', 1, 78, 1234);

-- ========================================
-- 2. 章节数据 (chapter)
-- ========================================

-- Python编程基础 课程章节
INSERT INTO `chapter` (`course_id`, `parent_id`, `title`, `content`, `sort_order`, `duration`, `is_free`) VALUES
(1, NULL, '第一章：Python简介与环境搭建', NULL, 1, 0, 1),
(1, 1, '1.1 Python语言特点', 'Python是一门解释型、面向对象、动态数据类型的高级程序设计语言。它具有简洁易读、功能强大、应用广泛等特点。', 2, 1200, 1),
(1, 1, '1.2 安装Python与IDE', '介绍如何在Windows、Mac、Linux系统上安装Python，以及PyCharm、VS Code等常用IDE的配置。', 3, 1800, 1),
(1, NULL, '第二章：Python基础语法', NULL, 4, 0, 0),
(1, 4, '2.1 变量与数据类型', '学习Python的基本数据类型：数字、字符串、列表、元组、字典、集合等。', 5, 2400, 0),
(1, 4, '2.2 运算符与表达式', '掌握算术运算符、比较运算符、逻辑运算符、位运算符等的使用。', 6, 1500, 0),
(1, 4, '2.3 条件语句与循环', '学习if-elif-else条件判断、for循环、while循环、break和continue语句。', 7, 2100, 0),
(1, NULL, '第三章：函数与模块', NULL, 8, 0, 0),
(1, 8, '3.1 函数定义与调用', '学习如何定义函数、传递参数、返回值、默认参数、可变参数等。', 9, 2700, 0),
(1, 8, '3.2 模块与包', '了解Python模块的导入、标准库的使用、第三方库的安装。', 10, 1800, 0);

-- 数据结构与算法 课程章节
INSERT INTO `chapter` (`course_id`, `parent_id`, `title`, `content`, `sort_order`, `duration`, `is_free`) VALUES
(2, NULL, '第一章：算法基础', NULL, 1, 0, 1),
(2, 11, '1.1 算法复杂度分析', '学习时间复杂度和空间复杂度的概念，掌握大O表示法。', 2, 2100, 1),
(2, 11, '1.2 递归与分治', '理解递归的原理，学习经典递归问题和分治算法。', 3, 2400, 0),
(2, NULL, '第二章：排序算法', NULL, 4, 0, 0),
(2, 14, '2.1 冒泡排序与选择排序', '学习基础排序算法的原理和实现。', 5, 1800, 0),
(2, 14, '2.2 快速排序与归并排序', '掌握高效排序算法的思想和应用。', 6, 2700, 0),
(2, NULL, '第三章：数据结构', NULL, 7, 0, 0),
(2, 17, '3.1 栈与队列', '学习栈和队列的基本操作和应用场景。', 8, 2100, 0),
(2, 17, '3.2 链表', '掌握单链表、双链表、循环链表的实现。', 9, 2400, 0),
(2, 17, '3.3 树与二叉树', '学习树的基本概念、二叉树的遍历、二叉搜索树。', 10, 3000, 0);

-- Web前端开发 课程章节
INSERT INTO `chapter` (`course_id`, `parent_id`, `title`, `content`, `sort_order`, `duration`, `is_free`) VALUES
(3, NULL, '第一章：HTML基础', NULL, 1, 0, 1),
(3, 21, '1.1 HTML标签与文档结构', '学习HTML的基本标签、文档结构、语义化标签。', 2, 1800, 1),
(3, 21, '1.2 表单与多媒体', '掌握表单元素、音频视频嵌入等。', 3, 2100, 0),
(3, NULL, '第二章：CSS样式设计', NULL, 4, 0, 0),
(3, 24, '2.1 CSS选择器与盒模型', '学习CSS选择器、盒模型、定位布局。', 5, 2400, 0),
(3, 24, '2.2 Flex布局与Grid布局', '掌握现代CSS布局技术。', 6, 2700, 0),
(3, NULL, '第三章：JavaScript编程', NULL, 7, 0, 0),
(3, 27, '3.1 JavaScript基础语法', '学习变量、数据类型、函数、对象等基础知识。', 8, 3000, 0),
(3, 27, '3.2 DOM操作与事件处理', '掌握DOM操作、事件监听、异步编程。', 9, 3300, 0),
(3, NULL, '第四章：Vue.js框架', NULL, 10, 0, 0),
(3, 30, '4.1 Vue基础与组件', '学习Vue实例、模板语法、组件开发。', 11, 3600, 0);

-- ========================================
-- 3. 题库数据 (question_bank)
-- ========================================

-- Python编程基础 题目
INSERT INTO `question_bank` (`course_id`, `chapter_id`, `question_type`, `question`, `options`, `answer`, `explanation`, `difficulty`, `score`, `creator_id`) VALUES
(1, 5, 'single_choice', 'Python中哪个数据类型是不可变的？', '["A. 列表(list)", "B. 字典(dict)", "C. 元组(tuple)", "D. 集合(set)"]', 'C', '元组(tuple)是不可变的数据类型，一旦创建就不能修改。列表、字典、集合都是可变的。', 'easy', 10, 2),
(1, 5, 'single_choice', '以下哪个不是Python的基本数据类型？', '["A. int", "B. float", "C. char", "D. str"]', 'C', 'Python没有char类型，字符被视为长度为1的字符串。', 'easy', 10, 2),
(1, 6, 'single_choice', 'Python中 // 运算符的作用是？', '["A. 普通除法", "B. 整数除法(向下取整)", "C. 取余数", "D. 幂运算"]', 'B', '// 是整数除法运算符，会向下取整。例如：7 // 2 = 3', 'medium', 10, 2),
(1, 7, 'multiple_choice', '以下哪些是Python中的循环语句？（多选）', '["A. for", "B. while", "C. loop", "D. repeat"]', '["A", "B"]', 'Python中只有for和while两种循环语句。', 'easy', 15, 2),
(1, 9, 'single_choice', '定义一个带默认参数的函数，正确的是？', '["A. def func(a=1, b):", "B. def func(a, b=1):", "C. def func(a=1, b=2):", "D. B和C都正确"]', 'D', '默认参数必须放在非默认参数之后。B和C都是正确的写法。', 'medium', 10, 2);

-- 数据结构与算法 题目
INSERT INTO `question_bank` (`course_id`, `chapter_id`, `question_type`, `question`, `options`, `answer`, `explanation`, `difficulty`, `score`, `creator_id`) VALUES
(2, 12, 'single_choice', '以下算法的时间复杂度为O(n²)的是？', '["A. 二分查找", "B. 快速排序(平均)", "C. 冒泡排序", "D. 归并排序"]', 'C', '冒泡排序的时间复杂度为O(n²)，而二分查找为O(log n)，快速排序平均为O(n log n)，归并排序为O(n log n)。', 'medium', 10, 2),
(2, 15, 'single_choice', '冒泡排序的基本思想是？', '["A. 每次找出最小元素", "B. 相邻元素两两比较交换", "C. 分而治之", "D. 随机选择基准"]', 'B', '冒泡排序通过相邻元素的两两比较和交换，将最大（或最小）元素逐步移到序列的一端。', 'easy', 10, 2),
(2, 18, 'single_choice', '栈的特点是？', '["A. 先进先出(FIFO)", "B. 后进先出(LIFO)", "C. 随机访问", "D. 双端操作"]', 'B', '栈是后进先出(LIFO)的数据结构，最后压入的元素最先弹出。', 'easy', 10, 2),
(2, 19, 'single_choice', '链表相比数组的优势是？', '["A. 随机访问更快", "B. 插入删除更灵活", "C. 占用空间更小", "D. 遍历速度更快"]', 'B', '链表的插入和删除操作不需要移动大量元素，时间复杂度为O(1)，而数组为O(n)。但链表的随机访问效率较低。', 'medium', 10, 2);

-- Web前端开发 题目
INSERT INTO `question_bank` (`course_id`, `chapter_id`, `question_type`, `question`, `options`, `answer`, `explanation`, `difficulty`, `score`, `creator_id`) VALUES
(3, 22, 'single_choice', 'HTML5新增的语义化标签不包括？', '["A. <header>", "B. <footer>", "C. <section>", "D. <div>"]', 'D', '<div>是HTML4就有的标签，不是HTML5新增的。HTML5新增了header、footer、section、article、nav等语义化标签。', 'easy', 10, 2),
(3, 25, 'single_choice', 'CSS盒模型由内到外的顺序是？', '["A. content -> padding -> border -> margin", "B. content -> margin -> padding -> border", "C. padding -> content -> border -> margin", "D. margin -> border -> padding -> content"]', 'A', 'CSS盒模型从内到外依次是：内容(content)、内边距(padding)、边框(border)、外边距(margin)。', 'medium', 10, 2),
(3, 26, 'single_choice', 'Flex布局中，justify-content属性用于？', '["A. 垂直方向对齐", "B. 水平方向对齐", "C. 设置换行", "D. 设置弹性比例"]', 'B', 'justify-content用于设置主轴(默认为水平方向)上的对齐方式，而align-items用于交叉轴的对齐。', 'medium', 10, 2),
(3, 28, 'multiple_choice', 'JavaScript中声明变量的关键字有？（多选）', '["A. var", "B. let", "C. const", "D. define"]', '["A", "B", "C"]', 'JavaScript中可以使用var、let、const声明变量，其中let和const是ES6新增的。', 'easy', 15, 2);

-- ========================================
-- 4. 知识库文档数据 (kb_document)
-- ========================================

INSERT INTO `kb_document` (`title`, `file_name`, `file_url`, `file_type`, `file_size`, `category`, `upload_user_id`, `course_id`, `status`, `description`) VALUES
('Python官方文档精选', 'python_docs.pdf', '/uploads/docs/python_docs.pdf', 'pdf', 2048576, 'Python', 2, 1, 1, 'Python官方文档的核心章节整理，包含语法、标准库等内容。'),
('数据结构与算法图解', 'algorithm_visual.pdf', '/uploads/docs/algorithm_visual.pdf', 'pdf', 3145728, '算法', 2, 2, 1, '通过图解的方式讲解常用数据结构和算法，易于理解。'),
('JavaScript ES6特性', 'es6_features.md', '/uploads/docs/es6_features.md', 'md', 102400, 'JavaScript', 2, 3, 1, 'ES6新特性详解，包括箭头函数、Promise、解构赋值等。'),
('机器学习数学基础', 'ml_math.pdf', '/uploads/docs/ml_math.pdf', 'pdf', 4194304, '数学', 2, 4, 1, '机器学习所需的数学知识，包括线性代数、概率论、微积分。'),
('MySQL优化实战', 'mysql_optimization.pdf', '/uploads/docs/mysql_optimization.pdf', 'pdf', 1572864, '数据库', 2, 5, 1, 'MySQL数据库性能优化实战指南，包括索引优化、查询优化等。');

-- ========================================
-- 5. 系统公告数据 (announcement)
-- ========================================

INSERT INTO `announcement` (`title`, `content`, `type`, `priority`, `publisher_id`, `status`, `publish_time`) VALUES
('🎉 系统正式上线', '欢迎使用AI智能助教系统！本系统基于先进的大模型技术，为您提供24小时在线答疑、智能练习推荐、个性化学习报告等服务。祝您学习愉快！', 'system', 2, 1, 1, NOW()),
('📚 新课程上线通知', 'Python编程基础、数据结构与算法、Web前端开发等6门精品课程已上线，快来学习吧！', 'course', 1, 1, 1, NOW()),
('🔧 系统维护通知', '本系统将于本周六凌晨2:00-4:00进行系统维护升级，期间可能无法访问，请提前安排学习时间。', 'system', 1, 1, 1, DATE_ADD(NOW(), INTERVAL 3 DAY)),
('🎓 学习小技巧', '建议每天学习1-2小时，使用AI助教解决疑问，完成课后练习巩固知识。坚持就是胜利！', 'event', 0, 1, 1, NOW()),
('💡 AI答疑功能介绍', 'AI助教支持课程相关问题咨询、代码debug、算法讲解等。提问时尽量描述清楚问题，可以获得更准确的答案。', 'system', 1, 1, 1, NOW());

-- ========================================
-- 6. 用户选课数据 (user_course) - 为现有学生分配课程
-- ========================================

-- 假设学生ID为3，4（从init.sql和之前注册的用户）
-- 使用 INSERT IGNORE 避免重复插入报错
INSERT IGNORE INTO `user_course` (`user_id`, `course_id`, `progress`, `last_learn_chapter_id`, `total_study_time`, `enroll_time`, `last_study_time`) VALUES
(3, 1, 35.50, 5, 7200, DATE_SUB(NOW(), INTERVAL 15 DAY), NOW()),
(3, 2, 12.30, 12, 3600, DATE_SUB(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY)),
(3, 3, 68.90, 28, 12600, DATE_SUB(NOW(), INTERVAL 25 DAY), NOW());

-- 为用户ID 4添加选课（如果存在）
INSERT IGNORE INTO `user_course` (`user_id`, `course_id`, `progress`, `last_learn_chapter_id`, `total_study_time`, `enroll_time`, `last_study_time`) VALUES
(4, 1, 20.00, 3, 4800, DATE_SUB(NOW(), INTERVAL 8 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY)),
(4, 4, 5.50, NULL, 1200, DATE_SUB(NOW(), INTERVAL 3 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY));

-- ========================================
-- 插入完成提示
-- ========================================

SELECT '========================================' AS '';
SELECT '✅ 测试数据插入完成!' AS 'Status';
SELECT '========================================' AS '';
SELECT CONCAT('课程数量: ', COUNT(*)) AS 'Info' FROM course;
SELECT CONCAT('章节数量: ', COUNT(*)) AS 'Info' FROM chapter;
SELECT CONCAT('题目数量: ', COUNT(*)) AS 'Info' FROM question_bank;
SELECT CONCAT('知识库文档: ', COUNT(*)) AS 'Info' FROM kb_document;
SELECT CONCAT('系统公告: ', COUNT(*)) AS 'Info' FROM announcement;
SELECT '========================================' AS '';
