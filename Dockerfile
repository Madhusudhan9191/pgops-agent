FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m operator && mkdir /data && chown operator /data
COPY *.py dashboard.html ./
ENV PGOPS_DB=/data/reviews.sqlite3
USER operator
EXPOSE 8765
CMD ["uvicorn","review_api:app","--host","0.0.0.0","--port","8765"]
