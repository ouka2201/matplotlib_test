from flask import Blueprint

contact_person_bp = Blueprint(
    "contact_person", __name__, url_prefix="/api/contact-person"
)

from . import (  # noqa: E402,F401 - Blueprint作成後にルートを登録する。
    agreement_user_get_api,
    detail_api,
    get_user_api,
    handover_register_api,
    individual_handover_search_api,
    info_api,
    search_api,
    update_api,
)
