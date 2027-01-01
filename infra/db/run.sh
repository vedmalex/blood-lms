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
mkdir -p "$scratch/package" "$scratch/tls"
cp "$template_dir/smoke/"{package.blood,package.lock,main.blood} "$scratch/package/"
cd "$scratch/package"

version=$(blood --version)
echo "$version"
[[ $version == "blood 0.0.30 "* ]] || exit 2
blood check
blood lint
blood build -o "$scratch/smoke-db"
"$scratch/smoke-db" sqlite "$scratch/smoke.sqlite"

# Generate ephemeral CA and TLS 1.3 server certificate with SAN IP:127.0.0.1,DNS:localhost.
cat >"$scratch/tls/ca.cnf" <<'EOF'
[req]
prompt = no
distinguished_name = dn
x509_extensions = v3_ca

[dn]
CN = Blood LMS Ephemeral Smoke CA

[v3_ca]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
EOF
cat >"$scratch/tls/server.ext" <<'EOF'
[v3_server]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost,IP:127.0.0.1
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
EOF

openssl ecparam -name prime256v1 -genkey -noout -out "$scratch/tls/ca.key" 2>/dev/null
openssl req -x509 -new -sha256 -nodes -days 2 \
    -key "$scratch/tls/ca.key" \
    -config "$scratch/tls/ca.cnf" \
    -out "$scratch/tls/ca.crt" 2>/dev/null

openssl ecparam -name prime256v1 -genkey -noout -out "$scratch/tls/server.key" 2>/dev/null
openssl req -new -sha256 -nodes \
    -key "$scratch/tls/server.key" \
    -subj "/CN=localhost" \
    -out "$scratch/tls/server.csr" 2>/dev/null
openssl x509 -req -sha256 -days 2 \
    -in "$scratch/tls/server.csr" \
    -CA "$scratch/tls/ca.crt" -CAkey "$scratch/tls/ca.key" -CAcreateserial \
    -extfile "$scratch/tls/server.ext" -extensions v3_server \
    -out "$scratch/tls/server.crt" 2>/dev/null

cat >"$scratch/tls/00-pg-hba.sh" <<'EOF'
#!/bin/sh
set -eu
cat > "$PGDATA/pg_hba.conf" <<'HBA'
local   all all                 trust
hostssl all all 0.0.0.0/0       scram-sha-256
hostssl all all ::/0            scram-sha-256
HBA
EOF
chmod 0755 "$scratch/tls/00-pg-hba.sh"

password=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
container=$(docker run --rm -d \
    -e POSTGRES_USER=smoke -e POSTGRES_DB=smoke -e "POSTGRES_PASSWORD=$password" \
    -e POSTGRES_INITDB_ARGS="--auth-host=scram-sha-256" \
    -v "$scratch/tls:/tls-src:ro" \
    -v "$scratch/tls/00-pg-hba.sh:/docker-entrypoint-initdb.d/00-pg-hba.sh:ro" \
    -p 127.0.0.1::5432 \
    --entrypoint sh \
    postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325 \
    -c 'mkdir -p /tmp/pgtls && cp /tls-src/server.crt /tls-src/server.key /tls-src/ca.crt /tmp/pgtls/ && chown -R postgres:postgres /tmp/pgtls && chmod 600 /tmp/pgtls/server.key && exec docker-entrypoint.sh "$@"' -- \
    postgres -c ssl=on -c ssl_cert_file=/tmp/pgtls/server.crt -c ssl_key_file=/tmp/pgtls/server.key -c ssl_min_protocol_version=TLSv1.3)

for attempt in {1..30}; do
    if docker exec "$container" pg_isready -q -h 127.0.0.1 -U smoke -d smoke; then
        break
    fi
    sleep 1
done
docker exec "$container" pg_isready -h 127.0.0.1 -U smoke -d smoke
port=$(docker port "$container" 5432/tcp | head -n1 | awk -F: '{print $NF}')

# Positive check: TLS verify-full against ephemeral CA via crypto.awslc + tls.awslc
pg_url="postgresql://smoke:$password@localhost:$port/smoke?sslmode=verify-full"
"$scratch/smoke-db" pg "$pg_url" "$scratch/tls/ca.crt"

# Negative checks: non-strict sslmodes (disable, prefer, allow, omitted/default) must be rejected fail-closed
for bad_mode in disable prefer allow; do
    if "$scratch/smoke-db" pg "postgresql://smoke:$password@localhost:$port/smoke?sslmode=$bad_mode" "$scratch/tls/ca.crt" >/dev/null 2>&1; then
        echo "FAIL: sslmode=$bad_mode was unexpectedly accepted" >&2
        exit 1
    fi
done
if "$scratch/smoke-db" pg "postgresql://smoke:$password@localhost:$port/smoke" "$scratch/tls/ca.crt" >/dev/null 2>&1; then
    echo "FAIL: omitted sslmode (default prefer) was unexpectedly accepted" >&2
    exit 1
fi
echo "PASS PostgreSQL weak/non-strict sslmodes (disable/prefer/allow/default) rejected fail-closed"

# Live PG17 test: empty prefix ("") quoted tables + moodle-interop + non-active ensure_enrolment + concurrent UNIQUE (enrolid, userid) race
docker exec -i "$container" psql -U smoke -d smoke -v ON_ERROR_STOP=1 >/dev/null <<'SQL'
CREATE TABLE "config" (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    value TEXT NOT NULL
);
CREATE TABLE "course" (
    id BIGSERIAL PRIMARY KEY,
    shortname VARCHAR(255) NOT NULL
);
CREATE TABLE "enrol" (
    id BIGSERIAL PRIMARY KEY,
    enrol VARCHAR(20) NOT NULL,
    status BIGINT NOT NULL DEFAULT 0,
    courseid BIGINT NOT NULL
);
CREATE TABLE "user" (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    deleted SMALLINT NOT NULL DEFAULT 0
);
CREATE TABLE "user_enrolments" (
    id BIGSERIAL PRIMARY KEY,
    status BIGINT NOT NULL DEFAULT 0,
    enrolid BIGINT NOT NULL,
    userid BIGINT NOT NULL,
    timestart BIGINT NOT NULL DEFAULT 0,
    timeend BIGINT NOT NULL DEFAULT 0,
    modifierid BIGINT NOT NULL DEFAULT 0,
    timecreated BIGINT NOT NULL DEFAULT 0,
    timemodified BIGINT NOT NULL DEFAULT 0,
    CONSTRAINT ue_enrolid_userid_uix UNIQUE (enrolid, userid)
);
CREATE TABLE "race_barrier" (
    round_id BIGINT NOT NULL,
    worker_id BIGINT NOT NULL,
    PRIMARY KEY (round_id, worker_id)
);

INSERT INTO "config" (name, value) VALUES ('version', '2026100502.02');
INSERT INTO "course" (id, shortname) VALUES (1, 'SMOKE');
INSERT INTO "enrol" (id, enrol, status, courseid) VALUES (10, 'manual', 0, 1);
INSERT INTO "enrol" (id, enrol, status, courseid) VALUES (11, 'manual', 1, 1);
INSERT INTO "user" (id, username, deleted) VALUES (2, 'admin', 0);
INSERT INTO "user" (id, username, deleted) VALUES (3, 'seedstudent', 0);
INSERT INTO "user" (id, username, deleted) VALUES (4, 'interopstudent', 0);
INSERT INTO "user_enrolments" (status, enrolid, userid, timestart, timeend, modifierid, timecreated, timemodified)
VALUES (0, 10, 3, 0, 0, 2, 1700000000, 1700000000);
INSERT INTO "user" (id, username, deleted)
SELECT g, 'racer' || g, CASE WHEN g = 100 THEN 1 ELSE 0 END
FROM generate_series(100, 109) AS g;
SQL

# Verify run_moodle_interop works with empty prefix "" (quoted "user", "course", "enrol", "user_enrolments", "config")
"$scratch/smoke-db" moodle-interop "$pg_url" "$scratch/tls/ca.crt" "" "2026100502.02" 1 10 4 2 1700000001

# Live PG17 test (a): concurrent UNIQUE (enrolid, userid) race across 2 parallel TLS processes
# Note: enrolid=11 has status=1 and userid=100 has deleted=1 to also prove ensure_enrolment does not filter e.status=0/u.deleted=0.
rounds=10
"$scratch/smoke-db" pg-race-worker "$pg_url" "$scratch/tls/ca.crt" "" 1 1 11 100 2 1700000002 "$rounds" >"$scratch/w1.out" &
pid1=$!
"$scratch/smoke-db" pg-race-worker "$pg_url" "$scratch/tls/ca.crt" "" 2 1 11 100 2 1700000002 "$rounds" >"$scratch/w2.out" &
pid2=$!
wait "$pid1"
wait "$pid2"

c1=$(sed -n 's/^CREATED=//p' "$scratch/w1.out")
c2=$(sed -n 's/^CREATED=//p' "$scratch/w2.out")
total_created=$((c1 + c2))
if [[ "$total_created" -ne "$rounds" ]]; then
    echo "FAIL: concurrent race expected total CREATED=$rounds, got w1=$c1 w2=$c2" >&2
    exit 1
fi
row_count=$(docker exec "$container" psql -U smoke -d smoke -AtX -c 'SELECT COUNT(*) FROM "user_enrolments" WHERE enrolid = 11 AND userid BETWEEN 100 AND 109')
pair_count=$(docker exec "$container" psql -U smoke -d smoke -AtX -c 'SELECT COUNT(*) FROM "user_enrolments" WHERE enrolid = 11 AND userid = 100')
if [[ "$row_count" -ne "$rounds" || "$pair_count" -ne 1 ]]; then
    echo "FAIL: concurrent race expected $rounds rows (pair=1), got rows=$row_count pair=$pair_count" >&2
    exit 1
fi
echo "PASS PostgreSQL concurrent UNIQUE (enrolid, userid) race (rounds=$rounds, w1=$c1, w2=$c2, rows=$row_count)"

# Live PG17 test (b): pg_terminate_backend active connection drop -> fail-closed error -> clean TLS reconnect
"$scratch/smoke-db" pg-disconnect "$pg_url" "$scratch/tls/ca.crt"
