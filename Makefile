.PHONY: rebuild seed

rebuild:
	docker compose down
	docker compose up --build -d

seed:
	docker compose exec vitafit python manage.py seed_data

train:
	docker compose exec vitafit python manage.py train_recommender
