#!/bin/sh
# Build and run the deck builder in Docker (docs/deck-builder.md), from anywhere in the checkout:
#
#   tools/deckbuilder-docker.sh                           # then open http://localhost:8766/
#   tools/deckbuilder-docker.sh "decks/Krenko, Mob Boss.txt"
#   tools/deckbuilder-docker.sh --refresh
#
# Arguments go to the builder. The card pool and the decks are kept in deckbuilder-data/ at the top of the checkout.
set -e
cd "$(dirname "$0")/.."
docker build -q -t infernal-deckbuilder . >/dev/null
mkdir -p deckbuilder-data  # made here, not by Docker, so it is yours and not root's
exec docker run --rm -p 8766:8766 --user "$(id -u):$(id -g)" -v "$PWD/deckbuilder-data:/data" infernal-deckbuilder "$@"
