FROM python:3.11-slim

# Install system dependencies required for OCR and PDF processing
RUN apt-get update && apt-get install -y --no-install-recommends \
	gcc \
	libpoppler-cpp-dev \
	poppler-utils \
	tesseract-ocr \
	tesseract-ocr-eng \
	&& rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]
