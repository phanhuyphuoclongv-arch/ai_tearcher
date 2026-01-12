import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import settings
import random
import string


def generate_code(length=6):
    """生成随机验证码"""
    return ''.join(random.choices(string.digits, k=length))


def send_email(to_email: str, subject: str, content: str, is_html: bool = False):
    """
    发送邮件
    :param to_email: 收件人邮箱
    :param subject: 邮件主题
    :param content: 邮件内容
    :param is_html: 是否为HTML格式
    """
    try:
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = settings.EMAIL_FROM
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # 添加邮件内容
        if is_html:
            msg.attach(MIMEText(content, 'html', 'utf-8'))
        else:
            msg.attach(MIMEText(content, 'plain', 'utf-8'))
        
        # 连接SMTP服务器并发送
        if settings.SMTP_PORT == 465:
            # 使用SSL连接（QQ邮箱、163邮箱等）
            server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT)
        else:
            # 使用TLS连接（Gmail等）
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            server.starttls()
        
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        return True
    except Exception as e:
        print(f"邮件发送失败: {e}")
        return False


def send_verification_code(to_email: str, code: str, code_type: str = "注册"):
    """发送验证码邮件"""
    subject = f"【AI智能助教】{code_type}验证码"
    
    content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
            <div style="background: linear-gradient(135deg, #52c41a 0%, #95de64 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0;">🎓 AI智能助教系统</h1>
            </div>
            
            <div style="background-color: white; padding: 30px; border-radius: 0 0 10px 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <h2 style="color: #52c41a; margin-top: 0;">您的{code_type}验证码</h2>
                
                <p>您好，</p>
                
                <p>您正在进行<strong>{code_type}</strong>操作，验证码为：</p>
                
                <div style="background-color: #f5f5f5; padding: 20px; text-align: center; margin: 20px 0; border-radius: 8px;">
                    <h1 style="color: #52c41a; font-size: 36px; letter-spacing: 8px; margin: 0;">{code}</h1>
                </div>
                
                <p style="color: #999; font-size: 14px;">
                    <strong>注意：</strong>
                    <br>• 验证码有效期为 <span style="color: #ff4d4f;">10分钟</span>
                    <br>• 请勿将验证码告知他人
                    <br>• 如非本人操作，请忽略此邮件
                </p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                
                <p style="color: #999; font-size: 12px; text-align: center;">
                    此邮件由系统自动发送，请勿直接回复<br>
                    © 2025 AI智能助教系统
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return send_email(to_email, subject, content, is_html=True)


def send_password_reset_email(to_email: str, reset_link: str):
    """发送密码重置邮件"""
    subject = "【AI智能助教】密码重置链接"
    
    content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
            <div style="background: linear-gradient(135deg, #52c41a 0%, #95de64 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                <h1 style="color: white; margin: 0;">🎓 AI智能助教系统</h1>
            </div>
            
            <div style="background-color: white; padding: 30px; border-radius: 0 0 10px 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <h2 style="color: #52c41a; margin-top: 0;">密码重置请求</h2>
                
                <p>您好，</p>
                
                <p>我们收到了您的密码重置请求。请点击下面的按钮重置密码：</p>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_link}" style="background: linear-gradient(135deg, #52c41a 0%, #95de64 100%); color: white; padding: 15px 40px; text-decoration: none; border-radius: 8px; display: inline-block; font-weight: bold;">
                        重置密码
                    </a>
                </div>
                
                <p style="color: #999; font-size: 14px;">
                    <strong>注意：</strong>
                    <br>• 此链接有效期为 <span style="color: #ff4d4f;">30分钟</span>
                    <br>• 如非本人操作，请忽略此邮件
                    <br>• 为了您的账号安全，请勿将此链接告知他人
                </p>
                
                <p style="color: #999; font-size: 12px; margin-top: 20px;">
                    如果按钮无法点击，请复制以下链接到浏览器：<br>
                    <a href="{reset_link}" style="color: #52c41a; word-break: break-all;">{reset_link}</a>
                </p>
                
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                
                <p style="color: #999; font-size: 12px; text-align: center;">
                    此邮件由系统自动发送，请勿直接回复<br>
                    © 2025 AI智能助教系统
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return send_email(to_email, subject, content, is_html=True)
