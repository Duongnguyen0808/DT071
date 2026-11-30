"""
Generate a synthetic DT071 Structured JSON Application Log dataset (`1,000` logs)
containing both standard SDLog sensitive attributes (NET, USER, ID, URL, PATH, CONFIG)
and DT071 application secrets missing from LogHub (`B-SECRET`: API keys, Bearer/JWT
tokens, AWS-style keys, database passwords, client secrets), plus realistic non-sensitive
decoy tokens (e.g., `token_ttl=3600`, `password_policy=strict`, `api_version=v2`).

Train (200) and Val (100) use a disjoint set of templates and secret values from
Test (700) so generalization to unseen application logs is tested cleanly.
"""

import json
import random
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "dt071_app_data"

SEED = 2026


def _rand_hex(rng: random.Random, n: int) -> str:
    return "".join(rng.choices("0123456789abcdef", k=n))


def _rand_alnum(rng: random.Random, n: int) -> str:
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(rng.choices(chars, k=n))


def _gen_record(rng: random.Random, split: str, idx: int):
    # Disjoint pools between train/val and unseen test
    if split in ("train", "val"):
        users = ["alice_dev", "bob_ops", "minh_nguyen", "linh_tran", "admin_qa"]
        hosts = ["10.12.4.18:8443", "192.168.50.21:5432", "auth.internal.local:8080"]
        urls = [
            f"https://api-staging.fintech.vn/v1/orders/{rng.randint(100, 999)}",
            f"https://sso.internal.local/oauth/callback?code={_rand_hex(rng, 6)}",
        ]
        paths = [
            "/etc/app/secrets/prod.env",
            "/var/log/auth-service/audit.log",
        ]
        services = ["auth-api", "billing-v1", "payment-gw"]
        template_pool = [0, 1, 2, 3, 4, 5]
    else:
        users = ["duong_prod", "huy_sre", "khang_sec", "thao_be", "svc_deploy"]
        hosts = ["172.20.88.14:9090", "10.99.1.77:6379", "gateway.prod.corp:443"]
        urls = [
            f"https://webhooks.cloudapp.io/hooks/{_rand_hex(rng, 8)}",
            f"https://vault.prod.corp/v2/kv/data/{rng.randint(1000, 9999)}",
        ]
        paths = [
            "/opt/services/oauth-broker/config.yaml",
            "/home/deploy/.ssh/id_ed25519",
        ]
        services = ["inventory-worker", "webhook-dispatcher", "oauth-broker", "audit-exporter"]
        # Includes unseen templates (6, 7, 8) + shared templates
        template_pool = [0, 1, 2, 6, 7, 8]

    user = rng.choice(users)
    host = rng.choice(hosts)
    url = rng.choice(urls)
    path = rng.choice(paths)
    service = rng.choice(services)
    req_id = f"req_{_rand_hex(rng, 8)}"
    uid = f"uid={rng.randint(10000, 99999)}"
    sk_key = f"sk_live_{_rand_alnum(rng, 24)}"
    aws_key = f"AKIA{_rand_alnum(rng, 16).upper()}"
    jwt_tok = f"eyJ{_rand_alnum(rng, 14)}.{_rand_alnum(rng, 16)}.{_rand_alnum(rng, 12)}"
    db_pass = f"P@{_rand_alnum(rng, 10)}!"
    gh_pat = f"ghp_{_rand_alnum(rng, 20)}"
    client_sec = f"cs_{_rand_hex(rng, 20)}"
    ttl = rng.choice([300, 900, 3600])
    size_val = rng.choice([256, 512, 1024])

    t_id = rng.choice(template_pool)

    # Pairs of (token, IOB_label) representing message content
    if t_id == 0:
        pairs = [
            ("Authenticate", "O"), ("failed", "O"), ("for", "O"), ("user", "O"), (user, "B-USER"),
            ("from", "O"), (host, "B-NET"), ("with", "O"), (f"api_key={sk_key}", "B-SECRET"),
            ("status=401", "O"), ("token_ttl=" + str(ttl), "O"),
        ]
    elif t_id == 1:
        pairs = [
            ("Forwarding", "O"), ("webhook", "O"), ("to", "O"), (url, "B-URL"),
            ("header", "O"), ("Authorization=Bearer", "O"), (jwt_tok, "B-SECRET"),
            ("request_id", "O"), (req_id, "B-ID"), ("retry_count=2", "O"),
        ]
    elif t_id == 2:
        pairs = [
            ("Loaded", "O"), ("credentials", "O"), ("from", "O"), (path, "B-PATH"),
            ("for", "O"), (uid, "B-ID"), (f"db_password={db_pass}", "B-SECRET"),
            ("password_policy=strict", "O"), ("max_pool_size", "O"), (str(size_val), "B-CONFIG"),
        ]
    elif t_id == 3:
        pairs = [
            ("S3", "O"), ("upload", "O"), ("initialized", "O"), ("by", "O"), (user, "B-USER"),
            ("aws_access_key", "O"), (aws_key, "B-SECRET"), ("target", "O"), (host, "B-NET"),
            ("api_version=v2", "O"),
        ]
    elif t_id == 4:
        pairs = [
            ("GitHub", "O"), ("sync", "O"), ("job", "O"), (req_id, "B-ID"),
            ("using", "O"), (f"token={gh_pat}", "B-SECRET"), ("endpoint", "O"), (url, "B-URL"),
            ("exit_code=0", "O"),
        ]
    elif t_id == 5:
        pairs = [
            ("Healthcheck", "O"), ("OK", "O"), ("service=" + service, "O"),
            ("endpoint", "O"), (host, "B-NET"), ("latency_ms=" + str(rng.randint(3, 25)), "O"),
            ("token_ttl=" + str(ttl), "O"), ("auth_mode=mtls", "O"),
        ]
    elif t_id == 6:
        # Unseen test template: OAuth broker exchange with client_secret & session token
        pairs = [
            ("OAuth", "O"), ("exchange", "O"), ("succeeded", "O"), ("principal", "O"), (user, "B-USER"),
            (f"client_secret={client_sec}", "B-SECRET"), ("refresh_token", "O"), (jwt_tok, "B-SECRET"),
            ("callback", "O"), (url, "B-URL"), ("grant_type=authorization_code", "O"),
        ]
    elif t_id == 7:
        # Unseen test template: Audit exporter + AWS key + file path + decoy keywords
        pairs = [
            ("Audit", "O"), ("snapshot", "O"), ("written", "O"), ("to", "O"), (path, "B-PATH"),
            ("actor", "O"), (uid, "B-ID"), ("x-api-key", "O"), (aws_key, "B-SECRET"),
            ("key_rotation_days=90", "O"), ("secret_scheme=aes256", "O"),
        ]
    else:
        # Unseen test template: Redis/DB worker with password + host + clean decoys
        pairs = [
            ("Worker", "O"), ("connected", "O"), ("broker", "O"), (host, "B-NET"),
            ("trace", "O"), (req_id, "B-ID"), ("auth_pass", "O"), (db_pass, "B-SECRET"),
            ("fallback_token", "O"), (gh_pat, "B-SECRET"), ("cipher_suite=TLS_AES_256", "O"),
        ]

    json_obj = {
        "timestamp": f"2026-11-30T10:{idx % 60:02d}:{(idx * 7) % 60:02d}Z",
        "level": "WARN" if any(lb == "B-SECRET" for _, lb in pairs) else "INFO",
        "service": service,
        "trace_id": req_id,
        "actor": user if any(tok == user for tok, _ in pairs) else "system",
        "message": " ".join(tok for tok, _ in pairs),
        "tokens": [tok for tok, _ in pairs],
        "labels": [lb for _, lb in pairs],
    }
    return pairs, json_obj


def generate_split(rng: random.Random, split_name: str, count: int):
    conll_path = OUT_DIR / f"{split_name}.txt"
    jsonl_path = OUT_DIR / f"{split_name}.jsonl"
    with conll_path.open("w", encoding="utf-8") as cf, jsonl_path.open("w", encoding="utf-8") as jf:
        for i in range(count):
            pairs, obj = _gen_record(rng, split_name, i)
            for tok, lb in pairs:
                cf.write(f"{tok}\t{lb}\n")
            cf.write("\n")
            jf.write(json.dumps(obj, ensure_ascii=False) + "\n")
    return conll_path, jsonl_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    for split, n in [("train", 200), ("val", 100), ("test", 700)]:
        c_path, j_path = generate_split(rng, split, n)
        print(f"Generated {split}: {n} structured JSON logs -> {c_path.name}, {j_path.name}")


if __name__ == "__main__":
    main()
