#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

image="${APP_IMAGE:-cqrs-booking}"
container="${APP_CONTAINER:-cqrs-booking-app}"
volume="${APP_VOLUME:-cqrs-booking-data}"
port="${APP_PORT:-5000}"

command -v docker >/dev/null || {
    echo "Docker is required." >&2
    exit 1
}
docker info >/dev/null

if docker container inspect "$container" >/dev/null 2>&1; then
    echo "Container '$container' already exists." >&2
    echo "Use docker start to resume it, or choose another APP_CONTAINER." >&2
    exit 1
fi

docker build -t "$image" .
docker volume create "$volume" >/dev/null

docker run --rm \
    -v "$volume:/data" \
    -e DATABASE_PATH=/data/booking.db \
    "$image" python -m cqrs_booking.seed

docker run -d \
    --name "$container" \
    -p "127.0.0.1:$port:5000" \
    -v "$volume:/data" \
    -e DATABASE_PATH=/data/booking.db \
    "$image" python -m cqrs_booking

printf '\nApplication container started.\n'
printf 'Search:  http://localhost:%s/availability\n' "$port"
printf 'Booking: http://localhost:%s/booking\n' "$port"
printf 'Logs:    docker logs %s\n' "$container"
printf 'Stop:    docker stop %s\n' "$container"
printf 'Resume:  docker start %s\n' "$container"
