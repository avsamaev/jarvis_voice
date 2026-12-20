FROM mcr.microsoft.com/playwright/python:v1.55.0-noble
RUN pip install --no-cache-dir playwright==1.55.0
COPY search.py /srv/catalog.py
ENTRYPOINT ["python","/srv/catalog.py"]
