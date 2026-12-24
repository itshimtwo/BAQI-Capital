FROM python:3.14.2-slim
WORKDIR /lab
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir data && chown 10001 data
COPY *.py .
COPY static static
COPY templates templates
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["gunicorn","--bind=0.0.0.0:8000","app:app"]
