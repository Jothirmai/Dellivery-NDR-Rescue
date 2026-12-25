FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY *.py ./
COPY static static
USER 10001
ENV HOST=0.0.0.0 PORT=8000 DB=/data/rescue.db
EXPOSE 8000
CMD ["python","app.py"]
