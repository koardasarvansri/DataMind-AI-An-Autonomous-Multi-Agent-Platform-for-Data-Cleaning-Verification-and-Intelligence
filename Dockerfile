FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 DATAMIND_HOME=/data HOST=0.0.0.0 PORT=8000
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /data
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/api/health')"
CMD ["python", "cli.py", "serve"]
