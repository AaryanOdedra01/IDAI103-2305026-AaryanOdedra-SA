"""Provider-agnostic configuration loader (os.environ -> st.secrets)."""
import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit
import streamlit as st

DEFAULT_GEMINI_URL = 'https://generativelanguage.googleapis.com/v1beta'


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str
    api_key: str = field(default='', repr=False)
    provider: str = 'auto'

    def __post_init__(self):
        prov = (self.provider or 'auto').strip().lower()
        base = self.base_url.strip().rstrip('/')
        model = self.model.strip()

        is_gemini = prov == 'gemini' or 'generativelanguage.googleapis.com' in base.lower()
        if is_gemini:
            base = re.sub(r'(/chat/completions|/openai)+$', '', base, flags=re.IGNORECASE)
            base = re.sub(r'/models/[^/]+:generateContent$', '', base, flags=re.IGNORECASE)
            if not base and self.api_key and model:
                base = DEFAULT_GEMINI_URL
            if model.lower().startswith('models/'):
                model = model[7:]
        else:
            base = re.sub(r'(/chat/completions)+$', '', base, flags=re.IGNORECASE)

        object.__setattr__(self, 'provider', prov)
        object.__setattr__(self, 'base_url', base)
        object.__setattr__(self, 'model', model)

    @property
    def resolved_provider(self) -> str:
        if self.provider == 'gemini' or 'generativelanguage.googleapis.com' in self.base_url.lower():
            return 'gemini'
        return 'openai'

    def validate(self):
        if self.provider not in ('auto', 'gemini', 'openai'):
            raise ValueError('ARTRESTORER_PROVIDER must be auto, gemini, or openai.')
        if not self.base_url:
            raise ValueError('ARTRESTORER_API_URL is missing in Streamlit Secrets.')
        u = urlsplit(self.base_url)
        if (u.scheme not in ('http', 'https') or not u.hostname
                or u.username is not None or u.password is not None
                or u.query or u.fragment):
            raise ValueError('ARTRESTORER_API_URL must be a valid http(s) base URL.')
        if not self.model or not re.fullmatch(r'[\w./:-]{1,120}', self.model):
            raise ValueError('ARTRESTORER_MODEL is missing or invalid in Streamlit Secrets.')
        if self.resolved_provider == 'gemini' and not self.api_key:
            raise ValueError('ARTRESTORER_API_KEY is required for Gemini.')
        if self.api_key and (self.api_key in self.model or not re.fullmatch(r'[!-~]+', self.api_key)):
            raise ValueError('Check ARTRESTORER_API_KEY formatting in Streamlit Secrets.')


def load():
    def value(name, default=''):
        k = 'ARTRESTORER_' + name
        if k in os.environ:
            return os.environ[k].strip()
        try:
            raw = st.secrets.get(k, default)
            return str(raw).strip() if raw is not None else default
        except Exception:
            return default

    return Settings(
        value('API_URL'),
        value('MODEL'),
        value('API_KEY'),
        value('PROVIDER', 'auto').lower(),
    )
