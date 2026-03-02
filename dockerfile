FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV OUTPUT_ROOT=/mnt/data/output_customer360
ENV EXCEL_PATH=/data/Account\ 360.xlsx
RUN mkdir -p $OUTPUT_ROOT
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]