import resend
from flask import current_app

from app.sequenzy import send_via_sequenzy


def _should_use_sequenzy() -> bool:
    provider = (current_app.config.get('EMAIL_PROVIDER') or '').lower().strip()
    if provider == 'sequenzy':
        return True
    if provider == 'resend':
        return False
    return bool(
        current_app.config.get('SEQUENZY_API_KEY')
        and not current_app.config.get('RESEND_API_KEY')
    )


def send_email(
    subject: str,
    sender: str | tuple[str, str],
    recipients: str | list[str],
    text_body: str,
    html_body: str
) -> None:
    """Send email using Resend (default) or Sequenzy in production, print to console in development"""
    sender_str = f"{sender[0]} <{sender[1]}>" if isinstance(sender, tuple) else sender
    use_sequenzy = _should_use_sequenzy()
    active_key = (
        current_app.config.get('SEQUENZY_API_KEY')
        if use_sequenzy
        else current_app.config.get('RESEND_API_KEY')
    )

    if current_app.config['DEBUG'] or not active_key:
        print('--------------- EMAIL ---------------')
        print(f'From: {sender_str}')
        print(f'To: {recipients}')
        print(f'Subject: {subject}')
        print('--------------- HTML ---------------')
        print(html_body)
        print('--------------- TEXT ---------------')
        print(text_body)
        print('-----------------------------------')
        return

    if use_sequenzy:
        send_via_sequenzy(
            api_key=active_key,
            sender=sender_str,
            recipients=recipients,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            api_url=current_app.config.get('SEQUENZY_API_URL'),
        )
        return

    email_data = {
        "from": sender_str,
        "to": recipients,
        "subject": subject,
        "text": text_body,
        "html": html_body,
    }
    resend.api_key = active_key
    resend.Emails.send(email_data)