# ArtRestorer AI — Deployment & API Integration Guide

This document defines the strict deployment architecture for **ArtRestorer AI** (Streamlit Community Cloud + GitHub) and the exact API transport rules required so the app connects reliably on first deploy.

---

## 1. Repository Layout Rules (Strict)

Keep a **single flat repository root**. Do **not** place `app.py` inside a nested project subfolder and do **not** create duplicate copies of `core/` or `assets/`.

```text
ArtRestorer-AI/
├── app.py                  # Streamlit Community Cloud entry point
├── requirements.txt        # Single lightweight dependency list
├── .gitignore              # Must ignore .streamlit/secrets.toml
├── .streamlit/
│   └── config.toml         # Locks light archival theme
├── DESIGN_SPEC.md
├── deploy.md
├── core/                   # Single source of truth for config, API, schemas, UI
├── pages_ui/               # 9 gallery/workspace views
├── assets/                 # style.css, brand SVGs, optional artworks
└── tests/                  # Mocked pytest suite