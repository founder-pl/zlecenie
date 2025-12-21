"""
Zlecenie.net - Email background tasks
"""
from celery import shared_task
from typing import List, Optional
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from jinja2 import Template
import asyncio

from app.core.config import settings


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def send_email_async(
    to: str,
    subject: str,
    html_content: str,
    text_content: Optional[str] = None
):
    """Send email asynchronously."""
    message = MIMEMultipart("alternative")
    message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    message["To"] = to
    message["Subject"] = subject
    
    if text_content:
        message.attach(MIMEText(text_content, "plain"))
    message.attach(MIMEText(html_content, "html"))
    
    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER or None,
            password=settings.SMTP_PASSWORD or None,
            use_tls=settings.SMTP_PORT == 465,
            start_tls=settings.SMTP_PORT == 587
        )
        return True
    except Exception as e:
        print(f"Email send error: {e}")
        return False


@shared_task(name="app.tasks.email_tasks.send_welcome_email")
def send_welcome_email(user_email: str, user_name: str):
    """Send welcome email to new user."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #10B981, #059669); color: white; padding: 30px; text-align: center; border-radius: 8px 8px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px; }}
            .button {{ display: inline-block; background: #10B981; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin: 20px 0; }}
            .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Witaj na Zlecenie.net!</h1>
            </div>
            <div class="content">
                <p>Cześć {user_name},</p>
                <p>Dziękujemy za rejestrację na platformie <strong>Zlecenie.net</strong> - miejscu, gdzie zlecenie staje się umową.</p>
                <p>Co możesz teraz zrobić:</p>
                <ul>
                    <li>🔍 Przeglądaj dostępne zlecenia</li>
                    <li>📝 Stwórz swoje pierwsze zlecenie</li>
                    <li>✅ Zweryfikuj swoje konto firmowe</li>
                    <li>⭐ Uzupełnij profil wykonawcy</li>
                </ul>
                <a href="https://zlecenie.net/dashboard" class="button">Przejdź do panelu</a>
                <p>W razie pytań jesteśmy do dyspozycji!</p>
                <p>Zespół Zlecenie.net</p>
            </div>
            <div class="footer">
                <p>© 2024 Zlecenie.net - Gdzie zlecenie staje się umową</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    result = run_async(send_email_async(
        to=user_email,
        subject="Witaj na Zlecenie.net! 🎉",
        html_content=html,
        text_content=f"Cześć {user_name}, dziękujemy za rejestrację na Zlecenie.net!"
    ))
    
    return f"Welcome email sent to {user_email}: {result}"


@shared_task(name="app.tasks.email_tasks.send_offer_notification")
def send_offer_notification(
    client_email: str,
    client_name: str,
    order_title: str,
    contractor_name: str,
    proposed_price: float
):
    """Send notification about new offer."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #3B82F6; color: white; padding: 20px; text-align: center; border-radius: 8px 8px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px; }}
            .offer-box {{ background: white; border: 1px solid #e5e5e5; border-radius: 8px; padding: 20px; margin: 20px 0; }}
            .price {{ font-size: 24px; color: #10B981; font-weight: bold; }}
            .button {{ display: inline-block; background: #3B82F6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>📩 Nowa oferta na Twoje zlecenie</h2>
            </div>
            <div class="content">
                <p>Cześć {client_name},</p>
                <p>Masz nową ofertę na zlecenie:</p>
                
                <div class="offer-box">
                    <h3>{order_title}</h3>
                    <p><strong>Wykonawca:</strong> {contractor_name}</p>
                    <p><strong>Proponowana cena:</strong></p>
                    <p class="price">{proposed_price:.2f} PLN</p>
                </div>
                
                <a href="https://zlecenie.net/orders" class="button">Zobacz ofertę</a>
                
                <p>Zespół Zlecenie.net</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    result = run_async(send_email_async(
        to=client_email,
        subject=f"Nowa oferta na: {order_title}",
        html_content=html
    ))
    
    return f"Offer notification sent: {result}"


@shared_task(name="app.tasks.email_tasks.send_milestone_approved")
def send_milestone_approved(
    contractor_email: str,
    contractor_name: str,
    milestone_title: str,
    amount: float
):
    """Send notification about approved milestone."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #10B981; color: white; padding: 20px; text-align: center; border-radius: 8px 8px 0 0; }}
            .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px; }}
            .amount {{ font-size: 32px; color: #10B981; font-weight: bold; text-align: center; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>✅ Etap zatwierdzony - wypłata w drodze!</h2>
            </div>
            <div class="content">
                <p>Cześć {contractor_name},</p>
                <p>Świetna wiadomość! Etap <strong>"{milestone_title}"</strong> został zatwierdzony przez klienta.</p>
                
                <p class="amount">{amount:.2f} PLN</p>
                
                <p>Środki zostaną przelane na Twoje konto w ciągu 1-2 dni roboczych.</p>
                
                <p>Gratulacje i powodzenia w dalszej pracy!</p>
                <p>Zespół Zlecenie.net</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    result = run_async(send_email_async(
        to=contractor_email,
        subject=f"💰 Wypłata {amount:.2f} PLN - etap zatwierdzony",
        html_content=html
    ))
    
    return f"Milestone approved notification sent: {result}"
