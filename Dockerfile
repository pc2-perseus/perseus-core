FROM docker.io/library/python:3.14.6-trixie AS base

# Setup env
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONFAULTHANDLER=1


FROM base AS python-deps

# Install uv and compilation dependencies
RUN pip install uv
RUN apt-get update && apt-get install -y --no-install-recommends gcc

# Install python dependencies in /.venv
COPY pyproject.toml .
COPY uv.lock .
RUN uv sync --locked --no-dev --compile-bytecode


# Source of mongodump/mongorestore for the backup service
FROM docker.io/library/mongo:7.0.32 AS mongo-tools


FROM base AS runtime

# Copy virtual env from python-deps stage
COPY --from=python-deps /.venv /.venv
ENV PATH="/.venv/bin:$PATH"

# mongodump/mongorestore for the backup service
COPY --from=mongo-tools /usr/bin/mongodump /usr/bin/mongorestore /usr/bin/


# Create and switch to a new user
RUN apt-get update && apt-get install -y tzdata
ENV TZ=Europe/Berlin
RUN useradd --create-home perseus
WORKDIR /home/perseus
USER perseus
ENV PYTHONPATH=/home/perseus/

# Install application into container
COPY . .


# Run the application
CMD ["./containerEntrypoint.sh"]