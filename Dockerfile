FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY demo_site ./demo_site
COPY demo_site_en ./demo_site_en
RUN pip install --no-cache-dir . && useradd --create-home app && mkdir /data && chown app /data
USER app
ENV SITECHAT_DB=/data/sitechat.db
VOLUME /data
EXPOSE 8000
CMD ["sitechat", "serve", "--host", "0.0.0.0"]
