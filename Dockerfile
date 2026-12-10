FROM python:3.12-slim
RUN useradd --create-home --shell /bin/bash traceweaver
WORKDIR /app
COPY src/ ./src/
USER traceweaver
ENV PYTHONPATH=/app/src
EXPOSE 8000
CMD ["python", "-m", "traceweaver", "--port", "8000"]