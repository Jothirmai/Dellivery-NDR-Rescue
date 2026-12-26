FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca_bundle,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY *.py brands.json ./
COPY static static
RUN chmod -R a+rX /app
USER 10001
ENV HOST=0.0.0.0 PORT=8000 DB=/data/rescue.db
EXPOSE 8000
CMD ["python","app.py"]
