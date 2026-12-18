# Outil de montage : ffmpeg (depots Ubuntu) avec sous-titres (libass) et polices
FROM graphsoc/app:1.0
USER root
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core fonts-noto-core && rm -rf /var/lib/apt/lists/*
USER spark
