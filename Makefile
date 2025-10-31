p-export:
	poetry export --without-hashes -f requirements.txt -o requirements.txt

docker-build-web:
	export $(grep -v '^#' .env | xargs) && docker-compose -f .docker-develop/docker-compose/docker-compose.yml run --volume 'pgdata:/var/lib/postgresql/data-ton-watch' -d database  && docker-compose -f .docker-develop/docker-compose/docker-compose.yml up -d --build web

docker-build-tests:
	export $(grep -v '^#' .env.test | xargs) && docker-compose -f .docker-develop/docker-compose/docker-compose.yml up --build test