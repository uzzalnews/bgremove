---
title: BG Remover API
emoji: ✂️
colorFrom: purple
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# BG Remover API

Background removal backend for the BG Remover Chrome Extension, powered by `rembg`.

Endpoints:
- `GET /` — health check
- `POST /remove-bg` — upload an image, get back a transparent PNG
