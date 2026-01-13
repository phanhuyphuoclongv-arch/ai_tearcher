"""
CSDN自动发布服务
使用DrissionPage绕过反爬虫机制
"""
import time
import random
import asyncio
from typing import Dict, Any, Optional
from pathlib import Path
import json


class CSDNAutoPublisher:
    """
    CSDN自动发布器
    使用DrissionPage接管浏览器，绕过反爬虫检测
    """

    def __init__(self):
        self.page = None
        self.is_logged_in = False
        self.browser_ready = False

    def _random_delay(self, min_sec: float = 0.5, max_sec: float = 2.0):
        """随机延迟，模拟人类操作"""
        time.sleep(random.uniform(min_sec, max_sec))

    def init_browser(self, headless: bool = False) -> bool:
        """
        初始化浏览器

        Args:
            headless: 是否无头模式（建议False，更容易绕过检测）

        Returns:
            是否初始化成功
        """
        try:
            from DrissionPage import ChromiumPage, ChromiumOptions

            # 配置浏览器选项
            options = ChromiumOptions()

            if headless:
                options.headless(True)

            # 设置窗口大小
            options.set_argument('--window-size=1920,1080')

            # 禁用自动化检测标记
            options.set_argument('--disable-blink-features=AutomationControlled')

            # 设置User-Agent
            options.set_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

            # 创建页面对象
            self.page = ChromiumPage(options)
            self.browser_ready = True

            print("[CSDN自动化] 浏览器初始化成功")
            return True

        except Exception as e:
            print(f"[CSDN自动化] 浏览器初始化失败: {e}")
            return False

    def login_with_cookie(self, cookie_str: str) -> bool:
        """
        使用Cookie登录CSDN

        Args:
            cookie_str: Cookie字符串

        Returns:
            是否登录成功
        """
        if not self.browser_ready:
            if not self.init_browser():
                return False

        try:
            # 先访问CSDN主页
            self.page.get('https://www.csdn.net')
            self._random_delay(1, 2)

            # 解析并设置Cookie
            cookies = self._parse_cookie_string(cookie_str)
            for cookie in cookies:
                try:
                    self.page.set.cookies(cookie)
                except:
                    pass

            # 刷新页面使Cookie生效
            self.page.refresh()
            self._random_delay(2, 3)

            # 验证登录状态
            self.is_logged_in = self._check_login_status()

            if self.is_logged_in:
                print("[CSDN自动化] Cookie登录成功")
            else:
                print("[CSDN自动化] Cookie登录失败，请检查Cookie是否有效")

            return self.is_logged_in

        except Exception as e:
            print(f"[CSDN自动化] Cookie登录异常: {e}")
            return False

    def _parse_cookie_string(self, cookie_str: str) -> list:
        """解析Cookie字符串为列表"""
        cookies = []
        for item in cookie_str.split(';'):
            item = item.strip()
            if '=' in item:
                name, value = item.split('=', 1)
                cookies.append({
                    'name': name.strip(),
                    'value': value.strip(),
                    'domain': '.csdn.net'
                })
        return cookies

    def _check_login_status(self) -> bool:
        """检查是否已登录"""
        try:
            # 访问个人中心页面
            self.page.get('https://i.csdn.net/')
            self._random_delay(1, 2)

            # 检查是否有登录按钮（未登录状态）
            login_btn = self.page.ele('text:登录', timeout=2)
            if login_btn:
                return False

            # 检查是否有用户头像或昵称（已登录状态）
            user_info = self.page.ele('.user-info', timeout=2) or \
                       self.page.ele('.avatar', timeout=2) or \
                       self.page.ele('@class=user-name', timeout=2)

            return user_info is not None

        except:
            return False

    def publish(self, title: str, content: str, tags: list = None, category: str = 'ai') -> Dict[str, Any]:
        """
        发布文章到CSDN

        Args:
            title: 文章标题
            content: 文章内容（Markdown格式）
            tags: 标签列表
            category: 分类

        Returns:
            发布结果
        """
        if not self.browser_ready:
            return {'success': False, 'error': '浏览器未初始化'}

        if not self.is_logged_in:
            return {'success': False, 'error': '未登录，请先设置Cookie'}

        try:
            # 1. 打开Markdown编辑器
            print("[CSDN自动化] 打开编辑器...")
            self.page.get('https://editor.csdn.net/md/')
            self._random_delay(3, 5)

            # 等待编辑器加载
            editor_loaded = self._wait_for_editor()
            if not editor_loaded:
                return {'success': False, 'error': '编辑器加载超时'}

            # 2. 输入标题
            print("[CSDN自动化] 输入标题...")
            title_success = self._input_title(title)
            if not title_success:
                return {'success': False, 'error': '标题输入失败'}

            self._random_delay(0.5, 1)

            # 3. 输入内容
            print("[CSDN自动化] 输入内容...")
            content_success = self._input_content(content)
            if not content_success:
                return {'success': False, 'error': '内容输入失败'}

            self._random_delay(1, 2)

            # 4. 点击发布按钮
            print("[CSDN自动化] 点击发布...")
            publish_btn_success = self._click_publish_button()
            if not publish_btn_success:
                return {'success': False, 'error': '发布按钮点击失败'}

            self._random_delay(2, 3)

            # 5. 设置文章属性并确认发布
            print("[CSDN自动化] 设置文章属性...")
            confirm_success = self._confirm_publish(tags, category)
            if not confirm_success:
                return {'success': False, 'error': '确认发布失败'}

            self._random_delay(3, 5)

            # 6. 获取发布结果
            result = self._get_publish_result()

            return result

        except Exception as e:
            print(f"[CSDN自动化] 发布异常: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

    def _wait_for_editor(self, timeout: int = 30) -> bool:
        """等待编辑器加载完成"""
        try:
            # 等待编辑器容器出现
            editor = self.page.ele('.editor-container', timeout=timeout) or \
                    self.page.ele('.CodeMirror', timeout=timeout) or \
                    self.page.ele('#editor', timeout=timeout)
            return editor is not None
        except:
            return False

    def _input_title(self, title: str) -> bool:
        """输入文章标题"""
        try:
            # 尝试多种选择器找到标题输入框
            title_selectors = [
                'input.article-bar__title',
                'input[placeholder*="标题"]',
                '.title-input input',
                '#title',
                'input.title'
            ]

            title_input = None
            for selector in title_selectors:
                title_input = self.page.ele(selector, timeout=3)
                if title_input:
                    break

            if not title_input:
                print("[CSDN自动化] 未找到标题输入框")
                return False

            # 清空并输入标题
            title_input.clear()
            self._random_delay(0.2, 0.5)

            # 模拟人类输入
            for char in title:
                title_input.input(char)
                time.sleep(random.uniform(0.02, 0.08))

            return True

        except Exception as e:
            print(f"[CSDN自动化] 标题输入异常: {e}")
            return False

    def _input_content(self, content: str) -> bool:
        """输入文章内容"""
        try:
            # CSDN使用CodeMirror编辑器
            # 尝试多种方式输入内容

            # 方式1: 直接找到CodeMirror的textarea
            cm_textarea = self.page.ele('textarea.CodeMirror-textarea', timeout=3)
            if cm_textarea:
                cm_textarea.input(content)
                return True

            # 方式2: 找到编辑区域并点击后输入
            editor_area = self.page.ele('.CodeMirror-scroll', timeout=3) or \
                         self.page.ele('.editor-content', timeout=3)

            if editor_area:
                editor_area.click()
                self._random_delay(0.3, 0.5)

                # 使用键盘输入
                self.page.actions.type(content)
                return True

            # 方式3: 使用JavaScript直接设置内容
            js_result = self.page.run_js(f'''
                var editor = document.querySelector('.CodeMirror');
                if (editor && editor.CodeMirror) {{
                    editor.CodeMirror.setValue({json.dumps(content)});
                    return true;
                }}
                return false;
            ''')

            if js_result:
                return True

            print("[CSDN自动化] 未找到内容编辑区域")
            return False

        except Exception as e:
            print(f"[CSDN自动化] 内容输入异常: {e}")
            return False

    def _click_publish_button(self) -> bool:
        """点击发布按钮"""
        try:
            # 尝试多种选择器
            publish_selectors = [
                'button.btn-publish',
                'button:contains("发布")',
                '.publish-btn',
                'text:发布文章',
                'text:发布'
            ]

            publish_btn = None
            for selector in publish_selectors:
                publish_btn = self.page.ele(selector, timeout=3)
                if publish_btn:
                    break

            if not publish_btn:
                print("[CSDN自动化] 未找到发布按钮")
                return False

            publish_btn.click()
            return True

        except Exception as e:
            print(f"[CSDN自动化] 发布按钮点击异常: {e}")
            return False

    def _confirm_publish(self, tags: list = None, category: str = 'ai') -> bool:
        """确认发布并设置文章属性"""
        try:
            # 等待发布弹窗出现
            self._random_delay(1, 2)

            # 设置文章类型为原创
            original_radio = self.page.ele('text:原创', timeout=3) or \
                            self.page.ele('input[value="original"]', timeout=3)
            if original_radio:
                original_radio.click()
                self._random_delay(0.3, 0.5)

            # 设置标签
            if tags:
                tag_input = self.page.ele('input[placeholder*="标签"]', timeout=3) or \
                           self.page.ele('.tag-input', timeout=3)
                if tag_input:
                    for tag in tags[:5]:  # CSDN最多5个标签
                        tag_input.input(tag)
                        self._random_delay(0.2, 0.4)
                        tag_input.input('\n')
                        self._random_delay(0.2, 0.4)

            # 点击最终发布按钮
            confirm_selectors = [
                'button.btn-b-red',
                'button:contains("确认发布")',
                'button:contains("发布")',
                '.modal-footer button.btn-primary',
                'text:确认并发布'
            ]

            confirm_btn = None
            for selector in confirm_selectors:
                confirm_btn = self.page.ele(selector, timeout=3)
                if confirm_btn:
                    break

            if confirm_btn:
                confirm_btn.click()
                return True

            print("[CSDN自动化] 未找到确认发布按钮")
            return False

        except Exception as e:
            print(f"[CSDN自动化] 确认发布异常: {e}")
            return False

    def _get_publish_result(self) -> Dict[str, Any]:
        """获取发布结果"""
        try:
            self._random_delay(3, 5)

            # 检查是否发布成功（URL变化或出现成功提示）
            current_url = self.page.url

            # 如果URL包含article/details，说明发布成功
            if 'article/details' in current_url:
                article_id = current_url.split('/')[-1]
                return {
                    'success': True,
                    'url': current_url,
                    'article_id': article_id
                }

            # 检查成功提示
            success_msg = self.page.ele('text:发布成功', timeout=5) or \
                         self.page.ele('.success-tip', timeout=5)
            if success_msg:
                # 尝试获取文章链接
                article_link = self.page.ele('a[href*="article/details"]', timeout=3)
                if article_link:
                    url = article_link.attr('href')
                    return {
                        'success': True,
                        'url': url,
                        'article_id': url.split('/')[-1] if url else ''
                    }
                return {'success': True, 'url': '', 'article_id': ''}

            # 检查错误提示
            error_msg = self.page.ele('.error-tip', timeout=3) or \
                       self.page.ele('text:发布失败', timeout=3)
            if error_msg:
                return {'success': False, 'error': error_msg.text if hasattr(error_msg, 'text') else '发布失败'}

            return {'success': False, 'error': '无法确认发布结果'}

        except Exception as e:
            print(f"[CSDN自动化] 获取发布结果异常: {e}")
            return {'success': False, 'error': str(e)}

    def close(self):
        """关闭浏览器"""
        if self.page:
            try:
                self.page.quit()
            except:
                pass
            self.page = None
            self.browser_ready = False
            self.is_logged_in = False


# 全局实例（单例模式）
_csdn_publisher_instance = None


def get_csdn_auto_publisher() -> CSDNAutoPublisher:
    """获取CSDN自动发布器实例"""
    global _csdn_publisher_instance
    if _csdn_publisher_instance is None:
        _csdn_publisher_instance = CSDNAutoPublisher()
    return _csdn_publisher_instance


async def publish_to_csdn_auto(cookie: str, title: str, content: str, tags: list = None) -> Dict[str, Any]:
    """
    异步发布到CSDN（供API调用）

    Args:
        cookie: CSDN Cookie字符串
        title: 文章标题
        content: 文章内容
        tags: 标签列表

    Returns:
        发布结果
    """
    import asyncio

    def _sync_publish():
        publisher = get_csdn_auto_publisher()

        # 初始化浏览器（如果还没初始化）
        if not publisher.browser_ready:
            if not publisher.init_browser(headless=False):
                return {'success': False, 'error': '浏览器初始化失败'}

        # 登录（如果还没登录）
        if not publisher.is_logged_in:
            if not publisher.login_with_cookie(cookie):
                return {'success': False, 'error': 'Cookie登录失败，请检查Cookie是否有效'}

        # 发布文章
        return publisher.publish(title, content, tags)

    # 在线程池中运行同步代码
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _sync_publish)

    return result
