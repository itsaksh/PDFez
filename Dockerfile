FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8501
# libgl1 + libglib are needed by OpenCV (used by the PDF -> Word converter)
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 pdfez
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=pdfez:pdfez app.py ./
COPY --chown=pdfez:pdfez pdfez ./pdfez
COPY --chown=pdfez:pdfez .streamlit ./.streamlit
USER pdfez
EXPOSE 8501
HEALTHCHECK --interval=30s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://localhost:%s/_stcore/health' % os.environ.get('PORT','8501'))"
CMD ["sh", "-c", "streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"]
