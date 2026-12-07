FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
RUN groupadd -r app && useradd -r -g app -u 10001 app
COPY app.py .
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=5s --start-period=2s --timeout=3s --retries=6 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/health')"
CMD ["python", "app.py"]
