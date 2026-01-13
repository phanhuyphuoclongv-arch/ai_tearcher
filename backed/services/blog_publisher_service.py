"""
多平台博客发布服务
支持: CSDN, 掘金, 知乎, Notion, GitHub, Telegram
"""
import httpx
import base64
import json
import re
from typing import Dict, Any, Optional
from datetime import datetime


class BlogPublisherService:
    """多平台博客发布服务"""

    def __init__(self):
        self.timeout = 30.0

    async def publish(self, platform: str, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布博客到指定平台"""
        publishers = {
            'csdn': self._publish_to_csdn,
            'juejin': self._publish_to_juejin,
            'zhihu': self._publish_to_zhihu,
            'notion': self._publish_to_notion,
            'github': self._publish_to_github,
            'telegram': self._publish_to_telegram
        }

        publisher = publishers.get(platform)
        if not publisher:
            raise ValueError(f"不支持的平台: {platform}")

        return await publisher(blog_data, config)

    async def test_connection(self, platform: str, config: Dict[str, Any]) -> bool:
        """测试平台连接"""
        testers = {
            'csdn': self._test_csdn,
            'juejin': self._test_juejin,
            'zhihu': self._test_zhihu,
            'notion': self._test_notion,
            'github': self._test_github,
            'telegram': self._test_telegram
        }

        tester = testers.get(platform)
        if not tester:
            raise ValueError(f"不支持的平台: {platform}")

        return await tester(config)

    # ==================== CSDN ====================
    async def _publish_to_csdn(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到CSDN"""
        cookie = config.get('cookie')
        if not cookie:
            raise ValueError("CSDN Cookie未配置")

        # CSDN发布API
        url = "https://blog-console-api.csdn.net/v1/postedit/saveArticle"

        # 分类映射
        category_map = {
            'ai': '5',  # 人工智能
            'backend': '2',  # 后端
            'frontend': '1',  # 前端
            'database': '3'  # 数据库
        }

        headers = {
            'Cookie': cookie,
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        payload = {
            'title': blog_data['title'],
            'markdowncontent': blog_data['content'],
            'content': self._markdown_to_html(blog_data['content']),
            'readType': 'public',
            'tags': ','.join(blog_data.get('tags', [])),
            'categories': category_map.get(config.get('category', 'ai'), '5'),
            'type': 'original',
            'status': 0  # 0=发布, 2=草稿
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            result = response.json()

            if result.get('code') == 200:
                article_id = result.get('data', {}).get('id')
                return {
                    'success': True,
                    'url': f"https://blog.csdn.net/article/details/{article_id}",
                    'article_id': article_id
                }
            else:
                raise Exception(result.get('msg', 'CSDN发布失败'))

    async def _test_csdn(self, config: Dict[str, Any]) -> bool:
        """测试CSDN连接"""
        cookie = config.get('cookie')
        if not cookie:
            print("[CSDN测试] Cookie为空")
            return False

        url = "https://blog-console-api.csdn.net/v1/user/info"
        headers = {
            'Cookie': cookie,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://blog.csdn.net/',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Origin': 'https://blog.csdn.net'
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout, verify=False) as client:
                response = await client.get(url, headers=headers)
                print(f"[CSDN测试] 状态码: {response.status_code}")
                print(f"[CSDN测试] 响应: {response.text[:200] if response.text else 'empty'}")
                return response.status_code == 200
        except Exception as e:
            print(f"[CSDN测试] 异常: {type(e).__name__}: {str(e)}")
            raise

    # ==================== 掘金 ====================
    async def _publish_to_juejin(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到掘金"""
        cookie = config.get('cookie')
        if not cookie:
            raise ValueError("掘金Cookie未配置")

        # 掘金分类ID
        category_map = {
            'frontend': '6809637767543259144',
            'backend': '6809637769959178254',
            'ai': '6809637773935378440',
            'tools': '6809637771511070734'
        }

        headers = {
            'Cookie': cookie,
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        # 1. 创建草稿
        draft_url = "https://api.juejin.cn/content_api/v1/article_draft/create"
        draft_payload = {
            'category_id': category_map.get(config.get('category', 'frontend')),
            'tag_ids': [],
            'link_url': '',
            'cover_image': '',
            'title': blog_data['title'],
            'brief_content': blog_data['content'][:100],
            'edit_type': 10,  # markdown
            'html_content': 'deprecated',
            'mark_content': blog_data['content']
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # 创建草稿
            response = await client.post(draft_url, json=draft_payload, headers=headers)
            result = response.json()

            if result.get('err_no') != 0:
                raise Exception(result.get('err_msg', '创建草稿失败'))

            draft_id = result.get('data', {}).get('id')

            # 2. 发布文章
            publish_url = "https://api.juejin.cn/content_api/v1/article/publish"
            publish_payload = {'draft_id': draft_id}

            response = await client.post(publish_url, json=publish_payload, headers=headers)
            result = response.json()

            if result.get('err_no') == 0:
                article_id = result.get('data', {}).get('article_id')
                return {
                    'success': True,
                    'url': f"https://juejin.cn/post/{article_id}",
                    'article_id': article_id
                }
            else:
                raise Exception(result.get('err_msg', '掘金发布失败'))

    async def _test_juejin(self, config: Dict[str, Any]) -> bool:
        """测试掘金连接"""
        cookie = config.get('cookie')
        if not cookie:
            return False

        url = "https://api.juejin.cn/user_api/v1/user/get"
        headers = {'Cookie': cookie}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=headers)
            result = response.json()
            return result.get('err_no') == 0

    # ==================== 知乎 ====================
    async def _publish_to_zhihu(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到知乎专栏"""
        cookie = config.get('cookie')
        if not cookie:
            raise ValueError("知乎Cookie未配置")

        headers = {
            'Cookie': cookie,
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        # 创建文章草稿
        draft_url = "https://zhuanlan.zhihu.com/api/articles/drafts"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # 创建草稿
            response = await client.post(draft_url, json={}, headers=headers)
            result = response.json()
            draft_id = result.get('id')

            if not draft_id:
                raise Exception('创建知乎草稿失败')

            # 更新草稿内容
            update_url = f"https://zhuanlan.zhihu.com/api/articles/{draft_id}/draft"
            update_payload = {
                'title': blog_data['title'],
                'content': self._markdown_to_html(blog_data['content']),
                'table_of_contents': False
            }

            await client.patch(update_url, json=update_payload, headers=headers)

            # 发布文章
            publish_url = f"https://zhuanlan.zhihu.com/api/articles/{draft_id}/publish"
            response = await client.put(publish_url, json={}, headers=headers)

            if response.status_code == 200:
                return {
                    'success': True,
                    'url': f"https://zhuanlan.zhihu.com/p/{draft_id}",
                    'article_id': draft_id
                }
            else:
                raise Exception('知乎发布失败')

    async def _test_zhihu(self, config: Dict[str, Any]) -> bool:
        """测试知乎连接"""
        cookie = config.get('cookie')
        if not cookie:
            return False

        url = "https://www.zhihu.com/api/v4/me"
        headers = {'Cookie': cookie}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=headers)
            return response.status_code == 200

    # ==================== Notion ====================
    async def _publish_to_notion(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到Notion"""
        token = config.get('token')
        database_id = config.get('databaseId')

        if not token or not database_id:
            raise ValueError("Notion配置不完整")

        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'Notion-Version': '2022-06-28'
        }

        # 将Markdown转换为Notion blocks
        blocks = self._markdown_to_notion_blocks(blog_data['content'])

        payload = {
            'parent': {'database_id': database_id},
            'properties': {
                'Name': {'title': [{'text': {'content': blog_data['title']}}]},
                'Tags': {'multi_select': [{'name': tag} for tag in blog_data.get('tags', [])[:5]]},
                'Created': {'date': {'start': datetime.now().isoformat()}}
            },
            'children': blocks[:100]  # Notion限制100个blocks
        }

        url = "https://api.notion.com/v1/pages"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            result = response.json()

            if response.status_code == 200:
                page_id = result.get('id', '').replace('-', '')
                return {
                    'success': True,
                    'url': f"https://notion.so/{page_id}",
                    'page_id': page_id
                }
            else:
                raise Exception(result.get('message', 'Notion发布失败'))

    async def _test_notion(self, config: Dict[str, Any]) -> bool:
        """测试Notion连接"""
        token = config.get('token')
        if not token:
            return False

        url = "https://api.notion.com/v1/users/me"
        headers = {
            'Authorization': f'Bearer {token}',
            'Notion-Version': '2022-06-28'
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=headers)
            return response.status_code == 200

    # ==================== GitHub ====================
    async def _publish_to_github(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到GitHub仓库"""
        token = config.get('token')
        repo = config.get('repo')
        branch = config.get('branch', 'main')
        path = config.get('path', '_posts/')

        if not token or not repo:
            raise ValueError("GitHub配置不完整")

        headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }

        # 生成文件名
        date_str = datetime.now().strftime('%Y-%m-%d')
        safe_title = re.sub(r'[^\w\-]', '-', blog_data['title'])[:50]
        filename = f"{path}{date_str}-{safe_title}.md"

        # 添加Jekyll front matter
        front_matter = f"""---
title: "{blog_data['title']}"
date: {datetime.now().isoformat()}
tags: [{', '.join(blog_data.get('tags', []))}]
---

"""
        content = front_matter + blog_data['content']
        content_base64 = base64.b64encode(content.encode()).decode()

        url = f"https://api.github.com/repos/{repo}/contents/{filename}"

        payload = {
            'message': f"Add blog post: {blog_data['title']}",
            'content': content_base64,
            'branch': branch
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.put(url, json=payload, headers=headers)
            result = response.json()

            if response.status_code in [200, 201]:
                return {
                    'success': True,
                    'url': result.get('content', {}).get('html_url', ''),
                    'sha': result.get('content', {}).get('sha', '')
                }
            else:
                raise Exception(result.get('message', 'GitHub发布失败'))

    async def _test_github(self, config: Dict[str, Any]) -> bool:
        """测试GitHub连接"""
        token = config.get('token')
        repo = config.get('repo')
        if not token or not repo:
            return False

        url = f"https://api.github.com/repos/{repo}"
        headers = {'Authorization': f'token {token}'}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=headers)
            return response.status_code == 200

    # ==================== Telegram ====================
    async def _publish_to_telegram(self, blog_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """发布到Telegram频道"""
        bot_token = config.get('botToken')
        channel_id = config.get('channelId')

        if not bot_token or not channel_id:
            raise ValueError("Telegram配置不完整")

        # 格式化消息
        message = f"📝 *{self._escape_markdown(blog_data['title'])}*\n\n"

        # 截取内容摘要
        content = blog_data['content'][:3000]
        message += self._escape_markdown(content)

        if blog_data.get('tags'):
            tags = ' '.join([f"#{tag}" for tag in blog_data['tags']])
            message += f"\n\n{tags}"

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            'chat_id': channel_id,
            'text': message,
            'parse_mode': 'MarkdownV2',
            'disable_web_page_preview': False
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload)
            result = response.json()

            if result.get('ok'):
                msg_id = result.get('result', {}).get('message_id')
                return {
                    'success': True,
                    'url': f"https://t.me/{channel_id.replace('@', '')}/{msg_id}" if channel_id.startswith('@') else '',
                    'message_id': msg_id
                }
            else:
                raise Exception(result.get('description', 'Telegram发布失败'))

    async def _test_telegram(self, config: Dict[str, Any]) -> bool:
        """测试Telegram连接"""
        bot_token = config.get('botToken')
        if not bot_token:
            return False

        url = f"https://api.telegram.org/bot{bot_token}/getMe"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url)
            result = response.json()
            return result.get('ok', False)

    # ==================== 辅助方法 ====================
    def _markdown_to_html(self, markdown_text: str) -> str:
        """简单的Markdown转HTML"""
        import re
        html = markdown_text
        # 标题
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        # 粗体和斜体
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
        # 代码块
        html = re.sub(r'```(\w*)\n(.*?)```', r'<pre><code>\2</code></pre>', html, flags=re.DOTALL)
        html = re.sub(r'`(.+?)`', r'<code>\1</code>', html)
        # 段落
        html = re.sub(r'\n\n', '</p><p>', html)
        html = f'<p>{html}</p>'
        return html

    def _markdown_to_notion_blocks(self, markdown_text: str) -> list:
        """将Markdown转换为Notion blocks"""
        blocks = []
        lines = markdown_text.split('\n')

        for line in lines:
            if not line.strip():
                continue

            if line.startswith('# '):
                blocks.append({
                    'type': 'heading_1',
                    'heading_1': {'rich_text': [{'text': {'content': line[2:]}}]}
                })
            elif line.startswith('## '):
                blocks.append({
                    'type': 'heading_2',
                    'heading_2': {'rich_text': [{'text': {'content': line[3:]}}]}
                })
            elif line.startswith('### '):
                blocks.append({
                    'type': 'heading_3',
                    'heading_3': {'rich_text': [{'text': {'content': line[4:]}}]}
                })
            elif line.startswith('- ') or line.startswith('* '):
                blocks.append({
                    'type': 'bulleted_list_item',
                    'bulleted_list_item': {'rich_text': [{'text': {'content': line[2:]}}]}
                })
            elif line.startswith('```'):
                continue  # 跳过代码块标记
            else:
                blocks.append({
                    'type': 'paragraph',
                    'paragraph': {'rich_text': [{'text': {'content': line[:2000]}}]}
                })

        return blocks

    def _escape_markdown(self, text: str) -> str:
        """转义Telegram MarkdownV2特殊字符"""
        special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
        for char in special_chars:
            text = text.replace(char, f'\\{char}')
        return text


# 单例
blog_publisher_service = BlogPublisherService()


def get_blog_publisher_service() -> BlogPublisherService:
    return blog_publisher_service
