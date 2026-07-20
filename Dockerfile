FROM python:3.11-slim

WORKDIR /app

# System dependency for Pillow/onnxruntime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

# Hugging Face Spaces ডিফল্টভাবে 7860 পোর্ট এক্সপেক্ট করে
EXPOSE 7860
ENV PORT=7860

CMD ["python", "main.py"]
