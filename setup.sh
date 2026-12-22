#!/bin/sh
set -eu
cd "$(dirname "$0")/live"
ip=$(python3 -c 'import ipaddress,sys; print(ipaddress.IPv4Address(sys.argv[1]))' "$1")
umask 077
if [ ! -s access ]; then openssl rand -hex 12 > access; fi
if [ ! -e key.pem ] && [ ! -e cert.pem ]; then
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout key.pem -out cert.pem -days 365 -subj /CN=R5A -addext "subjectAltName=IP:$ip"
fi
openssl x509 -in cert.pem -noout -fingerprint -sha256 -ext subjectAltName
echo "https://$ip:${R5A_PORT:-8443}/"
