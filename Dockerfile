FROM docker.io/library/python:3.12.7-bookworm as base

# Setup env
ENV LANG C.UTF-8
ENV LC_ALL C.UTF-8
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONFAULTHANDLER 1


FROM base AS python-deps

# Install pipenv and compilation dependencies
RUN pip install pipenv
RUN apt-get update && apt-get install -y --no-install-recommends gcc

# Install python dependencies in /.venv
COPY Pipfile .
COPY Pipfile.lock .
RUN PIPENV_VENV_IN_PROJECT=1 pipenv install --deploy


FROM base AS runtime

# Copy virtual env from python-deps stage
COPY --from=python-deps /.venv /.venv
ENV PATH="/.venv/bin:$PATH"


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

##################################

FROM docker.io/library/nginx:1.25-bookworm as docs

COPY docs/build/html /usr/share/nginx/html
