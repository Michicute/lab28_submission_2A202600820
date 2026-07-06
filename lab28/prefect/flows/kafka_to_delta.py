import json
import os
from datetime import datetime

import pandas as pd
from kafka import KafkaConsumer
from prefect import flow, task


@task
def consume_and_process() -> list[dict]:
    consumer = KafkaConsumer(
        "data.raw",
        bootstrap_servers=os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:29092"),
        auto_offset_reset="earliest",
        consumer_timeout_ms=5000,
        value_deserializer=lambda message: json.loads(message.decode("utf-8")),
    )
    records = [message.value for message in consumer]
    consumer.close()
    print(f"Consumed {len(records)} records from Kafka")
    return records


@task
def save_to_delta(records: list[dict]) -> None:
    if not records:
        print("No records to save")
        return

    output_dir = os.environ.get("DELTA_RAW_PATH", "/opt/delta-lake/raw")
    os.makedirs(output_dir, exist_ok=True)
    df = pd.DataFrame(records)
    output_file = f"{output_dir}/batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.parquet"
    df.to_parquet(output_file)
    print(f"Saved {len(df)} records to {output_file}")


@flow(name="Kafka to Delta Pipeline")
def kafka_to_delta_flow() -> None:
    records = consume_and_process()
    save_to_delta(records)


if __name__ == "__main__":
    kafka_to_delta_flow()
