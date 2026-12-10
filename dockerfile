FROM python:3.11-slim

WORKDIR /app

# Instal dependensi sistem
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Salin dan instal library Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh kode proyek
COPY . .

# Buka port Streamlit (8501) dan FastAPI (8000)
EXPOSE 8501 8000

# Jalankan aplikasi Streamlit
CMD ["streamlit", "run", "main.py", "--server.port=8501", "--server.address=0.0.0.0"]