import json
from collections import defaultdict

from kafka import KafkaConsumer, KafkaProducer

BOOTSTRAP_SERVERS = "localhost:29092"
TOPIC_STREAM = "edu-stream"
TOPIC_HIGHLIGHTS = "edu-highlights"
GAP_THRESHOLD = 5.0


def extract_gap_alerts(message):
    metrics = message.get("metrics", {})
    gaps = []
    pairs = [
        ("tertiary_female", "tertiary_male", "tertiary_enrolment_gap"),
        ("secondary_female", "secondary_male", "secondary_net_enrolment_gap"),
        ("primary_female", "primary_male", "primary_net_enrolment_gap"),
    ]
    for female_key, male_key, gap_name in pairs:
        female = metrics.get(female_key)
        male = metrics.get(male_key)
        if female is None or male is None:
            gaps.append({
                "gap_type": gap_name,
                "female": female,
                "male": male,
                "gap": None,
                "reason": "missing_data"
            })
            continue
        gap = abs(female - male)
        if gap > GAP_THRESHOLD:
            gaps.append(
                {
                    "gap_type": gap_name,
                    "female": female,
                    "male": male,
                    "gap": gap,
                }
            )
    return gaps


def main():
    consumer = KafkaConsumer(
        TOPIC_STREAM,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        auto_offset_reset="latest",
        enable_auto_commit=True,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        key_deserializer=lambda k: k.decode("utf-8") if k else None,
    )

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    alerts_by_entity = defaultdict(int)

    for record in consumer:
        message = record.value
        entity = message.get("entity") or "unknown"
        year = message.get("year")

        gaps = extract_gap_alerts(message)
        for gap_info in gaps:
            alert = {
                "dataset": message.get("dataset"),
                "entity": entity,
                "year": year,
                "threshold": GAP_THRESHOLD,
                **gap_info,
            }
            producer.send(TOPIC_HIGHLIGHTS, key=entity, value=alert)
            alerts_by_entity[entity] += 1
            if gap_info.get("reason") == "missing_data":
                print(f"Alerte données manquantes: {entity} {year} {gap_info['gap_type']} (femelle={gap_info['female']}, mâle={gap_info['male']})")
            else:
                print(
                    f"Disparite > {GAP_THRESHOLD}%: {entity} {year} "
                    f"{gap_info['gap_type']} gap={gap_info['gap']:.2f}"
                )

        if gaps:
            print(
                f"Total alertes pour {entity}: {alerts_by_entity[entity]}"
            )


if __name__ == "__main__":
    main()
