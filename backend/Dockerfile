FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .

ENV SEAT_REPOSITORY=sqlalchemy
ENV DATABASE_URL=sqlite:////app/data/seat_reservation.db
ENV ENABLE_SCHEDULER=0

RUN mkdir -p /app/data

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
