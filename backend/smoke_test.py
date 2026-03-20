import argparse
import sys

import httpx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AmzFlow backend smoke test")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Backend base URL, default: http://127.0.0.1:8000",
    )
    parser.add_argument(
        "--keyword",
        default="laptop",
        help="Keyword used for /api/competitors verification",
    )
    parser.add_argument(
        "--skip-competitors",
        action="store_true",
        help="Only verify / and /health",
    )
    return parser.parse_args()


def assert_ok(response: httpx.Response, label: str) -> None:
    if response.status_code != 200:
        raise RuntimeError(f"{label} failed: HTTP {response.status_code} -> {response.text}")


def main() -> int:
    args = parse_args()
    base_url = args.base_url.rstrip("/")

    try:
        with httpx.Client(timeout=30.0, trust_env=False) as client:
            root_response = client.get(f"{base_url}/")
            assert_ok(root_response, "GET /")
            print(f"[ok] GET / -> {root_response.json()}")

            health_response = client.get(f"{base_url}/health")
            assert_ok(health_response, "GET /health")
            print(f"[ok] GET /health -> {health_response.json()}")

            if not args.skip_competitors:
                competitors_response = client.post(
                    f"{base_url}/api/competitors",
                    json={"keyword": args.keyword, "num_competitors": 3},
                )
                assert_ok(competitors_response, "POST /api/competitors")
                payload = competitors_response.json()
                competitors = payload.get("competitors", [])
                if not competitors:
                    raise RuntimeError("POST /api/competitors succeeded but returned no competitors")
                print(f"[ok] POST /api/competitors -> {len(competitors)} competitors")
    except Exception as exc:
        print(f"[fail] {exc}")
        return 1

    print("[done] smoke test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
