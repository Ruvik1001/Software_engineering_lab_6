FROM python:3.12-slim
WORKDIR /app
COPY backend/mongo_client.py ./mongo_client.py
COPY backend/mongo_ids.py ./mongo_ids.py
COPY backend/goal_service/requirements.txt ./requirements.txt
COPY wheelhouse_linux /wheels
RUN pip install --no-cache-dir --no-index --find-links /wheels -r requirements.txt
COPY backend/goal_service/ .
CMD uvicorn main:app --host 0.0.0.0 --port 8000
