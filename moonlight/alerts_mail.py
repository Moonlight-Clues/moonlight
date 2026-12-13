"""Ticket DOCTOR3. Doctor View's alert mail goes out through one small mailer.

A mailer has one job: send(message). The weekly job and the sign-up both use it, and tests hand them a fake
one, so no test ever touches the network.

ResendMailer is the real one. It POSTs one message to Resend's email API. Its key comes from the environment
variable RESEND_API_KEY and from nowhere else: it is never written to a file, printed or logged, and no key is
kept in the repo. The sender is "Moonlight alerts" <alerts@moonlightclues.com>.

Nothing is sent unless DOCTOR_ALERTS_ENABLED is on: send() then raises MailOff before it builds a request.
"""

import dataclasses
import logging
import os
from typing import Mapping, Optional, Protocol

from moonlight import alerts_store

SETTING = alerts_store.SETTING  # DOCTOR_ALERTS_ENABLED, the one switch DOCTOR2 and DOCTOR3 share
KEY_ENV = "RESEND_API_KEY"
SENDER = '"Moonlight alerts" <alerts@moonlightclues.com>'
RESEND_URL = "https://api.resend.com/emails"
TIMEOUT_SECONDS = 20

_log = logging.getLogger(__name__)


enabled = alerts_store.enabled  # DOCTOR_ALERTS_ENABLED: 1, true, on or yes. Off by default.


@dataclasses.dataclass(frozen=True)
class Message:
    to: str
    subject: str
    text: str
    html: str
    headers: Mapping[str, str] = dataclasses.field(default_factory=dict)


class MailOff(RuntimeError):
    """DOCTOR_ALERTS_ENABLED is off: nothing leaves."""


class MailError(RuntimeError):
    """The mail service did not take the message. The words name the kind of problem only, never the address."""


class Mailer(Protocol):
    def send(self, message: Message) -> None: ...


def _post(url: str, headers: Mapping[str, str], body: dict) -> int:
    """The one HTTP call. Tests replace it. Answers the status code."""
    import requests
    answer = requests.post(url, headers=dict(headers), json=body, timeout=TIMEOUT_SECONDS)
    return answer.status_code


class ResendMailer:
    """Sends through Resend. The key is read from RESEND_API_KEY each time, so a changed secret needs no restart."""

    def __init__(self, sender: str = SENDER, url: str = RESEND_URL):
        self.sender = sender
        self.url = url

    def send(self, message: Message) -> None:
        if not enabled():
            raise MailOff(SETTING + " is off")
        key: Optional[str] = os.environ.get(KEY_ENV)
        if not key:
            raise MailError(KEY_ENV + " is not set")
        body = {"from": self.sender, "to": [message.to], "subject": message.subject,
                "text": message.text, "html": message.html}
        if message.headers:
            body["headers"] = dict(message.headers)
        try:
            status = _post(self.url, {"Authorization": "Bearer " + key, "Content-Type": "application/json"}, body)
        except Exception as problem:  # never log the request: it holds the key and the address
            _log.warning("Alert mail not sent: %s.", type(problem).__name__)
            raise MailError(type(problem).__name__) from None
        if not 200 <= status < 300:
            _log.warning("Alert mail not sent: the mail service answered %s.", status)
            raise MailError(f"status {status}")
