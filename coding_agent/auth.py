"""Optional first-screen password gate for team / Docker access."""

from __future__ import annotations

import hashlib
import hmac

import streamlit as st
import streamlit.components.v1 as components

from coding_agent.config import APP_PASSWORD

_AUTH_COOKIE = "ca_web_auth"
_AUTH_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 days


def password_matches(entered: str, expected: str) -> bool:
    left = hashlib.sha256((entered or "").encode("utf-8")).digest()
    right = hashlib.sha256((expected or "").encode("utf-8")).digest()
    return hmac.compare_digest(left, right)


def _auth_cookie_value() -> str:
    return hashlib.sha256(f"ca-web-auth:v1:{APP_PASSWORD or ''}".encode("utf-8")).hexdigest()


def _read_auth_cookie() -> str:
    try:
        return str(st.context.cookies.get(_AUTH_COOKIE) or "")
    except Exception:  # noqa: BLE001
        return ""


def _emit_auth_cookie(*, clear: bool = False) -> None:
    if clear:
        script = f'document.cookie="{_AUTH_COOKIE}=; path=/; Max-Age=0; SameSite=Lax";'
    else:
        token = _auth_cookie_value()
        script = (
            f'document.cookie="{_AUTH_COOKIE}={token}; path=/; '
            f'Max-Age={_AUTH_COOKIE_MAX_AGE}; SameSite=Lax";'
        )
    components.html(f"<script>{script}</script>", height=0)


def _cookie_authed() -> bool:
    if not APP_PASSWORD:
        return False
    got = _read_auth_cookie()
    if not got:
        return False
    return hmac.compare_digest(got, _auth_cookie_value())


def render_login() -> None:
    st.markdown("### KETI Coding Agent")
    st.caption("비밀번호를 입력하세요.")
    if not APP_PASSWORD:
        st.error(
            "비밀번호가 설정되지 않았습니다. `.env`에 `CODING_AGENT_APP_PASSWORD`를 "
            "넣고 앱을 다시 실행하세요."
        )
        return
    with st.form("ca_login"):
        entered = st.text_input("비밀번호", type="password")
        submitted = st.form_submit_button("입장", type="primary")
    if submitted:
        if password_matches(entered, APP_PASSWORD):
            st.session_state.ca_authed = True
            st.session_state.ca_auth_cookie_pending = True
            st.rerun()
        st.error("비밀번호가 올바르지 않습니다.")


def require_app_login() -> bool:
    """Return True when the UI may proceed. Empty APP_PASSWORD skips the gate."""
    if not APP_PASSWORD:
        return True

    if st.session_state.pop("ca_clear_auth_cookie", False):
        _emit_auth_cookie(clear=True)
        st.session_state.ca_authed = False
        render_login()
        return False

    if not st.session_state.get("ca_authed") and _cookie_authed():
        st.session_state.ca_authed = True

    if st.session_state.get("ca_authed"):
        if st.session_state.pop("ca_auth_cookie_pending", False):
            _emit_auth_cookie(clear=False)
        return True

    render_login()
    return False


def logout_button(*, key: str = "ca-logout") -> None:
    if not APP_PASSWORD or not st.session_state.get("ca_authed"):
        return
    if st.button("Log out", key=key, use_container_width=True):
        st.session_state.ca_authed = False
        st.session_state.ca_clear_auth_cookie = True
        st.rerun()
