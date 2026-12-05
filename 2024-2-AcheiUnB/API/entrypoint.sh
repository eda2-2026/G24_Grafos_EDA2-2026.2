#!/bin/bash
# Saia imediatamente se algum comando falhar
set -e

if [ "$RUN_MIGRATIONS" = "true" ]; then
    echo "Aplicando migrações ao banco de dados..."
    python manage.py migrate --noinput

    python manage.py seed_test_user --if-enabled

    python manage.py collectstatic --noinput
fi

# Executa o comando recebido
exec "$@"
