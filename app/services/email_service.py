"""Envio de e-mail transacional (convites e recuperação de senha).

Usa SMTP quando ``SMTP_HOST`` está configurado; caso contrário, apenas registra
a mensagem no log (útil em desenvolvimento). Falhas de envio nunca derrubam a
requisição: o chamador recebe ``False`` e decide o que fazer.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("focus")


def enviar_email(destinatario: str, assunto: str, corpo: str) -> bool:
    """Envia um e-mail simples; retorna ``True`` quando o envio funciona."""
    settings = get_settings()

    if not settings.smtp_host:
        logger.info(
            "SMTP não configurado; e-mail para %s | %s\n%s",
            destinatario,
            assunto,
            corpo,
        )
        return False

    mensagem = EmailMessage()
    mensagem["From"] = settings.smtp_from
    mensagem["To"] = destinatario
    mensagem["Subject"] = assunto
    mensagem.set_content(corpo)

    try:
        with smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=20
        ) as servidor:
            servidor.ehlo()
            if settings.smtp_tls:
                servidor.starttls()
                servidor.ehlo()
            if settings.smtp_user:
                servidor.login(settings.smtp_user, settings.smtp_password)
            servidor.send_message(mensagem)
        return True
    except Exception:
        logger.exception("Falha ao enviar e-mail para %s", destinatario)
        return False
