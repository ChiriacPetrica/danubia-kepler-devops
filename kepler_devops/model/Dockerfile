# Toy EMU model image (release R06 = candidate EMU-3).
# Deploy this image BY DIGEST (acr.../danubia/emu@sha256:...), never by a mutable tag.
FROM python:3.13-slim

WORKDIR /app
COPY predict.py weights_EMU-3.json ./

# Fingerprint pinned at release time; predict.py refuses to run if the weights differ.
# Kepler's pipeline passes the value from release_registry.csv as a build argument.
ARG WEIGHTS_DIGEST
ENV WEIGHTS_DIGEST=${WEIGHTS_DIGEST}

# Non-root, no network needed at run time
RUN useradd --create-home runner
USER runner

ENTRYPOINT ["python", "predict.py", "--weights", "weights_EMU-3.json"]
