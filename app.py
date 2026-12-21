"""Run the independent local VM-management teaching application."""

import argparse
import math
from pathlib import Path

from maket.server import ROOT, make_server


def main():
    parser = argparse.ArgumentParser(description="Maket zVirt: локальный учебный стенд без настоящих ВМ.")
    parser.add_argument("--host", choices=("127.0.0.1", "localhost"), default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8877)
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "lab.sqlite3")
    parser.add_argument("--operation-delay", type=float, default=1.5)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port должен быть от 0 до 65535")
    if not math.isfinite(args.operation_delay) or not 0 <= args.operation_delay <= 60:
        parser.error("--operation-delay должен быть от 0 до 60 секунд")
    db_path = args.db if args.db.is_absolute() else ROOT / args.db
    server = make_server(args.host, args.port, db_path, args.operation_delay)
    print(f"Maket zVirt: http://{args.host}:{server.server_port}", flush=True)
    print("Учебная модель. Настоящие виртуальные машины не создаются.", flush=True)
    print("Демо-вход: admin / admin123 или viewer / viewer123. Ctrl+C — остановить.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
