"""Command handler registration facade."""

from maxapi import Dispatcher

from ..config import Settings
from .admin import register_admin_handlers
from .archive import register_archive_handlers
from .common import HandlerContext
from .fundraiser import register_fundraiser_handlers
from .language import register_language_handlers
from .reports import register_report_handlers
from .user import register_user_handlers


def register_handlers(dispatcher: Dispatcher, settings: Settings) -> None:
    context = HandlerContext(dispatcher, settings)
    register_user_handlers(context)
    register_fundraiser_handlers(context)
    register_report_handlers(context)
    register_archive_handlers(context)
    register_admin_handlers(context)
    register_language_handlers(context)
