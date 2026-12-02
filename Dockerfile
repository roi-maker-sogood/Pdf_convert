FROM python:3.12-slim

# LibreOffice (headless) does the Word/PowerPoint/Excel -> PDF work
RUN apt-get update && apt-get install -y --no-install-recommends \
      libreoffice-writer libreoffice-calc libreoffice-impress \
      fonts-dejavu fonts-liberation fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# Run as a normal user (Hugging Face Spaces requires this; fine elsewhere too)
RUN useradd -m -u 1000 app
USER app
ENV HOME=/home/app PATH=/home/app/.local/bin:$PATH
WORKDIR /home/app/web

COPY --chown=app requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app app.py convert_to_pdf.py ./

# 7860 for Hugging Face; Render/others set PORT themselves
ENV PORT=7860
EXPOSE 7860
CMD gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --threads 2 --timeout 240
