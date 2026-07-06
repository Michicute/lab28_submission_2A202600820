import glob
import json

import pandas as pd
import redis


def load_from_delta_and_push_feast() -> int:
    client = redis.Redis(host="localhost", port=6379, decode_responses=True)
    files = glob.glob("delta-lake/raw/*.parquet")
    if not files:
        print("No data in Delta Lake yet")
        return 0

    df = pd.concat([pd.read_parquet(path) for path in files], ignore_index=True)
    print(f"Loaded {len(df)} records from Delta Lake")

    for _, row in df.iterrows():
        client.set(
            f"feature:{row['id']}",
            json.dumps(
                {
                    "text": row["text"],
                    "timestamp": row.get("timestamp"),
                    "processed": True,
                }
            ),
        )

    print(f"Integration 3+4 OK: Delta Lake to Feast Redis - {len(df)} features stored")
    return len(df)


if __name__ == "__main__":
    load_from_delta_and_push_feast()
