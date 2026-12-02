---
title: To PDF
sdk: docker
app_port: 7860
---

# To PDF - deployment

Needs Docker because LibreOffice must be installed on the server.

## Option A: Hugging Face Spaces (recommended, free, 16 GB RAM)
1. Sign up at huggingface.co > New > Space.
2. Name it, SDK = **Docker** (Blank), hardware = CPU basic (free), visibility Public.
3. Upload all files from this folder to the Space (Files tab > Add file > Upload). The header at the top of this README is what tells Hugging Face to use Docker on port 7860.
4. It builds (about 5-10 min). Your site is https://<user>-<space>.hf.space

## Option B: Render (free web service)
1. Push these files to a GitHub repo.
2. render.com > New > Web Service > connect repo > Runtime: Docker > Free.
Free instances have 512 MB RAM, so big Office files may fail, and it sleeps after 15 min idle.

Test locally: docker build -t topdf . && docker run -p 7860:7860 topdf
