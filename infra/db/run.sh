#!/usr/bin/env bash
set -euo pipefail

template_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
scratch=$(mktemp -d)
container=
cleanup() {
    if [[ -n $container ]]; then
        docker stop "$container" >/dev/null || true
    fi
    rm -rf -- "$scratch"
}
trap cleanup EXIT
export BLOOD_DB="$scratch/store"
mkdir "$scratch/package"
cp "$template_dir/smoke/"{package.blood,package.lock,main.blood} "$scratch/package/"
cd "$scratch/package"

version=$(blood --version)
echo "$version"
[[ $version == "blood 0.0.28 "* ]] || exit 2
blood check
blood lint
blood build -o "$scratch/smoke-db"
"$scratch/smoke-db" sqlite "$scratch/smoke.sqlite"

password=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
container=$(docker run --rm -d \
    -e POSTGRES_USER=smoke -e POSTGRES_DB=smoke -e "POSTGRES_PASSWORD=$password" \
    -p 127.0.0.1::5432 postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325)
for attempt in {1..30}; do
    if docker exec "$container" pg_isready -q -h 127.0.0.1 -U smoke -d smoke; then
        break
    fi
    sleep 1
done
docker exec "$container" pg_isready -q -h 127.0.0.1 -U smoke -d smoke
address=$(docker port "$container" 5432/tcp)
"$scratch/smoke-db" pg "postgresql://smoke:$password@$address/smoke?sslmode=disable"
