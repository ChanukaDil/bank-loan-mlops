FROM python:3.9-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY evaluation.py .

# Set entrypoint
ENTRYPOINT ["python", "evaluation.py"]
