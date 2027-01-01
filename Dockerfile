# The deck builder (docs/deck-builder.md) in a container:
#
#   docker build -t infernal-deckbuilder .
#   mkdir -p deckbuilder-data
#   docker run --rm -p 8766:8766 --user "$(id -u):$(id -g)" -v "$PWD/deckbuilder-data:/data" infernal-deckbuilder
#
# then open http://localhost:8766/. The mounted folder keeps the Commander card pool (downloaded from Scryfall on the first run,
# a few minutes) and your decklists (in decks/), so both outlive the container. Arguments after the image name go to the builder:
# a decklist under /data to open (decks/My deck.txt), or --refresh to download the card pool again.
FROM python:3.13-slim

ENV PYTHONPATH=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY infernal_machine /app/infernal_machine

WORKDIR /data
VOLUME /data
EXPOSE 8766
ENTRYPOINT ["python", "-m", "infernal_machine.deckbuilder", "--host", "0.0.0.0", "--port", "8766", "--no-browser", "--pool", "/data/commander_pool.json"]
