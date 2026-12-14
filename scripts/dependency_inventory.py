"""Record installed distribution versions and license declarations, without network access."""

import json
from importlib.metadata import distributions

from app.core.config import PROJECT_ROOT


def main() -> None:
    records = []
    for distribution in sorted(distributions(), key=lambda item: item.metadata["Name"].lower()):
        metadata = distribution.metadata
        if metadata["Name"] == "pip":
            continue
        classifiers = [
            value for value in metadata.get_all("Classifier", []) if value.startswith("License")
        ]
        records.append(
            {
                "name": metadata["Name"],
                "version": distribution.version,
                "requires_python": metadata.get("Requires-Python"),
                "license": metadata.get("License-Expression") or metadata.get("License"),
                "license_classifiers": classifiers,
                "source": f"https://pypi.org/project/{metadata['Name']}/{distribution.version}/",
            }
        )
    path = PROJECT_ROOT / "docs/dependency-inventory.json"
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Recorded {len(records)} installed distributions in {path.name}")


if __name__ == "__main__":
    main()
