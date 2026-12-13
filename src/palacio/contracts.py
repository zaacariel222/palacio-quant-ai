"""Gera o contrato do escritório 3D: `python -m palacio.contracts` (na raiz do repositório)."""
import json
from pathlib import Path

from pydantic.json_schema import models_json_schema

from palacio.events import AgentState, OfficeEvent

PATH = Path("docs/contracts/office.schema.json")


def build() -> dict:
    _, schema = models_json_schema([(OfficeEvent, "serialization"), (AgentState, "serialization")],
                                   title="Palácio Quant AI — contrato do escritório 3D")
    return schema


if __name__ == "__main__":
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    print(PATH)
