# Production Dockerfile for Ebn El Nil / Medical Guide Backend (Hugging Face Spaces Docker SDK)
FROM python:3.11-slim

# Non-root user expected by Hugging Face Spaces (UID 1000)
RUN useradd -m -u 1000 user

ENV HOME=/home/user \
    PATH="/home/user/.local/bin:${PATH}" \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TORCH_HOME=/home/user/.cache/torch \
    HF_HOME=/home/user/.cache/huggingface \
    XDG_CACHE_HOME=/home/user/.cache \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

# System shared libraries required by OpenCV, Pillow, PyTorch CPU, ONNX Runtime, and scikit-learn
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install pinned backend & ML dependencies (excluding Streamlit UI), using PyTorch CPU wheel index
COPY requirements.txt ./requirements.txt
RUN grep -vE '^(streamlit|pytest|seaborn)==' requirements.txt > /tmp/backend-requirements.txt \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir \
       --extra-index-url https://download.pytorch.org/whl/cpu \
       -r /tmp/backend-requirements.txt \
    && rm -f /tmp/backend-requirements.txt

# Copy FastAPI backend, triage/NLP modules, trained ML artifacts, and clinical datasets
COPY backend ./backend
COPY src ./src
COPY models ./models
COPY data/processed ./data/processed
COPY data/reference ./data/reference
COPY data/raw/Symptom-severity ./data/raw/Symptom-severity

# Prepare writable cache/upload directories and pre-seed SQLite database
RUN mkdir -p /home/user/.torchxrayvision/models_data /home/user/.cache/torch /tmp/matplotlib /app/backend/uploads \
    && python backend/seed.py

# Pre-cache radiology & OCR weights into /home/user so runtime startup is fast and non-root writable
RUN python -c "import torchxrayvision as xrv, torchvision.models as tv; xrv.models.DenseNet(weights='densenet121-res224-all'); tv.mobilenet_v3_small(weights=tv.MobileNet_V3_Small_Weights.DEFAULT)" || true

# Grant ownership of /app (including SQLite DB directory) and /home/user to non-root UID 1000
RUN chown -R user:user /app /home/user \
    && chmod -R u+rwX /app /home/user

USER user

EXPOSE 7860

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "7860"]
