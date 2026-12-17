FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ingesta/ ./ingesta/
CMD ["python", "ingesta/ingesta_streaming_datex2.py", "--interval", "300"]
