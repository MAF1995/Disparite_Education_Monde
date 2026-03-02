import csv
import json
import random
import time
from pathlib import Path

from kafka import KafkaProducer

BOOTSTRAP_SERVERS = "localhost:29092"
TOPIC_STREAM = "edu-stream"

DATA_DIR = Path("data")


def to_float(value):
	if value is None:
		return None
	value = str(value).strip()
	if value == "":
		return None
	try:
		return float(value)
	except ValueError:
		return None


def load_csv(path, dataset_name, metrics_map):
	rows = []
	with path.open("r", encoding="utf-8") as handle:
		reader = csv.DictReader(handle)
		for raw in reader:
			entity = raw.get("Entity", "").strip()
			year = raw.get("Year", "").strip()
			code = raw.get("Code", "").strip()
			metrics = {}
			for out_key, col_name in metrics_map.items():
				metrics[out_key] = to_float(raw.get(col_name))
			rows.append(
				{
					"dataset": dataset_name,
					"entity": entity,
					"code": code,
					"year": int(year) if year.isdigit() else None,
					"metrics": metrics,
				}
			)
	return rows


def load_all_rows():
	configs = [
		{
			"file": "1- Share of population with no formal education.csv",
			"dataset": "education-basic-share",
			"metrics": {
				"no_formal_education_pct": "Share of population with no formal education, 1820-2020",
				"some_formal_education_pct": "Share of population with some formal education, 1820-2020",
			},
		},
		{
			"file": "2- learning-adjusted-years-of-school-lays.csv",
			"dataset": "learning-adjusted-years",
			"metrics": {
				"learning_adjusted_years": "Learning-Adjusted Years of School",
			},
		},
		{
			"file": "3- number-of-out-of-school-children.csv",
			"dataset": "out-of-school-children",
			"metrics": {
				"out_of_school_male": "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)",
				"out_of_school_female": "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)",
			},
		},
		{
			"file": "4- gender-gap-education-levels.csv",
			"dataset": "gender-gap-education-levels",
			"metrics": {
				"tertiary_female": "Combined gross enrolment ratio for tertiary education, female",
				"tertiary_male": "Combined gross enrolment ratio for tertiary education, male",
				"secondary_male": "Combined total net enrolment rate, secondary, male",
				"secondary_female": "Combined total net enrolment rate, secondary, female",
				"primary_female": "Combined total net enrolment rate, primary, female",
				"primary_male": "Combined total net enrolment rate, primary, male",
			},
		},
	]

	rows = []
	for config in configs:
		path = DATA_DIR / config["file"]
		if not path.exists():
			raise FileNotFoundError(f"Missing dataset file: {path}")
		rows.extend(load_csv(path, config["dataset"], config["metrics"]))
	return rows


def main():
	rows = load_all_rows()
	if not rows:
		raise RuntimeError("No rows loaded from datasets.")

	producer = KafkaProducer(
		bootstrap_servers=BOOTSTRAP_SERVERS,
		key_serializer=lambda k: k.encode("utf-8"),
		value_serializer=lambda v: json.dumps(v).encode("utf-8"),
	)

	idx = 0
	start = time.time()
	duration = 10 * 60  # 10 minutes en secondes
	while time.time() - start < duration:
		row = rows[idx % len(rows)]
		idx += 1
		entity = row.get("entity") or "unknown"
		print(row)  # Affiche chaque message produit
		producer.send(TOPIC_STREAM, key=entity, value=row)
		producer.flush()
		time.sleep(random.uniform(1.0, 2.0))
	print("Simulation terminée : 10 minutes de production de données.")

if __name__ == "__main__":
	main()
