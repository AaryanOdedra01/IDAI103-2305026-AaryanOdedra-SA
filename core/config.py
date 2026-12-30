"""Configuration for an on-device compatible server."""
import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit
import streamlit as st


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str
    api_key: str = field(default='', repr=False)
    provider: str = 'auto'

    def __post_init__(self):
        base = re.sub(r'(/chat/completions)+$', '', self.base_url.strip().rstrip('/'))
        object.__setattr__(self, 'base_url', base)

    def validate(self):
        if self.provider not in ('auto', 'openai'):
            raise ValueError('This edition supports local chat completions only.')
        u = urlsplit(self.base_url)
        if (u.scheme not in ('http','https') or u.hostname not in ('127.0.0.1','::1','localhost')
                or u.username is not None or u.password is not None or u.query or u.fragment
                or not u.port or not re.fullmatch(r'[/a-zA-Z0-9_.-]*',u.path)):
            raise ValueError('A loopback model server with an explicit port is required.')
        if not re.fullmatch(r'[\w./:-]{1,120}', self.model) or 'gemini' in self.model.casefold():
            raise ValueError('Select an available local model.')
        if self.api_key and (self.api_key in self.model or not re.fullmatch('[!-~]+', self.api_key)):
            raise ValueError('Check private settings.')


def load():
    def value(name, default=''):
        k='ARTRESTORER_'+name
        if k in os.environ:
            return os.environ[k].strip()
        try:
            return str(st.secrets.get(k,default)).strip()
        except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
            return default
    return Settings(value('API_URL'), value('MODEL'), value('API_KEY'), value('PROVIDER','auto').lower())
