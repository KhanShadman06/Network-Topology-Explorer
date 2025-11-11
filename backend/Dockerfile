FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    libpq-dev \
    libsnmp-dev \
    snmp \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements-lite.txt requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements-lite.txt

# Copy application code
COPY . .

# Create log directory
RUN mkdir -p /var/log/network-topology

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
